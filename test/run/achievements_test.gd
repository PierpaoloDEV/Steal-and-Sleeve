extends GdUnitTestSuite
## I traguardi nel Run (SPEC §2.4): la condizione di ognuno dei 32, una volta sola, cosa si salva,
## cosa passa alla città dopo e cosa trovano i salvataggi di prima.



func _base() -> CardSetData:
	return CardSets.base_set()


func _card(paid := false) -> Card:
	var card := Card.new(_base(), 0)
	card.paid = paid
	return card


func _day(p_seed := 84) -> Run:
	var run := Run.new_game(p_seed)
	run.first_day = null
	return run


func _to_evening(run: Run) -> Run:
	run.close_shops()
	run.arrive_home()
	run.close_auction()
	run.close_report()
	return run


func _evening() -> Run:
	return _to_evening(_day())


func _reload(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


## La villa comprata al giorno `day` con `bought` centesimi su 1000 da merce comprata.
func _buy_villa(run: Run, day: int, bought := 0) -> void:
	run.day = day
	run.stats.money_earned = 1000
	run.stats.money_from_bought = bought
	run.money = run.villa_price()
	assert_bool(run.buy_villa()).is_true()


## Tutto il set nell'album, tranne l'ultima carta che manca, che resta nel mazzetto.
func _almost_complete(run: Run, card_set: CardSetData) -> Card:
	var last: Card = null
	for index in CardSetData.CARD_COUNT:
		var card := Card.new(card_set, index)
		if last != null:
			run.album.add(last)
		last = card
	run.bundle.append(last)
	return last


# --- l'elenco ---------------------------------------------------------------------------------

func test_there_are_32_and_nothing_is_unlocked_at_the_start() -> void:
	assert_int(Achievements.all().size()).is_equal(32)
	var run := _day()
	assert_array(run.achievements.unlocked).is_empty()
	for id in Achievements.all():
		assert_str(Achievements.title(id)).is_not_empty()
		assert_str(Achievements.joke(id)).is_not_equal("ACHIEVEMENT_%s_JOKE" % id.to_upper())


func test_each_one_unlocks_and_is_announced_only_once() -> void:
	var achievements := Achievements.new()
	assert_bool(achievements.unlock(Achievements.JAM)).is_true()
	assert_bool(achievements.unlock(Achievements.JAM)).is_false()
	assert_array(achievements.take_news()).is_equal([Achievements.JAM])
	assert_array(achievements.take_news()).is_empty()
	assert_array(achievements.unseen).is_equal([Achievements.JAM])
	assert_bool(achievements.see_all()).is_true()
	assert_bool(achievements.see_all()).is_false()
	assert_bool(achievements.has(Achievements.JAM)).is_true()


# --- furto e cacciate ---------------------------------------------------------------------------

func test_paying_a_pack_is_honest_and_stealing_is_not() -> void:
	var run := _day()
	run.money = 100_000
	run.steal_pack(0, 0)
	assert_bool(run.achievements.has(Achievements.HONEST)).is_false()
	run.grab_pack(0, 1)
	assert_bool(run.pay_held(0)).is_true()
	assert_bool(run.achievements.has(Achievements.HONEST)).is_true()


func test_fifty_packs_in_a_day_without_strikes() -> void:
	var run := _day()
	run.stats.packs_stolen = 49
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.VELVET)).is_false()
	# Il giorno dopo si riparte da zero: contano solo quelle di oggi.
	run.open_shop()
	run.stats.packs_stolen += 49
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.VELVET)).is_false()
	run.open_shop()
	run.stats.packs_stolen += 50
	assert_bool(run.achievements.has(Achievements.VELVET)).is_false()
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.VELVET)).is_true()


func test_a_strike_ruins_velvet_hands_only_for_that_day() -> void:
	var run := _day()
	run.stats.packs_stolen = 80
	run.catch_red_handed(0)
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.VELVET)).is_false()
	run.open_shop()
	run.stats.packs_stolen += 50
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.VELVET)).is_true()


func test_boxes_sent_down_in_the_evening_still_count_for_velvet_hands() -> void:
	var run := _day()
	run.stats.packs_stolen = 40
	run.bag_boxes.append(Box.new(_base(), 1))
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.VELVET)).is_false()
	run.empty_pockets()
	assert_bool(run.achievements.has(Achievements.VELVET)).is_true()


func test_the_gang_does_not_count_for_velvet_hands() -> void:
	var run := _day()
	run.upgrades["thief"] = 5
	run.gang.begin_day(run)
	for i in run.day_ticks + 1:
		run.gang.advance_tick(run, i)
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.VELVET)).is_false()


func test_twenty_five_ejections_across_cities() -> void:
	var run := _day()
	run.achievements.ejections = 24
	run.achievements = run.achievements.for_next_city()
	run.catch_red_handed(0)
	run.catch_red_handed(0)
	assert_bool(run.achievements.has(Achievements.KNOWN_FACE)).is_false()
	run.catch_red_handed(0)
	assert_bool(run.achievements.has(Achievements.KNOWN_FACE)).is_true()


func test_facts_seen_only_by_the_shop() -> void:
	var run := _day()
	run.slip_away()
	run.sweep_shelf()
	run.escape_siren(0)
	assert_array(run.achievements.unlocked).is_equal([Achievements.CLOSE_CALL, Achievements.SPRING_CLEANING, Achievements.SEVEN_SECONDS])
	assert_bool(run.close_for_grenade(0)).is_true()
	assert_bool(run.achievements.has(Achievements.GRENADED)).is_true()


# --- carte ----------------------------------------------------------------------------------

func test_a_golden_pack_opened_by_anyone() -> void:
	var run := _evening()
	var plain := Pack.new(_base(), 1)
	plain.golden = false
	var golden := Pack.new(_base(), 2)
	golden.golden = true
	run.deposit.assign([plain])
	run.open_packs()
	assert_bool(run.achievements.has(Achievements.GOLDEN)).is_false()
	run.deposit.assign([golden])
	run.open_packs()
	assert_bool(run.achievements.has(Achievements.GOLDEN)).is_true()


## Il gioco non segnala gli errori di stampa (§7.2): si scopre quando entra nell'Album.
func test_a_misprint_is_found_only_when_it_enters_the_album() -> void:
	var run := _evening()
	var pack := Pack.new(_base(), 1)
	pack.golden = false
	pack.cards[0].misprint = Card.Misprint.ART
	run.deposit.assign([pack])
	run.open_packs()
	assert_bool(run.achievements.has(Achievements.MISPRINT)).is_false()
	run.take_tray()
	run.put_in_album(pack.cards[0])
	assert_bool(run.achievements.has(Achievements.MISPRINT)).is_true()


func test_completing_a_set_and_then_all_of_them() -> void:
	var run := _evening()
	for card_set in CardSets.first_city():
		assert_bool(run.achievements.has(Achievements.ALL_SETS)).is_false()
		var last := _almost_complete(run, card_set)
		assert_bool(run.achievements.has(Achievements.SET_PREFIX + card_set.id)).is_false()
		assert_int(run.put_in_album(last)).is_equal(Run.AlbumResult.SET_COMPLETED)
		assert_bool(run.achievements.has(Achievements.SET_PREFIX + card_set.id)).is_true()
	assert_bool(run.achievements.has(Achievements.ALL_SETS)).is_true()


func test_sets_of_other_cities_give_nothing() -> void:
	var run := _evening()
	run.put_in_album(_almost_complete(run, CardSets.of_city(84, 2)[0]))
	assert_array(run.achievements.unlocked).is_empty()


# --- vendite --------------------------------------------------------------------------------

func test_fifty_copies_of_the_same_card_in_one_day() -> void:
	var run := _evening()
	run.fleet.set_tier(2)
	var load_copies := func(count: int) -> void:
		run.vehicle_at().away_ticks = 0
		for i in count:
			var copy := _card()
			copy.is_copy = true
			run.vehicle_at().cards.append(copy)
		run.depart_vehicle()
	load_copies.call(49)
	assert_bool(run.achievements.has(Achievements.DUPLICATES)).is_false()
	load_copies.call(1)
	assert_bool(run.achievements.has(Achievements.DUPLICATES)).is_true()


func test_the_rich_and_the_influencer() -> void:
	var run := _day()
	run.upgrades[Upgrades.YOUR_SHOP_ID] = 5
	run._apply_fleet_upgrades()
	run.your_shop.influencer_due = true
	for i in 3000:
		run.your_shop.cards.append(_card())
		run.ticks_left = 5000
		run.advance_tick()
		if run.achievements.unlocked.size() == 2:
			break
	assert_array(run.achievements.unlocked).contains_exactly_in_any_order([Achievements.BIG_FISH, Achievements.VIRAL])


func test_the_illegal_auction() -> void:
	var run := _evening()
	var dice := RandomNumberGenerator.new()
	run.auction = IllegalAuction.hold(_card(), 1000, dice)
	run.close_auction()
	assert_bool(run.achievements.has(Achievements.BLACK_MARKET)).is_true()


func test_a_full_shop_stops_the_line() -> void:
	var layout := BackroomLayout.new()
	var piece := layout.add(BackroomSim.DISPLAY_FEEDER_ID, Vector2i(3, 3), 0)
	var sim := BackroomSim.new()
	sim._layout = layout
	sim._shop = YourShopSales.new()
	sim._achievements = Achievements.new()
	var offer := func(goods: Goods) -> void:
		for turn in BackroomLayout.DIRS:
			sim._offer(piece.origin + turn, piece.origin, goods)
	# A bancone chiuso non è un ingorgo, e nemmeno una bustina senza lo Scaffale sigillati.
	offer.call(Goods.of_card(_card()))
	sim._shop.level = 1
	offer.call(Goods.of_pack(Pack.new(_base(), 1)))
	assert_array(sim._achievements.unlocked).is_empty()
	while sim._shop.card_room() > 0:
		sim._shop.show_card(_card())
	offer.call(Goods.of_card(_card()))
	assert_array(sim._achievements.unlocked).is_equal([Achievements.JAM])


# --- l'incasso da merce comprata ------------------------------------------------------------

func test_income_from_bought_goods_is_counted_apart() -> void:
	var run := _evening()
	run.vehicle_at().cards.append_array([_card(true), _card()])
	var pack := Pack.new(_base(), 3)
	pack.paid = true
	run.vehicle_at().packs.append(pack)
	var bought := run.market.price(_card()) + Vehicle.pack_price(pack, run.market)
	run.depart_vehicle()
	assert_int(run.stats.money_from_bought).is_equal(bought)
	assert_int(run.stats.money_earned).is_greater(bought)
	assert_int(_reload(run).stats.money_from_bought).is_equal(bought)


func test_customers_and_auction_count_bought_goods_too() -> void:
	var run := _day()
	run.upgrades[Upgrades.YOUR_SHOP_ID] = 1
	run._apply_fleet_upgrades()
	for i in 20:
		run.your_shop.cards.append(_card(true))
	while run.stats.money_earned == 0:
		run.ticks_left = 5000
		run.advance_tick()
	assert_int(run.stats.money_from_bought).is_equal(run.stats.money_earned)
	_to_evening(run)
	var before := run.stats.money_from_bought
	run.auction = IllegalAuction.hold(_card(true), 1000, RandomNumberGenerator.new())
	var paid := run.close_auction()
	assert_int(run.stats.money_from_bought - before).is_equal(paid)


# --- l'obiettivo finale ----------------------------------------------------------------------

func test_a_new_life_needs_seventy_percent() -> void:
	var run := _evening()
	_buy_villa(run, 98, 699)
	assert_bool(run.achievements.has(Achievements.NEW_LIFE)).is_false()
	run = _evening()
	_buy_villa(run, 98, 700)
	assert_bool(run.achievements.has(Achievements.NEW_LIFE)).is_true()


func test_lone_wolf_only_without_thieves() -> void:
	var run := _evening()
	run.upgrades["thief"] = 1
	_buy_villa(run, 98)
	assert_bool(run.achievements.has(Achievements.LONE_WOLF)).is_false()
	run = _evening()
	_buy_villa(run, 98)
	assert_bool(run.achievements.has(Achievements.LONE_WOLF)).is_true()


func test_lightning_is_the_forty_percent_band() -> void:
	var run := _evening()
	_buy_villa(run, Notoriety.fast_day(1) + 1)
	assert_bool(run.achievements.has(Achievements.LIGHTNING)).is_false()
	run = _evening()
	_buy_villa(run, Notoriety.fast_day(1))
	assert_bool(run.achievements.has(Achievements.LIGHTNING)).is_true()


# --- giorni, traverse, Statua ------------------------------------------------------------------

func test_a_hundred_days_played_counting_every_city() -> void:
	var run := _day()
	run.past_days = 60
	run.day = 39
	_to_evening(run)
	run.open_shop()
	assert_bool(run.achievements.has(Achievements.SLEEPLESS)).is_false()
	_to_evening(run)
	assert_bool(run.achievements.has(Achievements.SLEEPLESS)).is_true()


func test_tourist_visits_both_streets_on_their_day() -> void:
	for late: bool in [false, true]:
		var run := _day()
		run.day = 10
		run.cross_street_days[0] = 10
		run.cut_ribbon(0)
		run.day = 21 if late else 20
		run.cross_street_days[1] = 20
		run = _reload(run)
		run.cut_ribbon(1)
		assert_bool(run.achievements.has(Achievements.TOURIST)).is_equal(not late)


func test_the_statue_becomes_a_monument() -> void:
	var run := _evening()
	_buy_villa(run, 98)
	run.prestige.bonuses[PrestigeBonuses.STATUE_ID] = Prestige.MONUMENT_FROM - 1
	var next := run.next_city(CityChange.new(run))
	assert_bool(next.achievements.has(Achievements.MONUMENT)).is_false()
	run.prestige.bonuses[PrestigeBonuses.STATUE_ID] = Prestige.MONUMENT_FROM
	next = run.next_city(CityChange.new(run))
	assert_bool(next.achievements.has(Achievements.MONUMENT)).is_true()
	# Finché non si parte, la partita di prima non cambia.
	assert_bool(run.achievements.has(Achievements.MONUMENT)).is_false()


# --- salvataggio ------------------------------------------------------------------------------

func test_they_are_saved_and_come_along_to_the_next_city() -> void:
	var run := _evening()
	run.achievements.unlock(Achievements.JAM)
	run.achievements.see_all()
	run.achievements.unlock(Achievements.VIRAL)
	run.achievements.ejections = 7
	run.achievements.strikes_today = 2
	var back := _reload(run).achievements
	assert_dict(back.to_dict()).is_equal(run.achievements.to_dict())
	assert_array(back.take_news()).is_empty()
	_buy_villa(run, 98)
	var next := run.next_city(CityChange.new(run)).achievements
	assert_bool(next.has(Achievements.JAM)).is_true()
	assert_array(next.unseen).contains([Achievements.VIRAL])
	assert_int(next.ejections).is_equal(7)
	assert_int(next.strikes_today).is_equal(0)


func test_a_new_game_starts_from_zero() -> void:
	_day().achievements.unlock(Achievements.JAM)
	assert_array(_day().achievements.unlocked).is_empty()


## Un set non si completa due volte: chi lo aveva già non deve perdere il traguardo.
func test_old_saves_get_what_can_be_read_without_announcements() -> void:
	var run := _evening()
	run.put_in_album(_almost_complete(run, _base()))
	run.stats.packs_bought = 3
	run.stats.ejections = 25
	var old := run.to_dict()
	old.erase("achievements")
	(old.stats as Dictionary).erase("money_from_bought")
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(old)))
	assert_array(back.achievements.unlocked).contains_exactly_in_any_order(
			[Achievements.SET_PREFIX + "CON", Achievements.HONEST, Achievements.KNOWN_FACE])
	assert_array(back.achievements.take_news()).is_empty()
	assert_int(back.stats.money_from_bought).is_equal(0)


func test_broken_data_is_refused() -> void:
	var good := _evening().to_dict()
	for broken: Dictionary in [{"unlocked": ["nope"]}, {"unlocked": ["jam", "jam"]}, {"unseen": ["jam"]},
			{"ejections": -1}, {"streets_on_time": [true]}, {"streets_on_time": [1, 2]}]:
		var bad: Dictionary = JSON.parse_string(JSON.stringify(good))
		(bad.achievements as Dictionary).merge(broken, true)
		assert_object(Run.from_dict(bad)).override_failure_message(str(broken)).is_null()
