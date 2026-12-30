extends GdUnitTestSuite
## Il tuo negozio e il retrobottega (guida di stile §1 e §5): stanno nel budget, non coprono scritte e
## Polaroid, e i moduli del retrobottega riempiono i muri a ogni livello, anche oltre il Capannone.

const HOME := "res://scenes/home/visual/%s.tscn"
## I triangoli che ogni scena può avere al massimo (guida di stile §1).
const BUDGET: Dictionary[String, int] = {
	"your_shop_building": 18000, "your_shop_decor": 4500, "display_case": 2000, "covered_display": 4000, "sealed_shelf": 2000,
	"sign": 600, "chute": 1500, "workbench": 4000, "lectern": 2500, "pin_board": 1500,
	"achievements_board": 1500, "trophy_shelf": 1000, "deed_frame": 600, "name_plate": 600,
	"auction_stand": 1500, "polaroid": 200, "wall_tablet": 2000, "trophy_villa": 1500, "trophy_yacht": 1500,
	"trophy_castle": 1500, "trophy_island": 1500,
}
## Facciata (muro e vetrine) e locale (arredo fisso e lampade), dentro `your_shop.glb`.
const FACADE := 8000
const INTERIOR := 10000
## Una stanza del retrobottega col suo garage; dal Capannone in poi è grande come tre Megastore.
const BACKROOM := 10000
const HALL := 16000
## Sotto questa altezza sui muri del retrobottega niente sporge: ci stanno banco, leggio e macchinari.
const HEAD_HEIGHT := 2.0
const FLAT := 0.0205
## Quanto una capriata può entrare nel muro che la regge (spesso 20 cm).
const INTO_WALL := 0.05
## Le scritte e i posti che un modello non deve coprire.
const READABLE: Dictionary[String, Array] = {
	"sign": ["Inside", "Outside"], "name_plate": ["Words"], "covered_display": ["Words"], "deed_frame": ["Words", "Stamp"],
	"achievements_board": ["Title", "Count", "Row0", "Row1", "Row2", "Row3", "Row4"],
	"pin_board": ["NoteSpot", "PhotoSpot0", "PhotoSpot3", "PhotoSpot5", "PhotoSpot8", "PhotoSpot11"],
	"your_shop_decor": ["NeonSign/Words", "Boutique/Words"],
	"trophy_villa": ["Words"], "trophy_yacht": ["Words"], "trophy_castle": ["Words"], "trophy_island": ["Words"],
}


func _scene(name: String) -> Node3D:
	return auto_free((load(HOME % name) as PackedScene).instantiate()) as Node3D


func test_every_home_scene_is_within_the_budget() -> void:
	for name: String in BUDGET:
		assert_int(_triangles(_scene(name))).override_failure_message(name).is_between(50, BUDGET[name])
	var model := _scene("your_shop_building").get_node("Model")
	var facade := 0
	for part in ["Wall", "Inside", "Front"]:
		facade += _triangles(model.get_node(part))
	assert_int(facade).is_less_equal(FACADE)
	assert_int(_triangles(model) - facade).is_less_equal(INTERIOR)


func test_every_backroom_is_within_the_budget() -> void:
	for level in Backroom.SCENE_LEVELS:
		assert_int(_triangles(_scene("backroom_l%d" % level))).override_failure_message("livello %d" % level) \
				.is_between(1000, BACKROOM if level < 5 else HALL)


func test_no_model_covers_words_or_photos() -> void:
	for name: String in READABLE:
		var root := _scene(name)
		var faces := _faces(root)
		for path: String in READABLE[name]:
			var at := _to_root(root.get_node(path), root)
			var toward := at.basis.z.normalized()
			var from := at.origin + toward * 0.3
			for i in range(0, faces.size(), 3):
				var hit: Variant = Geometry3D.ray_intersects_triangle(from, -toward, faces[i], faces[i + 1], faces[i + 2])
				if hit != null:
					assert_float(from.distance_to(hit)).override_failure_message("%s: %s è coperto" % [name, path]) \
							.is_greater(0.3)


func test_modules_fill_the_backroom_walls_at_every_level() -> void:
	for level in range(1, 10):
		var room := auto_free(Backroom.build(level)) as Node3D
		var low := (room.get_node("InteriorMin") as Node3D).position
		var high := (room.get_node("InteriorMax") as Node3D).position
		var walls := {
			"LeftWall/Trim": [Vector3(low.x, 0, 0), Vector3(low.x, 0, low.z)],
			"RightWall/Trim": [Vector3(high.x, 0, low.z), Vector3(high.x, 0, 0)],
			"BackWall/Left/Trim": [Vector3(low.x, 0, low.z), Vector3(-3, 0, low.z)],
			"BackWall/Right/Trim": [Vector3(3, 0, low.z), Vector3(high.x, 0, low.z)],
			"FrontWallLeft/Trim": [Vector3(-6, 0, 0), Vector3(low.x, 0, 0)],
			"FrontWallRight/Trim": [Vector3(high.x, 0, 0), Vector3(6, 0, 0)],
		}
		for path: String in walls:
			var trim := room.get_node_or_null(path) as MultiMeshInstance3D
			var length: float = (walls[path][0] as Vector3).distance_to(walls[path][1])
			if trim == null:
				# Manca solo dove non c'è muro da rivestire.
				assert_bool(room.has_node(path.get_base_dir()) and length > 0.01 and not path.begins_with("BackWall")) \
						.override_failure_message("livello %d: manca %s" % [level, path]).is_false()
				continue
			var count: Vector2i = trim.get_meta("count")
			var step: Vector2 = trim.get_meta("step")
			var to_room := _to_root(trim, room)
			var where := "livello %d: %s" % [level, path]
			assert_int(trim.multimesh.instance_count).override_failure_message(where).is_equal(count.x * count.y)
			assert_vector(to_room.origin).override_failure_message(where) \
					.is_equal_approx(walls[path][0], Vector3.ONE * 0.01)
			assert_vector(to_room * Vector3(count.x * step.x, 0, 0)).override_failure_message(where) \
					.is_equal_approx(walls[path][1], Vector3.ONE * 0.01)


func test_beams_and_lamps_stay_inside_the_room() -> void:
	for level in range(1, 10):
		var room := auto_free(Backroom.build(level)) as Node3D
		var low := (room.get_node("InteriorMin") as Node3D).position
		var high := (room.get_node("InteriorMax") as Node3D).position
		for path in ["Roof/Beams", "Roof/Neons"]:
			var grid := room.get_node(path) as MultiMeshInstance3D
			var count: Vector2i = grid.get_meta("count")
			var step: Vector2 = grid.get_meta("step")
			var to_room := _to_root(grid, room)
			var box := grid.multimesh.mesh.get_aabb()
			var last := Vector3((count.x - 1) * step.x, 0, (count.y - 1) * step.y)
			var all := to_room * box.merge(AABB(box.position + last, box.size))
			var where := "livello %d: %s %s" % [level, path, all]
			assert_float(all.position.x).override_failure_message(where).is_greater_equal(low.x - INTO_WALL)
			assert_float(all.end.x).override_failure_message(where).is_less_equal(high.x + INTO_WALL)
			assert_float(all.position.z).override_failure_message(where).is_greater_equal(low.z - 0.01)
			assert_float(all.end.z).override_failure_message(where).is_less_equal(0.01)
			assert_float(all.position.y).override_failure_message(where).is_greater(2.8)


func test_nothing_on_the_backroom_walls_takes_room_from_the_grid() -> void:
	for level in Backroom.SCENE_LEVELS:
		var room := _scene("backroom_l%d" % level)
		for path in ["LeftWall/Trim", "FrontTrim"]:
			var mesh := (room.get_node(path) as MultiMeshInstance3D).multimesh.mesh
			for point in mesh.get_faces():
				if point.y < HEAD_HEIGHT:
					assert_float(point.z).override_failure_message("livello %d: %s %s" % [level, path, point]) \
							.is_less_equal(FLAT)


func test_front_walls_cover_the_houses_next_door() -> void:
	# Il retro delle palazzine arriva giusto al muro di mezzo: sullo stesso piano le due facce sfarfallano.
	for level in range(1, 10):
		var room := auto_free(Backroom.build(level)) as Node3D
		for side in ["FrontWallLeft/Mesh", "FrontWallRight/Mesh"]:
			var wall := room.get_node_or_null(side) as MeshInstance3D
			if wall != null:
				var box := _to_root(wall, room) * wall.mesh.get_aabb()
				assert_float(box.position.z).override_failure_message("livello %d: %s" % [level, side]) \
						.is_between(-0.005, -0.003)


func _to_root(node: Node, root: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	while node != root:
		if node is Node3D:
			t = (node as Node3D).transform * t
		node = node.get_parent()
	return t


func _faces(root: Node3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mesh.name != "Photo":
			out.append_array(_to_root(mesh, root) * mesh.mesh.get_faces())
	return out


func _triangles(root: Node) -> int:
	var total := 0
	var nodes := root.find_children("*", "GeometryInstance3D", true, false)
	nodes.append(root)
	for node in nodes:
		if node is MeshInstance3D:
			total += (node as MeshInstance3D).mesh.get_faces().size() / 3
		elif node is MultiMeshInstance3D and (node as MultiMeshInstance3D).multimesh.mesh != null:
			var grid := (node as MultiMeshInstance3D).multimesh
			total += grid.mesh.get_faces().size() / 3 * maxi(grid.instance_count, 0)
	return total
