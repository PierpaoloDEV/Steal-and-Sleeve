extends GdUnitTestSuite
## I testi passano da tr() e il CSV delle lingue cambia il testo.

var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)


func test_text_changes_between_italian_and_english() -> void:
	TranslationServer.set_locale("it")
	assert_str(tr("MENU_PLACEHOLDER")).is_equal("Il gioco è in costruzione")
	TranslationServer.set_locale("en")
	assert_str(tr("MENU_PLACEHOLDER")).is_equal("The game is under construction")


func test_every_launch_language_has_the_placeholder() -> void:
	for code in ["it", "en", "es", "fr", "de", "pt_BR"]:
		TranslationServer.set_locale(code)
		assert_str(tr("MENU_PLACEHOLDER")).override_failure_message(code).is_not_equal("MENU_PLACEHOLDER")


func test_system_language_is_picked_for_the_game() -> void:
	var pick := func(l: String) -> String: return load("res://scripts/autoload/settings.gd").pick_language(l)
	assert_str(pick.call("it_IT")).is_equal("it")
	assert_str(pick.call("pt_BR")).is_equal("pt_BR")
	assert_str(pick.call("pt_PT")).is_equal("pt_BR")
	assert_str(pick.call("de")).is_equal("de")
	assert_str(pick.call("ja_JP")).is_equal("en")
