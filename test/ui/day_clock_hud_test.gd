extends GdUnitTestSuite
## Orologio e soldi sul post-it (SPEC §10): i soldi che cambiano si riscrivono e accanto sale
## la differenza col suo segno.

var _hud: DayClockHud


func before_test() -> void:
	_hud = auto_free(DayClockHud.new())
	add_child(_hud)


func after_test() -> void:
	Game.run = null


func test_money_is_on_the_note() -> void:
	var run := Run.new_game(1)
	run.money = 300_000
	_hud.show_run(run)
	assert_str(_hud.shown_money()).is_equal("3.000 €")
	# Il primo numero si scrive e basta.
	assert_object(_hud.find_child("Floater", true, false)).is_null()


func test_a_change_rises_beside_the_money() -> void:
	var run := Run.new_game(1)
	_hud.show_run(run)
	run.money = 35_000
	_hud.show_run(run)
	assert_str(_hud.shown_money()).is_equal("350 €")
	var floater := _hud.find_child("Floater", true, false) as Label
	assert_object(floater).is_not_null()
	assert_str(floater.text).is_equal("+350 €")
	run.money = 10_000
	_hud.show_run(run)
	var texts := []
	for label in _hud.find_children("*", "Label", true, false):
		texts.append((label as Label).text)
	assert_array(texts).contains(["−250 €"])


func test_the_timer_reads_minutes_and_seconds_to_closing() -> void:
	var run := Run.new_game(1)
	run.ticks_left = 222 * TickClock.TICKS_PER_SECOND
	assert_str(_hud.time_text(run)).is_equal("3:42")
	run.ticks_left = 65 * TickClock.TICKS_PER_SECOND
	assert_str(_hud.time_text(run)).is_equal("1:05")
	run.ticks_left = 1
	assert_str(_hud.time_text(run)).is_equal("0:01")
	# Con "Sveglia presto" al massimo la giornata è di 10 minuti (§3.2).
	run.ticks_left = 600 * TickClock.TICKS_PER_SECOND
	assert_str(_hud.time_text(run)).is_equal("10:00")


func test_a_loaded_game_is_written_without_a_floater() -> void:
	var run := Run.new_game(1)
	_hud.show_run(run)
	var loaded := Run.new_game(2)
	loaded.money = 99_900
	_hud.show_run(loaded)
	assert_str(_hud.shown_money()).is_equal("999 €")
	assert_object(_hud.find_child("Floater", true, false)).is_null()
