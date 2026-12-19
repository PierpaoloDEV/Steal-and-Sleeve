extends GdUnitTestSuite
## Le abitudini del Distratto (SPEC §4.4): telefono → sospiro → occhiata → cassa → occhiata,
## con i suoi tempi; col telefono e alla cassa guarda in basso.

const H := DistractedRoutine.Habit

var _routine: DistractedRoutine
var _started: Array[int] = []


func before_test() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	_routine = DistractedRoutine.new(rng)
	_started.clear()
	_routine.habit_started.connect(func(habit: int) -> void: _started.append(habit))


func _advance(seconds: float) -> void:
	for i in roundi(seconds / 0.05):
		_routine.update(0.05)


## Va avanti fino alla prossima abitudine e dice quanto è durata quella di prima.
func _next() -> float:
	var length := _routine.time_left()
	_routine.update(length + 0.001)
	return length


func test_starts_on_the_phone_looking_down() -> void:
	assert_int(_routine.habit).is_equal(H.PHONE)
	assert_float(_routine.look_down).is_equal(1.0)
	assert_float(_routine.time_left()).is_between(5.0, 7.5)


func test_habits_follow_the_fixed_order() -> void:
	for i in 10:
		_next()
	assert_array(_started).contains_exactly([
		H.SIGH, H.GLANCE, H.REGISTER, H.GLANCE, H.PHONE,
		H.SIGH, H.GLANCE, H.REGISTER, H.GLANCE, H.PHONE,
	])


func test_each_habit_lasts_its_time() -> void:
	for round_ in 5:
		assert_float(_next()).is_between(5.0, 7.5) # telefono
		assert_float(_next()).is_equal_approx(0.9, 0.01) # sospiro
		assert_float(_next()).is_equal_approx(3.2, 0.01) # occhiata
		assert_float(_next()).is_between(3.5, 5.5) # cassa
		assert_float(_next()).is_equal_approx(3.2, 0.01) # occhiata


func test_the_glance_looks_up_and_sweeps_from_side_to_side() -> void:
	_next()
	_next()
	assert_int(_routine.habit).is_equal(H.GLANCE)
	assert_float(_routine.look_down).is_equal(0.0)
	var start := _routine.turn
	_advance(3.1)
	var end := _routine.turn
	assert_float(absf(end - start)).is_greater(1.5)
	_next()
	assert_int(_routine.habit).is_equal(H.REGISTER)
	assert_float(_routine.look_down).is_greater(0.5)
	_next()
	# La seconda occhiata va dall'altra parte.
	_advance(3.1)
	assert_float(signf(_routine.turn)).is_equal(-signf(end))


func test_restart_goes_back_to_the_phone() -> void:
	_next()
	_next()
	_routine.restart()
	assert_int(_routine.habit).is_equal(H.PHONE)
