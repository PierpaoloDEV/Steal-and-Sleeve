extends GdUnitTestSuite
## La Lavagnetta da vicino e il post-it dei traguardi (SPEC §2.4).


var _run: Run
var _panel: AchievementsPanel


func before_test() -> void:
	_run = Run.new_game(84)
	_panel = auto_free(AchievementsPanel.new())
	add_child(_panel)


func _row(id: String) -> Node:
	return _panel.find_child(id, true, false)


func test_locked_ones_are_question_marks_without_a_hint() -> void:
	_run.achievements.unlock(Achievements.HONEST)
	_panel.open(_run)
	var titles := _panel.shown_titles()
	assert_int(titles.size()).is_equal(32)
	assert_int(titles.count("???")).is_equal(31)
	assert_array(titles).contains([Achievements.title(Achievements.HONEST)])
	assert_object(_row(Achievements.JAM).find_child("Joke", true, false)).is_null()
	assert_str((_row(Achievements.HONEST).find_child("Joke", true, false) as Label).text).is_equal(Achievements.joke(Achievements.HONEST))
	assert_str((_panel.find_child("Count", true, false) as Label).text).is_equal("1 / 32")


func test_new_ones_are_coloured_only_the_first_time() -> void:
	var closed: Array[bool] = []
	_panel.closed.connect(func(changed: bool) -> void: closed.append(changed))
	_run.achievements.unlock(Achievements.HONEST)
	for chalk: Color in [AchievementsPanel.FRESH_CHALK, AchievementsPanel.CHALK]:
		_panel.open(_run)
		var title := _row(Achievements.HONEST).find_child("Title", true, false) as Label
		assert_that(title.get_theme_color("font_color")).is_equal(chalk)
		_panel.close()
	assert_array(closed).is_equal([true, false])


func test_the_wheel_scrolls_and_stops_at_the_ends() -> void:
	_panel.open(_run)
	await get_tree().process_frame
	await get_tree().process_frame
	var scroll := _panel.find_child("Scroll", true, false) as ScrollContainer
	var wheel := InputEventMouseButton.new()
	wheel.pressed = true
	wheel.button_index = MOUSE_BUTTON_WHEEL_UP
	_panel._input(wheel)
	assert_int(scroll.scroll_vertical).is_equal(0)
	wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
	_panel._input(wheel)
	assert_int(scroll.scroll_vertical).is_equal(AchievementsPanel.WHEEL_STEP)
	for i in 60:
		_panel._input(wheel)
	var last := _row(Achievements.SLEEPLESS) as Control
	var bottom := last.position.y + last.size.y - scroll.scroll_vertical
	assert_float(bottom).is_equal_approx(scroll.size.y, 2.0)


## Col testo al 150% in una finestra da 1280×720 lo spazio è 853×480 (SPEC §10.2).
func test_it_stays_inside_a_small_screen_in_every_language() -> void:
	var before := TranslationServer.get_locale()
	var stage: Control = auto_free(Control.new())
	add_child(stage)
	stage.size = Vector2(853, 480)
	var panel := AchievementsPanel.new()
	stage.add_child(panel)
	for id in Achievements.all():
		_run.achievements.unlock(id)
	for language: String in ["it", "en", "es", "fr", "de", "pt_BR"]:
		TranslationServer.set_locale(language)
		panel.open(_run)
		for i in 3:
			await get_tree().process_frame
		var column := panel.find_child("Column", true, false) as Control
		assert_bool(Rect2(Vector2.ZERO, stage.size).encloses(column.get_rect())) \
				.override_failure_message(language).is_true()
		assert_float((panel.find_child("Scroll", true, false) as Control).size.y).is_greater(200.0)
		panel.close()
	TranslationServer.set_locale(before)


func test_the_post_it_shows_one_achievement_after_the_other_and_leaves() -> void:
	var notice: AchievementNotice = auto_free(AchievementNotice.new())
	add_child(notice)
	EventBus.achievement_unlocked.emit(Achievements.HONEST)
	EventBus.achievement_unlocked.emit(Achievements.JAM)
	assert_str(notice.shown_text()).contains(Achievements.title(Achievements.HONEST))
	assert_int(notice.mouse_filter).is_equal(Control.MOUSE_FILTER_IGNORE)
	notice._process(PostItNotice.SECONDS + 0.1)
	assert_str(notice.shown_text()).contains(Achievements.title(Achievements.JAM))
	notice._process(PostItNotice.SECONDS + 0.1)
	assert_str(notice.shown_text()).is_empty()
