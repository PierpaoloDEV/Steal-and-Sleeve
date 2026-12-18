extends GdUnitTestSuite
## Il tick va a 10 al secondo qualunque sia il numero di fotogrammi.


func _ticks_in_one_second(fps: int) -> int:
	var clock := TickClock.new()
	var total := 0
	for i in fps:
		total += clock.advance(1.0 / fps)
	return total


func test_ten_ticks_per_second_at_any_fps() -> void:
	for fps in [24, 30, 60, 144, 240]:
		assert_int(_ticks_in_one_second(fps)).override_failure_message("fps %d" % fps).is_equal(10)


func test_slow_frame_runs_several_ticks() -> void:
	var clock := TickClock.new()
	assert_int(clock.advance(0.35)).is_equal(3)
	assert_float(clock.fraction()).is_equal_approx(0.5, 0.0001)


func test_long_freeze_is_capped() -> void:
	var clock := TickClock.new()
	assert_int(clock.advance(5.0)).is_equal(TickClock.MAX_TICKS_PER_FRAME)
	assert_float(clock.fraction()).is_equal(0.0)


func test_negative_delta_is_ignored() -> void:
	var clock := TickClock.new()
	assert_int(clock.advance(-1.0)).is_equal(0)
