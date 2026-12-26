extends GdUnitTestSuite
## I suoni del banco da lavoro (`BenchSounds`): ogni stella e ogni rarità ha il suo file.


func _file_of(id: StringName) -> String:
	assert_object(SoundBook.spec(id)).override_failure_message("manca " + id).is_not_null()
	return SoundBook.stream(id).resource_path


func test_every_star_and_rarity_has_its_own_file() -> void:
	var files: Array[String] = []
	for i in CardSetData.Rarity.size():
		files.append(_file_of(StringName("bench_star%d" % i)))
		files.append(_file_of(StringName("bench_rarity%d" % i)))
	for id: StringName in [&"bench_drum", &"bench_golden", &"bench_holo"]:
		files.append(_file_of(id))
	for file in files:
		assert_str(file).starts_with("res://assets/audio/flat/")
		assert_int(files.count(file)).is_equal(1)


## Più una carta è rara, più la sua frase è forte e lunga.
func test_rarer_cards_sound_bigger() -> void:
	for i in range(1, CardSetData.Rarity.size()):
		assert_float(BenchSounds.RARITY_DB[i]).is_greater(BenchSounds.RARITY_DB[i - 1])
		assert_float(SoundBook.stream(StringName("bench_rarity%d" % i)).get_length()) \
				.is_greater(SoundBook.stream(StringName("bench_rarity%d" % (i - 1))).get_length())


## La Leggendaria batte il tamburo una volta per gradino oltre la Rara.
func test_the_drum_has_a_note_for_every_beat() -> void:
	assert_int(BenchSounds.DRUM_STEPS.size()).is_equal(CardSetData.Rarity.LEGENDARY - 2)
