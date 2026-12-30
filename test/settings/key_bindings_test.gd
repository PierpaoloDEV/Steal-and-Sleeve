extends GdUnitTestSuite
## La rimappatura dei comandi (SPEC §10.1): i tasti di partenza, i conflitti, il file e i prompt.

const PATH := "user://test_settings/keys.cfg"

var _old_path := ""
var _old_locale := ""


func before_test() -> void:
	_old_path = Settings.path
	_old_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	Settings.path = PATH
	DirAccess.make_dir_recursive_absolute(PATH.get_base_dir())
	DirAccess.remove_absolute(PATH)


func after_test() -> void:
	Settings.reset_keys()
	Settings.path = _old_path
	TranslationServer.set_locale(_old_locale)


func test_every_command_of_the_game_can_be_remapped() -> void:
	for action in InputMap.get_actions():
		if not String(action).begins_with("ui_"):
			assert_bool(KeyBindings.ACTIONS.has(String(action))).override_failure_message(action).is_true()
	for action: String in KeyBindings.ACTIONS:
		assert_int(KeyBindings.defaults(action).size()).override_failure_message(action).is_greater(0)


func test_the_default_keys_never_clash() -> void:
	var keys := KeyBindings.new()
	assert_bool(keys.has_conflicts()).is_false()
	assert_bool(keys.is_default()).is_true()
	# Salto e raffica sono tutti e due su Spazio, ma non si usano mai insieme.
	assert_str(keys.inputs("jump")[0]).is_equal(keys.inputs("burst")[0])


func test_two_commands_on_the_same_key_clash() -> void:
	var keys := KeyBindings.new()
	keys.rebind("grab", 0, "key:%d" % KEY_E)
	assert_array(keys.conflicts("grab", 0)).contains_exactly(["interact"])
	assert_array(keys.conflicts("interact", 0)).contains_exactly(["grab"])
	keys.rebind("grab", 0, "key:%d" % KEY_K)
	assert_bool(keys.has_conflicts()).is_false()


func test_a_clash_is_found_on_the_second_key_too() -> void:
	var keys := KeyBindings.new()
	keys.rebind("tablet", 0, keys.inputs("crouch")[1])
	assert_array(keys.conflicts("crouch", 0)).is_empty()
	assert_array(keys.conflicts("crouch", 1)).contains_exactly(["tablet"])


func test_the_burst_clashes_with_what_you_use_at_the_bench() -> void:
	var keys := KeyBindings.new()
	keys.rebind("burst", 0, "mouse:%d" % MOUSE_BUTTON_LEFT)
	assert_array(keys.conflicts("burst", 0)).contains_exactly([KeyBindings.BENCH_TEAR])
	keys.rebind("burst", 0, "key:%d" % KEY_E)
	assert_array(keys.conflicts("burst", 0)).contains_exactly(["interact"])


func test_nonsense_is_refused() -> void:
	var keys := KeyBindings.new()
	for wrong in ["", "key:", "key:tanti", "mouse:4", "mouse:99", "pad:1"]:
		assert_bool(keys.rebind("jump", 0, wrong)).override_failure_message(wrong).is_false()
	assert_bool(keys.rebind("fly", 0, "key:70")).is_false()
	assert_bool(keys.rebind("jump", 1, "key:70")).is_false()
	assert_bool(keys.is_default()).is_true()


## La rotella non si tiene premuta: la prendono solo i comandi che vanno a scatti (§10.1).
func test_only_the_bundle_takes_the_wheel() -> void:
	var keys := KeyBindings.new()
	var up := "mouse:%d" % MOUSE_BUTTON_WHEEL_UP
	assert_str(keys.inputs("bundle_previous")[0]).is_equal(up)
	assert_bool(keys.rebind("interact", 0, up)).is_false()
	assert_bool(keys.rebind("bundle_next", 0, up)).is_true()
	assert_array(keys.conflicts("bundle_next", 0)).contains_exactly(["bundle_previous"])
	assert_bool(keys.rebind("bundle_next", 0, "key:%d" % KEY_N)).is_true()


func test_changed_keys_come_back_from_the_file() -> void:
	var settings := GameSettings.new()
	settings.keys.rebind("crouch", 1, "key:%d" % KEY_X)
	settings.keys.rebind("vacuum", 0, "mouse:%d" % MOUSE_BUTTON_XBUTTON1)
	settings.save(PATH)
	var again := GameSettings.new()
	again.load(PATH)
	assert_str(again.keys.inputs("crouch")[0]).is_equal("key:%d" % KEY_C)
	assert_str(again.keys.inputs("crouch")[1]).is_equal("key:%d" % KEY_X)
	assert_str(again.keys.inputs("vacuum")[0]).is_equal("mouse:%d" % MOUSE_BUTTON_XBUTTON1)
	var cfg := ConfigFile.new()
	cfg.load(PATH)
	assert_int(cfg.get_section_keys(KeyBindings.SECTION).size()).is_equal(2)


func test_a_ruined_key_goes_back_to_its_default() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value(KeyBindings.SECTION, "jump", ["boh"])
	cfg.set_value(KeyBindings.SECTION, "coin", 12)
	cfg.set_value(KeyBindings.SECTION, "crouch", ["key:88"])
	cfg.set_value(KeyBindings.SECTION, "tablet", ["key:%d" % KEY_P])
	cfg.save(PATH)
	var settings := GameSettings.new()
	settings.load(PATH)
	for action in ["jump", "coin", "crouch"]:
		assert_array(Array(settings.keys.inputs(action))).is_equal(Array(KeyBindings.defaults(action)))
	assert_str(settings.keys.inputs("tablet")[0]).is_equal("key:%d" % KEY_P)


func test_a_new_key_works_at_once_and_the_old_one_stops() -> void:
	assert_bool(Settings.rebind("interact", 0, "key:%d" % KEY_H)).is_true()
	var press := InputEventKey.new()
	press.pressed = true
	press.physical_keycode = KEY_H
	assert_bool(press.is_action_pressed("interact")).is_true()
	press.physical_keycode = KEY_E
	assert_bool(press.is_action_pressed("interact")).is_false()
	Settings.reset_keys()
	assert_bool(press.is_action_pressed("interact")).is_true()


func test_prompt_and_note_show_the_current_key() -> void:
	var thing: Interactable = auto_free(Interactable.new())
	assert_str(thing.key_label()).is_equal("E")
	Settings.rebind("interact", 0, "key:%d" % KEY_H)
	assert_str(thing.key_label()).is_equal("H")
	Settings.rebind("interact", 0, "mouse:%d" % MOUSE_BUTTON_MIDDLE)
	assert_str(thing.key_label()).is_equal("Clic centrale")


func test_keys_have_a_name_in_every_language() -> void:
	for code in GameSettings.LANGUAGES:
		TranslationServer.set_locale(code)
		for action: String in KeyBindings.ACTIONS:
			assert_str(tr("ACTION_" + action.to_upper())).is_not_equal("ACTION_" + action.to_upper())
			assert_str(InputKeys.label_for(action)).override_failure_message(code + action) \
					.not_contains("KEYCAP").is_not_equal("?")
		for key: String in GameSettings.FIELDS:
			if GameSettings.FIELDS[key].tab == GameSettings.HIDDEN:
				continue
			assert_str(tr("SETTING_" + key.to_upper())).is_not_equal("SETTING_" + key.to_upper())
		for key in ["ACTION_BENCH_TEAR", "KEYS_TITLE", "KEYS_PRESS", "KEYS_CONFLICT", "KEYS_RESET",
				"BENCH_BURST_ONCE", "BENCH_BURST_STOPPED_ONCE", "BENCH_AUTO_ON", "BENCH_AUTO_OFF",
				"BENCH_AUTO_STOPPED", "BENCH_AUTO_TIP", "BUILD_KEYS_HINT", "BUILD_KEYS_ONCE_HINT",
				"FINALE_SKIP_ONCE", "CREDITS_FASTER_ONCE", "CAPTION_CLERK", "CAPTION_GUARD", "CAPTION_AGENT",
				"CAPTION_GUEST", "CAPTION_CUSTOMER", "CAPTION_HOODED", "CAPTION_MUMBLE"] + CaptionsHud.ORDER:
			assert_str(tr(key)).override_failure_message(code + " " + key).is_not_equal(key)
		assert_int(tr("BUILD_KEYS_HINT").count("%s")).is_equal(4)
		assert_int(tr("BUILD_KEYS_ONCE_HINT").count("%s")).is_equal(4)


func test_the_note_and_the_receipt_are_rewritten_when_a_key_changes() -> void:
	var note: TodoNote = auto_free(TodoNote.new())
	add_child(note)
	note.setup(Run.new_game(5))
	assert_str(note._lines[0].text).contains("[E]")
	Settings.rebind("interact", 0, "key:%d" % KEY_H)
	assert_str(note._lines[0].text).contains("[H]")
	Settings.rebind("note", 0, "key:%d" % KEY_L)
	assert_str(note._hint.text).contains("[L]")
	var receipt: DayReceipt = auto_free(DayReceipt.new())
	add_child(receipt)
	Settings.rebind("jump", 0, "key:%d" % KEY_K)
	assert_str(receipt._hint.text).contains("K")


## Nel file ci sono solo i comandi cambiati: quelli che mancano non sono un errore.
func test_a_file_without_saved_keys_loads_without_errors() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("general", "language", "it")
	var keys := KeyBindings.new()
	await assert_error(func() -> void: keys.load_from(cfg)).is_success()
	assert_bool(keys.is_default()).is_true()
