extends GdUnitTestSuite
## La folla della Fiera (SPEC §7.1): quanti sono, dove camminano, che restano solo di scena.

const CITY := "res://scenes/city/city.tscn"
const FairBench := preload("res://tools/fair_bench/fair_bench.gd")
const STEP := 0.1

var _city: City
var _run: Run
var _player: Player
var _crowd: FairCrowd


func before_test() -> void:
	_run = FairBench.sunday(2)
	Game.start(_run)
	var runner := scene_runner(CITY)
	_city = runner.scene() as City
	_player = runner.find_child("Player") as Player
	_player.set_physics_process(false)
	_run.open_shop()
	await _frames(3)
	_crowd = _city.fair.get_node("Crowd") as FairCrowd
	# Il tempo lo fa andare il test.
	_crowd.set_physics_process(false)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func test_at_most_thirty_people_counting_the_staff() -> void:
	assert_int(_crowd.visitors.size() + _city.fair.staff().size()).is_equal(FairCrowd.MOST_PEOPLE)
	var outside := _crowd.visitors.filter(func(v: FairVisitor) -> bool:
		return not _city.fair.contains(v.global_position))
	assert_int(outside.size()).is_equal(FairCrowd.IN_SQUARE)


func test_they_walk_around_without_going_through_furniture() -> void:
	var space := _city.get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	query.shape = ball
	query.exclude = [_player.get_rid()]
	for person in _city.fair.staff():
		for body: Node in person.find_children("*", "CollisionObject3D", true, false):
			query.exclude += [(body as CollisionObject3D).get_rid()]
	# Scaffali e bancarelle si toccano davvero: se no il controllo qui sotto non direbbe niente.
	var shelf := _city.fair.shelf_front(0)
	ball.radius = 0.3
	for solid: Vector3 in [shelf.origin - shelf.basis.z * 0.8, _city.fair.to_global(Vector3(FairCrowd.STALLS[0], 0, 18.4))]:
		query.transform.origin = Vector3(solid.x, 0.8, solid.z)
		assert_array(space.intersect_shape(query)).is_not_empty()
	ball.radius = 0.15
	var walked: Array[float] = []
	var stops: Array[int] = []
	walked.resize(_crowd.visitors.size())
	stops.resize(_crowd.visitors.size())
	for step in 600:
		var before := _crowd.visitors.map(func(v: FairVisitor) -> Vector3: return v.position)
		var walking := _crowd.visitors.map(func(v: FairVisitor) -> bool: return v.is_walking())
		_crowd.advance(STEP)
		for i in _crowd.visitors.size():
			var visitor := _crowd.visitors[i]
			walked[i] += visitor.position.distance_to(before[i])
			stops[i] += int(walking[i] and not visitor.is_walking())
			query.transform.origin = visitor.model.global_position + Vector3.UP * 0.8
			var hits := space.intersect_shape(query)
			assert_array(hits).override_failure_message("%s dentro %s in %s" % [visitor.name,
					hits.map(func(h: Dictionary) -> String: return str(h.collider)), visitor.position]).is_empty()
	for i in walked.size():
		assert_float(walked[i]).is_greater(3.0)
		assert_int(stops[i]).is_greater(0)


func test_they_do_not_stand_on_each_other() -> void:
	for step in 300:
		_crowd.advance(STEP)
		for a in _crowd.visitors:
			for b in _crowd.visitors:
				if a != b:
					assert_float(a.goal.origin.distance_to(b.goal.origin)).is_greater_equal(FairCrowd.ELBOW_ROOM)


## Le facce e i capelli delle altre persone non restano nascosti lì a occupare la scheda video.
func test_they_carry_only_their_own_parts() -> void:
	for visitor in _crowd.visitors:
		var head := visitor.model.get_node(CustomerModel.SKELETON + "head")
		var faces := head.get_children().filter(func(n: Node) -> bool: return n.name.begins_with("Look"))
		assert_bool(faces.all(func(n: Node) -> bool: return String(n.name).trim_suffix("Far") == "Look%d" % visitor.model.person)).is_true()
		assert_bool((faces[0] as Node3D).visible).is_true()


## Senza corpo fisico non coprono la vista, non fermano il giocatore e non si mettono davanti alle bustine.
func test_they_have_no_body() -> void:
	assert_array(_crowd.find_children("*", "CollisionObject3D", true, false)).is_empty()


func test_who_is_browsing_makes_way_for_the_player() -> void:
	var visitor := _crowd.visitors[FairCrowd.IN_SQUARE]
	_player.global_position = visitor.global_position + _city.fair.global_basis * visitor.goal.basis.z * 0.8
	for step in 100:
		_crowd.advance(STEP)
	assert_float(visitor.global_position.distance_to(_player.global_position)).is_greater(FairCrowd.MAKE_WAY)


func test_they_leave_the_run_alone() -> void:
	var before := JSON.stringify(_run.to_dict())
	for step in 300:
		_crowd.advance(STEP)
	assert_str(JSON.stringify(_run.to_dict())).is_equal(before)


func test_they_are_there_only_while_the_fair_is_open() -> void:
	assert_bool(_crowd.visible).is_true()
	_player.global_position = _city.fair.door_inside()
	_run.close_shops()
	_crowd._physics_process(STEP)
	# Con te dentro restano, come chi gioca ai tavoli.
	assert_bool(_crowd.visible).is_true()
	_player.global_position = _city.your_shop.home_spot()
	_crowd._physics_process(STEP)
	assert_bool(_crowd.visible).is_false()
