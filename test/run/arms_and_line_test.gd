extends GdUnitTestSuite
## Bracci meccanici, linea di spacchettamento automatica e Overclock (SPEC §6.5, §9.6): 25, 40 e
## 60 bustine al minuto per braccio, ~290 per linea su 3 nastri express, +10% a livello; e il
## capannone che con un buon layout apre ~14.000 bustine al giorno (§6.1). I nastri di prova
## finiscono in un Nastro al veicolo con l'Astronave, che non si riempie.

const MINUTE := 60 * TickClock.TICKS_PER_SECOND


func _run(packs := 0) -> Run:
	var run := Run.new_game(7171)
	run.backroom_level = 6
	run.upgrades[Upgrades.VEHICLE_ID] = Vehicle.LAST_TIER
	run.fleet.set_tier(Vehicle.LAST_TIER)
	_fill_deposit(run, packs)
	return run


func _fill_deposit(run: Run, packs: int) -> void:
	for i in packs:
		run.deposit.append(Pack.new(CardSets.base_set(), i))


func _ticks(run: Run, count: int) -> void:
	for i in count:
		run.advance_tick()


## Le bustine aperte finora, contate dalle carte: sul veicolo, sui nastri e nei macchinari.
func _opened(run: Run) -> float:
	var cards := run.vehicle.cards.size()
	for piece in run.layout.pieces:
		for goods in piece.goods:
			if not goods.is_pack():
				cards += 1
	return float(cards) / Pack.CARD_COUNT


## Baia → nastro → braccio → due nastri express → Nastro al veicolo, dalla colonna `x`.
func _arm_lane(run: Run, x: int) -> BackroomLayout.Piece:
	run.layout.add("loading_bay", Vector2i(x, 1), 0)
	run.layout.add("belt", Vector2i(x, 3), 0)
	var arm := run.layout.add("robot_arm", Vector2i(x, 4), 0)
	for z in [6, 7]:
		run.layout.add("express_belt", Vector2i(x, z), 0)
	run.layout.add("vehicle_belt", Vector2i(x, 8), 0)
	return arm


## Una linea in (x, 1) con le sue 3 file di nastri `belt` fino a 3 Nastri al veicolo.
func _line_lane(run: Run, x: int, belt := "express_belt") -> BackroomLayout.Piece:
	var line := run.layout.add("unpacking_line", Vector2i(x, 1), 0)
	for lane in 3:
		for z in [6, 7]:
			run.layout.add(belt, Vector2i(x + lane, z), 0)
		run.layout.add("vehicle_belt", Vector2i(x + lane, 8), 0)
	return line


## Quante bustine al minuto apre `run`, misurate su un minuto a regime.
func _per_minute(run: Run) -> float:
	_ticks(run, 100)
	var before := _opened(run)
	_ticks(run, MINUTE)
	return _opened(run) - before


func test_arms_open_25_40_and_60_packs_a_minute() -> void:
	for tier in 3:
		var run := _run(200)
		run.upgrades[Upgrades.ARM_SPEED_ID] = tier
		_arm_lane(run, 2)
		assert_float(_per_minute(run)).override_failure_message("Mk%d" % (tier + 1)) \
				.is_equal_approx([25, 40, 60][tier], 1.0)


func test_a_line_on_three_express_belts_opens_about_290_packs_a_minute() -> void:
	var run := _run(500)
	_line_lane(run, 2)
	assert_float(_per_minute(run)).is_between(284.0, 292.0)


func test_slower_belts_hold_the_line_back() -> void:
	var run := _run(500)
	_line_lane(run, 2, "belt")
	# 3 nastri da 2 oggetti/s: 6 carte/s, 72 bustine al minuto.
	assert_float(_per_minute(run)).is_equal_approx(72.0, 2.0)


func test_overclock_adds_ten_percent_a_level() -> void:
	assert_int(BackroomSim.arm_rate(0, 1)).is_equal(275)
	assert_int(BackroomSim.line_rate(2)).is_equal(3600)
	var run := _run(200)
	run.upgrades[Upgrades.OVERCLOCK_ID] = 1
	_arm_lane(run, 2)
	# 27,5 al minuto: non è un numero intero di tick a bustina, ma il ritmo è esatto lo stesso.
	assert_float(_per_minute(run)).is_equal_approx(27.5, 1.0)


func test_every_card_comes_out_once_and_in_the_line_nothing_is_lost() -> void:
	var run := _run(23)
	var expected: Array[Card] = []
	for pack in run.deposit:
		expected.append_array(pack.cards)
	_line_lane(run, 2)
	_ticks(run, 200)
	assert_array(run.deposit).is_empty()
	assert_array(run.vehicle.cards).contains_exactly_in_any_order(expected)


func test_without_a_way_out_arm_and_line_stop() -> void:
	var run := _run(100)
	var line := run.layout.add("unpacking_line", Vector2i(2, 1), 0)
	_ticks(run, 300)
	assert_bool(BackroomSim.holds_valid(line)).is_true()
	var taken := 100 - run.deposit.size()
	_ticks(run, 300)
	assert_int(100 - run.deposit.size()).is_equal(taken)
	assert_int(taken).is_less_equal(BackroomSim.LINE_STATIONS + 3)


func test_an_arm_takes_packs_only_from_behind() -> void:
	var run := _run()
	var arm := run.layout.add("robot_arm", Vector2i(2, 4), 0)
	var side := run.layout.add("belt", Vector2i(1, 4), 1)
	side.goods.append(Goods.of_pack(Pack.new(CardSets.base_set(), 1)))
	_ticks(run, 60)
	assert_array(arm.goods).is_empty()
	assert_int(side.goods.size()).is_equal(1)


func test_dismantling_a_working_line_loses_nothing() -> void:
	var run := _run(40)
	run.layout.add("unpacking_line", Vector2i(2, 1), 0)
	_ticks(run, 50)
	run.close_shops()
	run.arrive_home()
	assert_str(run.dismantle(Vector2i(3, 3))).is_equal("unpacking_line")
	assert_int(run.deposit.size() * Pack.CARD_COUNT + run.tray.size()).is_equal(40 * Pack.CARD_COUNT)


func test_arm_and_line_go_on_the_same_after_a_save() -> void:
	var run := _run(300)
	run.upgrades[Upgrades.ARM_SPEED_ID] = 2
	run.upgrades[Upgrades.OVERCLOCK_ID] = 1
	_arm_lane(run, 8)
	_line_lane(run, 2)
	_ticks(run, 137)
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(back).is_not_null()
	_ticks(run, 150)
	_ticks(back, 150)
	assert_str(JSON.stringify(back.layout.to_list())).is_equal(JSON.stringify(run.layout.to_list()))


## 4 linee e 5 bracci Mk3 (§6.1), tutti dentro il Capannone: la giornata al massimo di Sveglia
## presto dura 10 minuti.
func test_a_good_warehouse_opens_about_14000_packs_a_day() -> void:
	var run := _run(2200)
	run.upgrades[Upgrades.ARM_SPEED_ID] = 2
	for x in [-9, -6, -3, 0]:
		_line_lane(run, x)
	for x in [4, 6, 8, 10, 12]:
		_arm_lane(run, x)
	assert_bool(run.layout.is_valid(6)).is_true()
	assert_float(_per_minute(run) * 10.0).is_between(13_500.0, 15_000.0)


## Il capannone pieno di nastri carichi: qualche migliaio di oggetti e il tick resta una piccola
## parte dei suoi 100 ms (il limite è largo, per i computer lenti).
func test_thousands_of_goods_on_the_belts_stay_light() -> void:
	var run := _run()
	run.backroom_level = 10
	var card := Card.new(CardSets.base_set(), 0)
	var size := Backroom.cells(10)
	var goods_count := 0
	for x in range(-Backroom.STREET_SIDE_CELLS, size.x - Backroom.STREET_SIDE_CELLS):
		for z in range(1, size.y - 1):
			var belt := run.layout.add("express_belt", Vector2i(x, z), 0 if x % 2 == 0 else 2)
			for progress in [BackroomSim.CELL_STEPS, BackroomSim.SPACING]:
				var goods := Goods.of_card(card)
				goods.progress = progress
				belt.goods.append(goods)
				goods_count += 1
		# In fondo a ogni fila un Nastro al veicolo tiene tutto in movimento.
		run.layout.add("vehicle_belt", Vector2i(x, size.y - 1 if x % 2 == 0 else -1), 0)
	assert_int(goods_count).is_greater(2_000)
	_ticks(run, 2)
	var start := Time.get_ticks_usec()
	_ticks(run, 20)
	var each := (Time.get_ticks_usec() - start) / 20_000.0
	print("Tick con %d oggetti: %.2f ms" % [goods_count, each])
	assert_float(each).is_less(50.0)
