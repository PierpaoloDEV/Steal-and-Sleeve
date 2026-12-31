extends GdUnitTestSuite
## Il menu principale (SPEC §10, §12.5): le 3 partite su schede, con città, giorno, soldi,
## villa e tempo di gioco; continua, nuova partita e cancella con conferma.

const DIR := "user://test_saves/menu/"

var _files: SaveFiles
var _locale := ""


func before_test() -> void:
	_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_files = SaveFiles.new(DIR)
	for slot in range(1, SaveFiles.SLOT_COUNT + 1):
		_files.erase(slot)


func after_test() -> void:
	for slot in range(1, SaveFiles.SLOT_COUNT + 1):
		_files.erase(slot)
	TranslationServer.set_locale(_locale)


func _menu() -> MainMenu:
	var menu: MainMenu = auto_free(MainMenu.new())
	menu.files = _files
	add_child(menu)
	return menu


func _saved(slot: int, money := 0, day := 1) -> Run:
	var run := Run.new_game(slot)
	run.money = money
	run.day = day
	_files.write(slot, run)
	return run


func _card(menu: MainMenu, slot: int) -> Control:
	return menu.find_child("Slot%d" % slot, true, false) as Control


func test_the_card_says_city_day_money_villa_and_time() -> void:
	var run := Run.new_game(1)
	run.day = 23
	run.money = 18_240_000
	run.tick_count = (6 * 3600 + 12 * 60) * TickClock.TICKS_PER_SECOND
	assert_str(MainMenu.card_title(1, run)).is_equal("Partita 1 — Città 1, giorno 23")
	assert_str(MainMenu.card_details(run)).is_equal("182.400 € · villa 0,3%")
	assert_str(MainMenu.play_time_text(run.play_seconds())).is_equal("giocato 6 h 12 min")
	assert_str(MainMenu.play_time_text(125)).is_equal("giocato 2 min")
	assert_str(MainMenu.card_title(2, null)).is_equal("Partita 2 — vuota")


func test_percentages_have_one_decimal() -> void:
	assert_str(MainMenu.percent_text(0.0)).is_equal("0%")
	assert_str(MainMenu.percent_text(0.003)).is_equal("0,3%")
	assert_str(MainMenu.percent_text(0.5)).is_equal("50%")
	assert_str(MainMenu.percent_text(1.0)).is_equal("100%")


func test_full_and_empty_cards_have_their_buttons() -> void:
	_saved(2, 5000, 4)
	var menu := _menu()
	await await_idle_frame()
	assert_object(_card(menu, 1).find_child("New", true, false)).is_not_null()
	assert_object(_card(menu, 1).find_child("Erase", true, false)).is_null()
	assert_object(_card(menu, 2).find_child("Play", true, false)).is_not_null()
	assert_object(_card(menu, 2).find_child("Erase", true, false)).is_not_null()
	assert_object(_card(menu, 2).find_child("New", true, false)).is_null()


func test_continue_takes_the_last_game_played() -> void:
	_saved(1)
	_saved(3)
	# Il file della 1 è più vecchio.
	var older := JSON.stringify(_with_saved_at(_files.path(1), 1))
	var file := FileAccess.open(_files.path(1), FileAccess.WRITE)
	file.store_string(older)
	file.close()
	var menu := _menu()
	assert_int(menu.last_played()).is_equal(3)
	assert_int(menu.first_empty()).is_equal(2)
	var asked := []
	menu.continue_requested.connect(func(slot: int) -> void: asked.append(slot))
	(menu.find_child("Continue", true, false) as Button).pressed.emit()
	assert_array(asked).contains_exactly([3])


func test_without_saves_continue_is_off_and_new_takes_the_first_slot() -> void:
	var menu := _menu()
	assert_bool((menu.find_child("Continue", true, false) as Button).disabled).is_true()
	var asked := []
	menu.new_requested.connect(func(slot: int) -> void: asked.append(slot))
	(menu.find_child("NewGame", true, false) as Button).pressed.emit()
	(_card(menu, 3).find_child("New", true, false) as Button).pressed.emit()
	assert_array(asked).contains_exactly([1, 3])


func test_with_all_games_full_new_game_is_off() -> void:
	for slot in range(1, SaveFiles.SLOT_COUNT + 1):
		_saved(slot)
	var menu := _menu()
	assert_bool((menu.find_child("NewGame", true, false) as Button).disabled).is_true()


func test_erasing_asks_first() -> void:
	_saved(2)
	var menu := _menu()
	await await_idle_frame()
	(_card(menu, 2).find_child("Erase", true, false) as Button).pressed.emit()
	var confirm := menu.find_child("Confirm", true, false) as ConfirmNote
	assert_str(confirm.shown_text()).is_equal("Cancellare la partita 2? Non si torna indietro.")
	confirm.answer(false)
	assert_bool(_files.exists(2)).is_true()
	(_card(menu, 2).find_child("Erase", true, false) as Button).pressed.emit()
	confirm.answer(true)
	assert_bool(_files.exists(2)).is_false()
	await await_idle_frame()
	assert_object(_card(menu, 2).find_child("New", true, false)).is_not_null()


func test_settings_open_over_the_menu_and_esc_closes_them() -> void:
	var menu := _menu()
	(menu.find_child("SettingsButton", true, false) as Button).pressed.emit()
	var sheet := menu.find_child("Settings", true, false) as SettingsSheet
	assert_bool(sheet.visible).is_true()
	var esc := InputEventAction.new()
	esc.action = "ui_cancel"
	esc.pressed = true
	menu._unhandled_input(esc)
	assert_bool(sheet.visible).is_false()


func _with_saved_at(file_path: String, when: int) -> Dictionary:
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file_path))
	doc.saved_at = when
	return doc


func test_the_backdrop_plays_the_video_or_stays_still() -> void:
	var path := Settings.path
	var before: bool = Settings.get_value(MenuBackdrop.SETTING)
	Settings.path = "user://test_settings/menu_backdrop.cfg"
	Settings.set_value(MenuBackdrop.SETTING, true)
	var backdrop := _menu().find_child("Backdrop", true, false) as MenuBackdrop
	assert_bool(backdrop.video.is_playing()).is_true()
	assert_bool(backdrop.video.loop).is_true()
	Settings.set_value(MenuBackdrop.SETTING, false)
	assert_object(backdrop.video).is_null()
	assert_object(backdrop.still.texture).is_not_null()
	Settings.set_value(MenuBackdrop.SETTING, true)
	assert_object(backdrop.video).is_not_null()
	Settings.set_value(MenuBackdrop.SETTING, before)
	Settings.path = path


func test_the_backdrop_covers_every_screen_without_stretching() -> void:
	var image := Vector2(1920, 1080)
	for room: Vector2 in [Vector2(1280, 720), Vector2(2560, 1080), Vector2(1280, 1024)]:
		var place := MenuBackdrop.cover(image, room)
		assert_float(place.size.aspect()).is_equal_approx(image.aspect(), 0.001)
		assert_bool(place.grow(0.01).encloses(Rect2(Vector2.ZERO, room))).is_true()
		assert_vector(place.get_center()).is_equal_approx(room / 2.0, Vector2.ONE * 0.01)


func test_the_sheets_spread_with_the_screen() -> void:
	assert_float(MainMenu.gap_for(1000.0)).is_equal(MainMenu.GAP_LEAST)
	assert_float(MainMenu.gap_for(1280.0)).is_equal(210.0)
	assert_float(MainMenu.gap_for(2560.0)).is_equal(MainMenu.GAP_MOST)
