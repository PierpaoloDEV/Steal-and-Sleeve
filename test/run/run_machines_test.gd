extends GdUnitTestSuite
## La Ferramenta e il retrobottega da costruire nel Run (SPEC §6.1, §6.3): si compra di sera al
## bancone o col Catalogo online, i pezzi finiscono subito nei Pezzi da montare, si rivende a
## metà prezzo; si piazza, si ruota e si smonta solo di sera dalla Stanza in su, e tutto si
## salva.


func _evening(money := 0, level := 2) -> Run:
	var run := Run.new_game(65)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.money = money
	run.backroom_level = level
	return run


func _round_trip(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func test_by_day_the_hardware_store_does_not_sell() -> void:
	var run := Run.new_game(65)
	run.money = 100_00
	run.backroom_level = 2
	assert_bool(run.hardware_open(true)).is_false()
	assert_bool(run.buy_machine("belt", 1, true)).is_false()
	assert_int(run.money).is_equal(100_00)


func test_at_the_counter_parts_go_straight_to_the_list() -> void:
	var run := _evening(100_00)
	assert_bool(run.hardware_open(false)).is_false()
	assert_bool(run.buy_machine("belt", 10, false)).is_false()
	assert_bool(run.buy_machine("belt", 10, true)).is_true()
	assert_int(run.part_count("belt")).is_equal(10)
	assert_int(run.money).is_equal(80_00)
	# Uno del prossimo retrobottega non si compra ancora.
	assert_bool(run.buy_machine("splitter", 1, true)).is_false()


func test_the_online_catalog_sells_from_anywhere() -> void:
	var run := _evening(100_00)
	run.upgrades[Upgrades.ONLINE_CATALOG_ID] = 1
	assert_bool(run.hardware_open(false)).is_true()
	assert_bool(run.buy_machine("card_box", 1, false)).is_true()


func test_selling_gives_back_half() -> void:
	var run := _evening(30_00)
	run.buy_machine("loading_bay", 1, true)
	assert_int(run.money).is_equal(0)
	assert_bool(run.sell_machine("loading_bay", true)).is_true()
	assert_int(run.money).is_equal(15_00)
	assert_int(run.part_count("loading_bay")).is_equal(0)
	assert_bool(run.sell_machine("loading_bay", true)).is_false()


## Un acquisto solo (§6.5): lo sbustatore arriva con la scrivania, e montata lui ci lavora.
func test_an_unpacker_comes_with_his_desk_and_works_once_it_is_placed() -> void:
	var run := _evening(230_00)
	for count: int in [1, 2]:
		assert_bool(run.buy_upgrade(Upgrades.UNPACKER_ID)).is_true()
		assert_int(run.part_count(BackroomSim.DESK_ID)).is_equal(count)
	assert_int(run.money).is_equal(0)
	var desk := run.place_part(BackroomSim.DESK_ID, Vector2i(-3, 2), 1)
	assert_int(run.desk_state(desk)).is_equal(BackroomSim.DeskState.SLEEPING)
	desk.goods.append(Goods.of_pack(Pack.new(CardSets.base_set(), 7)))
	assert_int(run.desk_state(desk)).is_equal(BackroomSim.DeskState.WORKING)


func test_the_hardware_store_does_not_deal_in_desks() -> void:
	var run := _evening(1_000_00)
	assert_bool(run.buy_machine(BackroomSim.DESK_ID, 1, true)).is_false()
	run.parts[BackroomSim.DESK_ID] = 1
	assert_bool(run.sell_machine(BackroomSim.DESK_ID, true)).is_false()
	assert_int(run.part_count(BackroomSim.DESK_ID)).is_equal(1)
	assert_int(run.money).is_equal(1_000_00)


## Un salvataggio di quando si compravano a parte: chi ha più sbustatori che scrivanie, montate o no,
## riceve quelle che mancano. Rileggerlo di nuovo non ne dà altre.
func test_old_saves_get_the_missing_desks() -> void:
	var run := _evening(77_00)
	run.upgrades[Upgrades.UNPACKER_ID] = 4
	run.parts[BackroomSim.DESK_ID] = 1
	run.layout.add(BackroomSim.DESK_ID, Vector2i(-3, 2), 1)
	var back := _round_trip(_round_trip(run))
	assert_int(back.part_count(BackroomSim.DESK_ID)).is_equal(3)
	assert_int(back.layout.pieces.size()).is_equal(1)
	assert_int(back.upgrade_level(Upgrades.UNPACKER_ID)).is_equal(4)
	assert_int(back.money).is_equal(77_00)


## Le scrivanie in più restano, e servono ai prossimi sbustatori.
func test_spare_desks_of_old_saves_wait_for_the_next_unpackers() -> void:
	var run := _evening(230_00)
	run.parts[BackroomSim.DESK_ID] = 1
	var back := _round_trip(run)
	assert_int(back.part_count(BackroomSim.DESK_ID)).is_equal(1)
	back.buy_upgrade(Upgrades.UNPACKER_ID)
	assert_int(back.part_count(BackroomSim.DESK_ID)).is_equal(1)
	back.buy_upgrade(Upgrades.UNPACKER_ID)
	assert_int(back.part_count(BackroomSim.DESK_ID)).is_equal(2)


func test_placing_takes_a_part_and_dismantling_gives_it_back() -> void:
	var run := _evening(100_00)
	run.buy_machine("card_box", 1, true)
	assert_object(run.place_part("card_box", Vector2i(0, 0), 0)).is_null()
	var piece := run.place_part("card_box", Vector2i(2, 2), 0)
	assert_object(piece).is_not_null()
	assert_int(run.part_count("card_box")).is_equal(0)
	assert_object(run.place_part("card_box", Vector2i(2, 3), 0)).is_null()
	assert_str(run.dismantle(Vector2i(2, 2))).is_equal("card_box")
	assert_int(run.part_count("card_box")).is_equal(1)
	assert_int(run.layout.pieces.size()).is_equal(0)


func test_you_build_only_in_the_evening_from_the_stanza() -> void:
	var run := _evening(100_00, 1)
	run.parts["belt"] = 1
	assert_bool(run.can_build()).is_false()
	assert_object(run.place_part("belt", Vector2i(0, 1), 0)).is_null()
	run.backroom_level = 2
	assert_object(run.place_part("belt", Vector2i(0, 1), 0)).is_not_null()
	run.open_shop()
	assert_bool(run.rotate_part(Vector2i(0, 1))).is_false()
	assert_str(run.dismantle(Vector2i(0, 1))).is_empty()


func test_rotating_a_piece_that_does_not_fit_leaves_it() -> void:
	var run := _evening(100_00)
	run.parts["loading_bay"] = 1
	# Contro il muro destro: girata di traverso uscirebbe dalla stanza.
	var piece := run.place_part("loading_bay", Vector2i(2, 2), 0)
	assert_bool(run.rotate_part(Vector2i(2, 2))).is_false()
	assert_int(piece.turns).is_equal(0)
	assert_bool(run.rotate_part(Vector2i(2, 3))).is_false()


func test_parts_and_layout_are_saved() -> void:
	var run := _evening(200_00)
	run.buy_machine("belt", 10, true)
	run.parts["unpacker_desk"] = 1
	run.place_part("unpacker_desk", Vector2i(-3, 2), 1)
	run.place_part("belt", Vector2i(0, 2), 3)
	var back := _round_trip(run)
	assert_object(back).is_not_null()
	assert_int(back.part_count("belt")).is_equal(9)
	assert_int(back.part_count("unpacker_desk")).is_equal(0)
	assert_array(back.layout.to_list()).is_equal(run.layout.to_list())


## Le stanze dal livello 4 (§6.1): dimensioni, e i pezzi piazzati restano dove sono a ogni
## espansione, anche oltre il Capannone.
func test_placed_machines_stay_put_through_every_expansion() -> void:
	var sizes := {4: Vector2i(14, 11), 5: Vector2i(20, 15), 6: Vector2i(24, 19), 7: Vector2i(28, 23),
			8: Vector2i(32, 27)}
	var run := _evening(0, 3)
	run.layout.add("unpacker_desk", Vector2i(-5, 6), 1)
	run.layout.add("belt", Vector2i(4, 7), 0)
	run.layout.add("belt", Vector2i(-2, 7), 0)
	var before := run.layout.to_list()
	for level: int in sizes:
		run.money = run.expansion_price()
		assert_bool(run.expand_backroom()).is_true()
		assert_that(Backroom.cells(level)).is_equal(sizes[level])
		var inside := 0
		for x in range(-60, 60):
			for z in range(-2, 60):
				inside += int(Backroom.in_room(level, Vector2i(x, z)))
		assert_int(inside).is_equal(sizes[level].x * sizes[level].y)
		assert_array(run.layout.to_list()).is_equal(before)
		assert_bool(run.layout.is_valid(level)).is_true()
		assert_int(Backroom.fixed_cells(level).size()).is_equal(8)


## Un salvataggio di prima, con pezzi davanti alla porta del garage larga o oltre il confine del
## lotto: tornano nei Pezzi da montare con la merce salva, e gli altri restano.
func test_old_saves_get_back_the_pieces_that_no_longer_fit() -> void:
	var run := _evening(0, 5)
	run.layout.add("card_box", Vector2i(-2, 14), 0).goods.append(
			Goods.of_card(Card.new(CardSets.base_set(), 3)))
	run.layout.add("belt", Vector2i(-10, 5), 0)
	run.layout.add("belt", Vector2i(3, 3), 0)
	var back := _round_trip(run)
	assert_object(back).is_not_null()
	assert_int(back.layout.pieces.size()).is_equal(1)
	assert_int(back.part_count("card_box")).is_equal(1)
	assert_int(back.part_count("belt")).is_equal(1)
	assert_int(back.tray.size()).is_equal(1)


func test_a_broken_layout_spoils_the_save() -> void:
	var run := _evening(0)
	var data := run.to_dict()
	data["layout"] = [{"id": "card_box", "x": 0, "z": 0, "turns": 0}]
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
	data["layout"] = []
	data["parts"] = {"teleporter": 3}
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
