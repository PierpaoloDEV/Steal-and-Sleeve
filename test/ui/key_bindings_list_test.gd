extends GdUnitTestSuite
## I tasti nella scheda Controlli (SPEC §10.1): si clicca, si preme il tasto nuovo, i conflitti si
## leggono.

const PATH := "user://test_settings/key_list.cfg"

var _sheet: SettingsSheet
var _list: KeyBindingsList
var _old_path := ""
var _old_locale := ""


func before_test() -> void:
	_old_path = Settings.path
	_old_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	Settings.path = PATH
	_sheet = auto_free(SettingsSheet.new())
	add_child(_sheet)
	_sheet.open("controls")
	_list = _sheet.key_list


func after_test() -> void:
	Settings.reset_keys()
	Settings.path = _old_path
	TranslationServer.set_locale(_old_locale)


func _press(code: Key) -> void:
	for down in [true, false]:
		var event := InputEventKey.new()
		event.pressed = down
		event.physical_keycode = code
		event.keycode = code
		get_viewport().push_input(event)


func test_the_keys_are_only_in_the_controls_tab() -> void:
	assert_bool(_list.is_visible_in_tree()).is_true()
	_sheet.show_tab("audio")
	assert_bool(_list.is_visible_in_tree()).is_false()


func test_clicking_a_key_waits_for_the_new_one() -> void:
	assert_str(_list.key_button("coin").text).is_equal("T")
	_list.key_button("coin").pressed.emit()
	assert_bool(_list.is_waiting()).is_true()
	assert_str(_list.key_button("coin").text).is_equal("Premi un tasto…")
	_press(KEY_K)
	assert_bool(_list.is_waiting()).is_false()
	assert_str(_list.key_button("coin").text).is_equal("K")
	assert_str(InputKeys.label_for("coin")).is_equal("K")


func test_esc_leaves_the_key_as_it_was_and_the_sheet_open() -> void:
	_list.wait_for("coin")
	_press(KEY_ESCAPE)
	assert_bool(_list.is_waiting()).is_false()
	assert_str(_list.key_button("coin").text).is_equal("T")
	assert_bool(_sheet.visible).is_true()


func test_crouch_has_two_keys_changed_one_at_a_time() -> void:
	_list.wait_for("crouch", 1)
	_press(KEY_X)
	assert_str(_list.key_button("crouch", 0).text).is_equal("C")
	assert_str(_list.key_button("crouch", 1).text).is_equal("X")


func test_a_mouse_button_can_be_chosen() -> void:
	_list.wait_for("coin")
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_MIDDLE
	click.pressed = true
	get_viewport().push_input(click)
	assert_str(_list.key_button("coin").text).is_equal("Clic centrale")


func test_the_wheel_can_be_chosen_only_for_the_bundle() -> void:
	var notch := InputEventMouseButton.new()
	notch.button_index = MOUSE_BUTTON_WHEEL_DOWN
	notch.pressed = true
	_list.wait_for("coin")
	get_viewport().push_input(notch)
	assert_bool(_list.is_waiting()).is_true()
	_list.wait_for("bundle_previous")
	get_viewport().push_input(notch)
	assert_bool(_list.is_waiting()).is_false()
	assert_str(_list.key_button("bundle_previous").text).is_equal("Rotella giù")


func test_a_clash_is_written_on_both_rows() -> void:
	assert_str(_list.warning("jump")).is_empty()
	assert_str(_list.warning("burst")).is_empty()
	_list.wait_for("grab")
	_press(KEY_E)
	assert_str(_list.warning("grab")).contains(KeyBindingsList.WARNING).contains("Usa e ruba")
	assert_str(_list.warning("interact")).contains("Prendi e carica i box")
	(_list.get_node("Reset") as Button).pressed.emit()
	assert_str(_list.warning("grab")).is_empty()
	assert_str(_list.key_button("grab").text).is_equal("F")


func test_leaving_the_tab_stops_waiting() -> void:
	_list.wait_for("coin")
	_sheet.show_tab("audio")
	assert_bool(_list.is_waiting()).is_false()


func test_a_sheet_too_big_for_the_screen_shrinks() -> void:
	assert_float(UiFit.scale_for(Vector2(400, 300), Vector2(853, 480))).is_equal(1.0)
	assert_float(UiFit.scale_for(Vector2(1000, 600), Vector2(853, 480))).is_equal_approx(0.8, 0.001)
	assert_float(UiFit.scale_for(Vector2.ZERO, Vector2(853, 480))).is_equal(1.0)
