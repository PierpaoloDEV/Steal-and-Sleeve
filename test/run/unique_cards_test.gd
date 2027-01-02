extends GdUnitTestSuite
## Le Leggendarie uniche nel Run (SPEC §7.5): una per stanza segreta, mai dalle bustine, tornano nella
## teca se le perdi, hanno la loro pagina nell'Album, non si fotocopiano e restano nel salvataggio.


## Una partita di giorno con tutti i negozi al livello 2 e tutti i passaggi aperti.
func _city(p_seed := 7) -> Run:
	var run := Run.new()
	run.game_seed = p_seed
	for i in Run.SECRET_ROOM_BANDS[-1].y + 1:
		run.add_shop(ShopData.for_level(2))
	for shop in run.secret_shops():
		run.open_secret(shop)
	return run


func _reload(saved: Dictionary) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(saved)))


func _unique(index := 0) -> Card:
	return Card.new(CardSets.unique_set(), index)


func test_five_legendaries_out_of_the_eleven_sets() -> void:
	var card_set := CardSets.unique_set()
	assert_int(card_set.card_count()).is_equal(5)
	assert_int(card_set.quip_count()).is_equal(5)
	assert_array(CardSets.all()).not_contains([card_set])
	var seen := {}
	for index in 5:
		var card := _unique(index)
		assert_int(card.rarity()).is_equal(CardSetData.Rarity.LEGENDARY)
		assert_int(card.info().title).is_equal(index)
		assert_str(card_set.quip_key(index)).is_equal("CARD_QUIP_UNI_%d" % index)
		seen[card.info().name] = true
	assert_int(seen.size()).is_equal(5)


## Bustine, tavoli, passanti e Vecchie edizioni pescano dai set dei livelli dei negozi.
func test_no_shop_level_sells_them() -> void:
	for level in range(1, CardSetData.FAIR_LEVEL + 1):
		for card_set in CardSets.for_level(level) + _city().sets_of_level(level):
			assert_bool(card_set.is_unique()).is_false()
	assert_object(CardSets.find(CardSets.city_id("CON", 2, "VER", 0, 1))).is_null()


func test_each_room_has_its_own_card() -> void:
	var run := _city()
	var homes := run.secret_shops()
	for i in homes.size():
		assert_int(run.unique_in_case(homes[i]).index).is_equal(i)
	for shop in run.shops.size():
		if not homes.has(shop):
			assert_object(run.unique_in_case(shop)).is_null()
			assert_bool(run.steal_unique(shop)).is_false()


func test_stealing_empties_the_case_for_good() -> void:
	var run := _city()
	var shop := run.secret_shops()[2]
	assert_bool(run.steal_unique(shop)).is_true()
	assert_int(run.pocket_cards.size()).is_equal(1)
	assert_str(run.pocket_cards[0].card_set.id).is_equal(CardSets.UNIQUE_ID)
	assert_int(run.pocket_cards[0].index).is_equal(2)
	assert_bool(run.steal_unique(shop)).is_false()
	run.begin_day()
	run.open_secret(shop)
	assert_object(run.unique_in_case(shop)).is_null()


func test_it_needs_the_passage_open_and_room_in_the_pockets() -> void:
	var run := _city()
	var shop := run.secret_shops()[0]
	run.shops[shop].secret_open = false
	assert_bool(run.can_steal_unique(shop)).is_false()
	run.shops[shop].secret_open = true
	while not run.pockets_full():
		run.steal_pack(shop, run.shops[shop].filled_spots()[0])
	assert_bool(run.can_steal_unique(shop)).is_false()


func test_thrown_out_with_it_puts_it_back_but_only_in_its_shop() -> void:
	var run := _city()
	var homes := run.secret_shops()
	run.steal_unique(homes[0])
	run.steal_unique(homes[1])
	while not run.shops[homes[0]].banned:
		run.catch_red_handed(homes[0])
	assert_object(run.unique_in_case(homes[0])).is_not_null()
	assert_object(run.unique_in_case(homes[1])).is_null()
	assert_array(run.pocket_cards.map(func(c: Card) -> int: return c.index)).is_equal([1])


func test_once_safe_being_thrown_out_changes_nothing() -> void:
	var run := _city()
	var shop := run.secret_shops()[0]
	run.steal_unique(shop)
	run.tray.append_array(run.pocket_cards)
	run.pocket_cards.clear()
	while not run.shops[shop].banned:
		run.catch_red_handed(shop)
	assert_object(run.unique_in_case(shop)).is_null()
	assert_int(run.tray.size()).is_equal(1)


func test_it_is_worth_a_base_legendary_and_is_never_copied() -> void:
	assert_float(Market.base_price(_unique())).is_equal_approx(25000.0, 0.01)
	assert_bool(_unique().can_be_copied()).is_false()
	assert_bool(Card.new(CardSets.base_set(), 119).can_be_copied()).is_true()


func test_the_special_page_shows_up_with_the_first_card_and_is_never_complete() -> void:
	var run := _city()
	assert_array(run.known_sets()).not_contains([CardSets.unique_set()])
	for index in 5:
		var card := _unique(index)
		run.bundle.append(card)
		assert_array(run.known_sets()).contains([CardSets.unique_set()])
		assert_int(run.put_in_album(card)).is_not_equal(Run.AlbumResult.REFUSED) \
				.is_not_equal(Run.AlbumResult.SET_COMPLETED)
	assert_int(run.album.filled(CardSets.unique_set())).is_equal(5)
	assert_bool(run.album.is_complete(CardSets.unique_set())).is_false()


func test_it_is_saved_and_old_saves_have_every_case_full() -> void:
	var run := _city()
	var homes := run.secret_shops()
	run.steal_unique(homes[0])
	run.bundle.append(_unique(3))
	run.put_in_album(run.bundle[0])
	var saved := run.to_dict()
	var loaded := _reload(saved)
	assert_object(loaded).is_not_null()
	assert_object(loaded.unique_in_case(homes[0])).is_null()
	assert_bool(loaded.pocket_cards[0].is_unique()).is_true()
	assert_int(loaded.album.filled(CardSets.unique_set())).is_equal(1)
	var old := saved.duplicate(true)
	for one: Dictionary in old.shops:
		one.erase("unique_taken")
	loaded = _reload(old)
	assert_object(loaded).is_not_null()
	assert_object(loaded.unique_in_case(homes[0])).is_not_null()


func test_a_card_past_the_fifth_is_a_damaged_save() -> void:
	var run := _city()
	run.steal_unique(run.secret_shops()[0])
	var saved := run.to_dict()
	assert_str(JSON.stringify(saved.pocket_cards)).contains("UNI")
	var broken: Dictionary = JSON.parse_string(JSON.stringify(saved))
	var card: Variant = broken.pocket_cards[0]
	for key: Variant in card:
		if card[key] is float and card[key] == 0.0:
			card[key] = 5
			break
	assert_object(Run.from_dict(broken)).is_null()


func test_a_new_city_fills_the_cases_again() -> void:
	var run := _city()
	run.steal_unique(run.secret_shops()[0])
	run.shops.clear()
	for i in Run.SECRET_ROOM_BANDS[-1].y + 1:
		run.add_shop(ShopData.for_level(2))
	for shop in run.secret_shops():
		assert_object(run.unique_in_case(shop)).is_not_null()


func test_stranded_at_night_it_goes_back_to_its_case() -> void:
	var run := _city()
	var shop := run.secret_shops()[1]
	run.steal_unique(shop)
	run._stranded()
	assert_array(run.pocket_cards).is_empty()
	assert_object(run.unique_in_case(shop)).is_not_null()
