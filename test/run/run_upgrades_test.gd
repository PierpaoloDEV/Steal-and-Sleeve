extends GdUnitTestSuite
## Comprare potenziamenti ed espandere il retrobottega (SPEC §9.0): di giorno si guarda
## soltanto, la sera si compra ovunque; il retrobottega apre i gruppi; la scheda mostra solo il
## gruppo del prossimo retrobottega e niente dopo. Tutto torna uguale dal salvataggio.

const Section := UpgradeBoard.Section
const Tick := UpgradeBoard.Tick


func _evening(money := 0) -> Run:
	var run := Run.new_game(61)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.money = money
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func _ids(rows: Array[UpgradeBoard.Row], section: Section) -> Array:
	return rows.filter(func(r: UpgradeBoard.Row) -> bool: return r.section == section) \
			.map(func(r: UpgradeBoard.Row) -> String: return r.data.id)


func test_a_new_game_starts_in_the_small_room_with_nothing() -> void:
	var run := Run.new_game(1)
	assert_int(run.backroom_level).is_equal(1)
	assert_dict(run.upgrades).is_empty()
	assert_int(run.upgrade_level("jacket")).is_equal(0)


func test_buying_takes_the_money_and_raises_the_level() -> void:
	var run := _evening(100_00)
	assert_bool(run.buy_upgrade("jacket")).is_true()
	assert_int(run.money).is_equal(65_00)
	assert_int(run.upgrade_level("jacket")).is_equal(1)
	# Il livello 2 della giacca arriva col retrobottega 2.
	assert_bool(run.upgrade_open("jacket")).is_false()
	assert_bool(run.buy_upgrade("jacket")).is_false()
	assert_int(run.money).is_equal(65_00)


func test_by_day_you_only_look() -> void:
	var run := Run.new_game(1)
	run.money = 1_000_00
	assert_bool(run.upgrade_open("jacket")).is_true()
	assert_bool(run.can_buy_upgrade("jacket")).is_false()
	assert_bool(run.buy_upgrade("jacket")).is_false()
	assert_bool(run.can_expand()).is_false()
	assert_int(run.money).is_equal(1_000_00)


func test_without_the_money_nothing_is_bought() -> void:
	var run := _evening(34_00)
	assert_bool(run.buy_upgrade("jacket")).is_false()
	assert_int(run.money).is_equal(34_00)
	assert_int(run.upgrade_level("jacket")).is_equal(0)


func test_locked_groups_and_missing_requirements_cannot_be_bought() -> void:
	var run := _evening(100_000_00)
	assert_bool(run.buy_upgrade("silent_shoes")).is_false()
	run.backroom_level = 3
	assert_bool(run.buy_upgrade("vacuum_range")).is_false()
	assert_bool(run.buy_upgrade("vacuum")).is_true()
	assert_bool(run.buy_upgrade("vacuum_range")).is_true()
	assert_bool(run.buy_upgrade("no_such_upgrade")).is_false()


func test_magician_hands_drive_the_bench() -> void:
	var run := _evening(10_000_00)
	run.backroom_level = 3
	assert_bool(run.buy_upgrade("sleight")).is_true()
	assert_int(run.sleight_level).is_equal(1)
	assert_bool(run.buy_upgrade("sleight")).is_true()
	assert_int(run.sleight_level).is_equal(2)


func test_expanding_needs_only_the_money_and_brings_news() -> void:
	var run := _evening(99_00)
	assert_bool(run.expand_backroom()).is_false()
	run.money = 150_00
	assert_bool(run.expand_backroom()).is_true()
	assert_int(run.backroom_level).is_equal(2)
	assert_int(run.money).is_equal(50_00)
	assert_int(run.news_level).is_equal(2)
	run.see_news()
	assert_int(run.news_level).is_equal(0)


func test_only_the_next_group_shows_with_names_and_nothing_after() -> void:
	var run := _evening(0)
	var rows := UpgradeBoard.rows(run)
	var next := _ids(rows, Section.NEXT)
	assert_array(next).contains(["silent_shoes", "duffel_bag", "sleight", "vehicle"])
	for id in next:
		assert_int(Upgrades.find(id).first_backroom()).is_equal(2)
	var shown := rows.map(func(r: UpgradeBoard.Row) -> String: return r.data.id)
	assert_array(shown).not_contains(["vacuum", "grenade", "thief"])


func test_the_list_goes_from_the_cheapest() -> void:
	var run := _evening(48_00)
	var rows := UpgradeBoard.rows(run)
	assert_array(_ids(rows, Section.AFFORD)).is_equal(["jacket", "quick_hands"])
	assert_array(_ids(rows, Section.SAVING)).is_equal(["shoes", "magnet_gloves"])
	var sections := rows.map(func(r: UpgradeBoard.Row) -> int: return r.section)
	var sorted := sections.duplicate()
	sorted.sort()
	assert_array(sections).is_equal(sorted)


func test_news_of_an_expansion_and_new_levels() -> void:
	var run := _evening(200_00)
	run.buy_upgrade("jacket")
	run.expand_backroom()
	var rows := UpgradeBoard.rows(run)
	var news := _ids(rows, Section.NEW)
	assert_array(news).contains(["silent_shoes", "sleight"])
	assert_array(news).not_contains(["jacket"])
	var jacket: UpgradeBoard.Row = rows.filter(func(r: UpgradeBoard.Row) -> bool:
		return r.data.id == "jacket")[0]
	assert_bool(jacket.is_new_level).is_true()
	run.see_news()
	rows = UpgradeBoard.rows(run)
	assert_array(_ids(rows, Section.NEW)).is_empty()
	jacket = rows.filter(func(r: UpgradeBoard.Row) -> bool: return r.data.id == "jacket")[0]
	assert_bool(jacket.is_new_level).is_false()


func test_maxed_rows_say_how_they_go_on() -> void:
	var run := _evening(1_000_00)
	run.buy_upgrade("jacket")
	var jacket := UpgradeBoard.row_for(run, Upgrades.find("jacket"))
	assert_int(jacket.section).is_equal(Section.MAXED)
	assert_int(jacket.continues_with).is_equal(2)
	assert_array(jacket.ticks).is_equal([Tick.BOUGHT, Tick.NEXT, Tick.NEXT])
	run.backroom_level = 2
	run.buy_upgrade("silent_shoes")
	assert_int(UpgradeBoard.row_for(run, Upgrades.find("silent_shoes")).continues_with).is_equal(-1)
	run.buy_upgrade("magnet_gloves")
	run.buy_upgrade("magnet_gloves")
	# I guanti da 8 m arrivano col 4: non col prossimo retrobottega, quindi "per ora".
	assert_int(UpgradeBoard.row_for(run, Upgrades.find("magnet_gloves")).continues_with).is_equal(0)


## Ciò che potenzia un macchinario si vede solo se il macchinario c'è; l'Overclock vuole bracci
## o linee, uno dei due basta.
func test_machine_upgrades_show_once_you_own_the_machine() -> void:
	var run := _evening(100_000_000_00)
	run.backroom_level = 7
	for case in [["duplicator", "duplicator_chance"], ["robot_arm", "robot_arm_speed"],
			["robot_arm", "overclock"], ["unpacking_line", "overclock"]]:
		run.parts.clear()
		assert_object(UpgradeBoard.row_for(run, Upgrades.find(case[1]))).is_null()
		assert_bool(run.can_buy_upgrade(case[1])).is_false()
		run.parts[case[0]] = 1
		var row := UpgradeBoard.row_for(run, Upgrades.find(case[1]))
		assert_object(row).override_failure_message(str(case)).is_not_null()
		assert_int(row.section).is_equal(Section.AFFORD)
		assert_bool(run.can_buy_upgrade(case[1])).is_true()


func test_filters_keep_one_category() -> void:
	var run := _evening(0)
	run.backroom_level = 3
	for row in UpgradeBoard.rows(run, UpgradeData.Category.GANG):
		assert_int(row.data.category).is_equal(UpgradeData.Category.GANG)
	assert_int(UpgradeBoard.rows(run, UpgradeData.Category.GANG).size()).is_greater(0)


func test_upgrades_and_backroom_come_back_from_the_save() -> void:
	var run := _evening(100_000_00)
	run.expand_backroom()
	run.buy_upgrade("jacket")
	run.buy_upgrade("sleight")
	var back := _through_json(run)
	assert_object(back).is_not_null()
	assert_int(back.backroom_level).is_equal(2)
	assert_int(back.news_level).is_equal(2)
	assert_int(back.upgrade_level("jacket")).is_equal(1)
	assert_int(back.sleight_level).is_equal(1)


func test_old_saves_start_in_the_small_room() -> void:
	var data := Run.new_game(3).to_dict()
	data.erase("backroom_level")
	data.erase("upgrades")
	data.erase("news_level")
	data["sleight_level"] = 2
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(data)))
	assert_int(back.backroom_level).is_equal(1)
	assert_int(back.upgrade_level("sleight")).is_equal(2)


func test_damaged_upgrades_give_no_run() -> void:
	for broken: Dictionary in [{"backroom_level": 0}, {"backroom_level": 99},
			{"upgrades": {"jacket": 99}}, {"upgrades": {"nope": 1}}, {"upgrades": [1]},
			{"news_level": 4}]:
		var data := Run.new_game(3).to_dict()
		data.merge(broken, true)
		var back := Run.from_dict(JSON.parse_string(JSON.stringify(data)))
		assert_object(back).override_failure_message(str(broken)).is_null()
