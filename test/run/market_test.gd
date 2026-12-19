extends GdUnitTestSuite
## Il prezzo di mercato (SPEC §7.3): valore della rarità per set e varianti, domanda che
## oscilla entro ±30% giorno per giorno, saturazione al grossista fino al 40%.

const Rarity := CardSetData.Rarity


func _card(rarity: Rarity, level := 1) -> Card:
	var card_set := CardSets.base_set()
	if level != card_set.level:
		card_set = card_set.duplicate() as CardSetData
		card_set.level = level
	return Card.new(card_set, card_set.first_index(rarity))


func test_base_values_follow_rarity_set_and_variants() -> void:
	assert_float(Market.base_price(_card(Rarity.COMMON))).is_equal(5.0)
	assert_float(Market.base_price(_card(Rarity.LEGENDARY))).is_equal(25_000.0)
	assert_float(Market.base_price(_card(Rarity.RARE, 5))).is_equal(150.0 * 40.0)
	assert_float(Market.base_price(_card(Rarity.SECRET, CardSetData.FAIR_LEVEL))).is_equal(400_000.0)
	var shiny := _card(Rarity.LEGENDARY)
	shiny.holo = true
	shiny.full_art = true
	assert_float(Market.base_price(shiny)).is_equal(150_000.0)


func test_demand_swings_within_30_percent_and_moves() -> void:
	var market := Market.new(1234)
	var card := _card(Rarity.ULTRA_RARE)
	var seen := {}
	for day in range(1, 200):
		market.begin_day(day)
		var demand := market.demand(card)
		assert_float(demand).is_between(0.7, 1.3)
		var price := market.price(card)
		assert_int(price).is_between(roundi(800 * 0.7), roundi(800 * 1.3))
		seen[snappedf(demand, 0.01)] = true
	assert_int(seen.size()).is_greater(50)


func test_demand_changes_a_little_from_one_day_to_the_next() -> void:
	var market := Market.new(99)
	var card := _card(Rarity.RARE)
	market.begin_day(1)
	var yesterday := market.demand(card)
	for day in range(2, 100):
		market.begin_day(day)
		var now := market.demand(card)
		assert_float(absf(now - yesterday)).is_less_equal(0.6 / 2.0)
		yesterday = now


func test_same_game_seed_same_demand_and_cards_differ() -> void:
	var one := Market.new(7)
	var two := Market.new(7)
	var other := Market.new(8)
	one.begin_day(13)
	two.begin_day(13)
	other.begin_day(13)
	var card := _card(Rarity.SECRET)
	assert_float(one.demand(card)).is_equal(two.demand(card))
	assert_float(one.demand(card)).is_not_equal(other.demand(card))
	var neighbour := Card.new(card.card_set, card.index + 1)
	assert_float(one.demand(card)).is_not_equal(one.demand(neighbour))


func test_saturation_drops_1_percent_a_copy_down_to_40() -> void:
	assert_float(Market.saturation(0)).is_equal(1.0)
	assert_float(Market.saturation(1)).is_equal_approx(0.99, 0.0001)
	assert_float(Market.saturation(50)).is_equal_approx(0.5, 0.0001)
	assert_float(Market.saturation(60)).is_equal_approx(0.4, 0.0001)
	assert_float(Market.saturation(500)).is_equal(0.4)


func test_wholesale_counts_same_cards_sold_today() -> void:
	var market := Market.new(3)
	market.begin_day(4)
	var card := _card(Rarity.LEGENDARY)
	var first := market.wholesale_price(card)
	assert_int(first).is_equal(market.price(card))
	market.record_wholesale(card)
	assert_int(market.wholesale_price(card)).is_equal(roundi(market.price(card) * 0.99))
	var holo := Card.new(card.card_set, card.index)
	holo.holo = true
	assert_int(market.wholesale_price(holo)).is_equal(roundi(market.price(holo) * 0.99))
	var other := Card.new(card.card_set, card.index + 1)
	assert_int(market.wholesale_price(other)).is_equal(market.price(other))
	market.begin_day(5)
	assert_int(market.wholesale_price(card)).is_equal(market.price(card))


func test_the_run_keeps_the_market_across_saves() -> void:
	var run := Run.new_game(55)
	var card := _card(Rarity.RARE)
	run.market.record_wholesale(card)
	run.market.record_wholesale(card)
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(back).is_not_null()
	assert_int(back.market.wholesale_price(card)).is_equal(run.market.wholesale_price(card))
	assert_int(back.market.day).is_equal(run.day)
	assert_dict(back.to_dict()).is_equal(run.to_dict())


func test_a_new_day_moves_the_market() -> void:
	var run := Run.new_game(55)
	run.market.record_wholesale(_card(Rarity.RARE))
	run.close_shops()
	run.arrive_home()
	run.open_shop()
	assert_int(run.market.day).is_equal(2)
	assert_dict(run.market.sold_today).is_empty()


func test_a_version_2_save_gets_packs_shops_and_market() -> void:
	var run := Run.new_game(21)
	run.steal_pack(0, 0)
	run.steal_pack(0, 1)
	var doc := {"version": 2, "run": run.to_dict()}
	for pack: Dictionary in doc.run.pockets:
		pack.erase("set")
		pack.erase("seed")
	for shop: Dictionary in doc.run.shops:
		shop.erase("stock_seed")
	doc.run.erase("market")
	var back := Run.from_dict(SaveFiles._upgrade(doc, 2).run)
	assert_object(back).is_not_null()
	assert_int(back.pockets.size()).is_equal(2)
	assert_str(back.pockets[0].card_set.id).is_equal("CON")
	assert_int(back.pockets[0].pack_seed).is_not_equal(back.pockets[1].pack_seed)
	assert_dict(back.market.sold_today).is_empty()
