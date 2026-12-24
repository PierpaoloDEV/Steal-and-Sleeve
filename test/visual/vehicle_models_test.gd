extends GdUnitTestSuite
## I modelli dei veicoli di vendita, dei mezzi del corriere e dei droni (SPEC §5.2, §9.5.1, §12.6; guida di
## stile §1): stanno nel budget, usano solo i materiali della libreria, ruote, eliche e portelli sono nodi a
## parte col perno al posto giusto, e il carico porta le misure con cui `cargo.gdshader` lo riempie.

const LIBRARY := "res://assets/materials/"
const BUDGET := 4000
const EPS := 0.02
const HOME := "res://scenes/home/visual/%s.tscn"
const STREET := "res://scenes/npc/visual/%s.tscn"
## Quante ruote ha ogni veicolo della scala (§5.2): chi vola nessuna.
const WHEELS := {pickup = 4, van = 4, truck = 6, semi = 8, helicopter = 0, ufo = 0, spaceship = 0}
## I portelli di ogni veicolo, che si aprono da soli.
const DOORS := {pickup = ["Tailgate"], van = ["DoorL", "DoorR"], truck = ["Tailboard"], semi = ["DoorL", "DoorR"],
	helicopter = ["Ramp"], ufo = [], spaceship = ["Hatch"]}
const ROTORS := {courier_bike = 0, courier_scooter = 0, drone = 4, cargo_drone = 6}


func _model(path: String) -> Node3D:
	var model := (load(path) as PackedScene).instantiate() as Node3D
	add_child(auto_free(model))
	return model


## Le mesh del mezzo, senza il Corriere che ci sta sopra (ha il suo test).
func _parts(model: Node3D) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	var rider := model.get_node_or_null("Rider")
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if rider == null or not rider.is_ancestor_of(part):
			out.append(part)
	return out


func _paths() -> Array[String]:
	var out: Array[String] = []
	for vehicle: String in WHEELS:
		out.append(HOME % vehicle)
	for ride: String in ROTORS:
		out.append(STREET % ride)
	return out


func _starting_with(model: Node3D, prefix: String) -> Array[Node]:
	return model.get_children().filter(func(child: Node) -> bool: return child.name.begins_with(prefix))


func test_every_vehicle_is_within_budget_and_uses_the_library() -> void:
	for path in _paths():
		var model := _model(path)
		var triangles := 0
		for part in _parts(model):
			# Raggio e fiamma sono effetti della scena, non del modello.
			if part.name in [&"Beam", &"Flame"]:
				continue
			@warning_ignore("integer_division")
			triangles += part.mesh.get_faces().size() / 3
			for surface in part.mesh.get_surface_count():
				assert_str(part.mesh.surface_get_material(surface).resource_path) \
						.override_failure_message("%s: %s ha un materiale suo" % [path, part.name]).starts_with(LIBRARY)
		assert_int(triangles).override_failure_message("%s: %d triangoli" % [path, triangles]).is_between(1, BUDGET)


## Il mozzo di ogni ruota è al centro del nodo e la ruota tocca terra: girando su X non balla.
func test_wheels_turn_around_their_hub() -> void:
	for path in _paths():
		var model := _model(path)
		var wheels := _starting_with(model, "Wheel")
		var vehicle := path.get_file().get_basename()
		var wanted: int = WHEELS.get(vehicle, 2 if ROTORS.get(vehicle, 1) == 0 else 0)
		assert_int(wheels.size()).override_failure_message("%s: %d ruote" % [path, wheels.size()]).is_equal(wanted)
		for wheel: MeshInstance3D in wheels:
			var box := wheel.mesh.get_aabb()
			var middle := box.get_center()
			assert_vector(Vector2(middle.y, middle.z)).override_failure_message("%s: %s ha il perno storto" % [path, wheel.name]) \
					.is_equal_approx(Vector2.ZERO, Vector2.ONE * EPS)
			assert_float(wheel.position.y).override_failure_message("%s: %s non tocca terra" % [path, wheel.name]) \
					.is_equal_approx(box.size.y / 2.0, EPS)


func test_rotors_turn_around_their_mast() -> void:
	for ride: String in ROTORS:
		var rotors := _starting_with(_model(STREET % ride), "Rotor")
		assert_int(rotors.size()).override_failure_message(ride).is_equal(ROTORS[ride])
		for rotor: MeshInstance3D in rotors:
			_assert_centered(rotor, ride)
	_assert_centered(_model(HOME % "helicopter").get_node("Rotor") as MeshInstance3D, "helicopter")


func _assert_centered(rotor: MeshInstance3D, what: String) -> void:
	var middle := rotor.mesh.get_aabb().get_center()
	assert_vector(Vector2(middle.x, middle.z)).override_failure_message("%s: %s ha il perno storto" % [what, rotor.name]) \
			.is_equal_approx(Vector2.ZERO, Vector2.ONE * EPS)


## Il perno di un portello sta su un suo bordo, non in mezzo.
func test_doors_are_hinged_on_an_edge() -> void:
	for vehicle: String in DOORS:
		var model := _model(HOME % vehicle)
		for door: String in DOORS[vehicle]:
			var part := model.get_node_or_null(door) as MeshInstance3D
			assert_object(part).override_failure_message("%s: manca %s" % [vehicle, door]).is_not_null()
			var box := part.mesh.get_aabb()
			var longest := box.size[box.size.max_axis_index()]
			var off := box.get_center().abs()
			assert_float(off[off.max_axis_index()]).override_failure_message("%s: %s gira attorno al centro" % [vehicle, door]) \
					.is_greater(minf(longest, box.size[off.max_axis_index()]) * 0.4)


## Il garage schiaccia il carico in altezza: lo shader lo rimette a posto con la quota di ogni vertice dal
## fondo (UV2.x) e fa comparire gli scatoloni secondo il loro turno (UV.y).
func test_cargo_carries_heights_and_turns_for_its_shader() -> void:
	for vehicle: String in WHEELS:
		var cargo := _model(HOME % vehicle).get_node("Bed/Cargo") as MeshInstance3D
		var box := cargo.mesh.get_aabb()
		assert_float(box.get_center().y).override_failure_message(vehicle).is_equal_approx(0.0, EPS)
		assert_str(cargo.mesh.surface_get_material(0).resource_name).is_equal("cargo")
		var arrays := cargo.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var turns: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
		var heights: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2]
		var off := 0.0
		var seen := {}
		for i in points.size():
			off = maxf(off, absf(heights[i].x - (points[i].y - box.position.y)))
			seen[snappedf(turns[i].y, 0.001)] = true
		assert_float(off).override_failure_message("%s: quote sbagliate di %.3f" % [vehicle, off]).is_less(EPS)
		var order := seen.keys()
		order.sort()
		# Il primo c'è appena si carica qualcosa, l'ultimo solo quasi a pieno.
		assert_float(order[0]).override_failure_message(vehicle).is_equal_approx(0.0, 0.01)
		assert_float(order[-1]).override_failure_message(vehicle).is_between(0.75, 0.99)
		assert_int(order.size()).override_failure_message("%s: %d scatoloni" % [vehicle, order.size()]).is_greater(5)


## A ogni tier il veicolo si nota di più: quelli a ruote crescono, poi si vola e si sale ancora.
func test_every_step_of_the_ladder_is_bigger() -> void:
	var before := 0.0
	for vehicle: String in ["pickup", "van", "truck", "semi"]:
		var box := AABB()
		for part in _parts(_model(HOME % vehicle)):
			var own := part.global_transform * part.mesh.get_aabb()
			box = own if box.size == Vector3.ZERO else box.merge(own)
		var bulk := box.size.y * box.size.z
		assert_float(bulk).override_failure_message(vehicle).is_greater(before * 1.15)
		before = bulk
