extends GdUnitTestSuite
## L'Album quanto basta al banco (SPEC §6.2, §7.4): sa quali numeri mancano, le copie non
## entrano, un errore di stampa di un numero che hai non è nuovo, e va e torna dal salvataggio.


func _card(index: int) -> Card:
	return Card.new(CardSets.base_set(), index)


func test_a_new_album_misses_every_card() -> void:
	var album := Album.new()
	assert_bool(album.is_missing(_card(0))).is_true()
	assert_int(album.count()).is_equal(0)


func test_a_card_put_in_is_no_longer_missing() -> void:
	var album := Album.new()
	assert_bool(album.add(_card(7))).is_true()
	assert_bool(album.is_missing(_card(7))).is_false()
	assert_bool(album.is_missing(_card(8))).is_true()
	assert_bool(album.add(_card(7))).is_false()
	assert_int(album.count()).is_equal(1)


func test_copies_never_go_in() -> void:
	var copy := _card(3)
	copy.is_copy = true
	assert_bool(Album.new().add(copy)).is_false()


func test_a_misprint_of_a_number_you_have_is_not_new() -> void:
	var album := Album.new()
	album.add(_card(5))
	var misprint := _card(5)
	misprint.misprint = Card.Misprint.NAME
	assert_bool(album.is_missing(misprint)).is_false()


func test_it_comes_back_from_the_save() -> void:
	var album := Album.new()
	for index in [9, 2, 40]:
		album.add(_card(index))
	var data := SaveReader.new(JSON.parse_string(JSON.stringify(album.to_dict())))
	var back := Album.from_reader(data)
	assert_bool(data.broken).is_false()
	assert_int(back.count()).is_equal(3)
	assert_bool(back.is_missing(_card(2))).is_false()


func test_unknown_sets_and_numbers_spoil_the_save() -> void:
	for bad: Dictionary in [{"nope": [1]}, {CardSets.base_set().id: [CardSetData.CARD_COUNT]},
			{CardSets.base_set().id: ["x"]}]:
		var data := SaveReader.new(bad)
		Album.from_reader(data)
		assert_bool(data.broken).is_true()
