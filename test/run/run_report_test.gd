extends GdUnitTestSuite
## Il resoconto serale nel Run (SPEC §5.5): fatto a inizio sera con bottino, speso al
## bancone e cacciate della giornata, record personali, tenuto finché non viene strappato.


func _ticks(run: Run, count: int) -> void:
	# L'orologio fermo del primo giorno (§2.2) lo prova run_first_day_test: qui corre.
	if run.first_day != null:
		run.first_day.release_clock()
	for i in count:
		run.advance_tick()


func _end_day_at_home(run: Run) -> void:
	_ticks(run, run.ticks_left)
	run.arrive_home()


func _next_day(run: Run) -> void:
	run.close_report()
	run.open_shop()


## Ruba `packs` bustine e le butta nello Scivolo una alla volta: le tasche ne tengono poche.
func _bring_home(run: Run, packs: int) -> void:
	for spot in packs:
		assert_bool(run.steal_pack(0, spot)).is_true()
		run.empty_pockets()


func test_no_report_during_the_day() -> void:
	var run := Run.new_game()
	assert_object(run.report).is_null()
	run.close_shops()
	assert_object(run.report).is_null()


func test_the_evening_starts_with_the_day_report() -> void:
	var run := Run.new_game()
	_bring_home(run, 3)
	_end_day_at_home(run)
	assert_object(run.report).is_not_null()
	assert_int(run.report.day).is_equal(1)
	assert_int(run.report.packs_home).is_equal(3)
	assert_int(run.report.total()).is_equal(0)


func test_too_late_still_gets_a_report_without_the_lost_packs() -> void:
	var run := Run.new_game()
	_bring_home(run, 2)
	run.steal_pack(0, 10)
	run.close_shops()
	_ticks(run, Run.HOMECOMING_TICKS)
	assert_bool(run.is_evening()).is_true()
	assert_int(run.report.packs_home).is_equal(2)


func test_the_counter_spending_goes_in_the_report() -> void:
	var run := Run.new_game()
	run.money = 1000
	assert_bool(run.grab_pack(0, 0)).is_true()
	assert_bool(run.pay_held(0)).is_true()
	assert_bool(run.grab_pack(0, 1)).is_true()
	assert_bool(run.pay_held(0)).is_true()
	_end_day_at_home(run)
	assert_int(run.report.spent_at_counter).is_equal(800)
	assert_int(run.report.total()).is_equal(-800)


func test_ejections_go_in_the_news_one_per_shop() -> void:
	var run := Run.new_game()
	for i in RunShop.MAX_STRIKES:
		run.catch_red_handed(1)
	for i in RunShop.MAX_STRIKES:
		run.catch_red_handed(0)
	_end_day_at_home(run)
	assert_array(run.report.ejected_from).contains_exactly(["Carte & Co.", "Il Mazzo"])


func test_closing_the_report_leaves_the_evening_as_it_is() -> void:
	var run := Run.new_game()
	_end_day_at_home(run)
	run.close_report()
	assert_object(run.report).is_null()
	assert_bool(run.is_evening()).is_true()


func test_a_new_day_starts_from_zero() -> void:
	var run := Run.new_game()
	run.money = 1000
	run.grab_pack(0, 0)
	run.pay_held(0)
	for i in RunShop.MAX_STRIKES:
		run.catch_red_handed(0)
	_end_day_at_home(run)
	_next_day(run)
	assert_int(run.spent_at_counter_today).is_equal(0)
	assert_array(run.ejected_today).is_empty()
	_end_day_at_home(run)
	assert_int(run.report.day).is_equal(2)
	assert_int(run.report.spent_at_counter).is_equal(0)
	assert_array(run.report.ejected_from).is_empty()


func test_the_first_day_sets_the_record_without_a_stamp() -> void:
	var run := Run.new_game()
	_bring_home(run, 5)
	_end_day_at_home(run)
	assert_int(run.report.packs_record_before).is_equal(DayReport.NO_RECORD)
	assert_int(run.best_packs_home).is_equal(5)


func test_beating_the_record_stamps_it_with_the_one_before() -> void:
	var run := Run.new_game()
	_bring_home(run, 5)
	_end_day_at_home(run)
	_next_day(run)
	_bring_home(run, 4)
	_end_day_at_home(run)
	assert_int(run.report.packs_record_before).is_equal(DayReport.NO_RECORD)
	assert_int(run.best_packs_home).is_equal(5)
	_next_day(run)
	_bring_home(run, 8)
	_end_day_at_home(run)
	assert_int(run.report.packs_record_before).is_equal(5)
	assert_int(run.best_packs_home).is_equal(8)


func test_equalling_the_record_is_not_a_record() -> void:
	var run := Run.new_game()
	_bring_home(run, 5)
	_end_day_at_home(run)
	_next_day(run)
	_bring_home(run, 5)
	_end_day_at_home(run)
	assert_int(run.report.packs_record_before).is_equal(DayReport.NO_RECORD)
