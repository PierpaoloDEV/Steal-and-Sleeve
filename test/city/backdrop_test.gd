extends GdUnitTestSuite
## Lo sfondo dell'obiettivo (colline, montagne, isolette) in tutte e quattro le città (SPEC §3.1): è solo
## visivo, quindi non deve entrare dove si cammina: le due traverse, coi loro lotti, e la piazza della Fiera.

const SCENERY := preload("res://scenes/city/visual/city_scenery.tscn")
## Sotto questa quota c'è il terreno (il mare arriva a 7 cm).
const GROUND := 0.1
const SKY := 200.0


func test_the_backdrop_stays_out_of_the_side_streets_and_the_fair(city: int,
		test_parameters := [[1], [2], [3], [4]]) -> void:
	var places := _places()
	var hill := _hill(city)
	var meshes := hill.find_children("*", "MeshInstance3D", true, false)
	assert_array(meshes).is_not_empty()
	for mesh: MeshInstance3D in meshes:
		for title: String in places:
			var inside := _inside(mesh, places[title])
			assert_array(inside).override_failure_message("città %d, %s: %s entra in %s vicino a %s" % [city, title,
					mesh.name, places[title], inside]).is_empty()


## L'obiettivo della città numero `city`, dov'è nella città.
func _hill(city: int) -> Node3D:
	var scenery: Node3D = auto_free(SCENERY.instantiate())
	if city > 1:
		City._swap(scenery.get_node("Hill"), CityTheme.of_city(city).goal)
	add_child(scenery)
	return scenery.get_node("Hill")


## Dove non deve entrare niente: i passaggi, le vie coi lotti e la piazza della Fiera.
func _places() -> Dictionary:
	var out := {}
	for street in 2:
		var title: String = ["Via delle fumetterie", "Galleria"][street]
		out[title + ", passaggio"] = _box(street, CrossStreet.HALF, City.STREET_HALF, CrossStreet.START)
		out[title] = _box(street, CrossStreet.HALF + City.LOT_DEPTH, CrossStreet.START, CrossStreet.SQUARE_Z)
	out["piazza della Fiera"] = _box(Run.CrossStreets.GALLERY, CrossStreet.SQUARE_HALF, CrossStreet.SQUARE_Z,
			CrossStreet.SQUARE_END)
	return out


## Largo `half` per lato, da `near` a `far` metri dalla strada principale lungo la via `street`.
func _box(street: int, half: float, near: float, far: float) -> AABB:
	var side := CrossStreet.SIDE[street]
	return AABB(Vector3(CrossStreet.X[street] - half, GROUND, near * side),
			Vector3(half * 2.0, SKY, (far - near) * side)).abs()


## I pezzi di `mesh` dentro `box`: un punto per ogni triangolo che ci entra, fino a tre.
func _inside(mesh: MeshInstance3D, box: AABB) -> PackedVector3Array:
	var out := PackedVector3Array()
	if mesh.mesh == null or not (mesh.global_transform * mesh.get_aabb()).intersects(box):
		return out
	var planes: Array[Plane] = [Plane(Vector3.RIGHT, box.end), Plane(Vector3.UP, box.end), Plane(Vector3.BACK, box.end),
			Plane(Vector3.LEFT, box.position), Plane(Vector3.DOWN, box.position), Plane(Vector3.FORWARD, box.position)]
	var points := mesh.global_transform * mesh.mesh.get_faces()
	for i in range(0, points.size(), 3):
		var piece := points.slice(i, i + 3)
		for plane in planes:
			if not piece.is_empty():
				piece = Geometry3D.clip_polygon(piece, plane)
		if not piece.is_empty():
			out.append(piece[0])
			if out.size() == 3:
				break
	return out


## Il casinò sta sotto terra (§3.11): lo sfondo non passa sopra la sua scala.
func test_the_backdrop_leaves_the_casino_free(city: int, test_parameters := [[1], [2], [3], [4]]) -> void:
	var hill := _hill(city)
	Casino.dig(hill)
	for mesh: MeshInstance3D in hill.find_children("*", "MeshInstance3D", true, false):
		assert_array(_inside(mesh, Casino.DUG.grow(-0.05))).override_failure_message(
				"città %d: %s" % [city, mesh.name]).is_empty()
