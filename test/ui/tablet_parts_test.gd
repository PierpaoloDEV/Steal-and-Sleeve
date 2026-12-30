extends GdUnitTestSuite
## Le schede I miei pezzi e Ferramenta del tablet (SPEC §9.0, §6.1, §6.3): i pezzi divisi per
## livello col prossimo sotto il lucchetto, un clic prende in mano; la Ferramenta compra ×1 e
## ×10 i nastri, rivende a metà prezzo ed è grigia lontano dal bancone senza Catalogo online.

var _tablet: Tablet


func before_test() -> void:
	TranslationServer.set_locale("it")
	_tablet = auto_free(Tablet.new())
	add_child(_tablet)
	_tablet.set_process(false)


func _evening(money := 0, level := 2) -> Run:
	var run := Run.new_game(65)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.money = money
	run.backroom_level = level
	return run


func test_my_parts_lists_the_open_levels_and_the_next_one_locked() -> void:
	var run := _evening()
	run.parts["belt"] = 4
	_tablet.open(run, Tablet.Tab.PARTS)
	assert_int(_tablet.tab).is_equal(Tablet.Tab.PARTS)
	assert_bool(_tablet.shows_part("belt")).is_true()
	assert_bool(_tablet.shows_part("card_box")).is_true()
	assert_bool(_tablet.shows_part("splitter")).is_false()
	assert_bool(_tablet.shows("jacket")).is_false()


func test_picking_a_part_closes_the_tablet() -> void:
	var run := _evening()
	run.parts["belt"] = 1
	var picked := []
	_tablet.part_picked.connect(func(id: String) -> void: picked.append(id))
	_tablet.open(run, Tablet.Tab.PARTS)
	assert_bool(_tablet.pick("card_box")).is_false()
	assert_bool(_tablet.pick("belt")).is_true()
	assert_array(picked).is_equal(["belt"])
	assert_bool(_tablet.visible).is_false()


func test_at_the_counter_belts_come_by_one_or_ten() -> void:
	var run := _evening(100_00)
	var changed := [0]
	_tablet.parts_changed.connect(func() -> void: changed[0] += 1)
	_tablet.open(run, Tablet.Tab.HARDWARE, true)
	assert_str(_tablet.hardware_notice()).is_empty()
	assert_bool(_tablet.can_press_machine("belt", 1)).is_true()
	assert_bool(_tablet.can_press_machine("belt", 10)).is_true()
	assert_bool(_tablet.can_press_machine("card_box", 10)).is_false()
	assert_bool(_tablet.buy_machine("belt", 10)).is_true()
	assert_int(run.part_count("belt")).is_equal(10)
	assert_int(run.money).is_equal(80_00)
	assert_object(_tablet.stamp_on("belt")).is_not_null()
	assert_int(changed[0]).is_equal(1)


func test_selling_is_at_half_price() -> void:
	var run := _evening(30_00)
	_tablet.open(run, Tablet.Tab.HARDWARE, true)
	assert_bool(_tablet.can_sell("loading_bay")).is_false()
	_tablet.buy_machine("loading_bay")
	_tablet._refresh()
	assert_bool(_tablet.can_sell("loading_bay")).is_true()
	assert_bool(_tablet.sell_machine("loading_bay")).is_true()
	assert_int(run.money).is_equal(15_00)


## La scrivania arriva con lo sbustatore (§6.5): si vede tra i pezzi, mai alla Ferramenta.
func test_the_desk_is_among_the_parts_but_not_in_the_store() -> void:
	var run := _evening(1_000_00)
	run.parts[BackroomSim.DESK_ID] = 1
	_tablet.open(run, Tablet.Tab.HARDWARE, true)
	assert_bool(_tablet.shows("loading_bay")).is_true()
	assert_bool(_tablet.shows(BackroomSim.DESK_ID)).is_false()
	assert_bool(_tablet.can_press_machine(BackroomSim.DESK_ID)).is_false()
	assert_bool(_tablet.can_sell(BackroomSim.DESK_ID)).is_false()
	_tablet.close()
	_tablet.open(run, Tablet.Tab.PARTS)
	assert_bool(_tablet.shows_part(BackroomSim.DESK_ID)).is_true()


func test_away_from_the_counter_it_needs_the_online_catalog() -> void:
	var run := _evening(100_00)
	_tablet.open(run, Tablet.Tab.HARDWARE)
	assert_str(_tablet.hardware_notice()).is_equal("TABLET_HARDWARE_NEEDS_CATALOG")
	assert_bool(_tablet.can_press_machine("belt")).is_false()
	assert_bool(_tablet.buy_machine("belt")).is_false()
	_tablet.close()
	run.upgrades[Upgrades.ONLINE_CATALOG_ID] = 1
	_tablet.open(run, Tablet.Tab.HARDWARE)
	assert_str(_tablet.hardware_notice()).is_empty()
	assert_bool(_tablet.can_press_machine("belt")).is_true()


func test_closing_forgets_the_counter() -> void:
	var run := _evening(100_00)
	_tablet.open(run, Tablet.Tab.HARDWARE, true)
	_tablet.close()
	_tablet.open(run)
	assert_int(_tablet.tab).is_equal(Tablet.Tab.HARDWARE)
	assert_bool(_tablet.at_counter).is_false()
	assert_bool(_tablet.can_press_machine("belt")).is_false()
