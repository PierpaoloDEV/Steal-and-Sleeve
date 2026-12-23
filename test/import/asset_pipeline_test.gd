extends GdUnitTestSuite
## La pipeline Blender → Godot (SPEC §13, guida di stile §3): ogni materiale chiamato come uno
## della libreria diventa quello condiviso, i nomi sconosciuti si segnalano, i suffissi creano
## le collisioni giuste, scala, origine e assi arrivano intatti.
## I `.glb` si rifanno con gli script in `blender/` (vedi blender/README.md).

const PostImport := preload("res://scripts/import/material_post_import.gd")
const LIBRARY := "res://assets/materials"
const FIXTURE := "res://test/fixtures/import_check.glb"
const SHELF := "res://assets/models/shelf_small.glb"
const KAYKIT := "res://assets/models/kaykit_cabinet.glb"
const MODEL_DIRS := ["res://assets/models", "res://test/fixtures"]
## Le famiglie della guida di stile §3 e i materiali del colore del negozio.
const REQUIRED := [
	"plastic_cream", "plastic_glossy_cream", "fabric_shirt", "wood_light", "wood_dark",
	"paint_cream", "metal_steel", "metal_gold", "foil", "glass", "paper_cream", "rubber_dark",
	"emissive_warm", "plaster_warm", "paint_shop", "fabric_shop", "plastic_shop",
]
## Budget di triangoli di un mobile grande (guida di stile §1).
const LARGE_FURNITURE_TRIS := 4000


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


func _materials(path: String) -> Array[Material]:
	var found: Array[Material] = []
	for mesh in _meshes(_instance(path)):
		for surface in mesh.mesh.get_surface_count():
			found.append(mesh.get_active_material(surface))
	return found


func _library(name: String) -> Material:
	return load("%s/%s.tres" % [LIBRARY, name])


func test_library_has_every_family_of_the_style_guide() -> void:
	for name in REQUIRED:
		var material := _library(name) as StandardMaterial3D
		assert_object(material).override_failure_message(name).is_not_null()
		assert_str(material.resource_name).is_equal(name)


func test_every_surface_uses_a_shared_library_material() -> void:
	for path in [FIXTURE, SHELF, KAYKIT]:
		var materials := _materials(path)
		assert_array(materials).override_failure_message(path).is_not_empty()
		for material in materials:
			assert_str(material.resource_path).override_failure_message(path) \
				.is_equal("%s/%s.tres" % [LIBRARY, material.resource_name])


func test_two_materials_on_one_mesh_are_both_replaced() -> void:
	var mesh := _instance(FIXTURE).find_child("two_materials") as MeshInstance3D
	var materials := []
	for surface in mesh.mesh.get_surface_count():
		materials.append(mesh.get_active_material(surface))
	assert_array(materials).contains_exactly_in_any_order(
		[_library("wood_light"), _library("metal_steel")])


func test_shelf_uses_the_shop_colour_and_wood() -> void:
	var materials := _materials(SHELF)
	assert_array(materials).contains([_library("paint_shop"), _library("wood_light")])


func _box_with(material_name: String) -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, BoxMesh.new().get_mesh_arrays())
	var material := StandardMaterial3D.new()
	material.resource_name = material_name
	mesh.surface_set_material(0, material)
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	return instance


func test_unknown_material_names_are_reported_and_kept() -> void:
	var root: Node3D = auto_free(Node3D.new())
	var odd := _box_with("not_in_library")
	var original := odd.mesh.surface_get_material(0)
	var twin := _box_with("not_in_library")
	var known := _box_with("wood_light.001")  # doppione di Blender
	for child in [odd, twin, known]:
		root.add_child(child)
	var unknown := PostImport.apply_library(root)
	assert_array(Array(unknown)).contains_exactly(["not_in_library"])
	assert_object(odd.mesh.surface_get_material(0)).is_same(original)
	assert_object(known.mesh.surface_get_material(0)).is_same(_library("wood_light"))


func test_no_material_copy_is_extracted_next_to_the_models() -> void:
	for dir in MODEL_DIRS:
		for file in DirAccess.get_files_at(dir):
			assert_bool(file.get_extension() in ["png", "jpg", "tres", "res"]) \
				.override_failure_message("%s/%s" % [dir, file]).is_false()


func test_shop_furniture_is_within_the_large_furniture_budget() -> void:
	for path: String in [SHELF, "res://assets/models/shelf_long.glb", "res://assets/models/game_table.glb"]:
		var triangles := 0
		for mesh in _meshes(_instance(path)):
			for surface in mesh.mesh.get_surface_count():
				triangles += mesh.mesh.surface_get_array_index_len(surface) / 3
		assert_int(triangles).override_failure_message("%s: %d" % [path, triangles]) \
				.is_less_equal(LARGE_FURNITURE_TRIS)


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


func test_external_model_is_life_size_with_origin_at_the_base() -> void:
	var root := _instance(KAYKIT)
	var box := _bounds(root, root)
	assert_float(box.position.y).is_equal_approx(0.0, 0.001)
	assert_float(box.size.y).is_equal_approx(0.81, 0.01)
	assert_array(_shapes(root)).is_not_empty()
