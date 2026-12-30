extends GdUnitTestSuite
## Il simulatore di bilanciamento (SPEC §8.1): gioca il `Run` vero e le sue disposizioni si montano
## davvero. Le tappe non si provano qui: dipendono dai numeri di `data/`, che si tarano lanciandolo.

const Player := preload("res://tools/balance_sim/sim_player.gd")
const Factory := preload("res://tools/balance_sim/sim_factory.gd")
const Model := preload("res://tools/balance_sim/sim_model.gd")


func _evening(backroom: int) -> Run:
	var run := Run.new_game(5)
	run.close_shops()
	run.arrive_home()
	run.backroom_level = backroom
	run.money = 1_000_000_000_00
	return run


func _plan(desks: int, arms := 0, lines := 0, duplicators := 0, automatic := true) -> Factory.Plan:
	var plan := Factory.Plan.new()
	plan.desks = desks
	plan.arms = arms
	plan.lines = lines
	plan.duplicators = duplicators
	plan.automatic = automatic
	return plan


func test_the_biggest_plan_of_every_backroom_fits() -> void:
	var plans := {2: _plan(2, 0, 0, 0, false), 3: _plan(4, 0, 0, 0, false), 4: _plan(6, 0, 0, 1),
			5: _plan(0, 12, 0, 2), 6: _plan(0, 15, 4, 3)}
	for level: int in plans:
		var run := _evening(level)
		run.parts[Factory.DESK] = plans[level].desks
		assert_bool(Factory.new().build(run, plans[level])).override_failure_message(
				"Il piano del retrobottega %d non ci sta" % level).is_true()
		assert_bool(run.layout.is_valid(level)).is_true()


func test_machines_open_what_the_plan_promises() -> void:
	# Tre linee e un duplicatore: 900 bustine al minuto, che finiscono tutte vendute.
	var run := _evening(6)
	run.upgrades[Upgrades.VEHICLE_ID] = 6
	run.fleet.set_tier(6)
	assert_bool(Factory.new().build(run, _plan(0, 0, 3, 1))).is_true()
	for piece in run.layout.pieces:
		if piece.id == Factory.SORTER:
			piece.threshold = CardSetData.Rarity.LEGENDARY
	run.deposit.clear()
	for i in 1200:
		run.deposit.append(Pack.new(CardSets.base_set(), i))
	for i in 60 * TickClock.TICKS_PER_SECOND:
		run.advance_tick()
	assert_int(1200 - run.deposit.size()).is_between(800, 920)


func test_changing_plan_keeps_the_parts() -> void:
	var run := _evening(4)
	var factory := Factory.new()
	assert_int(factory.missing_price(run, _plan(4))).is_equal(-1)
	run.parts[Factory.DESK] = 4
	assert_bool(factory.build(run, _plan(4))).is_true()
	assert_int(factory.missing_price(run, _plan(4))).is_equal(0)
	var money := run.money
	assert_bool(factory.build(run, _plan(3))).is_true()
	assert_int(run.money).is_equal(money)


func test_the_sorters_never_flood_the_duplicators() -> void:
	assert_int(Factory.threshold(300.0, 30.0)).is_equal(CardSetData.Rarity.SECRET)
	assert_int(Factory.threshold(300.0, 6.0)).is_equal(CardSetData.Rarity.LEGENDARY)
	assert_int(Factory.threshold(30.0, 6.0)).is_equal(CardSetData.Rarity.ULTRA_RARE)


func test_a_pack_is_worth_about_what_it_costs() -> void:
	# §8.1: una bustina aperta del set base vale in media ~4 €, quanto costa in negozio.
	assert_float(Model.pack_value()).is_between(380.0, 430.0)


func test_two_weeks_on_the_real_run() -> void:
	var player := Player.new(1, "tipico", "tipico", false)
	player.play(14)
	assert_int(player.run.day).is_equal(15)
	assert_int(player.days.size()).is_equal(14)
	assert_int(player.run.backroom_level).is_greater_equal(2)
	assert_int(player.run.stats.packs_bought).is_equal(0)
	assert_int(player.run.stats.packs_stolen).is_greater(200)
	assert_bool(player.milestones.has("retrobottega 2")).is_true()
	# La partita che lascia è una partita vera: si salva e si rilegge.
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(player.run.to_dict())))).is_not_null()


func test_same_seed_same_game() -> void:
	var money: Array[int] = []
	for i in 2:
		var player := Player.new(7, "bravo", "corsa", false)
		player.play(8)
		money.append(player.run.money)
	assert_int(money[0]).is_equal(money[1])


func test_who_buys_lives_on_shopping() -> void:
	var player := Player.new(2, "tipico", "tipico", true)
	player.play(30)
	assert_bool(player.milestones.has("compra")).is_true()
	var stolen := player.run.stats.packs_stolen
	var bought := player.run.stats.packs_bought
	player.play(40)
	# Ruba ancora solo se resta al verde.
	assert_int(player.run.stats.packs_bought - bought).is_greater(
			player.run.stats.packs_stolen - stolen)
