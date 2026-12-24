extends GdUnitTestSuite
## Le voci dei personaggi (SPEC §10.3): il verso giusto per ogni battuta, il bus delle voci, toni
## vicini, e l'"Ah!" che si sente sopra il resto.

const SOUNDS: Array[StringName] = [&"voice_ah", &"voice_mh", &"voice_ehi", &"voice_talk"]

var _root: Node3D


func before_test() -> void:
	_root = auto_free(Node3D.new())
	add_child(_root)
	var camera := Camera3D.new()
	_root.add_child(camera)
	camera.make_current()


func after_test() -> void:
	for player in _root.find_children("Voice*", "", true, false):
		Audio.stop(player)
	for bus in Audio.BASE:
		Audio._ducked[bus] = 0.0
		Audio._hold[bus] = 0.0


func _voice(tone := 1.0) -> AudioStreamPlayer3D:
	return Babble.speaker(_root, tone, 14.0)


func test_every_line_has_its_sound() -> void:
	assert_str(Babble.sound_for(Clerk.GASP)).is_equal("voice_ah")
	assert_str(Babble.sound_for(Clerk.HM)).is_equal("voice_mh")
	assert_str(Babble.sound_for(Clerk.HEY)).is_equal("voice_ehi")
	assert_str(Babble.sound_for(Clerk.OUT)).is_equal("voice_ehi")


## Chi si è dimenticato qualcosa o si scusa non deve sembrare uno che ti ha visto.
func test_harmless_lines_do_not_sound_like_a_warning() -> void:
	for words in [Clerk.OOPS, Clerk.SORRY, Clerk.HUH, ""]:
		assert_str(Babble.sound_for(words)).is_equal("voice_talk")


func test_the_voices_are_on_their_bus_and_vary() -> void:
	for id in SOUNDS:
		var spec := SoundBook.spec(id)
		assert_str(spec.bus()).is_equal("Voices")
		assert_object(spec.stream()).is_instanceof(AudioStreamRandomizer)
		assert_int(spec.copies).is_equal(0)


func test_the_tones_stay_close() -> void:
	for tone in [Babble.DISTRACTED, Babble.CURIOUS, Babble.WANDERER, Babble.GUARD, Babble.CUSTOMER,
			Babble.RICH, Babble.INFLUENCER, Babble.AGENT, Babble.HOODED]:
		assert_float(tone).is_between(0.85, 1.12)


func test_a_new_line_cuts_the_one_before() -> void:
	var voice := _voice(Babble.GUARD)
	Babble.say(voice, Clerk.HM)
	assert_bool(voice.playing).is_true()
	Babble.say(voice, Clerk.HEY)
	assert_bool(voice.playing).is_true()
	assert_str(voice.get_meta(Audio.META)).is_equal("voice_ehi")
	assert_float(voice.pitch_scale).is_equal_approx(Babble.GUARD, 0.001)


func test_the_gasp_lowers_music_and_vacuum_but_the_chatter_does_not() -> void:
	var voice := _voice()
	Babble.say(voice)
	await get_tree().create_timer(0.3).timeout
	assert_float(Audio.ducked(&"MusicDuck")).is_equal(0.0)
	Babble.say(voice, Clerk.GASP)
	await get_tree().create_timer(0.3).timeout
	assert_float(Audio.ducked(&"MusicDuck")).is_less(-20.0)
	assert_float(Audio.ducked(&"Vacuum")).is_less(-6.0)
