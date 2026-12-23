extends GdUnitTestSuite
## L'obiettivo finale nel Run (SPEC §2.1, §12.5): si compra solo di sera, il Rogito tiene le
## statistiche della città ferme al giorno dell'acquisto, poi si sceglie se continuare.


## La sera del giorno `day`, senza un resoconto da leggere e coi soldi per la villa.
func _evening(day := 98) -> Run:
	var run := Run.new_game(81)
	run.first_day = null
	run.day = day
	run.close_shops()
	run.arrive_home()
	run.close_auction()
	run.close_report()
	run.money = Balance.shared().villa_price + 500
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func test_the_villa_is_sold_only_in_the_evening_after_the_auction() -> void:
	var run := Run.new_game(81)
	run.money = Balance.shared().villa_price
	assert_bool(run.buy_villa()).is_false()
	run.close_shops()
	assert_bool(run.buy_villa()).is_false()
	run.arrive_home()
	run.auction = IllegalAuction.new()
	assert_bool(run.buy_villa()).is_false()
	run.auction = null
	run.money = Balance.shared().villa_price - 1
	assert_bool(run.buy_villa()).is_false()
	assert_array(run.deeds).is_empty()
	run.money = Balance.shared().villa_price
	# Il resoconto si legge al Cartello: averlo ancora da leggere non ferma né questo né il cambio città.
	assert_object(run.report).is_not_null()
	assert_bool(run.buy_villa()).is_true()
	assert_bool(run.can_change_city()).is_true()


func test_the_richest_day_on_the_deed_counts_this_evening() -> void:
	var run := Run.new_game(81)
	run.close_shops()
	run.arrive_home()
	run.close_auction()
	run.money = Balance.shared().villa_price
	run.vehicle_income_since_report = 4200
	assert_bool(run.buy_villa()).is_true()
	assert_int(run.deeds[0].stats.best_day).is_equal(4200)


func test_buying_pays_once_and_writes_the_deed() -> void:
	var run := _evening(98)
	run.stats.packs_stolen = 41000
	assert_bool(run.buy_villa()).is_true()
	assert_int(run.money).is_equal(500)
	assert_bool(run.owns_villa()).is_true()
	assert_float(run.villa_fraction()).is_equal(1.0)
	assert_int(run.deeds.size()).is_equal(1)
	assert_int(run.deeds[0].day).is_equal(98)
	run.money = Balance.shared().villa_price
	assert_bool(run.buy_villa()).is_false()
	# Quello che succede dopo non cambia il Rogito.
	run.stats.packs_stolen += 10
	assert_int(run.deeds[0].stats.packs_stolen).is_equal(41000)


func test_continuing_wakes_you_up_the_morning_after() -> void:
	var run := _evening(98)
	assert_bool(run.continue_in_city()).is_false()
	assert_int(run.day).is_equal(98)
	run.buy_villa()
	assert_bool(run.continue_in_city()).is_true()
	assert_int(run.day).is_equal(99)
	assert_int(run.phase).is_equal(Run.Phase.DAY)
	assert_bool(run.finale_pending).is_false()
	assert_bool(run.owns_villa()).is_true()
	assert_bool(run.continue_in_city()).is_false()


func test_leaving_before_choosing_finds_the_deed_again() -> void:
	var run := _evening()
	run.stats.found([Card.new(CardSets.base_set(), 3)])
	run.buy_villa()
	var back := _through_json(run)
	assert_object(back).is_not_null()
	assert_bool(back.finale_pending).is_true()
	assert_dict(back.to_dict()).is_equal(run.to_dict())
	# Un finale aperto senza la villa è un salvataggio rovinato.
	var broken := run.to_dict()
	broken.deeds = []
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(broken)))).is_null()


func test_old_saves_start_from_what_the_run_already_knew() -> void:
	var run := Run.new_game(3)
	run.tick_count = 900
	run.best_day_total = 1200
	run.money = 5000
	var old := run.to_dict()
	for key in ["stats", "deeds", "finale_pending", "credits_seen"]:
		old.erase(key)
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(old)))
	assert_int(back.stats.ticks).is_equal(900)
	assert_int(back.stats.best_day).is_equal(1200)
	assert_int(back.stats.money_earned).is_equal(5000)
	assert_bool(back.owns_villa()).is_false()


func test_the_stats_follow_the_whole_city() -> void:
	var run := Run.new_game(81)
	run.money = 100_000
	for spot in 3:
		assert_bool(run.steal_pack(0, spot)).is_true()
	run.empty_pockets()
	assert_bool(run.grab_pack(1, 0)).is_true()
	assert_bool(run.pay_held(1)).is_true()
	for i in RunShop.MAX_STRIKES:
		run.catch_red_handed(0)
	run.advance_tick()
	assert_int(run.stats.packs_stolen).is_equal(3)
	assert_int(run.stats.packs_bought).is_equal(1)
	assert_int(run.stats.ejections).is_equal(1)
	assert_int(run.stats.ticks).is_equal(run.tick_count)
	# Comprare e vendere macchinari non è un guadagno: le vendite di carte sì.
	assert_int(run.stats.money_earned).is_equal(0)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	assert_object(run.stats.best_card).is_null()
	run.open_packs()
	assert_object(run.stats.best_card).is_not_null()
	assert_int(run.stats.best_card_value).is_greater(0)
	run.take_tray()
	run.load_bundle()
	var earned := run.depart_vehicle()
	assert_int(earned).is_greater(0)
	assert_int(run.stats.money_earned).is_equal(earned)
	# La giornata dopo azzera i conti di oggi, non quelli della città.
	run.open_shop()
	assert_int(run.stats.packs_stolen).is_equal(3)
	assert_int(run.stats.ejections).is_equal(1)


func test_a_stolen_box_counts_as_its_packs_once_it_is_safe() -> void:
	var run := Run.new_game(81)
	var stolen := Box.new(CardSets.base_set(), 1)
	var bought := Box.new(CardSets.base_set(), 2)
	bought.paid = true
	run.boxes = [CarriedBox.new(stolen, 0, 0), CarriedBox.new(bought, 0, 1)]
	assert_int(run.stats.packs_stolen).is_equal(0)
	run.empty_pockets()
	assert_int(run.stats.packs_stolen).is_equal(Box.PACKS)


func test_machines_find_precious_cards_too() -> void:
	var stats := CityStats.new()
	var cards: Array[Card] = []
	for i in CardSetData.CARD_COUNT:
		cards.append(Card.new(CardSets.base_set(), i))
	stats.found(cards)
	assert_int(stats.best_card.rarity()).is_equal(CardSetData.Rarity.LEGENDARY)
	var best := stats.best_card
	stats.found([cards[0]])
	assert_object(stats.best_card).is_same(best)


func test_notoriety_rewards_the_fast_ones() -> void:
	assert_int(Notoriety.earned(1, 85)).is_equal(14)
	assert_int(Notoriety.earned(1, 86)).is_equal(12)
	assert_int(Notoriety.earned(1, 100)).is_equal(12)
	assert_int(Notoriety.earned(1, 101)).is_equal(10)
	assert_int(Notoriety.earned(2, 50)).is_equal(21)
	assert_int(Notoriety.earned(9, 32)).is_equal(35)
	assert_int(Notoriety.earned(9, 41)).is_equal(25)
