extends GdUnitTestSuite
## I luoghi della città fatti in Blender (guida di stile §1 e §8): strada, Ferramenta, traverse e Fiera.
## Stanno nel budget, non ingombrano dove si passa e la sera la Ferramenta è l'unica accesa.

const VISUAL := "res://scenes/city/visual/%s.tscn"
## Tutta la scena, quello che contiene compreso (lampioni, grata, porta).
const BUDGETS: Dictionary[String, int] = {
	"street_lamp": 600,
	"street_furniture": 9000,
	"opening_ribbon": 2300,
	"hardware_store": 13000,
	"comics_front": 1200,
	"gallery_front": 1200,
	"comics_street": 17000,
	"gallery_street": 24000,
	"fair_interior": 9000,
	"fair_facade": 3000,
	"fair_front": 11000,
}
## Dove aspettano i corrieri e si apre la porta di un negozio: davanti alla facciata, per ogni lotto.
const DOOR_ROOM := 1.2


func test_every_place_is_within_the_budget() -> void:
	for place: String in BUDGETS:
		assert_int(_triangles(_scene(place))).override_failure_message(
				"%s: %d" % [place, _triangles(_scene(place))]).is_between(100, BUDGETS[place])


## Ogni superficie dei modelli usa un materiale della libreria: uno sconosciuto resterebbe dentro il `.glb`.
func test_models_use_only_library_materials() -> void:
	for place: String in BUDGETS:
		for mesh: MeshInstance3D in _scene(place).find_children("*", "MeshInstance3D", true, false):
			if mesh.mesh is not ArrayMesh:
				continue
			for surface in mesh.mesh.get_surface_count():
				assert_str(mesh.mesh.surface_get_material(surface).resource_path).override_failure_message(
						"%s/%s, superficie %d" % [place, mesh.name, surface]).starts_with("res://assets/materials/")


## L'arredo dei marciapiedi non sta davanti alla porta di nessun negozio, a nessun livello.
func test_street_furniture_leaves_the_shop_doors_free() -> void:
	var shapes := _scene("street_furniture").find_children("*", "CollisionShape3D", true, false)
	assert_int(shapes.size()).is_greater(12)
	for lot in range(1, City.LOT_ORDER.size() + 1):
		for level in range(1, 7):
			var data := ShopData.for_level(level)
			var facade := auto_free((load(data.facade_scene) as PackedScene).instantiate()) as Node3D
			var door := City.lot_transform(lot, data.size) * (facade.get_node("Sidewalk") as Node3D).position
			for shape: CollisionShape3D in shapes:
				var at := (shape.get_parent() as Node3D).position + (shape.get_parent().get_parent() as Node3D).position
				var gap := Vector2(at.x - door.x, at.z - door.z)
				assert_bool(absf(gap.x) < DOOR_ROOM and absf(gap.y) < 2.0).override_failure_message(
						"%s davanti alla porta del lotto %d, livello %d" % [shape.get_parent().name, lot, level]).is_false()


## Nelle altre città ai marciapiedi si aggiungono abeti, palme e altro: non crescono dentro l'arredo.
func test_street_furniture_does_not_touch_the_decor_of_other_cities() -> void:
	var boxes: Array[AABB] = []
	for shape: CollisionShape3D in _scene("street_furniture").find_children("*", "CollisionShape3D", true, false):
		var body := shape.get_parent() as Node3D
		var at := body.transform.origin + (body.get_parent() as Node3D).transform.origin
		boxes.append(Transform3D(Basis.IDENTITY, at) * shape.shape.get_debug_mesh().get_aabb())
	for theme: String in ["sea_decor", "mountain_decor", "tropical_decor"]:
		var touched := {}
		for mesh: MeshInstance3D in _scene(theme).find_children("*", "MeshInstance3D", true, false):
			for point in mesh.mesh.get_faces():
				for i in boxes.size():
					if boxes[i].has_point(point):
						touched[i] = boxes[i].get_center()
		assert_dict(touched).override_failure_message("%s: %s" % [theme, touched]).is_empty()


## Le lampadine della Ferramenta stanno sotto `Lamp`, che di giorno è spenta con tutto quello che ha dentro.
func test_only_the_evening_lights_the_hardware_store() -> void:
	var store := _scene("hardware_store")
	assert_bool((store.get_node("Lamp") as Node3D).visible).is_false()
	for mesh: MeshInstance3D in store.find_children("*", "MeshInstance3D", true, false):
		for surface in mesh.mesh.get_surface_count():
			var material := mesh.mesh.surface_get_material(surface)
			if material != null and material.resource_path.get_file().begins_with("emissive"):
				assert_bool(store.get_node("Lamp").is_ancestor_of(mesh)).override_failure_message(mesh.name).is_true()


## In pari col muro le righe di fianco del tendone sfarfallano (#181): stanno appena fuori.
func test_the_tent_stripes_stay_off_the_walls() -> void:
	var fair := _scene("fair_interior")
	var wall := fair.get_node("RightWall") as Node3D
	var outside := wall.position.x + ((wall.get_node("Mesh") as MeshInstance3D).mesh as BoxMesh).size.x / 2.0
	var faces := (fair.get_node("Model/Tent") as MeshInstance3D).mesh.get_faces()
	var stripes := 0
	for i in range(0, faces.size(), 3):
		var flat := absf(faces[i].x)
		if flat > outside - 0.1 and is_equal_approx(absf(faces[i + 1].x), flat) and is_equal_approx(absf(faces[i + 2].x), flat):
			stripes += 1
			assert_float(flat).is_greater(outside + 0.003)
	assert_int(stripes).is_greater(0)


## Il telo è più alto dei soffitti dei negozi: ogni telecamera della Fiera pende da un palo che ci arriva (#181).
func test_every_fair_camera_hangs_from_the_tent() -> void:
	var fair := _scene("fair_interior")
	var tent := (fair.get_node("Model/Tent") as MeshInstance3D).mesh.generate_triangle_mesh()
	var lamps := (fair.get_node("Model/Lamps") as MeshInstance3D).mesh.get_faces()
	for spot in Shop.camera_transforms(load("res://data/shops/fair.tres") as ShopData):
		var hit := tent.intersect_ray(spot.origin + Vector3.UP * 3.0, Vector3.UP)
		var low := INF
		var high := -INF
		for point in lamps:
			if Vector2(point.x - spot.origin.x, point.z - spot.origin.z).length() < 0.12:
				low = minf(low, point.y)
				high = maxf(high, point.y)
		assert_float(low).override_failure_message("%s: palo da %f" % [spot.origin, low]).is_equal_approx(3.0, 0.03)
		assert_float(high).override_failure_message("%s: palo fino a %f" % [spot.origin, high]).is_equal_approx(
				(hit.get("position", Vector3.ZERO) as Vector3).y, 0.05)


## Le file di lampadine sono legate in cima ai pali delle telecamere, non finiscono a mezz'aria (#181).
func test_the_fair_light_strings_are_tied_to_the_poles() -> void:
	var fair := _scene("fair_interior")
	var faces := (fair.get_node("Model/Lamps") as MeshInstance3D).mesh.get_faces()
	for side: float in [-1.0, 1.0]:
		var pole_top := 0.0
		for point in faces:
			if absf(point.x - side * 19.0) < 0.1 and absf(point.z) < 0.1:
				pole_top = maxf(pole_top, point.y)
		# L'ultimo tratto del filo: triangoli che partono prima del palo e ci arrivano.
		var tied := false
		for i in range(0, faces.size(), 3):
			var xs: Array[float] = [faces[i].x * side, faces[i + 1].x * side, faces[i + 2].x * side]
			var ys: Array[float] = [faces[i].y, faces[i + 1].y, faces[i + 2].y]
			tied = tied or (xs.min() < 18.5 and absf(xs.max() - 19.0) < 0.05 and pole_top - ys.min() < 0.3)
		assert_bool(tied).override_failure_message("capo %d: nessun filo arriva al palo" % side).is_true()


## Il vano squadrato della villa è chiuso sopra l'arco (#181): dall'atrio non si vede fuori attorno alla cornice.
func test_the_villa_doorway_is_closed_above_the_arch() -> void:
	var house: TriangleMesh = null
	for mesh: MeshInstance3D in _scene("villa_hill").find_children("House", "MeshInstance3D", true, false):
		house = mesh.mesh.generate_triangle_mesh()
	assert_object(house).is_not_null()
	for side: float in [-0.95, 0.95]:
		var hit := house.intersect_ray(Vector3(133.0, 10.7, side), Vector3.LEFT)
		assert_float((hit.get("position", Vector3.ZERO) as Vector3).x).is_between(131.95, 132.45)


func _scene(place: String) -> Node3D:
	return auto_free((load(VISUAL % place) as PackedScene).instantiate()) as Node3D


func _triangles(node: Node) -> int:
	var count := 0
	if node is MeshInstance3D:
		@warning_ignore("integer_division")
		count += (node as MeshInstance3D).mesh.get_faces().size() / 3
	for child in node.get_children():
		count += _triangles(child)
	return count
