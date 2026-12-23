extends GdUnitTestSuite
## "Premi una volta invece di tenere premuto" (SPEC §10.2).

const PATH := "user://test_settings/once.cfg"

var _old_path := ""


func before_test() -> void:
	_old_path = Settings.path
	Settings.path = PATH


func after_test() -> void:
	Settings.set_value("once_steal", false)
	Settings.path = _old_path


func test_off_it_is_just_the_key_held_down() -> void:
	var once := PressOnce.new("once_steal")
	assert_bool(once.update(true, true)).is_true()
	assert_bool(once.update(true, false)).is_true()
	assert_bool(once.update(false, false)).is_false()


func test_on_one_press_starts_and_the_next_stops() -> void:
	Settings.set_value("once_steal", true)
	var once := PressOnce.new("once_steal")
	assert_bool(once.update(true, true)).is_true()
	assert_bool(once.update(false, false)).is_true()
	assert_bool(once.update(true, true)).is_false()
	assert_bool(once.update(false, false)).is_false()


func test_when_the_action_ends_it_needs_another_press() -> void:
	Settings.set_value("once_steal", true)
	var once := PressOnce.new("once_steal")
	once.update(true, true)
	once.stop()
	assert_bool(once.update(true, false)).is_false()
	assert_bool(once.update(true, true)).is_true()


func test_every_hold_action_has_its_own_option() -> void:
	var settings := GameSettings.new()
	for key in ["once_steal", "once_vacuum", "once_burst", "once_belts", "once_sprint", "once_crouch",
			"once_grenade", "once_skip"]:
		assert_bool(settings.get_value(key)).override_failure_message(key).is_false()
		assert_str(GameSettings.FIELDS[key].tab).is_equal("accessibility")
