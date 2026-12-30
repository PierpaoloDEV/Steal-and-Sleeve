extends GdUnitTestSuite
## La simulazione a tick del retrobottega (SPEC §6.7): nastri da 2, 4 e 8 oggetti/s con 2 posti a
## cella, baia di carico, scrivania sbustatore e cassetta carte; deterministica, uguale di giorno
## e di sera e senza nessuna scena, e si salva a metà lavoro.

const BOX := Vector2i(0, 30)


func _run() -> Run:
	var run := Run.new_game(6666)
	run.backroom_level = 6
	return run


func _cards(count: int, salt := 0) -> Array[Card]:
	var out: Array[Card] = []
	var pack_seed := salt
	while out.size() < count:
		out.append_array(Pack.new(CardSets.base_set(), pack_seed).cards)
		pack_seed += 1
	return out.slice(0, count)


func _ticks(run: Run, count: int) -> void:
	for i in count:
		run.advance_tick()


## Una fila di `length` nastri `id` verso il fondo che finisce in una cassetta, già piena di carte.
func _full_line(run: Run, id: String, length: int) -> void:
	var cards := _cards(length * 2)
	for z in length:
		var belt := run.layout.add(id, Vector2i(0, BOX.y - length + z), 0)
		for progress in [BackroomSim.CELL_STEPS, BackroomSim.SPACING]:
			var goods := Goods.of_card(cards.pop_back())
			goods.progress = progress
			belt.goods.append(goods)
	run.layout.add("card_box", BOX, 0)


func _box(run: Run) -> BackroomLayout.Piece:
	return run.layout.piece_at(BOX)


func test_belts_carry_two_four_and_eight_things_a_second() -> void:
	for case in [["belt", 2], ["fast_belt", 4], ["express_belt", 8]]:
		var run := _run()
		_full_line(run, case[0], 25)
		_ticks(run, 5 * TickClock.TICKS_PER_SECOND)
		assert_int(_box(run).goods.size()).override_failure_message("%s: %d" % [case[0], _box(run).goods.size()]) \
				.is_between(case[1] * 5 - 1, case[1] * 5 + 1)


func test_a_full_card_box_stops_the_belt() -> void:
	var run := _run()
	_full_line(run, "belt", 2)
	for card in _cards(BackroomSim.CARD_BOX_SLOTS - 1, 99):
		_box(run).goods.append(Goods.of_card(card))
	_ticks(run, 50)
	assert_int(_box(run).goods.size()).is_equal(BackroomSim.CARD_BOX_SLOTS)
	var last := run.layout.piece_at(BOX - Vector2i(0, 1))
	assert_int(last.goods.size()).is_equal(2)
	assert_int(last.goods[0].progress).is_equal(BackroomSim.CELL_STEPS)
	# Svuotata la cassetta, il nastro riparte.
	run.bundle.clear()
	assert_int(run.take_card_box(BOX)).is_equal(BackroomSim.CARD_BOX_SLOTS)
	assert_int(run.bundle.size()).is_equal(BackroomSim.CARD_BOX_SLOTS)
	_ticks(run, 50)
	assert_int(_box(run).goods.size()).is_equal(3)


## Baia → 2 nastri → scrivania → nastro → cassetta (§6.6).
func _bay_to_box(run: Run) -> void:
	run.layout.add("loading_bay", Vector2i(0, 2), 0)
	run.layout.add("belt", Vector2i(0, 4), 0)
	run.layout.add("belt", Vector2i(0, 5), 0)
	run.layout.add("unpacker_desk", Vector2i(0, 6), 0)
	run.layout.add("belt", Vector2i(2, 6), 1)
	run.layout.add("card_box", Vector2i(3, 6), 0)


func _desk(run: Run) -> BackroomLayout.Piece:
	return run.layout.piece_at(Vector2i(0, 6))


func test_the_bay_the_desk_and_the_box_turn_packs_into_cards() -> void:
	var run := _run()
	run.upgrades[Upgrades.UNPACKER_ID] = 1
	_bay_to_box(run)
	var packs: Array[Pack] = [Pack.new(CardSets.base_set(), 1), Pack.new(CardSets.base_set(), 2)]
	run.deposit.assign(packs)
	assert_int(run.desk_state(_desk(run))).is_equal(BackroomSim.DeskState.SLEEPING)
	_ticks(run, 60)
	assert_array(run.deposit).is_empty()
	assert_int(run.desk_state(_desk(run))).is_equal(BackroomSim.DeskState.WORKING)
	# Mani nude: 4 bustine al minuto, 15 s l'una (§9.6).
	_ticks(run, 2 * 150 + 40)
	var box := run.layout.piece_at(Vector2i(3, 6))
	assert_int(box.goods.size()).is_equal(2 * Pack.CARD_COUNT)
	var expected: Array[Card] = packs[0].cards + packs[1].cards
	assert_array(box.goods.map(func(g: Goods) -> Card: return g.card)).contains_exactly(expected)
	assert_int(run.desk_state(_desk(run))).is_equal(BackroomSim.DeskState.SLEEPING)


func test_faster_unpackers_open_more_packs() -> void:
	var slow := _run()
	var fast := _run()
	# Macchinetta del caffè: 15 bustine al minuto invece di 4 (§9.6).
	fast.upgrades[Upgrades.UNPACKER_SPEED_ID] = 4
	for run in [slow, fast]:
		run.upgrades[Upgrades.UNPACKER_ID] = 1
		_bay_to_box(run)
		for i in 20:
			run.deposit.append(Pack.new(CardSets.base_set(), i))
		_ticks(run, 60 * TickClock.TICKS_PER_SECOND)
	var opened := func(run: Run) -> int:
		return run.layout.piece_at(Vector2i(3, 6)).goods.size() / Pack.CARD_COUNT
	assert_int(opened.call(slow)).is_between(3, 4)
	assert_int(opened.call(fast)).is_between(13, 15)


func test_without_an_unpacker_the_desk_waits_and_the_belt_fills_up() -> void:
	var run := _run()
	_bay_to_box(run)
	for i in 6:
		run.deposit.append(Pack.new(CardSets.base_set(), i))
	_ticks(run, 200)
	assert_int(run.desk_state(_desk(run))).is_equal(BackroomSim.DeskState.NO_WORKER)
	assert_array(_desk(run).goods).is_empty()
	# Due nastri da due posti e la bustina che aspetta nella baia: il resto resta nel Deposito.
	assert_int(run.layout.piece_at(Vector2i(0, 5)).goods.size()).is_equal(2)
	assert_int(run.layout.piece_at(Vector2i(0, 4)).goods.size()).is_equal(2)
	assert_int(run.deposit.size()).is_equal(1)


func test_a_desk_with_its_way_out_blocked_looks_around() -> void:
	var run := _run()
	run.upgrades[Upgrades.UNPACKER_ID] = 1
	run.layout.add("unpacker_desk", Vector2i(0, 6), 0)
	# Il nastro in uscita va contro il muro: si riempie e la scrivania non sa dove mettere le carte.
	run.layout.add("belt", Vector2i(2, 6), 1)
	_desk(run).goods.append(Goods.of_pack(Pack.new(CardSets.base_set(), 7)))
	_ticks(run, 200)
	assert_int(run.desk_state(_desk(run))).is_equal(BackroomSim.DeskState.BLOCKED)
	assert_int(_desk(run).goods.size()).is_equal(Pack.CARD_COUNT - 2)


## Una scrivania col suo sbustatore e senza nastri attorno.
func _lone_desk() -> Run:
	var run := _run()
	run.close_shops()
	run.arrive_home()
	run.bundle.clear()
	run.tray.clear()
	run.upgrades[Upgrades.UNPACKER_ID] = 1
	run.layout.add("unpacker_desk", Vector2i(0, 6), 0)
	return run


func test_a_desk_with_no_way_out_puts_the_cards_in_its_basket() -> void:
	var run := _lone_desk()
	# Un nastro che punta dentro porta bustine: non è un'uscita.
	run.layout.add("belt", Vector2i(0, 5), 0)
	var pack := Pack.new(CardSets.base_set(), 7)
	_desk(run).goods.append(Goods.of_pack(pack))
	_ticks(run, 200)
	assert_int(run.desk_state(_desk(run))).is_equal(BackroomSim.DeskState.SLEEPING)
	# Si salva con le sue carte.
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_int(_desk(loaded).basket.size()).is_equal(Pack.CARD_COUNT)
	assert_int(run.take_card_box(Vector2i(1, 7))).is_equal(Pack.CARD_COUNT)
	assert_array(run.bundle).contains_exactly(pack.cards)
	assert_int(run.take_card_box(Vector2i(1, 7))).is_equal(0)


func test_a_full_basket_stops_the_desk_until_it_is_emptied() -> void:
	var run := _lone_desk()
	for card in _cards(BackroomSim.BASKET_SLOTS - 1, 50):
		_desk(run).basket.append(Goods.of_card(card))
	_desk(run).goods.append(Goods.of_pack(Pack.new(CardSets.base_set(), 7)))
	_ticks(run, 200)
	assert_int(_desk(run).basket.size()).is_equal(BackroomSim.BASKET_SLOTS)
	assert_int(run.desk_state(_desk(run))).is_equal(BackroomSim.DeskState.BLOCKED)
	run.take_card_box(Vector2i(0, 6))
	_ticks(run, 10)
	assert_int(_desk(run).basket.size()).is_equal(Pack.CARD_COUNT - 1)


func test_with_a_belt_going_out_the_basket_is_left_alone() -> void:
	var run := _lone_desk()
	_desk(run).basket.append(Goods.of_card(_cards(1)[0]))
	run.layout.add("belt", Vector2i(2, 6), 1)
	run.layout.add("card_box", Vector2i(3, 6), 0)
	_desk(run).goods.append(Goods.of_pack(Pack.new(CardSets.base_set(), 7)))
	_ticks(run, 250)
	assert_int(run.layout.piece_at(Vector2i(3, 6)).goods.size()).is_equal(Pack.CARD_COUNT)
	assert_int(_desk(run).basket.size()).is_equal(1)
	# Smontandola le carte del cestino vanno nel vassoio.
	run.dismantle(Vector2i(0, 6))
	assert_int(run.tray.size()).is_equal(1)


func test_only_the_hired_unpackers_work_in_the_order_desks_were_placed() -> void:
	var run := _run()
	run.upgrades[Upgrades.UNPACKER_ID] = 1
	var first := run.layout.add("unpacker_desk", Vector2i(0, 6), 0)
	var second := run.layout.add("unpacker_desk", Vector2i(0, 8), 0)
	assert_int(run.desk_state(first)).is_equal(BackroomSim.DeskState.SLEEPING)
	assert_int(run.desk_state(second)).is_equal(BackroomSim.DeskState.NO_WORKER)


func test_machines_work_by_day_and_by_evening_without_any_scene() -> void:
	var run := _run()
	run.upgrades[Upgrades.UNPACKER_ID] = 1
	_bay_to_box(run)
	run.deposit.append(Pack.new(CardSets.base_set(), 3))
	assert_int(run.phase).is_equal(Run.Phase.DAY)
	_ticks(run, 250)
	assert_int(run.layout.piece_at(Vector2i(3, 6)).goods.size()).is_equal(Pack.CARD_COUNT)
	run.close_shops()
	run.arrive_home()
	run.deposit.append(Pack.new(CardSets.base_set(), 4))
	_ticks(run, 250)
	assert_int(run.layout.piece_at(Vector2i(3, 6)).goods.size()).is_equal(2 * Pack.CARD_COUNT)


func _busy_run() -> Run:
	var run := _run()
	run.upgrades[Upgrades.UNPACKER_ID] = 2
	# La seconda scrivania aspetta ancora di essere montata.
	run.parts[BackroomSim.DESK_ID] = 1
	run.upgrades[Upgrades.UNPACKER_SPEED_ID] = 2
	_bay_to_box(run)
	for i in 30:
		run.deposit.append(Pack.new(CardSets.base_set(), 1000 + i))
	return run


func test_same_inputs_give_the_same_result_even_through_a_save() -> void:
	var straight := _busy_run()
	_ticks(straight, 900)
	var saved := _busy_run()
	_ticks(saved, 437)
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(saved.to_dict())))
	assert_object(loaded).is_not_null()
	_ticks(loaded, 900 - 437)
	assert_str(JSON.stringify(loaded.to_dict())).is_equal(JSON.stringify(straight.to_dict()))
	# E qualcosa si è mosso davvero.
	assert_int(straight.layout.piece_at(Vector2i(3, 6)).goods.size()).is_greater(0)


func test_dismantling_gives_back_what_was_inside() -> void:
	var run := _run()
	run.close_shops()
	run.arrive_home()
	run.upgrades[Upgrades.UNPACKER_ID] = 1
	_bay_to_box(run)
	var pack := Pack.new(CardSets.base_set(), 5)
	run.layout.piece_at(Vector2i(0, 4)).goods.append(Goods.of_pack(pack))
	var card := _cards(1, 77)[0]
	run.layout.piece_at(Vector2i(3, 6)).goods.append(Goods.of_card(card))
	run.tray.clear()
	assert_str(run.dismantle(Vector2i(0, 4))).is_equal("belt")
	assert_bool(run.deposit.has(pack)).is_true()
	assert_str(run.dismantle(Vector2i(3, 6))).is_equal("card_box")
	assert_array(run.tray).contains_exactly([card])


func test_a_broken_load_is_refused() -> void:
	var run := _run()
	run.layout.add("belt", Vector2i(0, 4), 0)
	var dict := run.to_dict()
	var goods := Goods.of_card(_cards(1)[0])
	dict["layout"][0]["goods"] = [goods.to_dict(), goods.to_dict(), goods.to_dict()]
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(dict)))).is_null()
