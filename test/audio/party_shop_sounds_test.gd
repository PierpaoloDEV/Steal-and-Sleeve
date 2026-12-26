extends GdUnitTestSuite
## I suoni di festa, asta, garage, clienti speciali e Polaroid: file veri, e i rilanci uno per nota.

const PLACED: Array[StringName] = [&"applause", &"firework", &"thermometer_pop", &"card_dive", &"guest_rich",
	&"guest_influencer", &"garage_cough", &"garage_van_horn", &"garage_truck_horn", &"garage_semi_horn",
	&"garage_rotor", &"garage_ufo", &"garage_countdown", &"garage_rocket", &"polaroid"]
const FLAT: Array[StringName] = [&"stamp", &"auction_knock", &"auction_gavel"]


## I file da cui esce il suono `id`.
func _files(id: StringName, args: Array = []) -> Array[String]:
	var stream := SoundBook.stream(id, args)
	var varied := stream as AudioStreamRandomizer
	if varied == null:
		return [stream.resource_path]
	var out: Array[String] = []
	for i in varied.streams_count:
		out.append(varied.get_stream(i).resource_path)
	return out


func test_every_sound_is_a_file_in_its_folder() -> void:
	for id in PLACED:
		for file in _files(id):
			assert_str(file).override_failure_message("%s: %s" % [id, file]).starts_with("res://assets/audio/world/")
	for id in FLAT:
		for file in _files(id):
			assert_str(file).override_failure_message("%s: %s" % [id, file]).starts_with("res://assets/audio/flat/")


func test_fireworks_vary_and_the_applause_goes_on() -> void:
	assert_int(_files(&"firework").size()).is_equal(3)
	assert_bool(SoundSpec.loops(SoundBook.stream(&"applause"))).is_true()


func test_every_raise_has_its_own_note() -> void:
	var files: Array[String] = []
	for count in range(1, IllegalAuction.MAX_RAISES + 1):
		var file := _files(&"auction_bid", [count])[0]
		assert_array(files).not_contains([file])
		files.append(file)
