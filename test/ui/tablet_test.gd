extends GdUnitTestSuite
## Il tablet con la scheda Potenziamenti (SPEC §9.0): di giorno si guarda soltanto e i prezzi
## non si premono; la sera si compra, col timbro "COMPRATO"; si vede solo il gruppo del
## prossimo retrobottega; chiuderlo di sera mette via le novità. Nella città Tab lo tira fuori
## e comprare salva.

var _tablet: Tablet


func before_test() -> void:
	TranslationServer.set_locale("it")
	_tablet = auto_free(Tablet.new())
	add_child(_tablet)
	_tablet.set_process(false)


func _evening(money := 0) -> Run:
	var run := Run.new_game(61)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.money = money
	return run


func test_by_day_prices_cannot_be_pressed() -> void:
	var run := Run.new_game(61)
	run.money = 1_000_00
	_tablet.open(run)
	assert_str(_tablet.day_notice()).is_equal("Di giorno si guarda soltanto: si compra la sera")
	assert_bool(_tablet.shows("jacket")).is_true()
	assert_bool(_tablet.can_press("jacket")).is_false()
	assert_bool(_tablet.buy("jacket")).is_false()
	assert_int(run.money).is_equal(1_000_00)


func test_in_the_evening_buying_stamps_bought() -> void:
	var run := _evening(100_00)
	var bought := []
	_tablet.bought.connect(func(id: String, level: int) -> void: bought.append([id, level]))
	_tablet.open(run)
	assert_str(_tablet.day_notice()).is_empty()
	assert_bool(_tablet.can_press("jacket")).is_true()
	assert_bool(_tablet.can_press("magnet_gloves")).is_false()
	assert_bool(_tablet.buy("jacket")).is_true()
	assert_int(run.money).is_equal(65_00)
	assert_array(bought).is_equal([["jacket", 1]])
	assert_object(_tablet.stamp_on("jacket")).is_not_null()
	assert_str(_tablet.stamp_on("jacket").text).is_equal("TABLET_BOUGHT")


func test_only_the_next_group_is_shown() -> void:
	_tablet.open(_evening(0))
	assert_bool(_tablet.shows("silent_shoes")).is_true()
	assert_bool(_tablet.can_press("silent_shoes")).is_false()
	assert_bool(_tablet.shows("vacuum")).is_false()
	assert_bool(_tablet.shows("grenade")).is_false()


func test_filters_keep_their_category() -> void:
	_tablet.open(_evening(0))
	_tablet.set_category(UpgradeData.Category.GADGET)
	assert_bool(_tablet.shows("magnet_gloves")).is_true()
	assert_bool(_tablet.shows("jacket")).is_false()
	_tablet.set_category(-1)
	assert_bool(_tablet.shows("jacket")).is_true()


func test_closing_in_the_evening_puts_news_away() -> void:
	var run := _evening(100_00)
	_tablet.open(run)
	assert_bool(_tablet.expand()).is_true()
	assert_int(run.news_level).is_equal(2)
	_tablet.close()
	assert_int(run.news_level).is_equal(0)


func test_big_sums_are_short() -> void:
	assert_str(Tablet.compact_money(Run.VILLA_PRICE)).is_equal("60 M €")
	assert_str(Tablet.compact_money(1_500_000_00)).is_equal("1,5 M €")
	assert_str(Tablet.compact_money(15_000_00)).is_equal("15.000 €")


func test_closing_by_day_keeps_the_news() -> void:
	var run := Run.new_game(61)
	run.news_level = 1
	_tablet.open(run)
	_tablet.close()
	assert_int(run.news_level).is_equal(1)


func test_tab_in_the_city_opens_it_and_buying_saves() -> void:
	var run := _evening(100_00)
	Game.start(run)
	var runner := scene_runner("res://scenes/city/city.tscn")
	var city := runner.scene() as City
	var player := runner.find_child("Player") as Player
	await get_tree().physics_frame
	runner.simulate_action_pressed("tablet")
	await get_tree().process_frame
	assert_bool(city.tablet.visible).is_true()
	assert_bool(player.cursor_free).is_true()
	# Salva in una cartella dei test, mai nelle partite vere.
	var old_files := SaveSystem.files
	var files := SaveFiles.new("user://test_saves/")
	SaveSystem.files = files
	SaveSystem.slot = 3
	city.tablet.buy("jacket")
	var saved := files.read(3)
	SaveSystem.slot = 0
	files.erase(3)
	SaveSystem.files = old_files
	assert_bool(saved.is_empty()).is_false()
	assert_int((saved.run as Run).upgrade_level("jacket")).is_equal(1)
	city.tablet.close()
	assert_bool(player.cursor_free).is_false()
	Game.run = null


func test_coins_say_how_many_you_have_and_never_max_out() -> void:
	var run := _evening(100_00)
	run.backroom_level = 2
	var bought := []
	_tablet.bought.connect(func(id: String, level: int) -> void: bought.append([id, level]))
	_tablet.open(run)
	assert_bool(_tablet.shows("coin")).is_true()
	assert_bool(_tablet.buy("coin")).is_true()
	assert_bool(_tablet.buy("coin")).is_true()
	assert_array(bought).is_equal([["coin", 1], ["coin", 2]])
	assert_int(run.money).is_equal(80_00)
	_tablet._refresh()
	var row := _tablet._rows_by_id["coin"] as Control
	var texts := row.find_children("*", "Label", true, false) \
			.map(func(l: Label) -> String: return l.text)
	assert_bool(texts.any(func(t: String) -> bool: return t.contains("ne hai 2"))).is_true()
	assert_bool(_tablet.can_press("coin")).is_true()
