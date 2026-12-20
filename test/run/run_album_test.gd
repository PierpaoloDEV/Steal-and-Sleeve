extends GdUnitTestSuite
## L'Album nel Run (SPEC §7.4, §5.5): le carte si mettono dal mazzetto e non tornano più, un
## set completato finisce nel resoconto della sera dopo, e tutto torna dal salvataggio.


func _card(index: int, holo := false) -> Card:
	var card := Card.new(CardSets.base_set(), index)
	card.holo = holo
	return card


## Un Run di sera, a resoconto strappato, con le carte `cards` nel mazzetto.
func _evening_with(cards: Array[Card]) -> Run:
	var run := Run.new_game(1357)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.bundle.append_array(cards)
	return run


## L'album pieno di tutto il set base tranne il numero `missing`.
func _fill_all_but(run: Run, missing: int) -> void:
	for index in CardSetData.CARD_COUNT:
		if index != missing:
			run.album.add(_card(index))


func test_a_card_from_the_bundle_goes_in_and_leaves_the_bundle() -> void:
	var card := _card(12)
	var run := _evening_with([card])
	assert_int(run.put_in_album(card)).is_equal(Run.AlbumResult.ADDED)
	assert_bool(run.bundle.has(card)).is_false()
	assert_bool(run.album.is_missing(card)).is_false()


func test_a_card_that_brings_nothing_stays_in_the_bundle() -> void:
	var first := _card(12)
	var double := _card(12)
	var run := _evening_with([first, double])
	run.put_in_album(first)
	assert_int(run.put_in_album(double)).is_equal(Run.AlbumResult.REFUSED)
	assert_bool(run.bundle.has(double)).is_true()


func test_only_cards_in_the_bundle_can_be_put_in() -> void:
	var run := _evening_with([])
	assert_int(run.put_in_album(_card(3))).is_equal(Run.AlbumResult.REFUSED)
	assert_int(run.album.count()).is_equal(0)


func test_a_variant_of_a_card_you_have_goes_in() -> void:
	var holo := _card(12, true)
	var run := _evening_with([holo])
	run.album.add(_card(12))
	assert_int(run.put_in_album(holo)).is_equal(Run.AlbumResult.ADDED)


func test_completing_a_set_lands_in_the_next_report() -> void:
	var last := _card(77)
	var run := _evening_with([last])
	_fill_all_but(run, 77)
	assert_int(run.put_in_album(last)).is_equal(Run.AlbumResult.SET_COMPLETED)
	assert_array(run.sets_completed_since_report).contains_exactly(["CON"])
	# Un'altra variante dopo non lo completa di nuovo.
	var holo := _card(77, true)
	run.bundle.append(holo)
	assert_int(run.put_in_album(holo)).is_equal(Run.AlbumResult.ADDED)
	run.open_shop()
	run.close_shops()
	run.arrive_home()
	assert_array(run.report.sets_completed).contains_exactly(["CON"])
	assert_array(run.sets_completed_since_report).is_empty()


func test_album_and_completed_sets_come_back_from_the_save() -> void:
	var last := _card(5)
	var run := _evening_with([last, _card(6, true)])
	_fill_all_but(run, 5)
	run.put_in_album(last)
	run.put_in_album(run.bundle[0])
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(back).is_not_null()
	assert_bool(back.album.is_complete(CardSets.base_set())).is_true()
	assert_int(back.album.cards_at("CON", 6).size()).is_equal(2)
	assert_array(back.sets_completed_since_report).contains_exactly(["CON"])


func test_a_save_with_an_unknown_completed_set_is_spoiled() -> void:
	var saved := _evening_with([]).to_dict()
	saved["sets_completed_since_report"] = ["NOPE"]
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(saved)))).is_null()
