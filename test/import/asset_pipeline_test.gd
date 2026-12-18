extends GdUnitTestSuite
## La pipeline Blender → Godot (SPEC §13): ogni materiale `palette` diventa quello condiviso,
## i suffissi creano le collisioni giuste, scala, origine e assi arrivano intatti.
## I `.glb` si rifanno con gli script in `blender/` (vedi blender/README.md).

const PALETTE := preload("res://assets/materials/palette.tres")
const PALETTE_PNG := "res://assets/textures/palette.png"
const FIXTURE := "res://test/fixtures/import_check.glb"
const SHELF := "res://assets/models/shelf_small.glb"
const MODEL_DIRS := ["res://assets/models", "res://test/fixtures"]


func _instance(path: String) -> Node3D:
	return auto_free((load(path) as PackedScene).instantiate())


func _meshes(node: Node) -> Array[MeshInstance3D]:
	var found: Array[MeshInstance3D] = []
	if node is MeshInstance3D:
		found.append(node)
	for child in node.get_children():
		found.append_array(_meshes(child))
	return found


func _shapes(node: Node) -> Array[Shape3D]:
	var found: Array[Shape3D] = []
	if node is CollisionShape3D:
		found.append(node.shape)
	for child in node.get_children():
		found.append_array(_shapes(child))
	return found


## Ingombro delle mesh di `node` nello spazio della radice della scena.
func _bounds(root: Node3D, node: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for mesh in _meshes(node):
		var local := _to_root(root, mesh) * mesh.get_aabb()
		box = local if first else box.merge(local)
		first = false
	return box


func _to_root(root: Node3D, node: Node3D) -> Transform3D:
	var xform := Transform3D.IDENTITY
	var current: Node = node
	while current != root:
		xform = (current as Node3D).transform * xform
		current = current.get_parent()
	return xform


func test_palette_material_is_nearest_on_the_shared_png() -> void:
	assert_int(PALETTE.texture_filter).is_equal(BaseMaterial3D.TEXTURE_FILTER_NEAREST)
	assert_str(PALETTE.albedo_texture.resource_path).is_equal(PALETTE_PNG)
	assert_vector(Vector2(PALETTE.albedo_texture.get_size())).is_equal(Vector2(256, 256))


func test_every_palette_surface_uses_the_shared_material() -> void:
	for path in [FIXTURE, SHELF]:
		var meshes := _meshes(_instance(path))
		assert_array(meshes).override_failure_message(path).is_not_empty()
		for mesh in meshes:
			for surface in mesh.mesh.get_surface_count():
				var material := mesh.get_active_material(surface)
				assert_bool(material == PALETTE) \
					.override_failure_message("%s: %s" % [path, mesh.name]).is_true()


func test_no_palette_copy_is_extracted_next_to_the_models() -> void:
	for dir in MODEL_DIRS:
		for file in DirAccess.get_files_at(dir):
			assert_bool(file.get_extension() in ["png", "jpg", "tres", "res"]) \
				.override_failure_message("%s/%s" % [dir, file]).is_false()


func test_col_suffix_keeps_the_mesh_and_adds_a_concave_body() -> void:
	var box := _instance(FIXTURE).find_child("box_col") as MeshInstance3D
	assert_object(box).is_not_null()
	var shapes := _shapes(box)
	assert_int(shapes.size()).is_equal(1)
	assert_object(shapes[0]).is_instanceof(ConcavePolygonShape3D)
	assert_object(box.find_child("*", true, false) as StaticBody3D).is_not_null()


func test_colonly_suffix_leaves_only_a_concave_body() -> void:
	var body := _instance(FIXTURE).find_child("box_colonly")
	assert_object(body).is_instanceof(StaticBody3D)
	assert_array(_meshes(body)).is_empty()
	var shapes := _shapes(body)
	assert_int(shapes.size()).is_equal(1)
	assert_object(shapes[0]).is_instanceof(ConcavePolygonShape3D)


func test_convcol_suffix_keeps_the_mesh_and_adds_a_convex_body() -> void:
	var box := _instance(FIXTURE).find_child("box_convcol")
	assert_object(box).is_instanceof(MeshInstance3D)
	var shapes := _shapes(box)
	assert_int(shapes.size()).is_equal(1)
	assert_object(shapes[0]).is_instanceof(ConvexPolygonShape3D)


func test_blender_front_arrives_as_plus_z() -> void:
	# In Blender il segnaposto sta a (0, -1, 0) cioè davanti, verso la vista frontale.
	var root := _instance(FIXTURE)
	var marker := root.find_child("front_marker") as Node3D
	var center := _bounds(root, marker).get_center()
	assert_vector(center).is_equal_approx(Vector3(0, 0.1, 1), Vector3.ONE * 0.001)


func test_shelf_is_life_size_with_origin_at_the_base() -> void:
	var root := _instance(SHELF)
	var box := _bounds(root, root)
	assert_vector(box.size).is_equal_approx(Vector3(1.2, 1.8, 0.4), Vector3.ONE * 0.001)
	assert_vector(box.position).is_equal_approx(Vector3(-0.6, 0, -0.2), Vector3.ONE * 0.001)


func test_shelf_has_a_collision_body() -> void:
	var shapes := _shapes(_instance(SHELF))
	assert_array(shapes).is_not_empty()
