extends GdUnitTestSuite
## Interni e mobili dei negozi (guida di stile §1 e §5): stanno nel budget, non rubano spazio a chi
## cammina e ogni livello ha i suoi materiali.

const INTERIOR := "res://scenes/city/visual/shop_interior_l%d.tscn"
const FURNITURE: Dictionary[String, int] = {
	"res://scenes/city/visual/counter.tscn": 4000,
	"res://scenes/city/visual/cabinet.tscn": 4000,
	"res://scenes/city/visual/shutter.tscn": 1500,
	"res://scenes/city/visual/old_editions_sign.tscn": 1500,
	"res://scenes/city/anti_theft_mirror.tscn": 1500,
}
## Tutto il kit di un interno, lampade comprese (guida di stile §1).
const KIT_BUDGET := 10000
## Gli scaffali stanno a 2 cm dal muro: dietro di loro niente può sporgere di più. Dove il muro è
## libero un quadro arriva a 10 cm: chi ci cammina accanto resta comunque più lontano.
const SHELF_GAP := 0.0205
const PICTURE := 0.1
const HEAD_HEIGHT := 1.9
## Un tappeto o una riga per terra: non è un gradino.
const RUG := 0.03


func test_every_interior_is_within_the_budget() -> void:
	for level in range(1, 7):
		var room := auto_free((load(INTERIOR % level) as PackedScene).instantiate()) as Node3D
		assert_int(_triangles(room)).override_failure_message("livello %d" % level) \
				.is_between(1000, KIT_BUDGET)


func test_every_piece_of_furniture_is_within_the_budget() -> void:
	for path: String in FURNITURE:
		var piece := auto_free((load(path) as PackedScene).instantiate()) as Node3D
		assert_int(_triangles(piece)).override_failure_message(path).is_less_equal(FURNITURE[path])


func test_nothing_on_the_walls_takes_room_from_furniture_or_people() -> void:
	for level in range(1, 7):
		var data := ShopData.for_level(level)
		var room := auto_free((load(INTERIOR % level) as PackedScene).instantiate()) as Node3D
		var shelves := Shop.shelves_of(data).map(func(t: Transform3D) -> Transform3D: return t.affine_inverse())
		var cabinets := Shop.cabinet_transforms(data).map(func(t: Transform3D) -> Transform3D: return t.affine_inverse())
		var half := data.size / 2.0
		var wrong: Array[String] = []
		for part: String in ["Kit", "Lamps", "Bulbs"]:
			var mesh := (room.get_node("Model/" + part) as MeshInstance3D).mesh
			for surface in mesh.get_surface_count():
				for point: Vector3 in mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
					var height := fposmod(point.y, Shop.FLOOR_HEIGHT) if data.floors > 1 else point.y
					var out := minf(half.x - absf(point.x), half.y - absf(point.z))
					if height < RUG or height > HEAD_HEIGHT or out <= SHELF_GAP:
						continue
					if out > PICTURE or _inside(shelves, 1.8, point) or _inside(cabinets, 1.45, point):
						wrong.append("%s %s" % [part, point])
		assert_array(wrong).override_failure_message("livello %d: %s" % [level, wrong.slice(0, 5)]).is_empty()


## Se il punto cade nell'ingombro di uno dei mobili (origine a terra, larghi 1,4 e fondi 0,4).
func _inside(furniture: Array, tall: float, point: Vector3) -> bool:
	return furniture.any(func(to_local: Transform3D) -> bool:
		var local := to_local * point
		return absf(local.x) < 0.7 and absf(local.z) < 0.2 and local.y > 0.0 and local.y < tall)


func test_every_level_wears_its_own_materials() -> void:
	var seen := {}
	for level in range(1, 7):
		var counter := auto_free((load("res://scenes/city/visual/counter.tscn") as PackedScene).instantiate()) as Node3D
		ShopLook.dress(counter, level)
		var paint := "paint_shop" if level == 1 else "paint_shop_%d" % level
		var names := _materials(counter)
		assert_array(names).override_failure_message("livello %d: %s" % [level, names]).contains([paint])
		var room := auto_free((load(INTERIOR % level) as PackedScene).instantiate()) as Node3D
		var floor_mesh := (room.get_node("Floor/Mesh") as MeshInstance3D).mesh as PrimitiveMesh
		assert_str(floor_mesh.material.resource_name).is_equal("floor_shop_%d" % level)
		var look := ",".join(_materials(room))
		assert_bool(seen.has(look)).override_failure_message("il livello %d è uguale a un altro" % level).is_false()
		seen[look] = true


func test_dressing_leaves_the_shared_model_alone() -> void:
	var scene := load("res://scenes/city/visual/counter.tscn") as PackedScene
	ShopLook.dress(auto_free(scene.instantiate()) as Node3D, 5)
	assert_array(_materials(auto_free(scene.instantiate()) as Node3D)).contains(["paint_shop"])


func test_every_swap_is_in_the_library() -> void:
	for level: int in ShopLook.SWAPS:
		var swaps: Dictionary = ShopLook.SWAPS[level]
		for from: String in swaps:
			for material: String in [from, swaps[from]]:
				assert_bool(ResourceLoader.exists(ShopLook.MATERIAL % material)) \
						.override_failure_message(material).is_true()


func _materials(root: Node) -> Array[String]:
	var names: Array[String] = []
	for part: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		for surface in part.mesh.get_surface_count():
			var material := part.get_active_material(surface)
			if material != null and not names.has(material.resource_name):
				names.append(material.resource_name)
	names.sort()
	return names


func _triangles(root: Node) -> int:
	var total := 0
	for part: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		@warning_ignore("integer_division")
		total += part.mesh.get_faces().size() / 3
	return total
