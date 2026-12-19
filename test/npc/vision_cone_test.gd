extends GdUnitTestSuite
## Il cono visivo (SPEC §4.1): diretto 60°/6 m, periferia 140°/9 m, più corto guardando in
## basso; scaffali e muri fermano la vista, il bancone solo se sei accovacciato.

var _cone: VisionCone


func before_test() -> void:
	_cone = auto_free(VisionCone.new())


## Dove cade un punto a `distance` metri e `degrees` gradi dallo sguardo (verso -Z).
func _zone_at(distance: float, degrees: float, reach := 1.0) -> VisionCone.Zone:
	var a := deg_to_rad(degrees)
	var target := Vector3(-sin(a), 0, -cos(a)) * distance
	return _cone.zone_in_shape(Vector3.ZERO, Vector3.FORWARD, target, reach)


func test_straight_ahead_and_close_is_direct() -> void:
	assert_int(_zone_at(3.0, 0.0)).is_equal(VisionCone.Zone.DIRECT)
	assert_int(_zone_at(5.9, 29.0)).is_equal(VisionCone.Zone.DIRECT)
	assert_int(_zone_at(5.9, -29.0)).is_equal(VisionCone.Zone.DIRECT)


func test_outside_the_direct_cone_is_periphery() -> void:
	assert_int(_zone_at(3.0, 40.0)).is_equal(VisionCone.Zone.PERIPHERY)
	assert_int(_zone_at(7.0, 0.0)).is_equal(VisionCone.Zone.PERIPHERY)
	assert_int(_zone_at(8.9, -69.0)).is_equal(VisionCone.Zone.PERIPHERY)


func test_behind_or_far_is_not_seen() -> void:
	assert_int(_zone_at(3.0, 75.0)).is_equal(VisionCone.Zone.NONE)
	assert_int(_zone_at(3.0, 180.0)).is_equal(VisionCone.Zone.NONE)
	assert_int(_zone_at(9.5, 0.0)).is_equal(VisionCone.Zone.NONE)


func test_height_does_not_matter() -> void:
	var target := Vector3(0, -0.8, -3.0)
	assert_int(_cone.zone_in_shape(Vector3.ZERO, Vector3.FORWARD, target, 1.0)).is_equal(VisionCone.Zone.DIRECT)


func test_looking_down_sees_only_at_thirty_percent() -> void:
	# 6 m × 0,3 = 1,8 m di cono diretto; 9 m × 0,3 = 2,7 m di periferia.
	assert_int(_zone_at(1.7, 0.0, 0.3)).is_equal(VisionCone.Zone.DIRECT)
	assert_int(_zone_at(2.5, 0.0, 0.3)).is_equal(VisionCone.Zone.PERIPHERY)
	assert_int(_zone_at(3.0, 0.0, 0.3)).is_equal(VisionCone.Zone.NONE)


func test_the_cone_follows_where_it_looks() -> void:
	var head := Node3D.new()
	add_child(head)
	auto_free(head)
	var cone := VisionCone.new()
	head.add_child(cone)
	head.rotation.y = PI / 2.0 # guarda verso -X
	assert_vector(cone.forward()).is_equal_approx(Vector3.LEFT, Vector3.ONE * 0.001)
	head.rotation.x = -0.6 # guarda anche in basso: conta solo la direzione orizzontale
	head.rotation_order = EULER_ORDER_YXZ
	assert_vector(cone.forward()).is_equal_approx(Vector3.LEFT, Vector3.ONE * 0.001)


# --- Linea di vista ---

func _wall(at: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	body.position = at
	add_child(body)
	auto_free(body)
	return body


func _eyes_at(at: Vector3) -> VisionCone:
	var cone := VisionCone.new()
	cone.position = at
	add_child(cone)
	auto_free(cone)
	return cone


func _settle() -> void:
	await get_tree().physics_frame
	await get_tree().physics_frame


func test_a_shelf_in_between_blocks_the_view() -> void:
	var cone := _eyes_at(Vector3(100, 1.62, 0))
	_wall(Vector3(100, 0.9, -2.5), Vector3(1.2, 1.8, 0.4)) # uno scaffale alto 1,8 m
	await _settle()
	var standing := Vector3(100, 1.6, -4.0)
	assert_int(cone.zone_of(standing)).is_equal(VisionCone.Zone.NONE)
	assert_int(cone.zone_of(Vector3(102, 1.6, -4.0))).is_equal(VisionCone.Zone.DIRECT)


func test_low_things_hide_you_only_when_crouching() -> void:
	var cone := _eyes_at(Vector3(200, 1.62, 0))
	_wall(Vector3(200, 0.5, -2.0), Vector3(2.0, 1.0, 0.6)) # un bancone alto 1 m, e tu subito dietro
	await _settle()
	var standing := Vector3(200, Player.STAND_EYES, -2.6)
	var crouching := Vector3(200, Player.CROUCH_EYES, -2.6)
	assert_int(cone.zone_of(standing)).is_equal(VisionCone.Zone.DIRECT)
	assert_int(cone.zone_of(crouching)).is_equal(VisionCone.Zone.NONE)


func test_excluded_bodies_do_not_block() -> void:
	var cone := _eyes_at(Vector3(300, 1.62, 0))
	var body := _wall(Vector3(300, 1.0, -3.0), Vector3(0.7, 2.0, 0.7))
	await _settle()
	var head := Vector3(300, 1.6, -3.0)
	assert_int(cone.zone_of(head)).is_equal(VisionCone.Zone.NONE)
	assert_int(cone.zone_of(head, [body.get_rid()])).is_equal(VisionCone.Zone.DIRECT)
