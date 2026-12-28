extends GdUnitTestSuite
## Vendere col pickup (SPEC §5.2, §7.3): di giorno e di sera si carica dal mazzetto e dal Deposito, 1 carta
## = 1 posto su 40; si parte, il grossista paga le carte al prezzo di mercato con la saturazione
## del giorno e le bustine sigillate al 40%, i soldi arrivano subito e l'incasso entra nel
## resoconto della sera dopo; durante i 30 s di viaggio non si carica.

const Rarity := CardSetData.Rarity


## Un Run di sera, resoconto già letto, con `count` bustine nel Deposito.
func _evening(count := 0) -> Run:
	var run := Run.new_game(777)
	for spot in count:
		run.steal_pack(0, spot)
	run.empty_pockets()
	run.close_shops()
	run.arrive_home()
	run.close_report()
	return run


func _card(index := 0) -> Card:
	return Card.new(CardSets.base_set(), index)


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func _trip(run: Run) -> void:
	for i in Vehicle.trip_ticks_for(0):
		run.advance_tick()


func test_the_starting_vehicle_is_the_broken_pickup() -> void:
	var run := Run.new_game(1)
	assert_int(run.vehicle.slots).is_equal(40)
	assert_int(run.vehicle.trip_ticks).is_equal(8 * TickClock.TICKS_PER_SECOND)
	assert_bool(run.vehicle.is_empty()).is_true()
	assert_bool(run.vehicle.is_away()).is_false()


func test_the_bundle_loads_one_card_per_slot_and_the_rest_stays_in_hand() -> void:
	var run := _evening()
	for i in 45:
		run.bundle.append(_card(i))
	var first: Card = run.bundle[0]
	assert_int(run.load_bundle()).is_equal(40)
	assert_int(run.vehicle.used_slots()).is_equal(40)
	assert_object(run.vehicle.cards[0]).is_same(first)
	assert_int(run.bundle.size()).is_equal(5)
	assert_bool(run.can_load_vehicle()).is_false()
	assert_int(run.load_bundle()).is_equal(0)


func test_sealed_packs_load_from_the_deposit_one_at_a_time() -> void:
	var run := _evening(2)
	var first: Pack = run.deposit[0]
	assert_bool(run.load_deposit_pack()).is_true()
	assert_array(run.vehicle.packs).is_equal([first])
	assert_int(run.deposit.size()).is_equal(1)
	assert_int(run.vehicle.used_slots()).is_equal(1)
	assert_bool(run.load_deposit_pack()).is_true()
	assert_bool(run.load_deposit_pack()).is_false()


func test_by_day_you_load_and_sell_too_and_the_income_is_in_that_evening_report() -> void:
	var run := Run.new_game(3)
	run.steal_pack(0, 0)
	run.empty_pockets()
	run.bundle.append(_card())
	assert_bool(run.is_evening()).is_false()
	assert_bool(run.can_depart()).is_false()
	assert_bool(run.load_deposit_pack()).is_true()
	assert_int(run.load_bundle()).is_equal(1)
	# Caricate per sbaglio si riprendono anche di giorno.
	assert_int(run.unload_vehicle()).is_equal(2)
	run.load_bundle()
	run.load_deposit_pack()
	var earned := run.depart_vehicle()
	assert_int(earned).is_greater(0)
	assert_int(run.money).is_equal(earned)
	assert_bool(run.can_load_vehicle()).is_false()
	run.close_shops()
	run.arrive_home()
	assert_int(run.report.vehicle_income).is_equal(earned)


## Quello caricato per sbaglio si riprende: le carte in mano, bustine e box in cima al Deposito.
func test_a_load_put_on_by_mistake_comes_back() -> void:
	var run := Run.new_game(77)
	for spot in 2:
		run.steal_pack(0, spot)
	run.empty_pockets()
	run.deposit_boxes.append(Box.new(CardSets.base_set(), 0))
	run.bundle.append(Card.new(CardSets.base_set(), 3))
	var first := run.deposit[0]
	assert_int(run.unload_vehicle()).is_equal(0)
	run.close_shops()
	run.arrive_home()
	run.load_bundle()
	run.load_deposit_pack()
	run.load_deposit_box()
	assert_int(run.unload_vehicle()).is_equal(3)
	assert_bool(run.vehicle.is_empty()).is_true()
	assert_int(run.bundle.size()).is_equal(1)
	assert_int(run.deposit_boxes.size()).is_equal(1)
	assert_int(run.deposit.size()).is_equal(2)
	assert_object(run.deposit[0]).is_same(first)
	# In viaggio non c'è più niente da riprendere.
	run.load_bundle()
	run.depart_vehicle()
	assert_int(run.unload_vehicle()).is_equal(0)


func test_an_empty_vehicle_does_not_leave() -> void:
	var run := _evening()
	assert_bool(run.can_depart()).is_false()
	assert_int(run.depart_vehicle()).is_equal(0)
	assert_bool(run.vehicle.is_away()).is_false()


func test_the_wholesaler_pays_market_price_for_cards_and_40_percent_for_sealed_packs() -> void:
	var run := _evening(1)
	var rare := Card.new(CardSets.base_set(), CardSets.base_set().first_index(Rarity.RARE))
	run.bundle.append(rare)
	run.load_bundle()
	run.load_deposit_pack()
	var expected := run.market.price(rare) + 160
	assert_int(run.vehicle.estimate(run.market)).is_equal(expected)
	assert_int(run.depart_vehicle()).is_equal(expected)
	assert_int(run.money).is_equal(expected)
	assert_bool(run.vehicle.is_empty()).is_true()


func test_sealed_packs_follow_the_price_of_their_set() -> void:
	var card_set := CardSets.base_set().duplicate() as CardSetData
	card_set.level = 3
	assert_int(Vehicle.pack_price(Pack.new(CardSets.base_set(), 1), Market.new())).is_equal(160)
	assert_int(Vehicle.pack_price(Pack.new(card_set, 1), Market.new())).is_equal(960)


func test_sales_apply_the_saturation_of_the_day() -> void:
	var run := _evening()
	var card := Card.new(CardSets.base_set(), CardSets.base_set().first_index(Rarity.ULTRA_RARE))
	var price := run.market.price(card)
	for i in 3:
		run.bundle.append(Card.new(card.card_set, card.index))
	run.load_bundle()
	var expected := roundi(price * 1.0) + roundi(price * 0.99) + roundi(price * 0.98)
	# La stima conta anche le copie uguali a bordo, e non cambia il mercato.
	assert_int(run.vehicle.estimate(run.market)).is_equal(expected)
	assert_int(run.vehicle.estimate(run.market)).is_equal(expected)
	assert_int(run.depart_vehicle()).is_equal(expected)
	assert_int(run.market.sold_today[Market.key(card)]).is_equal(3)
	# Al viaggio dopo, la stessa sera, la quarta copia vale il 97%.
	_trip(run)
	run.bundle.append(Card.new(card.card_set, card.index))
	run.load_bundle()
	assert_int(run.depart_vehicle()).is_equal(roundi(price * 0.97))
	# Girato il Cartello, la saturazione riparte da zero.
	run.open_shop()
	assert_int(run.market.wholesale_price(card)).is_equal(run.market.price(card))


func test_during_the_trip_nothing_loads_and_the_vehicle_comes_back_after_its_trip() -> void:
	var run := _evening(3)
	run.load_deposit_pack()
	run.depart_vehicle()
	assert_bool(run.vehicle.is_away()).is_true()
	assert_int(run.vehicle.away_seconds()).is_equal(8)
	assert_bool(run.can_load_vehicle()).is_false()
	assert_bool(run.load_deposit_pack()).is_false()
	run.bundle.append(_card())
	assert_int(run.load_bundle()).is_equal(0)
	for i in Vehicle.trip_ticks_for(0) - 1:
		run.advance_tick()
	assert_bool(run.vehicle.is_away()).is_true()
	run.advance_tick()
	assert_bool(run.vehicle.is_away()).is_false()
	assert_bool(run.load_deposit_pack()).is_true()


func test_the_income_without_a_report_waits_for_the_next_one() -> void:
	var run := _evening(1)
	run.load_deposit_pack()
	var earned := run.depart_vehicle()
	assert_int(earned).is_equal(160)
	run.open_shop()
	run.close_shops()
	run.arrive_home()
	assert_int(run.report.vehicle_income).is_equal(earned)
	assert_int(run.report.total()).is_equal(earned)
	assert_bool(run.report.lines().any(func(l: Dictionary) -> bool:
			return l.get("text", "") == "REPORT_VEHICLE")).is_true()
	# Contato una volta sola: lo scontrino dopo non lo ripete.
	run.close_report()
	run.open_shop()
	run.close_shops()
	run.arrive_home()
	assert_int(run.report.vehicle_income).is_equal(0)


func test_the_vehicle_and_its_load_are_saved() -> void:
	var run := _evening(2)
	run.load_deposit_pack()
	run.bundle.append(_card(37))
	run.load_bundle()
	var loaded := _through_json(run)
	assert_int(loaded.vehicle.packs.size()).is_equal(1)
	assert_int(loaded.vehicle.packs[0].pack_seed).is_equal(run.vehicle.packs[0].pack_seed)
	assert_int(loaded.vehicle.cards[0].index).is_equal(37)
	run.depart_vehicle()
	for i in 40:
		run.advance_tick()
	loaded = _through_json(run)
	assert_int(loaded.vehicle.away_ticks).is_equal(run.vehicle.away_ticks)
	assert_int(loaded.vehicle_income_since_report).is_equal(run.vehicle_income_since_report)
	assert_bool(loaded.vehicle.is_empty()).is_true()


func test_saves_from_before_the_vehicle_start_with_an_empty_pickup() -> void:
	var data := Run.new_game(9).to_dict()
	data.erase("fleet")
	data.erase("vehicle_income_since_report")
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(data)))
	assert_object(loaded).is_not_null()
	assert_bool(loaded.vehicle.is_empty()).is_true()
	assert_bool(loaded.vehicle.is_away()).is_false()


func test_a_broken_vehicle_save_is_refused() -> void:
	var data := Run.new_game(9).to_dict()
	data.erase("fleet")
	data["vehicle"] = {"cards": [], "packs": [], "away_ticks": -5}
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
