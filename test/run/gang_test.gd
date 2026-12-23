extends GdUnitTestSuite
## La Banda nel Run (SPEC §3.8 C): la formula `ladri × ritmo × durata × (1 − probabilità)`, la scorta
## in comune con le tue granate, il bottino nel Deposito a fine giornata, chi viene beccato, la
## mini-granata del Capobanda e il salvataggio.


## Una partita coi potenziamenti `owned` e `shops` negozi di livello `level`, la mattina.
func _run_with(owned: Dictionary, shops := 4, level := 5, p_seed := 7) -> Run:
	var run := Run.new()
	run.game_seed = p_seed
	run.rng.seed = p_seed
	for i in shops:
		run.add_shop(ShopData.for_level(level))
	run.upgrades = owned
	run.begin_day()
	return run


func _pass(run: Run, ticks: int) -> void:
	for i in ticks:
		run.advance_tick()


func _stock(run: Run) -> int:
	var total := 0
	for shop in run.shops:
		total += shop.stock()
	return total


## Nessuno verrà beccato: serve a contare esatto.
func _nobody_caught(run: Run) -> void:
	for raid in run.gang.raids:
		raid.caught_at = -1


func _evening(run: Run) -> void:
	_pass(run, run.ticks_left)
	run.arrive_home()


func test_without_thieves_nothing_happens() -> void:
	var run := _run_with({})
	var before := _stock(run)
	_evening(run)
	assert_int(_stock(run)).is_equal(before)
	assert_int(run.report.gang_packs).is_equal(0)


func test_free_thieves_bring_thieves_times_rate_times_minutes() -> void:
	# 4 minuti di giornata; ritmo 3, 6, 10, 15 con la Banda addestrata.
	for level in Balance.shared().thief_rates.size():
		var run := _run_with({"thief": 5, "gang_training": level})
		_nobody_caught(run)
		var before := _stock(run)
		_evening(run)
		var expected: int = 5 * Balance.shared().thief_rates[level] * 4
		assert_int(run.deposit.size()).is_equal(expected)
		assert_int(_stock(run)).is_equal(before - expected)


func test_a_longer_day_brings_more() -> void:
	var run := Run.new()
	for i in 6:
		run.add_shop(ShopData.for_level(5))
	# Con tutta la Sveglia presto la giornata dura 10 minuti (§3.2).
	run.upgrades = {"thief": 20, "gang_training": 3, "early_alarm": 12}
	run.begin_day()
	_nobody_caught(run)
	_evening(run)
	assert_int(run.deposit.size()).is_equal(20 * 15 * 10)


## Su tante giornate la media è quella della formula, con ogni livello della Banda furtiva.
func test_on_average_the_caught_ones_are_missing() -> void:
	for level in Balance.shared().thief_caught_chances.size():
		var run := Run.new()
		run.game_seed = 11
		for i in 4:
			run.add_shop(ShopData.for_level(1))
		run.upgrades = {"thief": 20, "gang_stealth": level}
		var caught := 0
		for day in 300:
			run.day = day + 1
			run.gang.begin_day(run)
			caught += run.gang.raids.filter(func(r: Gang.Raid) -> bool: return r.caught_at >= 0).size()
		assert_float(caught / 6000.0).is_equal_approx(Balance.shared().thief_caught_chances[level], 0.02)


func test_a_whole_day_follows_the_formula_with_the_caught_ones() -> void:
	var run := _run_with({"thief": 20})
	var free := run.gang.raids.filter(func(r: Gang.Raid) -> bool: return r.caught_at < 0).size()
	assert_int(free).is_between(1, 19)
	var before := _stock(run)
	_evening(run)
	assert_int(run.report.gang_packs).is_equal(free * 3 * 4)
	assert_int(run.report.thieves_caught).is_equal(20 - free)
	# Le bustine di chi è stato beccato sono tornate sugli scaffali.
	assert_int(_stock(run)).is_equal(before - run.report.gang_packs)


func test_a_caught_thief_stops_and_gives_everything_back() -> void:
	var run := _run_with({"thief": 1})
	var raid := run.gang.raids[0]
	raid.caught_at = 1200
	var before := _stock(run)
	_pass(run, 1199)
	assert_int(raid.loot.size()).is_between(5, 6)
	assert_int(_stock(run)).is_equal(before - raid.loot.size())
	_pass(run, 1)
	assert_bool(raid.caught).is_true()
	assert_int(_stock(run)).is_equal(before)
	_pass(run, 600)
	assert_int(_stock(run)).is_equal(before)


func test_the_loot_reaches_the_deposit_only_in_the_evening() -> void:
	var run := _run_with({"thief": 3})
	_nobody_caught(run)
	_pass(run, run.ticks_left)
	assert_int(run.phase).is_equal(Run.Phase.CLOSING)
	assert_int(run.deposit.size()).is_equal(0)
	var from: Vector2i = run.gang.raids[0].loot[0]
	var pack := run.shops[from.x].pack_at(from.y)
	run.arrive_home()
	assert_int(run.deposit.size()).is_equal(36)
	assert_dict(run.deposit[0].to_dict()).is_equal(pack.to_dict())
	assert_bool(run.deposit[0].paid).is_false()
	assert_int(run.report.gang_packs).is_equal(36)
	# Il bottino tuo e il suo record restano solo tuoi (§5.5).
	assert_int(run.report.packs_home).is_equal(0)
	assert_int(run.best_packs_home).is_equal(0)


func test_your_grenade_finds_less_after_the_gang() -> void:
	var run := _run_with({"thief": 6, "gang_training": 3, "grenade": 1, "grenade_radius": 1}, 1)
	_nobody_caught(run)
	var fresh := run.grenade_haul(0).packs
	_pass(run, 2000)
	assert_int(run.shops[0].stock()).is_less(run.shops[0].data.packs)
	assert_int(run.grenade_haul(0).packs).is_less(fresh)


func test_thieves_spread_over_the_shops_even_where_you_are_banned() -> void:
	var run := _run_with({"thief": 8})
	run.shops[0].banned = true
	_nobody_caught(run)
	for shop in run.shops.size():
		assert_int(run.gang.raids.filter(func(r: Gang.Raid) -> bool: return r.shop == shop).size()) \
				.is_equal(2)
	_pass(run, 600)
	assert_int(run.shops[0].stock()).is_less(run.shops[0].data.packs)


func test_an_empty_shop_sends_them_to_the_next_and_an_empty_city_stops_them() -> void:
	var run := _run_with({"thief": 2, "gang_training": 3}, 2, 1)
	_nobody_caught(run)
	for spot in run.shops[0].data.packs:
		run.shops[0].take(spot)
	_pass(run, 1200)
	assert_array(run.gang.raids.map(func(r: Gang.Raid) -> int: return r.shop)).is_equal([1, 1])
	_evening(run)
	assert_int(_stock(run)).is_equal(0)
	assert_int(run.deposit.size()).is_equal(run.shops[1].data.packs)


func test_the_gang_leader_gives_everyone_a_mini_grenade() -> void:
	var run := _run_with({"thief": 1, "gang_leader": 1}, 1, 3)
	var raid := run.gang.raids[0]
	raid.caught_at = -1
	raid.throw_at = 1
	_pass(run, 1)
	# 150 bustine × (28 ÷ 168) ≈ 25, come una tua granata da 3 m; i box restano.
	assert_int(raid.blast.size()).is_equal(GrenadeHaul.of(150, 0, 3.0, 168.0).packs)
	assert_int(run.shops[0].stock()).is_equal(150 - raid.blast.size())
	assert_int(run.shops[0].box_stock()).is_equal(2)
	assert_bool(run.shops[0].grenaded).is_false()
	_evening(run)
	assert_int(run.deposit.size()).is_equal(raid.blast.size() + 12)


func test_only_the_free_ones_throw() -> void:
	var run := _run_with({"thief": 20, "gang_leader": 1})
	for raid in run.gang.raids:
		assert_bool((raid.throw_at >= 0) != (raid.caught_at >= 0)).is_true()


func test_hiring_works_from_the_next_morning() -> void:
	var run := _run_with({})
	run.close_shops()
	run.arrive_home()
	run.backroom_level = 3
	run.money = 1_500_00
	assert_bool(run.can_buy_upgrade("gang_training")).is_false()
	assert_bool(run.buy_upgrade("thief")).is_true()
	run.open_shop()
	assert_int(run.gang.raids.size()).is_equal(1)


func test_the_gang_follows_the_price_list_in_its_filter() -> void:
	var expected := {"gang_training": [[4, 20_000_00], [5, 120_000_00], [6, 300_000_00]],
			"gang_stealth": [[4, 10_000_00], [6, 150_000_00]], "gang_leader": [[6, 400_000_00]]}
	var run := Run.new()
	run.backroom_level = 6
	run.upgrades = {"thief": 1}
	var shown := UpgradeBoard.rows(run, UpgradeData.Category.GANG).map(
			func(r: UpgradeBoard.Row) -> String: return r.data.id)
	assert_array(shown).contains(["thief", "courier"])
	for id: String in expected:
		assert_array(shown).contains([id])
		var data := Upgrades.find(id)
		assert_int(data.max_level()).is_equal(expected[id].size())
		for level in data.max_level():
			assert_int(data.unlock_level(level)).is_equal(expected[id][level][0])
			assert_int(data.price(level)).is_equal(expected[id][level][1])


func test_redoing_the_day_gives_the_same_raids() -> void:
	var a := _run_with({"thief": 6})
	var b := _run_with({"thief": 6})
	assert_array(a.gang.to_list()).is_equal(b.gang.to_list())


func test_the_raids_are_saved_and_old_saves_have_none() -> void:
	var run := _run_with({"thief": 4, "gang_leader": 1})
	_pass(run, 1000)
	var saved := run.to_dict()
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_object(loaded).is_not_null()
	assert_dict(loaded.to_dict()).is_equal(saved)
	_evening(run)
	_evening(loaded)
	assert_int(loaded.deposit.size()).is_equal(run.deposit.size())
	assert_int(Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict()))).report.gang_packs) \
			.is_equal(run.report.gang_packs)
	var old := saved.duplicate(true)
	old.erase("gang")
	assert_int(Run.from_dict(old).gang.raids.size()).is_equal(0)
	var broken := saved.duplicate(true)
	broken.gang[0].shop = 99
	assert_object(Run.from_dict(broken)).is_null()
