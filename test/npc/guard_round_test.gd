extends GdUnitTestSuite
## Il giro del controllore (SPEC §4.4), senza scene.


func _round() -> GuardRound:
	return GuardRound.new(PackedVector3Array([Vector3.ZERO, Vector3(5, 0, 0), Vector3(5, 0, 5)]))


func test_at_each_crossing_it_looks_right_then_left_for_two_seconds() -> void:
	var tour := _round()
	tour.arrived()
	assert_int(tour.step).is_equal(GuardRound.Step.LOOK)
	tour.update(0.5)
	assert_float(tour.turn).is_less(0.0)
	tour.update(1.0)
	assert_float(tour.turn).is_greater(0.0)
	tour.update(0.49)
	assert_int(tour.step).is_equal(GuardRound.Step.LOOK)
	tour.update(0.02)
	assert_int(tour.step).is_equal(GuardRound.Step.WALK)
	assert_vector(tour.goal()).is_equal(Vector3(5, 0, 0))


func test_the_round_starts_over() -> void:
	var tour := _round()
	for i in 3:
		assert_int(tour.target).is_equal(i)
		tour.arrived()
		tour.update(GuardRound.LOOK_SECONDS)
	assert_int(tour.target).is_equal(0)


func test_a_detour_goes_there_and_then_back_to_the_same_round() -> void:
	var tour := _round()
	tour.arrived()
	tour.update(GuardRound.LOOK_SECONDS)
	tour.detour_to(Vector3(9, 0, 9))
	assert_vector(tour.goal()).is_equal(Vector3(9, 0, 9))
	tour.arrived()
	tour.update(GuardRound.LOOK_SECONDS)
	assert_bool(tour.is_detouring()).is_false()
	assert_vector(tour.goal()).is_equal(Vector3(5, 0, 0))
