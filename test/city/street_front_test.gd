extends GdUnitTestSuite
## Le facciate della strada principale (SPEC §3.1, guida di stile §5): insegna col nome, tende e arredo in
## tre varianti, diverse tra negozi vicini, che non ingombrano la porta e stanno nel budget.

const LEVELS := 6
## Un negozio visto da fuori: facciata, porta e una variante di ognuno (guida di stile §1).
const BUDGET: Array[int] = [8000, 8000, 8000, 10000, 12000, 12000]
## Quanto può sporgere l'arredo: il marciapiede è di 2 m e davanti alla porta si passa.
const DECOR_OUT := 1.1
## Quanto sta libero accanto al vano della porta.
const DOOR_CLEAR := 0.35
## Le lettere alte così si leggono da 10 m (guida di stile §4).
const LETTERS := 0.35


func _front(level: int) -> Node3D:
	return auto_free((load(ShopData.for_level(level).front_scene) as PackedScene).instantiate())


func _triangles(node: Node) -> int:
	var count := 0
	if node is MeshInstance3D:
		var mesh := (node as MeshInstance3D).mesh
		@warning_ignore("integer_division")
		count += mesh.get_faces().size() / 3
	for child in node.get_children():
		count += _triangles(child)
	return count


## Due negozi vicini non hanno mai la stessa insegna, le stesse tende o lo stesso arredo; in diagonale
## ne cambia almeno una.
func test_neighbours_never_look_the_same() -> void:
	for a in City.LOT_ORDER:
		for b in City.LOT_ORDER:
			var across := absi(a.x - b.x)
			var same_side := a.y == b.y
			if a == b or across > 1:
				continue
			var one := StreetFront.look_of(a.x, a.y < 0)
			var two := StreetFront.look_of(b.x, b.y < 0)
			var changes := 0
			for kind in 3:
				changes += int(one[kind] != two[kind])
			assert_int(changes).override_failure_message("%s e %s" % [a, b]) \
					.is_greater_equal(3 if same_side or across == 0 else 1)


func test_every_level_has_its_variants_within_the_budget() -> void:
	for level in range(1, LEVELS + 1):
		for variant in StreetFront.VARIANTS:
			var front := _front(level) as StreetFront
			front.dress(Vector3i.ONE * variant)
			for kind in StreetFront.KINDS:
				for i in StreetFront.VARIANTS:
					assert_bool(front.has_node("Model/%s%d" % [kind, i])).is_equal(i == variant)
			var facade: Node3D = auto_free((load(ShopData.for_level(level).facade_scene) as PackedScene).instantiate())
			var count := _triangles(front.get_node("Model")) + _triangles(facade)
			assert_int(count).override_failure_message("livello %d, variante %d: %d" % [level, variant, count]) \
					.is_between(1, BUDGET[level - 1])


## Tavolini, fioriere e biciclette fermano chi ci sbatte ma lasciano libera la porta e il marciapiede.
func test_decor_keeps_the_door_free() -> void:
	for level in range(1, LEVELS + 1):
		var data := ShopData.for_level(level)
		var front := _front(level)
		add_child(front)
		var door_left := data.size.x / 2.0 - 2.0
		for variant in StreetFront.VARIANTS:
			var shapes := front.get_node("Model/Decor%d" % variant).find_children("*", "CollisionShape3D", true, false)
			assert_array(shapes).override_failure_message("livello %d" % level).is_not_empty()
			for shape: CollisionShape3D in shapes:
				var box := shape.global_transform * AABB(shape.shape.get_debug_mesh().get_aabb())
				var where := "livello %d, %s" % [level, shape.get_parent().name]
				assert_float(box.end.x).override_failure_message(where).is_less(door_left - DOOR_CLEAR)
				assert_float(box.position.x).override_failure_message(where).is_greater(-data.size.x / 2.0 - 0.2)
				assert_float(box.position.z).override_failure_message(where).is_greater_equal(-0.01)
				assert_float(box.end.z).override_failure_message(where).is_less_equal(DECOR_OUT)


func test_every_shop_name_is_readable_on_every_sign() -> void:
	for level in range(1, LEVELS + 1):
		var words := _front(level).get_node("Words") as FittedSign
		for shop_name in RunShop.NAMES:
			words.show_text(shop_name)
			assert_bool(words.fits()).override_failure_message("%s, livello %d" % [shop_name, level]).is_true()
			assert_float(words.font_size * words.pixel_size) \
					.override_failure_message("%s, livello %d" % [shop_name, level]).is_greater_equal(LETTERS)
