extends GdUnitTestSuite
## Il movimento fluido (#247): quello che si vede scorre tra un passo di fisica e l'altro, il posto vero no.

var _mover: Node3D
var _shown: Node3D
var _smooth: SmoothMotion


func before_test() -> void:
	_mover = auto_free(Node3D.new())
	_shown = Node3D.new()
	_shown.position = Vector3(0, 1.5, 0)
	_mover.add_child(_shown)
	add_child(_mover)
	_smooth = SmoothMotion.of(_shown)
	# I passi li fa il test: il momento in cui cadono i fotogrammi veri non conta.
	_smooth.set_process(false)
	get_tree().physics_frame.disconnect(_smooth._before_step)


func after_test() -> void:
	# `_exit_tree` si scollega da qui.
	get_tree().physics_frame.connect(_smooth._before_step)


## Un passo di fisica che sposta chi si muove di `by`, e il fotogramma dopo.
func _step(by: Vector3) -> void:
	_smooth._before_step()
	_mover.position += by
	_smooth._process(0.0)


func test_between_two_steps_it_is_on_the_way() -> void:
	_step(Vector3(0.1, 0, 0))
	var part := Engine.get_physics_interpolation_fraction()
	assert_vector(_shown.global_position).is_equal_approx(Vector3(0.1 * part, 1.5, 0), Vector3.ONE * 0.0001)


func test_the_true_place_is_back_before_every_step() -> void:
	for i in 50:
		_step(Vector3(0.1, 0, 0.05))
	_smooth._before_step()
	assert_vector(_shown.position).is_equal(Vector3(0, 1.5, 0))
	assert_vector(_mover.position).is_equal_approx(Vector3(5, 0, 2.5), Vector3.ONE * 0.0001)


func test_a_turned_mover_goes_the_right_way() -> void:
	_mover.rotation.y = PI / 2.0
	_step(Vector3(0.1, 0, 0))
	assert_float(_shown.global_position.z).is_equal_approx(0.0, 0.0001)
	assert_float(_shown.global_position.x).is_between(-0.0001, 0.1001)


func test_a_teleport_does_not_slide() -> void:
	_step(Vector3(0.1, 0, 0))
	_step(Vector3(20, 0, 0))
	assert_vector(_shown.global_position).is_equal_approx(Vector3(20.1, 1.5, 0), Vector3.ONE * 0.0001)
	assert_vector(_shown.position).is_equal(Vector3(0, 1.5, 0))


func test_settle_lets_the_place_be_changed() -> void:
	_step(Vector3(0.1, 0, 0))
	_smooth.settle()
	_shown.position = Vector3(0, 0.8, 0)
	_smooth._before_step()
	assert_vector(_shown.position).is_equal(Vector3(0, 0.8, 0))
