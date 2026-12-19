extends GdUnitTestSuite
## Il menu di pausa (SPEC §10, §12.5): Esc ferma il Run, nessun tasto "Salva", "Ultimo
## salvataggio: …", e uscendo di giorno avvisa che la giornata ricomincerà da capo.

var _menu: PauseMenu
var _locale := ""


func before_test() -> void:
	_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_menu = auto_free(PauseMenu.new())
	add_child(_menu)


func after_test() -> void:
	_menu.resume()
	get_tree().paused = false
	Game.paused = false
	Game.run = null
	TranslationServer.set_locale(_locale)


func _esc() -> void:
	var esc := InputEventAction.new()
	esc.action = "pause"
	esc.pressed = true
	_menu._unhandled_input(esc)


func test_esc_pauses_the_run_and_esc_again_resumes() -> void:
	Game.start(Run.new_game(1))
	_esc()
	assert_bool(_menu.is_open()).is_true()
	assert_bool(Game.paused).is_true()
	assert_bool(get_tree().paused).is_true()
	_esc()
	assert_bool(_menu.is_open()).is_false()
	assert_bool(Game.paused).is_false()
	assert_bool(get_tree().paused).is_false()


func test_without_a_game_esc_does_nothing() -> void:
	Game.run = null
	_esc()
	assert_bool(_menu.is_open()).is_false()
	assert_bool(Game.paused).is_false()


func test_there_is_no_save_button() -> void:
	Game.start(Run.new_game(1))
	_menu.open()
	var keys := []
	for b in _menu.find_children("*", "Button", true, false):
		keys.append((b as Button).text)
	assert_array(keys).contains(["PAUSE_RESUME", "MENU_SETTINGS", "PAUSE_TO_MENU", "PAUSE_QUIT_GAME"])
	for key: String in keys:
		assert_str(key).not_contains("SAVE")


func test_leaving_by_day_warns_that_the_day_starts_over() -> void:
	Game.start(Run.new_game(1))
	_menu.open()
	var left := []
	_menu.quit_to_menu_requested.connect(func() -> void: left.append("menu"))
	_menu.quit_to_menu()
	assert_str(_menu.shown_warning()).is_equal(
			"La giornata di oggi ricomincerà da capo. Uscire lo stesso?")
	_menu.answer_warning(false)
	assert_array(left).is_empty()
	assert_bool(_menu.is_open()).is_true()
	_menu.quit_to_menu()
	_menu.answer_warning(true)
	assert_array(left).contains_exactly(["menu"])


func test_leaving_in_the_evening_does_not_ask() -> void:
	var run := Run.new_game(1)
	run.close_shops()
	run.arrive_home()
	Game.start(run)
	_menu.open()
	var left := []
	_menu.quit_game_requested.connect(func() -> void: left.append("game"))
	_menu.quit_game()
	assert_str(_menu.shown_warning()).is_empty()
	assert_array(left).contains_exactly(["game"])


func test_last_save_is_said_in_words() -> void:
	assert_str(PauseMenu.last_save_text(20.4)).is_equal("Ultimo salvataggio: 20 secondi fa")
	assert_str(PauseMenu.ago_text(-1.0)).is_equal("non ancora")
	assert_str(PauseMenu.ago_text(2.0)).is_equal("adesso")
	assert_str(PauseMenu.ago_text(75.0)).is_equal("un minuto fa")
	assert_str(PauseMenu.ago_text(600.0)).is_equal("10 minuti fa")
	assert_str(PauseMenu.ago_text(4000.0)).is_equal("più di un'ora fa")
