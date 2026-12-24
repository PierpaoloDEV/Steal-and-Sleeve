extends GdUnitTestSuite
## I personaggi risparmiano CPU quando non si notano (SPEC §12.6): da lontano, dietro la camera, nascosti.

const CUSTOMER := preload("res://scenes/npc/visual/customer_model.tscn")

var _viewer: Camera3D
var _model: CustomerModel


func before_test() -> void:
	_viewer = auto_free(Camera3D.new())
	add_child(_viewer)
	_viewer.make_current()
	_model = auto_free(CUSTOMER.instantiate())
	add_child(_model)
	_model.set_motion(CharacterModel.Motion.WALK)


func _pose() -> Array:
	var skeleton := _model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	return range(skeleton.get_bone_count()).map(func(i: int) -> Transform3D: return skeleton.get_bone_pose(i))


func test_the_skeleton_slows_down_with_distance() -> void:
	# La camera guarda verso -Z.
	_viewer.position = Vector3(0, 1.6, 3)
	assert_float(_model.step_for(_viewer)).is_equal(0.0)
	_viewer.position.z = 15
	assert_float(_model.step_for(_viewer)).is_equal(CharacterModel.FAR_STEP)
	_viewer.position.z = 40
	assert_float(_model.step_for(_viewer)).is_equal(CharacterModel.FAR_AWAY_STEP)
	_viewer.position.z = -15
	assert_float(_model.step_for(_viewer)).is_equal(CharacterModel.UNSEEN_STEP)
	assert_float(_model.step_for(null)).is_equal(0.0)


func test_it_walks_when_shown_and_rests_when_hidden() -> void:
	_viewer.position = Vector3(0, 1.6, 3)
	for i in 20:
		await get_tree().process_frame
	var before := _pose()
	for i in 10:
		await get_tree().process_frame
	assert_array(_pose()).is_not_equal(before)
	_model.visible = false
	before = _pose()
	for i in 10:
		await get_tree().process_frame
	assert_array(_pose()).is_equal(before)
