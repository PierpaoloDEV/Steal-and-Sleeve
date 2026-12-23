extends GdUnitTestSuite
## Il foglio delle impostazioni (SPEC §10.2): le cinque schede e le voci che cambiano subito.

const PATH := "user://test_settings/sheet.cfg"

var _sheet: SettingsSheet
var _old_path := ""
var _old_fov := 0


func before_test() -> void:
	_old_path = Settings.path
	_old_fov = Settings.get_value("fov")
	Settings.path = PATH
	_sheet = auto_free(SettingsSheet.new())
	add_child(_sheet)


func after_test() -> void:
	Settings.set_value("fov", _old_fov)
	Settings.path = _old_path


func test_every_tab_shows_its_settings() -> void:
	_sheet.open()
	for tab in GameSettings.TABS:
		(_sheet.find_child("Tabs", true, false).get_node(tab) as Button).pressed.emit()
		assert_str(_sheet.current_tab()).is_equal(tab)
		for key in GameSettings.keys_in(tab):
			assert_object(_sheet.control(key)).override_failure_message(key).is_not_null()


func test_moving_a_slider_changes_the_setting() -> void:
	_sheet.open("video")
	var slider := _sheet.control("fov").get_node("Slider") as HSlider
	slider.value = 90
	assert_int(Settings.get_value("fov")).is_equal(90)
	assert_str((_sheet.control("fov").get_node("Value") as Label).text).is_equal("90°")


func test_back_closes_the_sheet() -> void:
	_sheet.open()
	var closed := []
	_sheet.closed.connect(func() -> void: closed.append(true))
	(_sheet.find_child("Back", true, false) as Button).pressed.emit()
	assert_bool(_sheet.visible).is_false()
	assert_array(closed).has_size(1)


func test_values_are_written_for_people() -> void:
	var before := TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	assert_str(SettingsSheet.value_text("music_volume", 0.8)).is_equal("80%")
	assert_str(SettingsSheet.value_text("ui_scale", 1.2)).is_equal("120%")
	assert_str(SettingsSheet.value_text("fov", 75)).is_equal("75°")
	assert_str(SettingsSheet.value_text("mouse_sensitivity", 1.25)).is_equal("×1,25")
	TranslationServer.set_locale(before)
