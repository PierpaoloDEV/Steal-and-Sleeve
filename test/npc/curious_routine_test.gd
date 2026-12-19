extends GdUnitTestSuite
## Le abitudini del Curioso (SPEC §4.4): cassa 3–5 s, occhiata dritta a te 1,5–2 s, e così via.

const H := CuriousRoutine.Habit

var _routine: CuriousRoutine


func before_test() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	_routine = CuriousRoutine.new(rng)


func _next() -> void:
	_routine.update(_routine.time_left() + 0.001)


func test_starts_at_the_register_looking_down() -> void:
	assert_int(_routine.habit).is_equal(H.REGISTER)
	assert_float(_routine.time_left()).is_between(3.0, 5.0)
	assert_float(_routine.look_down).is_greater(0.5)
	assert_bool(_routine.watches_player).is_false()
	assert_bool(_routine.on_phone()).is_false()


func test_alternates_register_and_looks_at_you() -> void:
	for i in 6:
		_next()
		assert_int(_routine.habit).is_equal(H.LOOK)
		assert_bool(_routine.watches_player).is_true()
		assert_float(_routine.look_down).is_equal(0.0)
		assert_float(_routine.time_left()).is_between(1.5, 2.0)
		_next()
		assert_int(_routine.habit).is_equal(H.REGISTER)
		assert_float(_routine.time_left()).is_between(3.0, 5.0)


func test_restart_goes_back_to_the_register() -> void:
	_next()
	_routine.restart()
	assert_int(_routine.habit).is_equal(H.REGISTER)
	assert_bool(_routine.watches_player).is_false()
