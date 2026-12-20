extends GdUnitTestSuite
## Le regole dell'Album (SPEC §7.4): un posto per numero che raccoglie anche le singole
## varianti, una carta entra solo se porta qualcosa che manca, le copie mai; la griglia del
## mazzetto mostra le errate senza l'errore; un set è completo con 120 posti pieni; va e
## torna dal salvataggio, anche da quelli di prima delle varianti.


func _card(index: int, holo := false, full_art := false,
		misprint := Card.Misprint.NONE, card_set: CardSetData = null) -> Card:
	var card := Card.new(card_set if card_set != null else CardSets.base_set(), index)
	card.holo = holo
	card.full_art = full_art
	card.misprint = misprint
	return card


## Il primo numero delle Segrete del set base: solo loro e le Leggendarie possono essere Full art.
func _secret() -> int:
	return CardSets.base_set().first_index(CardSetData.Rarity.SECRET)


func test_a_new_album_misses_every_card() -> void:
	var album := Album.new()
	assert_bool(album.is_missing(_card(0))).is_true()
	assert_int(album.count()).is_equal(0)


func test_a_card_goes_in_only_if_its_number_is_missing() -> void:
	var album := Album.new()
	assert_bool(album.add(_card(7))).is_true()
	assert_bool(album.is_missing(_card(7))).is_false()
	assert_bool(album.is_missing(_card(8))).is_true()
	assert_bool(album.can_add(_card(7))).is_false()
	assert_bool(album.add(_card(7))).is_false()
	assert_int(album.count()).is_equal(1)


func test_copies_never_go_in() -> void:
	var copy := _card(3, true)
	copy.is_copy = true
	var album := Album.new()
	assert_bool(album.add(copy)).is_false()
	album.add(_card(3))
	assert_bool(album.add(copy)).is_false()


func test_a_variant_that_is_missing_goes_in_beside_the_number() -> void:
	var album := Album.new()
	album.add(_card(5))
	assert_bool(album.add(_card(5, true))).is_true()
	assert_bool(album.add(_card(5, true))).is_false()
	assert_bool(album.add(_card(5, false, false, Card.Misprint.ART))).is_true()
	assert_int(album.cards_at("CON", 5).size()).is_equal(3)
	assert_int(album.count()).is_equal(1)


func test_once_you_have_the_holo_the_normal_card_brings_nothing() -> void:
	var album := Album.new()
	album.add(_card(9, true))
	assert_bool(album.can_add(_card(9))).is_false()


func test_variants_count_one_by_one_not_as_combinations() -> void:
	var secret := _secret()
	var album := Album.new()
	# Una Full art olografica le riempie tutte e due.
	album.add(_card(secret, true, true))
	assert_bool(album.can_add(_card(secret, true))).is_false()
	assert_bool(album.can_add(_card(secret, false, true))).is_false()
	# Le hai già da due carte separate: la combinazione non porta niente.
	var other := Album.new()
	other.add(_card(secret, true))
	other.add(_card(secret, false, true))
	assert_bool(other.can_add(_card(secret, true, true))).is_false()


func test_one_misprint_of_any_kind_fills_the_misprint_variant() -> void:
	var album := Album.new()
	album.add(_card(4, false, false, Card.Misprint.NAME))
	assert_bool(album.can_add(_card(4, false, false, Card.Misprint.ART))).is_false()
	assert_bool(album.can_add(_card(4, true))).is_true()


func test_the_slot_shows_the_most_precious_card_first() -> void:
	var album := Album.new()
	album.add(_card(2))
	album.add(_card(2, false, false, Card.Misprint.STATS))
	album.add(_card(2, true))
	var cards := album.cards_at("CON", 2)
	assert_int(cards[0].misprint).is_equal(Card.Misprint.STATS)
	assert_bool(cards[1].holo).is_true()
	assert_bool(cards[2].holo or cards[2].misprint != Card.Misprint.NONE).is_false()


func test_a_misprint_of_a_number_you_have_is_not_new_but_still_goes_in() -> void:
	var album := Album.new()
	album.add(_card(5))
	var misprint := _card(5, false, false, Card.Misprint.NAME)
	assert_bool(album.is_missing(misprint)).is_false()
	# Nella griglia è grigia come un doppione e mostrata senza l'errore…
	assert_bool(album.looks_addable(misprint)).is_false()
	assert_int(Album.apparent(misprint).misprint).is_equal(Card.Misprint.NONE)
	assert_float(Market.base_price(Album.apparent(misprint))).is_equal(Market.base_price(_card(5)))
	# …ma cliccandola entra.
	assert_bool(album.add(misprint)).is_true()


func test_the_bundle_grid_puts_new_cards_first_then_the_most_precious() -> void:
	var album := Album.new()
	album.add(_card(100))
	var cheap_new := _card(0)
	var precious_new := _card(110)
	var old_precious := _card(100)
	var old_misprint := _card(100, false, false, Card.Misprint.ART)
	var order := album.book_order([cheap_new, old_misprint, old_precious, precious_new] as Array[Card])
	assert_object(order[0]).is_same(precious_new)
	assert_object(order[1]).is_same(cheap_new)
	# L'errata vale come la normale, a vederla: non sale in cima.
	assert_float(Market.base_price(Album.apparent(order[2]))).is_equal(Market.base_price(old_precious))


func test_put_all_new_takes_one_card_per_missing_number_the_most_precious() -> void:
	var album := Album.new()
	album.add(_card(1))
	var normal := _card(8)
	var holo := _card(8, true)
	var copy := _card(9)
	copy.is_copy = true
	var news := album.new_cards([normal, _card(1, true), holo, copy, _card(3)] as Array[Card])
	assert_int(news.size()).is_equal(2)
	assert_object(news[0]).is_same(holo)
	assert_int(news[1].index).is_equal(3)


func test_a_set_is_complete_with_every_number_variants_not_needed() -> void:
	var album := Album.new()
	var card_set := CardSets.base_set()
	for index in CardSetData.CARD_COUNT - 1:
		album.add(_card(index))
	assert_int(album.filled(card_set)).is_equal(CardSetData.CARD_COUNT - 1)
	assert_bool(album.is_complete(card_set)).is_false()
	album.add(_card(CardSetData.CARD_COUNT - 1, true))
	assert_bool(album.is_complete(card_set)).is_true()
	assert_bool(album.is_complete(CardSets.find("VER"))).is_false()


func test_it_comes_back_from_the_save_with_its_variants() -> void:
	var album := Album.new()
	for index in [9, 2, 40]:
		album.add(_card(index))
	album.add(_card(2, true, false, Card.Misprint.NAME))
	album.add(_card(7, false, false, Card.Misprint.NONE, CardSets.find("VER")))
	var data := SaveReader.new(JSON.parse_string(JSON.stringify(album.to_dict())))
	var back := Album.from_reader(data)
	assert_bool(data.broken).is_false()
	assert_int(back.count()).is_equal(4)
	var two := back.cards_at("CON", 2)
	assert_int(two.size()).is_equal(2)
	assert_int(two[0].misprint).is_equal(Card.Misprint.NAME)
	assert_bool(two[0].holo).is_true()
	assert_bool(back.is_missing(_card(7, false, false, Card.Misprint.NONE, CardSets.find("VER")))).is_false()


func test_saves_from_before_the_variants_have_plain_numbers() -> void:
	var data := SaveReader.new({"CON": [3.0, 11]})
	var back := Album.from_reader(data)
	assert_bool(data.broken).is_false()
	assert_int(back.count()).is_equal(2)
	assert_bool(back.cards_at("CON", 3)[0].holo).is_false()


func test_unknown_sets_numbers_copies_and_strangers_spoil_the_save() -> void:
	var copy := _card(1).to_dict()
	copy["copy"] = true
	var stranger := _card(1, false, false, Card.Misprint.NONE, CardSets.find("VER")).to_dict()
	for bad: Dictionary in [{"nope": [1]}, {"CON": [CardSetData.CARD_COUNT]}, {"CON": ["x"]},
			{"CON": [copy]}, {"CON": [stranger]}]:
		var data := SaveReader.new(bad)
		Album.from_reader(data)
		assert_bool(data.broken).override_failure_message(str(bad)).is_true()
