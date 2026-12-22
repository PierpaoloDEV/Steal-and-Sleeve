extends GdUnitTestSuite
## Le regole della Granata risucchiatutto (SPEC §3.8 B): la formula del bottino, le tabelle dei
## potenziamenti, una per negozio al giorno, cariche che tornano la mattina, dritto nel Deposito,
## e il negozio che chiude per granata.


func _run_with(level: int, owned := {}) -> Run:
	var run := Run.new()
	run.upgrades = {"grenade": 1}
	run.upgrades.merge(owned, true)
	run.add_shop(ShopData.for_level(level))
	return run


func _spots(count: int) -> Array[int]:
	var out: Array[int] = []
	out.assign(range(count))
	return out


func _open(run: Run, shop := 0) -> Dictionary:
	var data := run.shops[shop].data
	return run.open_vortex(shop, _spots(data.packs), _spots(data.boxes))


# --- La formula: scorta × min(1, π·r² ÷ superficie) ---

func test_the_share_is_the_floor_the_vortex_covers() -> void:
	assert_float(GrenadeHaul.share(3.0, 168.0)).is_equal_approx(PI * 9.0 / 168.0, 1e-6)
	assert_float(GrenadeHaul.share(18.0, 168.0)).is_equal(1.0)
	assert_float(GrenadeHaul.share(0.0, 168.0)).is_equal(0.0)
	assert_float(GrenadeHaul.share(3.0, 0.0)).is_equal(0.0)


func test_the_examples_of_the_spec() -> void:
	var small := ShopData.for_level(3)
	assert_int(GrenadeHaul.of(small.packs, small.boxes, 3.0, small.size.x * small.size.y).total()).is_equal(29)
	for example: Array in [[5, 12.0, 920], [6, 18.0, 1840]]:
		var data := ShopData.for_level(example[0])
		var haul := GrenadeHaul.of(data.packs, data.boxes, example[1], data.size.x * data.size.y)
		assert_int(haul.total()).is_equal(example[2])
		assert_int(haul.packs).is_equal(data.packs)
		assert_int(haul.boxes).is_equal(data.boxes)


func test_the_haul_counts_what_is_left_and_takes_only_whole_boxes() -> void:
	# Metà negozio, 10 bustine e 3 box: 23 bustine, un box intero e le altre sfuse finché ce n'è.
	var half := GrenadeHaul.of(10, 3, 1.0, TAU)
	assert_int(half.boxes).is_equal(1)
	assert_int(half.packs).is_equal(10)
	assert_int(GrenadeHaul.of(100, 0, 1.0, TAU).packs).is_equal(50)
	assert_int(GrenadeHaul.of(0, 0, 18.0, 100.0).total()).is_equal(0)


# --- I potenziamenti ---

func test_the_levels_are_those_of_the_table() -> void:
	var run := _run_with(1)
	for level in 5:
		run.upgrades["grenade_radius"] = level
		assert_float(Perks.grenade_radius(run)).is_equal([3.0, 5.0, 8.0, 12.0, 18.0][level])
		run.upgrades["grenade_silent"] = level
		assert_float(Perks.grenade_heard_from(run)).is_equal([INF, 12.0, 8.0, 4.0, 0.0][level])
	for level in 6:
		run.upgrades["grenade_charges"] = level
		assert_int(Perks.grenade_charges(run)).is_equal([1, 2, 3, 5, 8, 12][level])
	var without := Run.new()
	assert_bool(Perks.has_grenade(without)).is_false()
	assert_int(Perks.grenade_charges(without)).is_equal(0)
	assert_float(Perks.grenade_radius(without)).is_equal(0.0)


func test_the_prices_are_those_of_the_table() -> void:
	# In euro; nei dati sono centesimi.
	var prices := {
		"grenade": [12_000],
		"grenade_radius": [40_000, 150_000, 600_000, 2_500_000],
		"grenade_charges": [30_000, 120_000, 500_000, 2_000_000, 6_000_000],
		"grenade_power": [250_000],
		"grenade_silent": [30_000, 100_000, 250_000, 1_000_000],
	}
	for id: String in prices:
		var upgrade := Upgrades.find(id)
		assert_array(Array(upgrade.prices)).override_failure_message(id).is_equal(
				prices[id].map(func(euros: int) -> int: return euros * 100))
		if id != "grenade":
			assert_str(upgrade.requires).is_equal("grenade")


# --- Lanciarla ---

func test_one_per_shop_per_day_and_charges_come_back_in_the_morning() -> void:
	var run := _run_with(1, {"grenade_charges": 1})
	run.add_shop(ShopData.for_level(1))
	run.add_shop(ShopData.for_level(1))
	assert_int(run.grenades_left()).is_equal(2)
	assert_bool(run.throw_grenade(0)).is_true()
	assert_bool(run.throw_grenade(0)).is_false()
	assert_int(run.grenades_left()).is_equal(1)
	assert_bool(run.throw_grenade(1)).is_true()
	assert_bool(run.can_throw_grenade(2)).is_false()
	assert_bool(run.throw_grenade(2)).is_false()
	run.begin_day()
	assert_int(run.grenades_left()).is_equal(2)
	assert_bool(run.can_throw_grenade(0)).is_true()


func test_without_the_grenade_or_in_a_banned_shop_you_cannot_throw() -> void:
	var run := _run_with(1)
	run.shops[0].banned = true
	assert_bool(run.throw_grenade(0)).is_false()
	run.shops[0].banned = false
	run.upgrades.clear()
	assert_bool(run.throw_grenade(0)).is_false()
	assert_int(run.grenades_used_today).is_equal(0)


func test_the_loot_goes_straight_to_the_deposit_nearest_first() -> void:
	var run := _run_with(3)
	var pockets := run.pockets.size()
	var deposit := run.deposit.size()
	var data := run.shops[0].data
	var expected := run.grenade_haul(0).packs
	assert_int(expected).is_greater(0)
	var order := _spots(data.packs)
	order.reverse()
	var taken := run.open_vortex(0, order, _spots(data.boxes))
	assert_array(taken.packs).is_equal(order.slice(0, expected))
	assert_int(run.deposit.size()).is_equal(deposit + expected)
	assert_int(run.pockets.size()).is_equal(pockets)
	assert_int(run.packs_home_today).is_equal(expected)
	assert_int(run.shops[0].stock()).is_equal(data.packs - expected)


func test_locked_boxes_need_the_power_suction() -> void:
	var run := _run_with(3, {"grenade_radius": 4})
	assert_array(_open(run).boxes).is_empty()
	assert_bool(run.shops[0].cabinet_open).is_false()
	run = _run_with(3, {"grenade_radius": 4, "grenade_power": 1})
	assert_int(_open(run).boxes.size()).is_equal(run.shops[0].data.boxes)
	assert_int(run.deposit_boxes.size()).is_equal(run.shops[0].data.boxes)
	assert_bool(run.shops[0].cabinet_open).is_true()
	# Con la vetrinetta già aperta i box sono liberi anche senza.
	run = _run_with(3, {"grenade_radius": 4})
	run.shops[0].cabinet_open = true
	assert_int(_open(run).boxes.size()).is_equal(run.shops[0].data.boxes)


func test_closed_for_the_grenade_bans_without_strikes_and_keeps_the_loot() -> void:
	var run := _run_with(3)
	run.steal_pack(0, 0)
	run.throw_grenade(0)
	_open(run)
	var deposit := run.deposit.size()
	run.shops[0].cabinet_open = true
	assert_bool(run.take_box(0, 0)).is_true()
	assert_bool(run.close_for_grenade(0)).is_true()
	assert_bool(run.is_banned(0)).is_true()
	assert_int(run.shops[0].strikes).is_equal(0)
	assert_int(run.ejections_today).is_equal(0)
	assert_int(run.pockets.size()).is_equal(1)
	assert_int(run.deposit.size()).is_equal(deposit)
	# Il box rubato che avevi in mano torna sullo scaffale.
	assert_bool(run.boxes.is_empty()).is_true()
	assert_bool(run.shops[0].has_box(0)).is_true()
	assert_bool(run.close_for_grenade(0)).is_false()
	run.begin_day()
	assert_bool(run.is_banned(0)).is_false()


func test_the_grenade_is_saved_and_old_saves_have_none() -> void:
	var run := _run_with(1)
	run.throw_grenade(0)
	var saved := run.to_dict()
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_object(loaded).is_not_null()
	assert_int(loaded.grenades_used_today).is_equal(1)
	assert_bool(loaded.shops[0].grenaded).is_true()
	var old := saved.duplicate(true)
	old.erase("grenades_used_today")
	(old.shops[0] as Dictionary).erase("grenaded")
	loaded = Run.from_dict(JSON.parse_string(JSON.stringify(old)))
	assert_object(loaded).is_not_null()
	assert_int(loaded.grenades_used_today).is_equal(0)
	assert_bool(loaded.shops[0].grenaded).is_false()
