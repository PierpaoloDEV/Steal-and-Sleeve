extends GdUnitTestSuite
## Il cono degli Occhiali disegnato a terra (SPEC §4.1, §9.1.3): pieno il diretto, a righe la
## periferia, e un muro davanti lo taglia anche negli occhiali.

var _root: Node3D
var _cone: VisionCone
var _view: ConeView


func before_test() -> void:
	_root = auto_free(Node3D.new())
	add_child(_root)
	_cone = VisionCone.new()
	_cone.position = Vector3(0, 1.6, 0)
	_root.add_child(_cone)
	_view = ConeView.new()
	_root.add_child(_view)


## Un muro largo che taglia la vista a `distance` metri davanti (-Z).
func _wall(distance: float) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(30, 4, 0.2)
	shape.shape = box
	body.add_child(shape)
	body.position = Vector3(0, 2, -distance - 0.1)
	_root.add_child(body)
	await get_tree().physics_frame
	await get_tree().physics_frame


func test_in_the_open_the_direct_cone_reaches_its_length() -> void:
	_view.redraw(_cone, 0.0, false)
	assert_float(_view.direct_reach()).is_equal_approx(_cone.direct_range, 0.05)
	assert_int(_view.triangle_count()).is_greater(0)


func test_a_wall_cuts_the_cone() -> void:
	await _wall(3.0)
	_view.redraw(_cone, 0.0, true)
	# Il cono si ferma al muro: lo spicchio più lungo non arriva oltre ~3 m in obliquo.
	assert_float(_view.direct_reach()).is_less(3.0 / cos(deg_to_rad(_cone.direct_angle / 2.0)) + 0.05)


func test_the_periphery_adds_its_own_stripes() -> void:
	_view.redraw(_cone, 0.0, false)
	var direct := _view.triangle_count()
	_view.redraw(_cone, 0.0, true)
	assert_int(_view.triangle_count()).is_greater(direct)
	# La periferia ha il suo materiale a righe, il diretto è pieno.
	var mesh := _view.mesh as ImmediateMesh
	var striped: float = (mesh.surface_get_material(1) as ShaderMaterial).get_shader_parameter("stripes")
	var solid: float = (mesh.surface_get_material(0) as ShaderMaterial).get_shader_parameter("stripes")
	assert_float(striped).is_greater(0.0)
	assert_float(solid).is_equal(0.0)


func test_looking_down_shortens_the_drawing() -> void:
	_cone.reach = 0.3
	_view.redraw(_cone, 0.0, false)
	assert_float(_view.direct_reach()).is_equal_approx(_cone.direct_range * 0.3, 0.05)
