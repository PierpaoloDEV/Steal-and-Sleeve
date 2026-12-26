extends GdUnitTestSuite
## I rumori di fondo (SPEC §10.3): quelli del posto dove sei, che cambiano con una dissolvenza, il brusio
## che cresce col livello del negozio, e i macchinari, di cui si sentono solo i più vicini.

const CITY := "res://scenes/city/city.tscn"
const BENCH := preload("res://tools/backroom_bench/backroom_bench.gd")

var _city: City
var _run: Run


func after_test() -> void:
	Game.run = null


func _load(evening := false) -> void:
	_run = Run.new_game(189)
	if evening:
		_run.close_shops()
		_run.arrive_home()
		_run.report = null
		_run.backroom_level = 6
		_run.upgrades[Upgrades.UNPACKER_ID] = 4
		BENCH.fill(_run.layout)
	Game.start(_run)
	_city = scene_runner(CITY).scene() as City
	await _wait(0.2)


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout


func _player() -> Player:
	return get_tree().get_first_node_in_group(Player.GROUP) as Player


## Il volume di un file dopo il `db` della sua riga, in dB RMS.
func _level(id: StringName) -> float:
	var data := (SoundBook.stream(id) as AudioStreamWAV)
	var bytes := FileAccess.get_file_as_bytes(data.resource_path)
	var sum := 0.0
	var count := 0
	for i in range(1024, bytes.size() - 1, 64):
		sum += pow(bytes.decode_s16(i) / 32768.0, 2.0)
		count += 1
	return linear_to_db(sqrt(sum / count)) + SoundBook.spec(id).db


func test_every_city_has_its_own_sounds() -> void:
	for theme in CityTheme.IDS:
		var day := PlaceAmbience.sounds_for(theme, false, 0, true)
		assert_int(day.size()).is_equal(2)
		for id: StringName in day:
			assert_object(SoundBook.spec(id)).override_failure_message("manca " + id).is_not_null()
		assert_array(PlaceAmbience.sounds_for(theme, false, 0, false).keys()).is_equal([StringName("street_" + theme)])


func test_the_murmur_grows_with_the_shop() -> void:
	var before := -100.0
	for level: int in ShopData.LEVELS + [CardSetData.FAIR_LEVEL]:
		var murmur: Array = PlaceAmbience.MURMURS[level]
		var now := _level(murmur[0]) + float(murmur[1])
		assert_float(now).override_failure_message("livello %d: %.1f dB dopo %.1f" % [level, now, before]).is_greater(before)
		before = now


func test_walking_into_a_shop_fades_from_the_street() -> void:
	await _load()
	var ambience := _city.ambience
	_player().global_position = City.lot_front(1) + Vector3(0, 0, -4)
	await _wait(PlaceAmbience.FADE_SECONDS + 0.4)
	assert_float(ambience.gain(&"street_province")).is_equal_approx(1.0, 0.01)
	assert_float(ambience.gain(&"murmur_small")).is_equal(0.0)
	_player().global_position = _city.shops[0].global_position + Vector3(0, 0.1, 0)
	# Nessuno stacco: da un fotogramma all'altro cambia sempre poco.
	var last := ambience.gain(&"street_province")
	var end := Time.get_ticks_msec() + int((PlaceAmbience.FADE_SECONDS + 0.4) * 1000)
	var middle := false
	while Time.get_ticks_msec() < end:
		await get_tree().process_frame
		var now := ambience.gain(&"street_province")
		assert_float(absf(now - last)).is_less_equal(get_process_delta_time() / PlaceAmbience.FADE_SECONDS + 0.1)
		middle = middle or (now < 0.9 and now > 0.3 and ambience.gain(&"murmur_small") > 0.0)
		last = now
	assert_bool(middle).is_true()
	assert_float(last).is_equal_approx(db_to_linear(PlaceAmbience.INDOORS_DB), 0.01)
	assert_float(ambience.gain(&"murmur_small")).is_equal_approx(db_to_linear(-4.0), 0.01)
	# A negozi chiusi non c'è più nessuno che parla.
	_run.close_shops()
	await _wait(PlaceAmbience.FADE_SECONDS + 0.4)
	assert_float(ambience.gain(&"murmur_small")).is_equal(0.0)


func test_every_machine_has_a_sound() -> void:
	for file in ResourceLoader.list_directory("res://data/machines/"):
		var data := load("res://data/machines/" + file) as MachineData
		if data == null:
			continue
		assert_bool(MachineSounds.SOUNDS.has(data.id)).override_failure_message(data.id).is_true()
		assert_int(SoundBook.spec(MachineSounds.SOUNDS[data.id]).copies).is_greater(0)


func test_of_a_full_backroom_only_the_nearest_are_heard() -> void:
	await _load(true)
	var sounds := _city.your_shop.builder.sounds
	var camera := Camera3D.new()
	_city.your_shop.builder.add_child(camera)
	camera.make_current()
	for spot: Vector3 in [Vector3(-8, 1.6, -8), Vector3(10, 1.6, -14)]:
		camera.position = spot
		await _wait(1.0)
		var heard := sounds.heard(&"machine_belt")
		assert_int(heard.size()).is_equal(SoundBook.spec(&"machine_belt").copies)
		var away := func(piece: BackroomLayout.Piece) -> float:
			return camera.position.distance_to(MachineView.center(piece.data(), piece.origin, piece.turns))
		var belts: Array = _run.layout.pieces.filter(func(p: BackroomLayout.Piece) -> bool: return p.data().belt)
		assert_int(belts.size()).is_greater(100)
		belts.sort_custom(func(a: Variant, b: Variant) -> bool: return away.call(a) < away.call(b))
		for piece in heard:
			assert_float(away.call(piece)).is_less(away.call(belts[heard.size() - 1]) + MachineSounds.STICKY + 0.2)
		for player: AudioStreamPlayer3D in sounds.get_children():
			assert_bool(player.position.is_finite()).is_true()
	# Gli altoparlanti non crescono coi macchinari.
	assert_int(sounds.get_child_count()).is_less(40)
	var start := Time.get_ticks_usec()
	for i in 20:
		sounds._review()
	var each := (Time.get_ticks_usec() - start) / 20.0
	print("retrobottega pieno, %d pezzi: %.0f us a giro, 5 giri al secondo" % [_run.layout.pieces.size(), each])
	assert_float(each).is_less(3000.0)
	# Lontano dal retrobottega tacciono tutti.
	camera.global_position = City.lot_front(8)
	await _wait(0.8)
	assert_array(sounds.heard(&"machine_belt")).is_empty()


func test_a_dismantled_belt_stops() -> void:
	await _load(true)
	var sounds := _city.your_shop.builder.sounds
	var camera := Camera3D.new()
	_city.your_shop.builder.add_child(camera)
	camera.make_current()
	camera.position = Vector3(-8, 1.6, -12)
	await _wait(0.8)
	var piece := sounds.heard(&"machine_belt")[0]
	_run.layout.remove(piece)
	await _wait(0.1)
	assert_array(sounds.heard(&"machine_belt")).not_contains([piece])


## Un colpo per ogni carta che arriva nella cassetta, nessuno se non arriva niente.
func test_a_card_landing_in_the_box_knocks() -> void:
	await _load(true)
	var sounds := _city.your_shop.builder.sounds
	var box: BackroomLayout.Piece = _run.layout.pieces.filter(func(p: BackroomLayout.Piece) -> bool:
		return p.id == BackroomSim.CARD_BOX_ID)[0]
	var camera := Camera3D.new()
	_city.your_shop.builder.add_child(camera)
	camera.make_current()
	camera.position = MachineView.center(box.data(), box.origin, box.turns) + Vector3(0, 1.6, 1)
	Game.paused = true
	await _wait(0.8)
	assert_array(sounds.heard(&"machine_box")).contains([box])
	var player := sounds.get_node("MachineBox0") as AudioStreamPlayer3D
	assert_bool(player.playing).is_false()
	box.goods.append(Goods.of_pack(Pack.new(CardSets.base_set(), 1)))
	await get_tree().process_frame
	await get_tree().process_frame
	assert_bool(player.playing).is_true()
	Game.paused = false
