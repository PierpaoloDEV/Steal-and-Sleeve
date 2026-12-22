extends GdUnitTestSuite
## L'Aspiratore nei dati (SPEC §3.8 A): tabelle di valori e prezzi, sacco che si somma alle tasche,
## box col Bocchettone largo e formula del bottino.

const L2 := "res://data/shops/shop_level_2.tres"
const L3 := "res://data/shops/shop_level_3.tres"


func _day(path := L2, upgrades := {"vacuum": 1}) -> Run:
	var run := Run.new()
	run.game_seed = 76
	run.add_shop(load(path))
	for id: String in upgrades:
		run.upgrades[id] = upgrades[id]
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


# --- le tabelle ---------------------------------------------------------------------------

func test_values_follow_the_table() -> void:
	var run := _day(L2, {})
	assert_float(Perks.vacuum_range(run)).is_equal(0.0)
	assert_float(Perks.vacuum_rate(run)).is_equal(0.0)
	assert_int(Perks.bag_slots(run)).is_equal(0)
	run.upgrades["vacuum"] = 1
	_follows(run, "vacuum_range", Perks.vacuum_range, [1.5, 2.5, 4.0, 6.0, 9.0])
	_follows(run, "vacuum_power", Perks.vacuum_rate, [2.0, 4.0, 8.0, 15.0])
	_follows(run, "vacuum_bag", Perks.bag_slots, [10, 25, 60, 150, 400])
	_follows(run, "vacuum_silencer", Perks.vacuum_noise, [3.0, 2.0, 1.5])
	_follows(run, "vacuum_wide", Perks.vacuums_boxes, [false, true])


## I valori di `perk` col potenziamento `id` a ogni livello, e tanti livelli quanti ne vende.
func _follows(run: Run, id: String, perk: Callable, expected: Array) -> void:
	assert_int(Upgrades.find(id).max_level()).is_equal(expected.size() - 1)
	for level in expected.size():
		run.upgrades[id] = level
		assert_that(perk.call(run)).override_failure_message("%s %d" % [id, level]).is_equal(expected[level])


func test_prices_and_unlocks_follow_the_table() -> void:
	var table := {
		"vacuum": [[600], [3]],
		"vacuum_range": [[2_500, 30_000, 150_000, 800_000], [3, 4, 5, 6]],
		"vacuum_power": [[3_000, 60_000, 400_000], [3, 4, 5]],
		"vacuum_bag": [[1_200, 25_000, 120_000, 700_000], [3, 4, 5, 6]],
		"vacuum_silencer": [[25_000, 200_000], [4, 6]],
		"vacuum_wide": [[50_000], [4]],
	}
	for id: String in table:
		var data := Upgrades.find(id)
		assert_array(Array(data.prices)).override_failure_message(id) \
				.is_equal(table[id][0].map(func(euro: int) -> int: return euro * 100))
		assert_array(Array(data.unlock_levels)).override_failure_message(id).is_equal(table[id][1])


# --- la formula del bottino ---------------------------------------------------------------

## L'esempio di fine partita: 420 bustine a 15/s sono 28 s, più 15 s di giro.
func test_haul_formula_matches_the_late_game_example() -> void:
	var packs := VacuumHaul.packs_per_trip(20, 400)
	assert_int(packs).is_equal(420)
	assert_float(VacuumHaul.trip_seconds(packs, 15.0, 15.0)).is_equal_approx(43.0, 1e-6)
	assert_int(VacuumHaul.packs_in(60.0, 20, 400, 15.0, 15.0, 100_000)).is_between(560, 590)


func test_haul_is_capped_by_the_stock_and_zero_without_a_vacuum() -> void:
	assert_int(VacuumHaul.packs_in(600.0, 20, 400, 15.0, 15.0, 1_000)).is_equal(1_000)
	assert_int(VacuumHaul.packs_in(600.0, 20, 0, 0.0, 15.0, 1_000)).is_equal(0)


func test_haul_at_the_first_level() -> void:
	# 4 tasche + 10 di sacco a 2/s: 7 s, più 13 s di giro: 3 giri al minuto.
	assert_int(VacuumHaul.packs_in(60.0, 4, 10, 2.0, 13.0, 1_000)).is_equal(42)


# --- il sacco -----------------------------------------------------------------------------

func test_the_bag_adds_to_the_pockets() -> void:
	var run := _day()
	assert_int(run.room()).is_equal(14)
	for spot in 14:
		assert_int(run.bag_used()).is_equal(maxi(0, spot - 4))
		assert_bool(run.vacuum_pack(0, spot)).is_true()
	assert_bool(run.pockets_full()).is_true()
	assert_bool(run.vacuum_pack(0, 14)).is_false()
	assert_int(run.shops[0].stock()).is_equal(66)
	assert_int(run.empty_pockets()).is_equal(14)
	assert_int(run.deposit.size()).is_equal(14)
	assert_int(run.packs_home_today).is_equal(14)


func test_it_needs_the_gadget_free_hands_and_an_open_shop() -> void:
	assert_bool(_day(L2, {}).can_use_vacuum(0)).is_false()
	var run := _day()
	assert_bool(run.can_use_vacuum(0)).is_true()
	assert_bool(run.can_use_vacuum(-1)).is_false()
	run.grab_pack(0, 0)
	assert_bool(run.can_use_vacuum(0)).is_false()
	run.put_back_held()
	run.shops[0].banned = true
	assert_bool(run.can_use_vacuum(0)).is_false()
	run.shops[0].banned = false
	run.close_shops()
	assert_bool(run.can_use_vacuum(0)).is_false()


func test_being_caught_takes_nothing_from_the_bag() -> void:
	var run := _day(L3, {"vacuum": 1, "vacuum_wide": 1})
	run.shops[0].cabinet_open = true
	for spot in 6:
		run.vacuum_pack(0, spot)
	assert_bool(run.vacuum_box(0, 0)).is_true()
	for i in RunShop.MAX_STRIKES:
		assert_bool(run.catch_red_handed(0)).is_true()
	assert_bool(run.is_banned(0)).is_true()
	assert_int(run.pockets.size()).is_equal(6)
	assert_int(run.bag_boxes.size()).is_equal(1)
	assert_bool(run.shops[0].has_box(0)).is_false()


# --- i box --------------------------------------------------------------------------------

func test_boxes_need_the_wide_nozzle_and_an_open_cabinet() -> void:
	var run := _day()
	run.shops[0].cabinet_open = true
	assert_bool(run.vacuum_box(0, 0)).is_false()
	run.upgrades["vacuum_wide"] = 1
	run.shops[0].cabinet_open = false
	assert_bool(run.vacuum_box(0, 0)).is_false()
	run.shops[0].cabinet_open = true
	assert_bool(run.vacuum_box(0, 0)).is_true()
	assert_int(run.bag_used()).is_equal(5)
	assert_int(run.room()).is_equal(9)
	# Nel sacco non è in mano: niente da vedere, e si continua ad aspirare.
	assert_array(run.boxes_in_hand()).is_empty()
	assert_bool(run.can_use_vacuum(0)).is_true()


## I box stanno solo nel sacco: le tasche libere non bastano.
func test_a_box_does_not_fit_in_the_pockets() -> void:
	var run := _day(L2, {"vacuum": 1, "vacuum_wide": 1, "jacket": 8})
	run.pocket_slots = Perks.pocket_slots(run)
	run.shops[0].cabinet_open = true
	for i in 2:
		run.bag_boxes.append(Box.new(CardSets.base_set(), i))
	assert_int(run.room()).is_equal(20)
	assert_bool(run.vacuum_box(0, 0)).is_false()


func test_boxes_in_the_bag_go_down_the_chute_still_sealed() -> void:
	var run := _day(L2, {"vacuum": 1, "vacuum_wide": 1})
	run.shops[0].cabinet_open = true
	run.vacuum_box(0, 0)
	assert_bool(run.can_empty_pockets()).is_true()
	assert_int(run.empty_pockets()).is_equal(1)
	assert_int(run.deposit_boxes.size()).is_equal(1)
	assert_int(run.boxes_home_today).is_equal(1)
	assert_array(run.bag_boxes).is_empty()


func test_the_bag_is_saved_and_lost_if_you_do_not_get_home() -> void:
	var run := _day(L2, {"vacuum": 1, "vacuum_wide": 1})
	run.shops[0].cabinet_open = true
	run.vacuum_box(0, 0)
	for spot in 6:
		run.vacuum_pack(0, spot)
	var loaded := _through_json(run)
	assert_object(loaded).is_not_null()
	assert_int(loaded.bag_used()).is_equal(7)
	assert_dict(loaded.bag_boxes[0].to_dict()).is_equal(run.bag_boxes[0].to_dict())
	# I salvataggi di prima non hanno il sacco.
	var old := run.to_dict()
	old.erase("bag_boxes")
	assert_array(Run.from_dict(JSON.parse_string(JSON.stringify(old))).bag_boxes).is_empty()
	run.close_shops()
	for i in Run.HOMECOMING_TICKS:
		run.advance_tick()
	assert_int(run.packs_lost_today).is_equal(18)
	assert_int(run.bag_used()).is_equal(0)
