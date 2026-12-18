extends GdUnitTestSuite
## La barra di furto (SPEC §3.5 B): si riempie tenendo premuto, mollando prima si azzera,
## e dopo un furto bisogna mollare il tasto prima di cominciarne un altro.

const STEP := 1.0 / 60.0


func _hold(progress: HoldProgress, seconds: float, held: bool, duration := 0.8) -> bool:
	var done := false
	for i in int(round(seconds / STEP)):
		done = progress.update(STEP, held, duration) or done
	return done


func test_completes_after_the_duration() -> void:
	var progress := HoldProgress.new()
	assert_bool(_hold(progress, 0.75, true)).is_false()
	assert_float(progress.fraction(0.8)).is_greater(0.9)
	assert_bool(_hold(progress, 0.1, true)).is_true()


func test_releasing_early_does_nothing() -> void:
	var progress := HoldProgress.new()
	assert_bool(_hold(progress, 0.6, true)).is_false()
	assert_bool(_hold(progress, 0.1, false)).is_false()
	assert_float(progress.fraction(0.8)).is_equal(0.0)
	assert_bool(_hold(progress, 0.6, true)).is_false()


func test_must_release_before_the_next_one() -> void:
	var progress := HoldProgress.new()
	assert_bool(_hold(progress, 0.85, true)).is_true()
	assert_bool(_hold(progress, 2.0, true)).is_false()
	assert_float(progress.fraction(0.8)).is_equal(0.0)
	_hold(progress, STEP, false)
	assert_bool(_hold(progress, 0.85, true)).is_true()


func test_aiming_elsewhere_with_the_key_down_needs_a_new_press() -> void:
	var progress := HoldProgress.new()
	_hold(progress, 0.6, true)
	progress.retarget(true)
	assert_float(progress.fraction(0.8)).is_equal(0.0)
	assert_bool(_hold(progress, 1.0, true)).is_false()
	progress.release()
	assert_bool(_hold(progress, 0.85, true)).is_true()


func test_aiming_elsewhere_with_the_key_up_is_ready() -> void:
	var progress := HoldProgress.new()
	progress.retarget(false)
	assert_bool(_hold(progress, 0.85, true)).is_true()
