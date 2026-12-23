extends GdUnitTestSuite
## I quattro fogli del cambio città (SPEC §9.8) e la cartina del viaggio.

var _sheet: CityChangeSheet
var _run: Run


func before_test() -> void:
	TranslationServer.set_locale("it")
	_sheet = auto_free(CityChangeSheet.new())
	add_child(_sheet)


func _open(city := 1, day := 54) -> void:
	_run = Run.new_game(5)
	_run.city = city
	_run._apply_city()
	_run.day = day
	_run.phase = Run.Phase.EVENING
	_run.close_report()
	_run.money = _run.villa_price()
	_run.buy_villa()
	assert_bool(_sheet.open(_run)).is_true()


func test_it_does_not_open_before_the_goal_is_yours() -> void:
	assert_bool(_sheet.open(Run.new_game(5))).is_false()
	assert_bool(_sheet.visible).is_false()


func test_the_first_sheet_prints_the_notoriety_like_the_receipt() -> void:
	_open(2, 54)
	assert_bool(_sheet.is_printing()).is_true()
	_sheet.next()
	assert_bool(_sheet.is_printing()).is_false()
	assert_int(_sheet.page).is_equal(CityChangeSheet.Page.NOTORIETY)
	assert_str(_sheet.shown_text()).contains("×1,5").contains("+20%") \
			.contains("comprato al giorno 54, entro il 60").contains("18").contains("×3,7")


func test_the_preview_tells_city_goal_difficulty_and_speed_limits() -> void:
	_open()
	_sheet.turn_to(CityChangeSheet.Page.PREVIEW)
	assert_str(_sheet.shown_text()).contains(CityNames.name_of(5, 2)).contains("Città di mare") \
			.contains("Yacht nel porto").contains(MoneyText.text(90_000_000 * 100)).contains("×1,5") \
			.contains("×0,85").contains("+40% entro il giorno 50").contains("+20% entro il giorno 60")
	assert_str(_sheet.shown_text()).not_contains("Difficoltà massima")


func test_the_top_difficulty_is_said_when_it_stops_growing() -> void:
	_open(4)
	_sheet.turn_to(CityChangeSheet.Page.PREVIEW)
	assert_str(_sheet.shown_text()).contains("Difficoltà massima: uguale alla città prima").contains("Isola privata")


func test_every_sheet_fits_on_its_paper() -> void:
	_open(5, 54)
	for code in ["it", "en", "es", "fr", "de", "pt_BR"]:
		TranslationServer.set_locale(code)
		for page: CityChangeSheet.Page in CityChangeSheet.Page.values():
			_sheet.turn_to(page)
			for i in 3:
				await get_tree().process_frame
			assert_vector((_sheet.find_child("Paper", true, false) as Control).size) \
					.override_failure_message("%s, foglio %d" % [code, page + 1]).is_equal(CityChangeSheet.PAPER_SIZE)
	TranslationServer.set_locale("it")


func test_bonuses_are_bought_and_taken_back() -> void:
	_open(1, 100)
	_sheet.turn_to(CityChangeSheet.Page.BONUSES)
	var card := _sheet.find_child("grandma_vacuum", true, false)
	var add := card.find_child("Add", true, false) as Button
	var remove := card.find_child("Remove", true, false) as Button
	assert_bool(remove.disabled).is_true()
	add.pressed.emit()
	assert_int(_sheet.change.points()).is_equal(7)
	assert_bool(add.disabled).is_true()
	remove.pressed.emit()
	assert_int(_sheet.change.points()).is_equal(12)
	# La Statua sta in fondo alla lista.
	var list := card.get_parent()
	assert_str(list.get_child(-1).name).is_equal("statue")
	# La scelta resta girando i fogli avanti e indietro.
	add.pressed.emit()
	_sheet.next()
	_sheet.back()
	assert_int(_sheet.change.level("grandma_vacuum")).is_equal(1)


func test_closing_from_any_sheet_changes_nothing() -> void:
	_open()
	var before := JSON.stringify(_run.to_dict())
	var closed: Array[int] = []
	_sheet.closed.connect(func() -> void: closed.append(1))
	for page: CityChangeSheet.Page in CityChangeSheet.Page.values():
		_sheet.open(_run)
		_sheet.change.add("lining")
		_sheet.turn_to(page)
		_sheet.close()
		assert_bool(_sheet.visible).is_false()
	assert_int(closed.size()).is_equal(4)
	_sheet.open(_run)
	# Indietro dal primo foglio chiude; riaprendo, le scelte di prima non ci sono più.
	assert_int(_sheet.change.level("lining")).is_equal(0)
	_sheet.back()
	assert_int(closed.size()).is_equal(5)
	assert_str(JSON.stringify(_run.to_dict())).is_equal(before)


func test_only_the_last_sheet_leaves() -> void:
	_open()
	var gone: Array[CityChange] = []
	_sheet.left.connect(func(change: CityChange) -> void: gone.append(change))
	_sheet.print_all()
	for i in 3:
		_sheet.next()
		assert_array(gone).is_empty()
	assert_str(_sheet.shown_text()).contains("i negozi").contains("l'Album").not_contains("la Statua")
	# Il tasto pronto è Indietro: Invio premuto in fretta non fa partire.
	assert_bool((_sheet.find_child("Next", true, false) as Button).has_focus()).is_false()
	_sheet.next()
	assert_int(gone.size()).is_equal(1)
	assert_bool(_sheet.visible).is_false()


func test_every_text_exists_in_every_language() -> void:
	var keys: Array[String] = ["DEED_TOTAL", "STATUE_PLAQUE", "SPEED_LIMITS", "CHANGE_HARDER", "CHANGE_HARDEST",
			"CHANGE_NO_RETURN", "CHANGE_MULTIPLIER"]
	keys.append_array(CityChangeSheet.LOSES)
	keys.append_array(CityChangeSheet.KEEPS)
	for bonus in PrestigeBonuses.all():
		keys.append_array([bonus.name_key, bonus.effect_key])
	for city in range(1, 5):
		var theme := CityTheme.of_city(city)
		keys.append_array([theme.name_key, theme.goal_key, theme.goal_short_key])
	for code in ["it", "en", "es", "fr", "de", "pt_BR"]:
		TranslationServer.set_locale(code)
		for key in keys:
			assert_str(tr(key)).override_failure_message("%s %s" % [code, key]).is_not_equal(key)
	TranslationServer.set_locale("it")


func test_the_journey_lasts_three_seconds_or_is_skipped_once() -> void:
	var map: JourneyMap = auto_free(JourneyMap.new())
	map.setup("Valmora", "Bormare")
	add_child(map)
	map.set_process(false)
	var ends: Array[int] = []
	map.finished.connect(func() -> void: ends.append(1))
	map.advance(2.9)
	assert_array(ends).is_empty()
	map.advance(0.2)
	map.skip()
	map.advance(1.0)
	assert_int(ends.size()).is_equal(1)
