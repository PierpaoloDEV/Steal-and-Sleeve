extends GdUnitTestSuite
## Il cambio città (SPEC §9.8, §7.1): difficoltà crescente, Notorietà, moltiplicatore delle carte e
## prezzi, i 12 bonus e la Statua, cosa resta e cosa si azzera, i set delle altre città, e i salvataggi.


## Un Run che ha comprato l'obiettivo al giorno `day`, di sera, con la scelta ancora da fare.
func _bought(day := 120, game_seed := 5, city := 1) -> Run:
	var run := Run.new_game(game_seed)
	run.city = city
	run._apply_city()
	run.day = day
	run.phase = Run.Phase.EVENING
	run.money = run.villa_price()
	run.close_report()
	assert_bool(run.buy_villa()).is_true()
	return run


## La città dopo, scegliendo i bonus `wanted`.
func _moved(run: Run, wanted: Array[String] = []) -> Run:
	var change := CityChange.new(run)
	for id in wanted:
		assert_bool(change.add(id)).override_failure_message(id).is_true()
	return run.next_city(change)


## Un Run nella città 2 coi bonus `bonuses`, senza passare dalla Notorietà.
func _with_bonuses(bonuses: Dictionary) -> Run:
	var run := _bought()
	run.prestige.bonuses = bonuses
	return _moved(run)


func _reload(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func test_the_difficulty_grows_three_times_then_stops() -> void:
	var curve := DifficultyCurve.shared()
	var table := {1: [1.0, 1.0, 1.0, 1.0, 1.0], 2: [1.5, 0.85, 1.2, 1.1, 1.5],
			3: [2.25, 0.7225, 1.4, 1.2, 2.0], 4: [3.375, 0.614125, 1.6, 1.3, 2.5],
			5: [3.375, 0.614125, 1.6, 1.3, 2.5], 40: [3.375, 0.614125, 1.6, 1.3, 2.5]}
	for city: int in table:
		var row := [curve.cost(city), curve.income(city), curve.suspicion(city), curve.cones(city),
				curve.notoriety(city)]
		for i in row.size():
			assert_float(row[i]).override_failure_message("città %d, colonna %d" % [city, i]) \
					.is_equal_approx(table[city][i], 0.0001)


func test_the_notoriety_of_the_table() -> void:
	# Città, base, +20%, +40%, ultimo giorno del +20%, ultimo del +40% (§9.8).
	for row: Array in [[1, 10, 12, 14, 100, 85], [2, 15, 18, 21, 60, 50], [3, 20, 24, 28, 50, 40],
			[4, 25, 30, 35, 50, 40], [5, 25, 30, 35, 40, 32], [9, 25, 30, 35, 40, 32]]:
		assert_int(Notoriety.earned(row[0], row[4] + 1)).is_equal(row[1])
		assert_int(Notoriety.earned(row[0], row[4])).is_equal(row[2])
		assert_int(Notoriety.earned(row[0], row[5] + 1)).is_equal(row[2])
		assert_int(Notoriety.earned(row[0], row[5])).is_equal(row[3])


func test_the_card_multiplier_follows_what_you_earned_up_to_twelve() -> void:
	var total := 0
	var expected: Array[float] = [2.5, 4.75, 7.75, 11.5, 12.0, 12.0]
	for i in expected.size():
		total += Notoriety.earned(i + 1, 999)
		assert_float(Prestige.multiplier_for(total)).is_equal_approx(expected[i], 0.0001)


func test_spending_does_not_lower_the_multiplier() -> void:
	var saver := _moved(_bought())
	var spender := _moved(_bought(), ["grandma_vacuum", "childhood_courier"])
	assert_int(saver.prestige.points).is_equal(10)
	assert_int(spender.prestige.points).is_equal(1)
	assert_float(spender.prestige.multiplier()).is_equal_approx(2.5, 0.0001)
	assert_float(spender.market.value_factor).is_equal_approx(saver.market.value_factor, 0.0001)


func test_shop_prices_and_the_wholesaler_follow_the_multiplier() -> void:
	var second := _moved(_bought())
	assert_int(second.pack_price_at(0)).is_equal(850)
	assert_int(second.spot_price(0, 0)).is_equal(850)
	assert_int(second.box_price_at(0)).is_equal(8500)
	# Il grossista paga il 40% (box 45%) di quel prezzo, senza un altro 0,85.
	assert_int(Vehicle.pack_price(second.shops[0].pack_at(0), second.market)).is_equal(340)
	assert_int(Vehicle.box_price(Box.new(second.shops[0].card_set, 1), second.market)).is_equal(3825)
	second.day = 999
	second.phase = Run.Phase.EVENING
	second.money = second.villa_price()
	second.buy_villa()
	var third := _moved(second)
	assert_int(third.pack_price_at(0)).is_equal(roundi(400 * 0.7225 * 4.75))


func test_cards_sell_for_the_multiplier_times_the_harder_market() -> void:
	var run := _moved(_bought())
	var card := Card.new(run.sets_of_level(1)[0], 0)
	var plain := Market.new(run.game_seed)
	plain.day = run.market.day
	assert_int(run.market.price(card)).is_equal(roundi(Market.base_price(card) * 2.5 * 0.85 * plain.demand(card)))


func test_everything_you_buy_costs_more() -> void:
	var run := _moved(_bought())
	assert_int(run.upgrade_price("jacket")).is_equal(roundi(Upgrades.find("jacket").price(0) * 1.5))
	assert_int(run.upgrade_price("coin")).is_equal(roundi(Upgrades.find("coin").price(0) * 1.5))
	assert_int(run.expansion_price()).is_equal(150_00)
	assert_int(run.machine_price("belt")).is_equal(roundi(Machines.find("belt").price * 1.5))
	assert_int(run.machine_resale("belt")).is_equal(run.machine_price("belt") / 2)
	run.backroom_level = 2
	assert_int(run.shop_level_up_price(0)).is_equal(roundi(ShopData.for_level(2).upgrade_price(0) * 1.5))
	assert_int(run.villa_price()).is_equal(90_000_000 * 100)
	run.phase = Run.Phase.EVENING
	run.money = run.upgrade_price("jacket")
	assert_bool(run.buy_upgrade("jacket")).is_true()
	assert_int(run.money).is_equal(0)


func test_watchers_see_farther_and_worry_faster() -> void:
	var run := _moved(_bought())
	assert_float(Perks.suspicion_rise(run)).is_equal_approx(1.2, 0.0001)
	var cone: VisionCone = auto_free(VisionCone.new())
	var ahead := Vector3(0, 0, -6.5)
	assert_int(cone.zone_in_shape(Vector3.ZERO, Vector3.FORWARD, ahead, 1.0)).is_equal(VisionCone.Zone.PERIPHERY)
	cone.stretch = Perks.cone_range(run)
	assert_int(cone.zone_in_shape(Vector3.ZERO, Vector3.FORWARD, ahead, 1.0)).is_equal(VisionCone.Zone.DIRECT)
	var brain := ClerkBrain.new()
	brain.rise_rate = Perks.suspicion_rise(run)
	brain.update(0.5, VisionCone.Zone.PERIPHERY, true, true, Vector3.ZERO, false)
	assert_float(brain.suspicion).is_equal_approx(36.0, 0.001)


func test_nothing_changes_until_you_leave() -> void:
	var run := _bought()
	var before := JSON.stringify(run.to_dict())
	var change := CityChange.new(run)
	change.add("grandma_vacuum")
	change.add("lining")
	assert_int(change.points()).is_equal(3)
	assert_bool(change.take_back("lining")).is_true()
	assert_int(change.points()).is_equal(5)
	assert_bool(change.take_back("lining")).is_false()
	run.next_city(change)
	assert_str(JSON.stringify(run.to_dict())).is_equal(before)


func test_you_only_leave_in_the_evening_after_buying() -> void:
	var run := Run.new_game(3)
	assert_bool(run.can_change_city()).is_false()
	run.phase = Run.Phase.EVENING
	assert_object(run.next_city(CityChange.new(run))).is_null()
	run = _bought()
	assert_bool(run.can_change_city()).is_true()
	# Chi continua cambia più tardi, una sera qualsiasi: di giorno no.
	assert_bool(run.continue_in_city()).is_true()
	assert_bool(run.can_change_city()).is_false()
	run.phase = Run.Phase.EVENING
	assert_bool(run.can_change_city()).is_true()


func test_staying_longer_gives_nothing_more() -> void:
	var run := _bought(84)
	run.continue_in_city()
	run.day = 300
	run.phase = Run.Phase.EVENING
	assert_int(CityChange.new(run).earned()).is_equal(14)


func test_what_stays_and_what_goes() -> void:
	var run := _bought(110)
	run.tick_count = 5000
	run.money = 777
	run.stats.packs_stolen = 40
	run.upgrades = {"jacket": 3}
	run.supplies = {"coin": 4}
	run.parts = {"belt": 9}
	run.backroom_level = 6
	run.deposit.append(Pack.new(CardSets.base_set(), 1))
	run.add_shop(Run.STARTING_SHOP_DATA)
	run.credits_seen = true
	run.album.add(Card.new(CardSets.base_set(), 7))
	var next := _moved(run, ["lining"])
	assert_int(next.city).is_equal(2)
	assert_int(next.day).is_equal(1)
	assert_int(next.phase).is_equal(Run.Phase.DAY)
	assert_int(next.money).is_equal(0)
	assert_int(next.backroom_level).is_equal(1)
	assert_int(next.shops.size()).is_equal(Run.STARTING_SHOPS)
	assert_bool(next.upgrades.is_empty() and next.supplies.is_empty() and next.parts.is_empty()).is_true()
	assert_bool(next.deposit.is_empty()).is_true()
	assert_int(next.stats.packs_stolen).is_equal(0)
	assert_bool(next.owns_villa()).is_false()
	assert_bool(next.finale_pending).is_false()
	assert_object(next.first_day_here()).is_null()
	# Resta quello che è della partita.
	assert_int(next.album.count()).is_equal(1)
	assert_int(next.deeds.size()).is_equal(1)
	assert_bool(next.credits_seen).is_true()
	assert_int(next.tick_count).is_equal(5000)
	assert_int(next.past_days).is_equal(110)
	assert_int(next.past_stolen).is_equal(40)
	assert_int(next.prestige.level("lining")).is_equal(1)


func test_the_useful_bonuses_cost_62_and_the_statue_never_ends() -> void:
	var total := 0
	for bonus in PrestigeBonuses.all():
		assert_str(bonus.id).is_not_empty()
		if bonus.endless:
			assert_str(bonus.id).is_equal(PrestigeBonuses.STATUE_ID)
			assert_int(bonus.price(0)).is_equal(10)
			assert_int(bonus.price(500)).is_equal(10)
			continue
		for price in bonus.prices:
			total += price
		assert_bool(bonus.is_maxed(bonus.prices.size())).is_true()
		if not bonus.grants.is_empty():
			assert_object(Upgrades.find(bonus.grants)).override_failure_message(bonus.id).is_not_null()
			assert_int(bonus.grant_levels.size()).is_equal(bonus.prices.size())
	assert_int(PrestigeBonuses.all().size()).is_equal(13)
	assert_int(total).is_equal(62)


func test_each_bonus_works_from_the_first_day() -> void:
	assert_int(_with_bonuses({"suitcase": 1}).money).is_equal(1_000_00)
	assert_int(_with_bonuses({"suitcase": 2}).money).is_equal(5_000_00)
	var run := _with_bonuses({"lining": 2, "grandpa_alarm": 2, "grandma_vacuum": 1, "childhood_courier": 1,
			"thief_cousin": 1, "trained_fingers": 1, "loyal_customers": 1, "family_glasses": 1,
			"pocket_catalog": 1, "goodnight_grenade": 1})
	assert_int(run.pocket_slots).is_equal(8)
	assert_int(run.day_ticks).is_equal(5 * 60 * TickClock.TICKS_PER_SECOND)
	assert_int(run.ticks_left).is_equal(run.day_ticks)
	assert_bool(Perks.has_vacuum(run)).is_true()
	assert_int(run.couriers.trips.size()).is_equal(1)
	assert_int(Perks.thieves(run)).is_equal(1)
	assert_int(run.sleight_level).is_equal(2)
	assert_bool(run.your_shop.is_open()).is_true()
	assert_int(Perks.glasses(run)).is_equal(1)
	assert_int(run.grenades_left()).is_equal(1)
	run.phase = Run.Phase.EVENING
	assert_bool(run.hardware_open(false)).is_true()
	assert_object(_reload(run)).is_not_null()


func test_the_lining_goes_beyond_the_best_jacket() -> void:
	var run := _with_bonuses({"lining": 2})
	run.upgrades["jacket"] = Upgrades.find("jacket").max_level()
	assert_int(Perks.pocket_slots(run)).is_equal(24)


func test_a_gift_goes_on_in_the_normal_order() -> void:
	var run := _with_bonuses({"grandma_vacuum": 1, "grandpa_alarm": 1})
	run.phase = Run.Phase.EVENING
	run.money = 1_000_000_00
	# Sveglia presto 2 vuole ancora il retrobottega 2, e costa il prezzo del secondo livello.
	assert_bool(run.can_buy_upgrade("early_alarm")).is_false()
	run.expand_backroom()
	assert_bool(run.can_buy_upgrade("early_alarm")).is_true()
	assert_int(run.upgrade_price("early_alarm")).is_equal(roundi(Upgrades.find("early_alarm").price(1) * 1.5))


func test_the_apprentice_waits_for_the_second_backroom() -> void:
	var run := _with_bonuses({"apprentice": 1})
	assert_int(run.upgrade_level(Upgrades.UNPACKER_ID)).is_equal(0)
	assert_int(run.part_count(BackroomSim.DESK_ID)).is_equal(0)
	run.phase = Run.Phase.EVENING
	run.money = 1_000_000_00
	run.expand_backroom()
	assert_int(run.upgrade_level(Upgrades.UNPACKER_ID)).is_equal(1)
	assert_int(run.part_count(BackroomSim.DESK_ID)).is_equal(1)
	run.expand_backroom()
	assert_int(run.part_count(BackroomSim.DESK_ID)).is_equal(1)
	# Il prossimo si paga come il secondo, e porta la sua scrivania.
	assert_int(run.upgrade_price(Upgrades.UNPACKER_ID)).is_equal(
			roundi(Upgrades.find(Upgrades.UNPACKER_ID).price(1) * 1.5))
	run.buy_upgrade(Upgrades.UNPACKER_ID)
	assert_int(run.part_count(BackroomSim.DESK_ID)).is_equal(2)


func test_the_list_goes_from_the_cheapest_with_the_statue_last() -> void:
	var run := _bought()
	run.prestige.bonuses = {"apprentice": 1}
	run.prestige.earned = 100
	run.prestige.points = 100
	var change := CityChange.new(run)
	var rows := change.rows()
	assert_str(rows.back().bonus.id).is_equal(PrestigeBonuses.STATUE_ID)
	assert_str(rows[-2].bonus.id).is_equal("apprentice")
	var last := 0
	for row in rows.slice(0, -2):
		assert_int(row.price).is_greater_equal(last)
		last = row.price
	assert_bool(change.add("apprentice")).is_false()
	assert_bool(change.take_back("apprentice")).is_false()
	assert_bool(change.add("suitcase")).is_true()
	assert_bool(change.add("suitcase")).is_true()
	assert_bool(change.add("suitcase")).is_false()
	assert_int(change.spent()).is_equal(9)


func test_the_statue_grows_half_a_meter_and_moves_out() -> void:
	var prestige := Prestige.new()
	var places := {0: Prestige.StatuePlace.NONE, 1: Prestige.StatuePlace.SHOP, 3: Prestige.StatuePlace.SHOP,
			4: Prestige.StatuePlace.SIDEWALK, 7: Prestige.StatuePlace.SIDEWALK,
			8: Prestige.StatuePlace.MONUMENT, 90: Prestige.StatuePlace.MONUMENT}
	for bought: int in places:
		prestige.bonuses = {PrestigeBonuses.STATUE_ID: bought}
		assert_int(prestige.statue_place()).is_equal(places[bought])
		assert_float(prestige.statue_height()).is_equal_approx(bought * 0.5, 0.001)


func test_every_city_sells_the_same_sets() -> void:
	var run := _moved(_bought())
	assert_int(run.city).is_equal(2)
	assert_object(run.shops[0].card_set).is_same(CardSets.base_set())
	assert_object(run.shops[0].pack_at(0).card_set).is_same(CardSets.base_set())
	assert_int(run.fair_set().level).is_equal(CardSets.find("SCA").level)
	run.backroom_level = 2
	run.phase = Run.Phase.EVENING
	run.money = 1_000_000_00
	assert_bool(run.level_up_shop(0)).is_true()
	assert_bool(CardSets.for_level(2).has(run.shops[0].card_set)).is_true()
	assert_object(run.shops[0].old_set).is_same(CardSets.base_set())


func test_the_album_goes_on_in_the_new_city() -> void:
	var run := _bought()
	run.album.add(Card.new(CardSets.base_set(), 3))
	var next := _moved(run)
	assert_bool(next.album.add(Card.new(CardSets.base_set(), 3))).is_false()
	assert_bool(next.album.add(Card.new(CardSets.base_set(), 4))).is_true()
	assert_int(next.known_sets().size()).is_equal(11)
	assert_int(_reload(next).album.count()).is_equal(2)


## I set non sono di una città sola: la pagina non ne scrive il nome.
func test_the_album_page_does_not_name_a_city() -> void:
	var book: AlbumBook = auto_free(AlbumBook.new())
	add_child(book)
	var next := _moved(_bought())
	book.open(next)
	var title: Label = book.find_child("SetName", true, false)
	assert_str(title.text).not_contains(CityNames.name_of(next.game_seed, 1))
	book.close()


## Prima della #225 le altre città avevano set rimescolati, scritti nel salvataggio col loro id.
func test_old_saves_keep_their_mixed_sets() -> void:
	for bad in ["VER-1-CON-1-5", "XXX-2-CON-1-5", "VER-2-CON-6-5", "VER-2-CON-1", "VER-2-CON-1-05", "VER-2-CON-1--5"]:
		assert_object(CardSets.find(bad)).override_failure_message(bad).is_null()
	var mixed := CardSets.find("VER-2-CON-1-5")
	var next := _moved(_bought())
	next.shops[0].card_set = mixed
	next.album.add(Card.new(mixed, 3))
	var back := _reload(next)
	assert_object(back).is_not_null()
	assert_object(back.shops[0].card_set).is_same(mixed)
	assert_int(back.album.filled(mixed)).is_equal(1)
	assert_array(back.known_sets()).contains([mixed])
	assert_int(back.known_sets().size()).is_equal(12)


func test_shops_of_old_saves_sell_the_eleven_sets_from_the_next_morning() -> void:
	var run := _moved(_bought())
	run.shops.clear()
	for level: int in [1, 3, 5, 3]:
		run.add_shop(ShopData.for_level(level))
	var ids: Array[String] = ["VER-2-CON-1-5", "ELE-2-CON-3-5", "DIV-2-CON-5-5", "OLT-2-CON-3-5"]
	for i in ids.size():
		run.shops[i].card_set = CardSets.find(ids[i])
	run.begin_day()
	var sold := run.shops.map(func(shop: RunShop) -> String: return shop.card_set.id)
	assert_array(sold).is_equal(["CON", "ELE", "DIV", "OLT"])
	assert_str(run.shops[1].pack_at(0).card_set.id).is_equal("ELE")


func test_the_new_city_survives_a_reload() -> void:
	var next := _moved(_bought(), ["grandma_vacuum", "suitcase"])
	var back := _reload(next)
	assert_object(back).is_not_null()
	assert_str(JSON.stringify(back.to_dict())).is_equal(JSON.stringify(next.to_dict()))
	assert_float(back.market.value_factor).is_equal_approx(next.market.value_factor, 0.0001)
	assert_int(back.pack_price_at(0)).is_equal(850)
	assert_object(back.shops[0].card_set).is_same(next.shops[0].card_set)


func test_saves_from_before_have_no_notoriety_and_wrong_ones_are_refused() -> void:
	var data := Run.new_game(3).to_dict()
	for key in ["prestige", "past_days", "past_stolen"]:
		data.erase(key)
	var old := Run.from_dict(JSON.parse_string(JSON.stringify(data)))
	assert_int(old.prestige.earned).is_equal(0)
	assert_float(old.market.value_factor).is_equal_approx(1.0, 0.0001)
	for wrong: Dictionary in [{"earned": 3, "points": 5, "bonuses": {}}, {"earned": 9, "points": -1, "bonuses": {}},
			{"earned": 9, "points": 1, "bonuses": {"lining": 3}}, {"earned": 9, "points": 1, "bonuses": {"boh": 1}}]:
		data.merge({"prestige": wrong, "past_days": 0, "past_stolen": 0}, true)
		assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()


func test_the_deed_counts_the_city_and_then_the_whole_game() -> void:
	var run := _bought(110)
	assert_bool(run.deeds[0].has_total()).is_false()
	assert_str(run.deeds[0].city_name()).is_equal("Valmora")
	run.stats.packs_stolen = 30
	var next := _moved(run)
	next.day = 60
	next.stats.packs_stolen = 12
	next.phase = Run.Phase.EVENING
	next.money = next.villa_price()
	assert_bool(next.buy_villa()).is_true()
	var deed := _reload(next).deeds[1]
	assert_bool(deed.has_total()).is_true()
	assert_int(deed.total_days).is_equal(170)
	assert_int(deed.total_stolen).is_equal(42)
	assert_str(deed.city_name()).is_equal(CityNames.name_of(5, 2))
	assert_str(deed.city_name()).is_not_equal("Valmora")
