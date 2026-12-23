extends GdUnitTestSuite
## La scala dei veicoli e la vendita automatica (SPEC §5.2, §5.3, §9.2): dal pickup
## all'Astronave e oltre, i Contatti all'ingrosso, il gemello che si carica un veicolo alla
## volta, il Nastro al veicolo e la Centralina che fa partire i veicoli da sola dentro il tick.

static var TRIP := Vehicle.trip_ticks_for(0)


## Un Run nel Capannone, di sera e col resoconto già letto, con `count` bustine nel Deposito.
func _evening(count := 0) -> Run:
	var run := Run.new_game(4242)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.backroom_level = 6
	for i in count:
		run.deposit.append(Pack.new(CardSets.base_set(), 100 + i))
	return run


## Lo stesso Run, ma di giorno: i negozi appena aperti.
func _day(count := 0) -> Run:
	var run := _evening(count)
	run.open_shop()
	return run


func _ticks(run: Run, count: int) -> void:
	for i in count:
		run.advance_tick()


func _card(index := 0) -> Card:
	return Card.new(CardSets.base_set(), index)


## Compra `levels` livelli del potenziamento `id`, coi soldi che servono.
func _buy(run: Run, id: String, levels := 1) -> void:
	for i in levels:
		run.money += run.upgrade_price(id)
		assert_bool(run.buy_upgrade(id)).is_true()


## Baia di carico → nastro → Nastro al veicolo: le bustine del Deposito salgono sigillate.
func _bay_to_vehicle(run: Run) -> void:
	run.layout.add("loading_bay", Vector2i(0, 2), 0)
	run.layout.add("belt", Vector2i(0, 4), 0)
	run.layout.add("vehicle_belt", Vector2i(0, 5), 0)


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


# --- la scala dei veicoli (§5.2) ------------------------------------------------------------

func test_the_vehicle_ladder_has_the_slots_and_trips_of_the_spec() -> void:
	var slots := [40, 120, 400, 1200, 3000, 10000, 40000]
	var seconds := [30, 30, 40, 50, 30, 8, 5]
	for tier in 7:
		assert_int(Vehicle.slots_for(tier)).is_equal(slots[tier])
		assert_int(Vehicle.trip_ticks_for(tier)).is_equal(seconds[tier] * TickClock.TICKS_PER_SECOND)


func test_spaceship_plus_one_has_half_again_the_slots_and_the_same_trip() -> void:
	assert_int(Vehicle.slots_for(7)).is_equal(60000)
	assert_int(Vehicle.slots_for(8)).is_equal(90000)
	assert_int(Vehicle.trip_ticks_for(9)).is_equal(5 * TickClock.TICKS_PER_SECOND)


func test_each_vehicle_costs_what_the_spec_says_and_opens_with_its_backroom() -> void:
	var data := Upgrades.find(Upgrades.VEHICLE_ID)
	var euros := [400, 2500, 30000, 200000, 1500000, 12000000]
	var backrooms := [2, 3, 4, 5, 6, 6]
	assert_int(data.max_level()).is_equal(6)
	for level in 6:
		assert_int(data.price(level)).is_equal(euros[level] * 100)
		assert_int(data.unlock_level(level)).is_equal(backrooms[level])


func test_the_next_vehicle_replaces_the_old_one_and_keeps_the_load() -> void:
	var run := _evening()
	run.vehicle.cards.append(_card())
	_buy(run, Upgrades.VEHICLE_ID)
	assert_int(run.vehicle.tier).is_equal(1)
	assert_int(run.vehicle.slots).is_equal(120)
	assert_int(run.vehicle.used_slots()).is_equal(1)
	_buy(run, Upgrades.VEHICLE_ID, 5)
	assert_int(run.vehicle.slots).is_equal(40000)
	assert_int(run.vehicle.trip_ticks).is_equal(5 * TickClock.TICKS_PER_SECOND)


func test_a_bigger_vehicle_comes_back_no_later_than_its_own_trip() -> void:
	var run := _evening()
	_buy(run, Upgrades.VEHICLE_ID, 4)
	run.vehicle.cards.append(_card())
	run.depart_vehicle()
	assert_int(run.vehicle.away_ticks).is_equal(30 * TickClock.TICKS_PER_SECOND)
	_buy(run, Upgrades.VEHICLE_ID)
	assert_int(run.vehicle.away_ticks).is_equal(8 * TickClock.TICKS_PER_SECOND)


func test_vehicle_names_go_on_past_the_spaceship() -> void:
	assert_str(Vehicle.tier_name(0)).is_not_empty()
	assert_str(Vehicle.tier_name(8)).ends_with(" +2")


# --- Contatti all'ingrosso (§9.2) -----------------------------------------------------------

func test_wholesale_contacts_add_five_percent_a_level() -> void:
	var run := _evening(1)
	_buy(run, Upgrades.WHOLESALE_CONTACTS_ID, 2)
	assert_int(run.wholesale_bonus()).is_equal(10)
	run.load_deposit_pack()
	assert_int(run.vehicle.estimate(run.market, run.wholesale_bonus())).is_equal(176)
	var before := run.money
	assert_int(run.depart_vehicle()).is_equal(176)
	assert_int(run.money - before).is_equal(176)


# --- il Secondo veicolo (§5.2) --------------------------------------------------------------

func test_the_second_vehicle_costs_150000_euros_from_backroom_5() -> void:
	var data := Upgrades.find(Upgrades.SECOND_VEHICLE_ID)
	assert_int(data.max_level()).is_equal(1)
	assert_int(data.price(0)).is_equal(150_000_00)
	assert_int(data.first_backroom()).is_equal(5)


func test_the_twin_is_always_like_the_first_vehicle() -> void:
	var run := _evening()
	_buy(run, Upgrades.VEHICLE_ID, 3)
	_buy(run, Upgrades.SECOND_VEHICLE_ID)
	assert_int(run.fleet.vehicles.size()).is_equal(2)
	assert_int(run.fleet.vehicles[1].slots).is_equal(1200)
	_buy(run, Upgrades.VEHICLE_ID)
	for vehicle in run.fleet.vehicles:
		assert_int(vehicle.tier).is_equal(4)
		assert_int(vehicle.slots).is_equal(3000)


func test_the_vehicle_belt_loads_one_vehicle_at_a_time() -> void:
	var run := _evening(12)
	_buy(run, Upgrades.SECOND_VEHICLE_ID)
	_bay_to_vehicle(run)
	var first := run.fleet.vehicles[0]
	var twin := run.fleet.vehicles[1]
	_ticks(run, 30)
	assert_int(first.packs.size()).is_greater(1)
	assert_int(twin.used_slots()).is_equal(0)
	# Partito il primo, il nastro riempie l'altro; il primo, tornato, aspetta il suo turno.
	var loaded := first.used_slots()
	run.depart_vehicle(0)
	_ticks(run, 120)
	assert_int(twin.packs.size()).is_greater(1)
	assert_object(run.vehicle).is_same(twin)
	_ticks(run, TRIP)
	assert_bool(first.is_away()).is_false()
	assert_int(first.used_slots()).is_equal(0)
	assert_int(twin.used_slots() + loaded).is_equal(12)


func test_with_both_vehicles_away_the_vehicle_belt_waits() -> void:
	var run := _evening(6)
	_buy(run, Upgrades.SECOND_VEHICLE_ID)
	for vehicle in run.fleet.vehicles:
		vehicle.cards.append(_card())
	run.depart_vehicle(0)
	run.depart_vehicle(1)
	_bay_to_vehicle(run)
	_ticks(run, 60)
	assert_int(run.layout.piece_at(Vector2i(0, 4)).goods.size()).is_greater(0)
	for vehicle in run.fleet.vehicles:
		assert_bool(vehicle.is_empty()).is_true()


# --- il Nastro al veicolo (§6.3) ------------------------------------------------------------

func test_the_vehicle_belt_carries_goods_on_board_by_day_too() -> void:
	var run := _day(4)
	_bay_to_vehicle(run)
	_ticks(run, 60)
	assert_int(run.vehicle.packs.size()).is_equal(4)
	assert_bool(run.deposit.is_empty()).is_true()


func test_a_full_vehicle_stops_the_vehicle_belt() -> void:
	var run := _evening(3)
	for i in Vehicle.slots_for(0) - 1:
		run.vehicle.cards.append(_card(i))
	_bay_to_vehicle(run)
	_ticks(run, 60)
	assert_int(run.vehicle.used_slots()).is_equal(Vehicle.slots_for(0))
	assert_int(run.deposit.size() + run.layout.piece_at(Vector2i(0, 4)).goods.size() \
			+ run.layout.piece_at(Vector2i(0, 2)).goods.size()).is_equal(2)


# --- la Centralina di spedizione (§5.3) -----------------------------------------------------

func test_with_the_shipping_hub_a_full_vehicle_leaves_by_itself_during_the_day() -> void:
	var run := _day()
	run.layout.add("shipping_hub", Vector2i(3, 3), 0)
	for i in Vehicle.slots_for(0):
		run.vehicle.cards.append(_card(i % 10))
	var expected := run.vehicle.estimate(run.market)
	var before := run.money
	run.advance_tick()
	assert_bool(run.vehicle.is_away()).is_true()
	assert_int(run.money - before).is_equal(expected)
	assert_array(run.take_departures()).is_equal([[0, expected]])
	assert_array(run.take_departures()).is_empty()
	# L'incasso entra nel resoconto della sera.
	run.close_shops()
	run.arrive_home()
	assert_int(run.report.vehicle_income).is_equal(expected)


func test_without_the_shipping_hub_nothing_leaves_by_itself() -> void:
	var run := _day()
	for i in Vehicle.slots_for(0):
		run.vehicle.cards.append(_card(i % 10))
	_ticks(run, 50)
	assert_bool(run.vehicle.is_away()).is_false()


func test_the_fill_rule_waits_until_the_load_is_full_enough() -> void:
	var run := _evening()
	run.layout.add("shipping_hub", Vector2i(3, 3), 0)
	run.fleet.rules.fill_percent = 50
	for i in 19:
		run.vehicle.cards.append(_card(i % 10))
	run.advance_tick()
	assert_bool(run.vehicle.is_away()).is_false()
	run.vehicle.cards.append(_card())
	run.advance_tick()
	assert_bool(run.vehicle.is_away()).is_true()


func test_the_timer_rule_leaves_every_n_minutes_with_something_on_board() -> void:
	var run := _evening()
	run.layout.add("shipping_hub", Vector2i(3, 3), 0)
	run.fleet.rules.fill_percent = 0
	run.fleet.rules.every_minutes = 1
	_ticks(run, 60 * TickClock.TICKS_PER_SECOND)
	assert_bool(run.vehicle.is_away()).is_false()
	run.vehicle.cards.append(_card())
	run.advance_tick()
	assert_bool(run.vehicle.is_away()).is_true()
	# Tornato, aspetta di nuovo un minuto intero.
	_ticks(run, TRIP)
	run.vehicle.cards.append(_card())
	_ticks(run, 60 * TickClock.TICKS_PER_SECOND - 2)
	assert_bool(run.vehicle.is_away()).is_false()
	_ticks(run, 2)
	assert_bool(run.vehicle.is_away()).is_true()


func test_the_minimum_value_holds_a_cheap_load() -> void:
	var run := _evening()
	run.layout.add("shipping_hub", Vector2i(3, 3), 0)
	run.fleet.rules.fill_percent = 25
	run.fleet.rules.min_value = 1_000_00
	for i in 20:
		run.vehicle.cards.append(_card(0))
	_ticks(run, 10)
	assert_bool(run.vehicle.is_away()).is_false()
	run.fleet.rules.min_value = 0
	run.advance_tick()
	assert_bool(run.vehicle.is_away()).is_true()


func test_depart_now_still_works_by_hand_with_the_shipping_hub() -> void:
	var run := _evening()
	run.layout.add("shipping_hub", Vector2i(3, 3), 0)
	run.vehicle.cards.append(_card())
	assert_bool(run.can_depart()).is_true()
	assert_int(run.depart_vehicle()).is_greater(0)


func test_the_rules_apply_to_both_vehicles() -> void:
	var run := _evening()
	_buy(run, Upgrades.SECOND_VEHICLE_ID)
	run.layout.add("shipping_hub", Vector2i(3, 3), 0)
	for vehicle in run.fleet.vehicles:
		for i in Vehicle.slots_for(0):
			vehicle.cards.append(_card(i % 10))
	run.advance_tick()
	for vehicle in run.fleet.vehicles:
		assert_bool(vehicle.is_away()).is_true()


func test_the_rules_shift_along_their_steps_and_stop_at_the_edges() -> void:
	var rules := ShippingRules.new()
	assert_int(rules.fill_percent).is_equal(100)
	rules.shift(ShippingRules.Rule.FILL, 1)
	assert_int(rules.fill_percent).is_equal(100)
	rules.shift(ShippingRules.Rule.FILL, -1)
	assert_int(rules.fill_percent).is_equal(90)
	rules.shift(ShippingRules.Rule.EVERY, -1)
	assert_int(rules.every_minutes).is_equal(0)
	rules.shift(ShippingRules.Rule.MIN_VALUE, 2)
	assert_int(rules.min_value).is_equal(50_00)


# --- salvataggio ----------------------------------------------------------------------------

func test_the_fleet_and_the_rules_are_saved() -> void:
	var run := _evening()
	_buy(run, Upgrades.VEHICLE_ID, 2)
	_buy(run, Upgrades.SECOND_VEHICLE_ID)
	run.fleet.rules.every_minutes = 5
	run.fleet.rules.min_value = 100_00
	for i in 300:
		run.fleet.vehicles[1].cards.append(_card(i % 10))
	run.vehicle.cards.append(_card())
	run.depart_vehicle(0)
	_ticks(run, 3)
	var loaded := _through_json(run)
	assert_object(loaded).is_not_null()
	assert_int(loaded.fleet.vehicles.size()).is_equal(2)
	assert_int(loaded.fleet.loading).is_equal(1)
	assert_int(loaded.fleet.vehicles[1].used_slots()).is_equal(300)
	assert_int(loaded.fleet.vehicles[1].slots).is_equal(400)
	assert_int(loaded.fleet.vehicles[0].away_ticks).is_equal(run.fleet.vehicles[0].away_ticks)
	assert_int(loaded.fleet.vehicles[1].waited_ticks).is_equal(run.fleet.vehicles[1].waited_ticks)
	assert_int(loaded.fleet.rules.every_minutes).is_equal(5)
	assert_int(loaded.fleet.rules.min_value).is_equal(100_00)


func test_saves_with_a_single_vehicle_load_into_the_fleet() -> void:
	var run := _evening()
	run.vehicle.cards.append(_card(3))
	var data := run.to_dict()
	data["vehicle"] = run.vehicle.to_dict()
	(data["vehicle"] as Dictionary).erase("waited_ticks")
	data.erase("fleet")
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(data)))
	assert_object(loaded).is_not_null()
	assert_int(loaded.fleet.vehicles.size()).is_equal(1)
	assert_int(loaded.vehicle.cards[0].index).is_equal(3)
	assert_int(loaded.fleet.rules.fill_percent).is_equal(100)


func test_broken_fleet_saves_are_refused() -> void:
	var run := _evening()
	var data := run.to_dict()
	data["fleet"]["rules"]["fill_percent"] = 33
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
	data = run.to_dict()
	# Un gemello senza averlo comprato.
	data["fleet"]["vehicles"].append(run.vehicle.to_dict())
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
	data = run.to_dict()
	data["fleet"]["loading"] = 3
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
