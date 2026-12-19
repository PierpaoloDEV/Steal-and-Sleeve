extends GdUnitTestSuite
## Le impostazioni comuni alle 3 partite (SPEC §10.2, §12.5): valori di partenza, limiti e il
## file in cui restano.

const PATH := "user://test_settings/settings.cfg"


func before_test() -> void:
	DirAccess.make_dir_recursive_absolute(PATH.get_base_dir())
	DirAccess.remove_absolute(PATH)


func test_a_new_file_has_the_defaults() -> void:
	var settings := GameSettings.new()
	assert_float(settings.get_value("master_volume")).is_equal(0.8)
	assert_bool(settings.get_value("fullscreen")).is_false()
	assert_int(settings.get_value("fov")).is_equal(75)
	assert_float(settings.get_value("mouse_sensitivity")).is_equal(1.0)
	assert_bool(settings.get_value("invert_y")).is_false()


func test_values_are_kept_inside_their_limits() -> void:
	var settings := GameSettings.new()
	settings.set_value("fov", 140)
	assert_int(settings.get_value("fov")).is_equal(100)
	settings.set_value("fov", 10)
	assert_int(settings.get_value("fov")).is_equal(70)
	settings.set_value("music_volume", 3.0)
	assert_float(settings.get_value("music_volume")).is_equal(1.0)
	settings.set_value("ui_scale", 2.0)
	assert_float(settings.get_value("ui_scale")).is_equal(1.5)


func test_a_choice_outside_the_list_is_refused() -> void:
	var settings := GameSettings.new()
	assert_bool(settings.set_value("language", "klingon")).is_false()
	assert_bool(settings.set_value("max_fps", 77)).is_false()
	assert_int(settings.get_value("max_fps")).is_equal(0)
	assert_bool(settings.set_value("max_fps", 60)).is_true()
	assert_int(settings.get_value("max_fps")).is_equal(60)
	# La soglia della raffica al banco: da Ultra rara in su se non la cambi (§6.2).
	assert_int(settings.get_value("burst_stop")).is_equal(CardSetData.Rarity.ULTRA_RARE)
	assert_bool(settings.set_value("burst_stop", CardSetData.Rarity.COMMON)).is_false()
	assert_bool(settings.set_value("burst_stop", CardSetData.Rarity.SECRET)).is_true()


func test_an_unknown_setting_is_refused() -> void:
	var settings := GameSettings.new()
	assert_bool(settings.set_value("cheats", true)).is_false()
	assert_bool(settings.has("cheats")).is_false()


func test_saved_values_come_back() -> void:
	var settings := GameSettings.new()
	settings.set_value("language", "de")
	settings.set_value("effects_volume", 0.25)
	settings.set_value("vsync", false)
	settings.set_value("resolution", "1920x1080")
	settings.set_value("mouse_sensitivity", 2.0)
	assert_int(settings.save(PATH)).is_equal(OK)
	var again := GameSettings.new()
	again.load(PATH)
	assert_str(again.get_value("language")).is_equal("de")
	assert_float(again.get_value("effects_volume")).is_equal(0.25)
	assert_bool(again.get_value("vsync")).is_false()
	assert_str(again.get_value("resolution")).is_equal("1920x1080")
	assert_float(again.get_value("mouse_sensitivity")).is_equal(2.0)


func test_a_file_with_wrong_values_keeps_the_good_ones() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("general", "language", "fr")
	cfg.set_value("video", "fov", "tanti")
	cfg.set_value("audio", "music_volume", 0.5)
	cfg.save(PATH)
	var settings := GameSettings.new()
	settings.load(PATH)
	assert_str(settings.get_value("language")).is_equal("fr")
	assert_int(settings.get_value("fov")).is_equal(75)
	assert_float(settings.get_value("music_volume")).is_equal(0.5)


func test_the_language_was_already_in_the_old_file() -> void:
	# Prima di questo ticket il file aveva solo la lingua, nella stessa sezione.
	var cfg := ConfigFile.new()
	cfg.set_value("general", "language", "es")
	cfg.save(PATH)
	var settings := GameSettings.new()
	settings.load(PATH)
	assert_str(settings.get_value("language")).is_equal("es")
	assert_float(settings.get_value("master_volume")).is_equal(0.8)


func test_every_tab_has_its_settings() -> void:
	for tab in GameSettings.TABS:
		assert_array(GameSettings.keys_in(tab)).override_failure_message(tab).is_not_empty()


func test_the_autoload_applies_and_remembers_a_change() -> void:
	var old_path: String = Settings.path
	var old_volume: float = Settings.get_value("effects_volume")
	Settings.path = PATH
	Settings.set_value("effects_volume", 0.5)
	var bus := AudioServer.get_bus_index("Effects")
	assert_int(bus).is_greater_equal(0)
	assert_float(AudioServer.get_bus_volume_db(bus)).is_equal_approx(linear_to_db(0.5), 0.01)
	var again := GameSettings.new()
	again.load(PATH)
	assert_float(again.get_value("effects_volume")).is_equal(0.5)
	Settings.set_value("effects_volume", old_volume)
	Settings.path = old_path
