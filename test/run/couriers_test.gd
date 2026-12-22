extends GdUnitTestSuite
## Corriere e droni nel Run (SPEC §9.5.1): capienze e tempi di ogni tier, livelli infiniti, lo Sciame
## che si dà il cambio, quello che entra nel Deposito, la sera e il salvataggio.

const TPS := TickClock.TICKS_PER_SECOND


func _run_with(tier: int, owned := {}) -> Run:
	var run := Run.new()
	run.game_seed = 7
	run.rng.seed = 7
	for i in 2:
		run.add_shop(ShopData.for_level(5))
	run.upgrades = {"courier": tier}
	run.upgrades.merge(owned)
	run.begin_day()
	return run


func _pass(run: Run, ticks: int) -> void:
	for i in ticks:
		run.advance_tick()


func _pocket(run: Run, count: int) -> void:
	for i in count:
		run.pockets.append(run.shops[0].take(run.shops[0].data.packs - 1 - i - run.deposit.size()))


func _carry(run: Run, count: int) -> void:
	for i in count:
		run.boxes.append(CarriedBox.new(run.shops[0].take_box(_box_spot(run)), 0, 0))


func _box_spot(run: Run) -> int:
	for spot in 99:
		if run.shops[0].has_box(spot):
			return spot
	return -1


func test_every_tier_follows_the_table() -> void:
	# Quanti, box ciascuno, secondi di andata e ritorno.
	var table := [[1, 1, 75.0], [1, 2, 45.0], [1, 1, 20.0], [2, 2, 15.0], [3, 4, 10.0], [4, 4, 9.0], [5, 4, 8.1]]
	for i in table.size():
		var run := _run_with(i + 1)
		assert_int(run.couriers.trips.size()).is_equal(table[i][0])
		assert_int(Perks.courier_boxes(run)).is_equal(table[i][1])
		assert_int(Perks.courier_trip_ticks(run)).is_equal(roundi(table[i][2] * TPS))


func test_without_a_courier_nobody_takes_anything() -> void:
	var run := _run_with(0)
	_pocket(run, 3)
	assert_bool(run.can_hand_over(0)).is_false()
	assert_int(run.hand_over(0)).is_equal(0)
	assert_int(run.pockets.size()).is_equal(3)


func test_the_courier_takes_pockets_bag_and_one_box_then_has_to_come_back() -> void:
	# Con l'Aspiratore 4 tasche + 10 posti di sacco.
	var run := _run_with(1, {"vacuum": 1})
	_pocket(run, 12)
	_carry(run, 3)
	assert_int(run.hand_over(0)).is_equal(13)
	assert_int(run.deposit.size()).is_equal(12)
	assert_int(run.deposit_boxes.size()).is_equal(1)
	assert_int(run.boxes.size()).is_equal(2)
	assert_int(run.packs_home_today).is_equal(12)
	assert_int(run.boxes_home_today).is_equal(1)
	_pass(run, 75 * TPS - 1)
	assert_bool(run.can_hand_over(0)).is_false()
	assert_int(run.hand_over(0)).is_equal(0)
	_pass(run, 1)
	assert_bool(run.can_hand_over(0)).is_true()
	assert_int(run.hand_over(0)).is_equal(1)
	assert_int(run.boxes.size()).is_equal(1)


func test_with_nothing_to_carry_the_courier_stays() -> void:
	var run := _run_with(1)
	assert_int(run.hand_over(0)).is_equal(0)
	assert_int(run.couriers.next_free()).is_equal(0)


func test_in_the_swarm_one_is_free_while_the_other_is_away() -> void:
	var run := _run_with(4)
	_pocket(run, 2)
	assert_int(run.hand_over(0)).is_equal(2)
	assert_int(run.couriers.next_free()).is_equal(1)
	_pass(run, 5 * TPS)
	_pocket(run, 2)
	assert_int(run.hand_over(1)).is_equal(2)
	assert_int(run.couriers.next_free()).is_equal(-1)
	assert_int(run.couriers.ticks_to_next()).is_equal(10 * TPS)
	_pass(run, 10 * TPS)
	assert_int(run.couriers.next_free()).is_equal(0)


func test_boxes_left_over_go_to_the_next_drone() -> void:
	var run := _run_with(4)
	_carry(run, 3)
	assert_int(run.hand_over(0)).is_equal(2)
	assert_int(run.boxes.size()).is_equal(1)
	# Il primo è in viaggio e il terzo non c'è.
	assert_int(run.hand_over(0)).is_equal(0)
	assert_int(run.hand_over(2)).is_equal(0)
	assert_int(run.hand_over(1)).is_equal(1)
	assert_int(run.couriers.next_free()).is_equal(-1)


func test_boxes_in_sight_go_before_the_ones_in_the_bag() -> void:
	var run := _run_with(1, {"vacuum": 1})
	run.bag_boxes.append(run.shops[0].take_box(_box_spot(run)))
	_carry(run, 1)
	run.hand_over(0)
	assert_int(run.boxes.size()).is_equal(0)
	assert_int(run.bag_boxes.size()).is_equal(1)


func test_they_work_while_you_go_home_but_not_in_the_evening() -> void:
	var run := _run_with(3)
	_pocket(run, 2)
	run.close_shops()
	assert_int(run.hand_over(0)).is_equal(2)
	run.arrive_home()
	run.pockets.append(run.deposit.pop_back())
	assert_bool(run.can_hand_over(0)).is_false()
	run.open_shop()
	assert_bool(run.can_hand_over(0)).is_true()


func test_the_endless_levels_follow_the_price_list() -> void:
	var data := Upgrades.find("courier")
	assert_int(data.unlock_level(4)).is_equal(6)
	assert_int(data.unlock_level(5)).is_equal(7)
	assert_int(data.price(5)).is_equal(900_000_00)
	for level in range(6, data.max_level()):
		assert_int(data.price(level)).is_between(roundi(data.price(level - 1) * 1.5) - 100,
				roundi(data.price(level - 1) * 1.5) + 100)
	TranslationServer.set_locale("it")
	assert_str(data.gives(4)).is_equal("Drone cargo")
	assert_str(data.gives(5)).is_equal("4 droni, −10% di tempo")


func test_trips_are_saved_and_old_saves_have_everyone_there() -> void:
	var run := _run_with(4)
	_pocket(run, 2)
	run.hand_over(0)
	_pass(run, 20)
	var saved := run.to_dict()
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_object(loaded).is_not_null()
	assert_dict(loaded.to_dict()).is_equal(saved)
	var old := saved.duplicate(true)
	old.erase("couriers")
	assert_array(Run.from_dict(old).couriers.trips).is_equal([0, 0])
	for bad: Array in [[-1, 0], [99999, 0], [0, 0, 0], ["x"]]:
		var broken := saved.duplicate(true)
		broken.couriers = bad
		assert_object(Run.from_dict(broken)).is_null()
