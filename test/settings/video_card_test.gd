extends GdUnitTestSuite
## La qualità di partenza scelta dalla scheda video (SPEC §10.2, #230).

const PATH := "user://test_settings/video_card.cfg"
const DEDICATED := RenderingDevice.DEVICE_TYPE_DISCRETE_GPU
const INTEGRATED := RenderingDevice.DEVICE_TYPE_INTEGRATED_GPU


func before_test() -> void:
	DirAccess.make_dir_recursive_absolute(PATH.get_base_dir())
	DirAccess.remove_absolute(PATH)


func test_weak_cards_start_in_low() -> void:
	for name: String in ["NVIDIA GeForce GTX 1050", "NVIDIA GeForce GTX 1050 Ti", "NVIDIA GeForce GTX 1060 6GB",
			"NVIDIA GeForce GTX 960M", "NVIDIA GeForce GTX 1650", "NVIDIA GeForce GT 1030", "NVIDIA GeForce MX450",
			"NVIDIA GeForce RTX 2050", "AMD Radeon RX 580 Series", "AMD Radeon RX 6500 XT", "AMD Radeon RX 5500 XT",
			"Intel(R) Arc(TM) A380 Graphics"]:
		_check(name, DEDICATED, VideoCard.LOW)


func test_middle_and_unknown_cards_start_in_medium() -> void:
	for name: String in ["NVIDIA GeForce GTX 1660 Ti", "NVIDIA GeForce GTX 1070", "NVIDIA GeForce GTX 980",
			"NVIDIA GeForce RTX 2060", "NVIDIA GeForce RTX 3050 Laptop GPU", "AMD Radeon RX 5700 XT",
			"Intel(R) Arc(TM) B580 Graphics", "Una scheda mai vista"]:
		_check(name, DEDICATED, VideoCard.MEDIUM)


func test_strong_cards_start_in_high() -> void:
	for name: String in ["NVIDIA GeForce RTX 2070 SUPER", "NVIDIA GeForce RTX 3060", "NVIDIA GeForce RTX 4090",
			"NVIDIA GeForce RTX 5070 Ti", "AMD Radeon RX 6800 XT", "AMD Radeon RX 7600", "AMD Radeon RX 9060 XT"]:
		_check(name, DEDICATED, VideoCard.HIGH)


func test_integrated_cards_start_in_low() -> void:
	for name: String in ["Intel(R) UHD Graphics 630", "AMD Radeon(TM) Graphics", "Intel(R) Arc(TM) Graphics"]:
		_check(name, INTEGRATED, VideoCard.LOW)


func test_a_new_file_gets_a_quality_and_a_saved_one_stays() -> void:
	var fresh := GameSettings.new()
	fresh.load(PATH)
	Settings.fill_quality(fresh, VideoCard.LOW)
	assert_int(fresh.get_value("quality")).is_equal(VideoCard.LOW)
	# Chi l'ha già nel file la tiene, anche se la scheda ne vorrebbe un'altra.
	fresh.set_value("quality", VideoCard.HIGH)
	fresh.save(PATH)
	var again := GameSettings.new()
	again.load(PATH)
	Settings.fill_quality(again, VideoCard.LOW)
	assert_int(again.get_value("quality")).is_equal(VideoCard.HIGH)


func test_a_wrong_quality_in_the_file_is_chosen_again() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("video", "quality", 7)
	cfg.save(PATH)
	var settings := GameSettings.new()
	settings.load(PATH)
	Settings.fill_quality(settings, VideoCard.MEDIUM)
	assert_int(settings.get_value("quality")).is_equal(VideoCard.MEDIUM)


func test_the_game_always_has_a_quality() -> void:
	assert_array(GameSettings.QUALITIES).contains([Settings.get_value("quality")])


func _check(name: String, type: RenderingDevice.DeviceType, quality: int) -> void:
	assert_int(VideoCard.quality_for(name, type)).override_failure_message(name).is_equal(quality)


func test_missing_shadows_start_like_the_quality_and_saved_ones_stay() -> void:
	for quality in GameSettings.QUALITIES:
		var fresh := GameSettings.new()
		Settings.fill_quality(fresh, quality)
		assert_int(fresh.get_value("shadows")).is_equal(quality)
	# Un file di prima della #232 ha la qualità ma non le ombre.
	var old := GameSettings.new()
	old.set_value("quality", VideoCard.MEDIUM)
	Settings.fill_quality(old, VideoCard.LOW)
	assert_int(old.get_value("shadows")).is_equal(GameSettings.SHADOWS_REDUCED)
	var chosen := GameSettings.new()
	chosen.set_value("quality", VideoCard.LOW)
	chosen.set_value("shadows", GameSettings.SHADOWS_FULL)
	Settings.fill_quality(chosen, VideoCard.LOW)
	assert_int(chosen.get_value("shadows")).is_equal(GameSettings.SHADOWS_FULL)
