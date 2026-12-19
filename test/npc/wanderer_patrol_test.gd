extends GdUnitTestSuite
## Il giro del Girovago (SPEC §4.4): di sosta in sosta, a ogni sosta sistema 2–3,5 s, e ogni
## tanto torna indietro.

var _patrol: WandererPatrol
var _turned := 0


func _stops(count: int) -> Array[Transform3D]:
	var stops: Array[Transform3D] = []
	for i in count:
		stops.append(Transform3D(Basis.IDENTITY, Vector3(i * 2.0, 0, 0)))
	return stops


func before_test() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	_patrol = WandererPatrol.new(_stops(5), 1, rng)
	_turned = 0
	_patrol.turned_back.connect(func() -> void: _turned += 1)


func test_walks_to_the_first_stop() -> void:
	assert_int(_patrol.step).is_equal(WandererPatrol.Step.WALK)
	assert_that(_patrol.goal()).is_equal(Vector3(2, 0, 0))
	# Camminando il tempo non conta: si riparte solo dopo aver sistemato.
	_patrol.update(10.0)
	assert_int(_patrol.target).is_equal(1)


func test_tidies_then_moves_on() -> void:
	_patrol.arrived()
	assert_int(_patrol.step).is_equal(WandererPatrol.Step.TIDY)
	assert_float(_patrol.time_left()).is_between(2.0, 3.5)
	assert_that(_patrol.facing()).is_equal(Vector3.FORWARD)
	_patrol.update(_patrol.time_left() + 0.01)
	assert_int(_patrol.step).is_equal(WandererPatrol.Step.WALK)
	assert_int(absi(_patrol.target - 1)).is_equal(1)


func test_goes_round_and_sometimes_turns_back() -> void:
	var visited: Array[int] = []
	for i in 60:
		_patrol.arrived()
		_patrol.update(4.0)
		visited.append(_patrol.target)
	assert_int(_turned).is_greater(0)
	assert_int(_turned).is_less(30)
	# Sempre da una sosta a quella accanto, girando in tondo.
	var previous := 1
	for target in visited:
		assert_int(mini(posmod(target - previous, 5), posmod(previous - target, 5))).is_equal(1)
		previous = target
	for stop in 5:
		assert_bool(visited.has(stop)).is_true()
