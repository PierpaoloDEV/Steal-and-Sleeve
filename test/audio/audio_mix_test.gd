extends GdUnitTestSuite
## Come i suoni stanno insieme (SPEC §10.3): chi si sente sopra chi, la musica che scende con allarme e
## sirena e risale piano, il limite di copie. I volumi si misurano sui bus, col mixer vero.

const LOUD := &"test_music"
const FLOOR := &"test_ambience"
const BELT := &"test_belt"
const CLACK := &"test_clack"
const BELTS := 100

var _root: Node3D
var _camera: Camera3D


func before() -> void:
	# Fondo e musica forti quanto un file può esserlo: il caso peggiore.
	SoundBook.add(LOUD, SoundSpec.Kind.MUSIC, _tone.bind(330.0, true))
	SoundBook.add(FLOOR, SoundSpec.Kind.AMBIENCE, _tone.bind(200.0, true))
	SoundBook.add(BELT, SoundSpec.Kind.AMBIENCE, _tone.bind(150.0, true), {copies = 6})
	SoundBook.add(CLACK, SoundSpec.Kind.EFFECT, _tone.bind(500.0, false), {copies = 3})


func before_test() -> void:
	_root = auto_free(Node3D.new())
	add_child(_root)
	_camera = Camera3D.new()
	_root.add_child(_camera)
	_camera.make_current()


func after_test() -> void:
	for player in _root.find_children("*", "", true, false):
		if player.has_meta(Audio.META):
			Audio.stop(player)
	# Il mix torna com'era per il prossimo test.
	for bus in Audio.BASE:
		Audio._ducked[bus] = 0.0
		Audio._hold[bus] = 0.0


func _tone(pitch: float, looped: bool) -> AudioStreamWAV:
	const RATE := 22050
	var data := PackedByteArray()
	data.resize(RATE * 2)
	for i in RATE:
		data.encode_s16(i * 2, int(sin(TAU * pitch * i / RATE) * 0.95 * 30000.0))
	var made := AudioStreamWAV.new()
	made.format = AudioStreamWAV.FORMAT_16_BITS
	made.mix_rate = RATE
	made.data = data
	if looped:
		made.loop_mode = AudioStreamWAV.LOOP_FORWARD
		made.loop_end = RATE
	return made


func _at(id: StringName, distance: float, heard_from := 60.0) -> AudioStreamPlayer3D:
	var player := Audio.speaker(_root, "S", id, heard_from)
	player.position = Vector3(0, 0, -distance)
	return player


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout


## Il picco più alto su `bus` in un po' di tempo, in dB, col suo volume compreso.
func _loudest(bus: StringName, seconds := 0.4) -> float:
	var index := AudioServer.get_bus_index(bus)
	var peak := -200.0
	var end := Time.get_ticks_msec() + int(seconds * 1000)
	while Time.get_ticks_msec() < end:
		await get_tree().process_frame
		peak = maxf(peak, maxf(AudioServer.get_bus_peak_volume_left_db(index, 0),
				AudioServer.get_bus_peak_volume_right_db(index, 0)))
	return peak


func _sounding(players: Array) -> Array:
	return players.filter(func(p: AudioStreamPlayer3D) -> bool: return p.playing)


func test_every_sound_goes_on_a_bus_that_exists() -> void:
	for id in SoundBook.ids():
		assert_int(AudioServer.get_bus_index(SoundBook.spec(id).bus())).is_greater(0)
	for bus: Array in [[&"MusicDuck", &"Music"], [&"Cues", &"Effects"], [&"Vacuum", &"Effects"], [&"Ambience", &"Effects"]]:
		assert_str(AudioServer.get_bus_send(AudioServer.get_bus_index(bus[0]))).is_equal(bus[1])


## Con aspiratore, fondo e musica accesi, l'allarme sta sopra a tutti.
func test_the_alarm_is_heard_over_everything() -> void:
	Audio.play(Audio.flat(_root, "Music", LOUD))
	Audio.play(Audio.flat(_root, "Floor", FLOOR))
	var motor := Audio.flat(_root, "Motor", &"vacuum")
	motor.volume_db = Vacuum.MOTOR_DB
	Audio.play(motor)
	await _wait(0.3)
	# Alla distanza massima da cui una telecamera ti riprende.
	Audio.play(_at("alarm", CameraEye.CONE_RANGE))
	await _wait(0.25)
	var levels := {}
	for i in 8:
		for bus: StringName in [&"Cues", &"Vacuum", &"Ambience", &"MusicDuck"]:
			levels[bus] = maxf(levels.get(bus, -200.0), await _loudest(bus, 0.015))
	for bus: StringName in [&"Vacuum", &"Ambience", &"MusicDuck"]:
		assert_float(levels[bus]).override_failure_message("%s copre l'allarme: %s" % [bus, levels]) \
				.is_less(levels[&"Cues"])


func test_the_order_without_cues() -> void:
	var motor := Audio.flat(_root, "Motor", &"vacuum")
	motor.volume_db = Vacuum.MOTOR_DB
	Audio.play(motor)
	Audio.play(Audio.flat(_root, "Music", LOUD))
	Audio.play(Audio.flat(_root, "Floor", FLOOR))
	await _wait(0.4)
	var vacuum := await _loudest(&"Vacuum")
	var ambience := await _loudest(&"Ambience")
	assert_float(vacuum).is_greater(ambience)
	assert_float(ambience).is_greater(await _loudest(&"MusicDuck"))


func test_music_almost_stops_with_the_alarm_and_comes_back_slowly(id: String,
		test_parameters := [["alarm"], ["siren"]]) -> void:
	var ringing := _at(id, 10.0)
	Audio.play(ringing)
	await _wait(0.5)
	assert_float(Audio.ducked(&"MusicDuck")).is_equal(-40.0)
	Audio.stop(ringing)
	# Prima aspetta, poi sale piano.
	await _wait(0.5)
	assert_float(Audio.ducked(&"MusicDuck")).is_equal(-40.0)
	await _wait(1.5)
	assert_float(Audio.ducked(&"MusicDuck")).is_between(-39.0, -20.0)


func test_an_alarm_too_far_to_hear_lowers_nothing() -> void:
	Audio.play(_at(&"alarm", 80.0))
	await _wait(0.4)
	assert_float(Audio.ducked(&"MusicDuck")).is_equal(0.0)


## Abbassare la musica non tocca il volume scelto nelle impostazioni.
func test_the_players_volumes_stay() -> void:
	var music := AudioServer.get_bus_index("Music")
	var effects := AudioServer.get_bus_index("Effects")
	var before_db := [AudioServer.get_bus_volume_db(music), AudioServer.get_bus_volume_db(effects)]
	Audio.play(_at(&"alarm", 5.0))
	await _wait(0.4)
	assert_array([AudioServer.get_bus_volume_db(music), AudioServer.get_bus_volume_db(effects)]).is_equal(before_db)


func test_of_a_hundred_belts_only_the_nearest_are_heard() -> void:
	var belts: Array[AudioStreamPlayer3D] = []
	for i in BELTS:
		belts.append(_at(BELT, BELTS - i))
		Audio.play(belts[i])
	await _wait(0.3)
	assert_array(_sounding(belts)).contains_exactly_in_any_order(belts.slice(BELTS - 6))
	assert_bool(Audio.is_on(belts[0])).is_true()
	# Dall'altra parte della fila si sentono gli altri.
	_camera.position.z = -(BELTS + 1)
	await _wait(0.3)
	assert_array(_sounding(belts)).contains_exactly_in_any_order(belts.slice(0, 6))
	# Uno spento non torna, e lascia il posto a un altro.
	Audio.stop(belts[0])
	await _wait(0.3)
	assert_bool(Audio.is_on(belts[0])).is_false()
	assert_array(_sounding(belts)).contains_exactly_in_any_order(belts.slice(1, 7))


func test_a_hundred_belts_cost_almost_nothing() -> void:
	for i in BELTS:
		Audio.play(_at(BELT, 1.0 + i))
	var start := Time.get_ticks_usec()
	for i in 20:
		Audio._review()
	var each := (Time.get_ticks_usec() - start) / 20.0
	print("cento nastri: %.0f us a giro, 10 giri al secondo" % each)
	assert_float(each).is_less(5000.0)


func test_a_short_sound_gives_way_to_a_nearer_one() -> void:
	var near: Array[AudioStreamPlayer3D] = [_at(CLACK, 2.0), _at(CLACK, 3.0), _at(CLACK, 9.0)]
	for player in near:
		assert_bool(Audio.play(player)).is_true()
	var ended := []
	near[2].finished.connect(func() -> void: ended.append(true))
	assert_bool(Audio.play(_at(CLACK, 20.0))).is_false()
	assert_bool(Audio.play(_at(CLACK, 5.0))).is_true()
	assert_bool(near[2].playing).is_false()
	assert_array(ended).has_size(1)


## Spegnere un negozio e riaccenderlo non fa ripartire chi deve tacere.
func test_the_limit_holds_after_a_pause() -> void:
	var belts: Array[AudioStreamPlayer3D] = []
	for i in 10:
		belts.append(_at(BELT, 1.0 + i))
		Audio.play(belts[i])
	await _wait(0.2)
	_root.process_mode = Node.PROCESS_MODE_DISABLED
	await _wait(0.2)
	assert_array(_sounding(belts)).is_empty()
	assert_bool(Audio.is_on(belts[0])).is_true()
	_root.process_mode = Node.PROCESS_MODE_INHERIT
	await _wait(0.3)
	assert_array(_sounding(belts)).contains_exactly_in_any_order(belts.slice(0, 6))


## Il sottotitolo di un suono che tace perché lontano sparisce, e torna quando si risente.
func test_the_caption_follows_what_is_heard() -> void:
	var belts: Array[AudioStreamPlayer3D] = []
	for i in 7:
		belts.append(_at(BELT, 1.0 + i))
		Audio.play(belts[i])
	var heard := CaptionsHud.Heard.new()
	heard.source = belts[6]
	await _wait(0.2)
	assert_bool(heard.is_alive()).is_true()
	assert_bool(heard.is_hushed()).is_true()
	Audio.stop(belts[0])
	await _wait(0.2)
	assert_bool(heard.is_hushed()).is_false()
	Audio.stop(belts[6])
	assert_bool(heard.is_alive()).is_false()


func test_repeated_sounds_vary() -> void:
	for id: StringName in [&"clerk_step", &"guard_keys", &"bench_tear", &"bench_deal"]:
		var varied := SoundBook.stream(id) as AudioStreamRandomizer
		assert_object(varied).is_not_null()
		assert_float(varied.random_pitch_semitones).is_greater(0.0)


## Nessuno script suona da solo, saltando il mix.
func test_everyone_plays_through_audio() -> void:
	var found := PackedStringArray()
	_look("res://scripts", found)
	assert_array(found).is_empty()


func _look(dir: String, found: PackedStringArray) -> void:
	for sub in DirAccess.get_directories_at(dir):
		_look(dir.path_join(sub), found)
	for file in DirAccess.get_files_at(dir):
		var path := dir.path_join(file)
		if file.get_extension() == "gd" and path != "res://scripts/autoload/audio.gd" \
				and "AudioStreamPlayer" in FileAccess.get_file_as_string(path) \
				and ("AudioStreamPlayer.new" in FileAccess.get_file_as_string(path)
				or "AudioStreamPlayer3D.new" in FileAccess.get_file_as_string(path)):
			found.append(path)
