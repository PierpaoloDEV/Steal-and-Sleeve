extends GdUnitTestSuite
## Merce, chiave, nascondigli, telecamera e attrezzi del ladro (guida di stile §1): stanno nel budget, la
## bustina è quella che gli scaffali e il banco si aspettano e la chiave si vede in ogni nascondiglio.

const VISUAL := "res://scenes/city/visual/%s.tscn"
const PACK := preload("res://assets/meshes/pack.tres")
const LYING_PACK := preload("res://assets/meshes/pack_goods.tres")
## Gli oggetti piccoli stanno in 600 triangoli; mobili e vortici, che si vedono uno alla volta, in di più.
const BUDGET: Dictionary[String, int] = {
	"pack": 600, "box": 600, "key": 600, "grenade": 600,
	"key_spot_doormat": 600, "key_spot_register": 600,
	"key_spot_drawer": 1600, "key_spot_jacket": 1600, "key_spot_vase": 1600,
	"security_camera": 1100,
	"vortex_tornado": 2000, "vortex_drain": 2000, "vortex_black_hole": 2000,
}
const VACUUM_BUDGET := 1800
const KEY_SPOTS: Array[String] = ["doormat", "drawer", "jacket", "register", "vase"]
const LIBRARY := "res://assets/materials/"


func test_every_object_is_within_the_budget_and_uses_the_library() -> void:
	var scenes: Dictionary[String, int] = {"res://scenes/player/visual/vacuum.tscn": VACUUM_BUDGET}
	for scene in BUDGET:
		scenes[VISUAL % scene] = BUDGET[scene]
	for path in scenes:
		var root := auto_free((load(path) as PackedScene).instantiate()) as Node3D
		var triangles := 0
		for part: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			triangles += _triangles(part.mesh)
			for surface in part.mesh.get_surface_count():
				assert_str(part.mesh.surface_get_material(surface).resource_path) \
						.override_failure_message("%s: %s ha un materiale suo" % [path, part.name]).starts_with(LIBRARY)
		assert_int(triangles).override_failure_message("%s: %d triangoli" % [path, triangles]) \
				.is_between(1, scenes[path])


## Bustine e box si disegnano a migliaia: la bustina resta leggera e ha un materiale solo.
func test_the_pack_is_light_and_as_big_as_the_shelves_expect() -> void:
	assert_int(PACK.get_surface_count()).is_equal(1)
	assert_int(_triangles(PACK)).is_less(250)
	assert_vector(PACK.get_aabb().size).is_equal_approx(Shop.PACK_SIZE, Vector3.ONE * 0.001)
	assert_vector(PACK.get_aabb().get_center()).is_equal_approx(Vector3.ZERO, Vector3.ONE * 0.001)
	# Il colore di quella dei nastri è dell'istanza: serve un materiale che lo legga.
	var foil := LYING_PACK.surface_get_material(0) as StandardMaterial3D
	assert_bool(foil.vertex_color_use_as_albedo).is_true()


## Al banco la striscia si stacca dove il modello ha il taglio: nessun triangolo sta a cavallo.
func test_the_strip_is_cut_along_an_edge() -> void:
	var cut := Shop.PACK_SIZE.y / 2.0 - Workbench.STRIP
	var faces := PACK.get_faces()
	var above := 0
	for i in range(0, faces.size(), 3):
		var low := minf(faces[i].y, minf(faces[i + 1].y, faces[i + 2].y))
		var high := maxf(faces[i].y, maxf(faces[i + 1].y, faces[i + 2].y))
		assert_bool(low > cut - 0.0005 or high < cut + 0.0005).is_true()
		above += int(low > cut - 0.0005)
	assert_int(above).is_greater(0)


## La chiave posata nel nascondiglio non è sepolta: guardandola da sopra o da davanti se ne vede più di metà.
func test_the_key_shows_in_every_hiding_place() -> void:
	var key := auto_free((load(VISUAL % "key") as PackedScene).instantiate()) as Node3D
	var points := PackedVector3Array()
	_faces(key.get_node("Mesh"), (key.get_node("Mesh") as Node3D).transform, points)
	for spot in KEY_SPOTS:
		var hiding := auto_free((load(VISUAL % ("key_spot_" + spot)) as PackedScene).instantiate()) as Node3D
		var at := (hiding.get_node("KeySpot") as Node3D).transform
		var walls := PackedVector3Array()
		_faces(hiding, Transform3D.IDENTITY, walls)
		var eye := at.origin + (Vector3(0, 0.3, 1.2) if spot == "jacket" else Vector3(0, 1.1, 0.6))
		var seen := 0
		var count := 0
		for i in range(0, points.size(), 9):
			var point := at * points[i]
			count += 1
			seen += int(not _blocked(eye, point + (eye - point).normalized() * 0.03, walls))
		assert_float(float(seen) / count).override_failure_message("%s: se ne vede %d su %d" % [spot, seen, count]) \
				.is_greater(0.5)


func _blocked(from: Vector3, to: Vector3, faces: PackedVector3Array) -> bool:
	for i in range(0, faces.size(), 3):
		if Geometry3D.segment_intersects_triangle(from, to, faces[i], faces[i + 1], faces[i + 2]) != null:
			return true
	return false


func _faces(node: Node, to_root: Transform3D, out: PackedVector3Array) -> void:
	if node is MeshInstance3D:
		out.append_array(to_root * (node as MeshInstance3D).mesh.get_faces())
	for child in node.get_children():
		if child is Node3D:
			_faces(child, to_root * (child as Node3D).transform, out)


func _triangles(mesh: Mesh) -> int:
	@warning_ignore("integer_division")
	return mesh.get_faces().size() / 3
