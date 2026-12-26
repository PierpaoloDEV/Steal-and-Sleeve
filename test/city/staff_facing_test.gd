extends GdUnitTestSuite
## Da che parte guarda chi lavora nei negozi (SPEC §4), su tutti e due i lati della strada: i
## negozi di fronte sono girati di 180°, e il modello e il cono visivo devono girarsi con loro.

const CITY := "res://scenes/city/city.tscn"
## Quanto può scostarsi, in radianti, chi cammina: il corpo si gira un po' alla volta.
const TOLERANCE := 0.15

var _city: City


func after_test() -> void:
	Game.run = null


## Una città con quattro negozi di livello `level`, due per lato della strada. Il personale sta
## fermo: lo muove il test.
func _open(level: int) -> void:
	var run := Run.new()
	for i in 4:
		run.add_shop(ShopData.for_level(level))
	Game.start(run)
	_city = scene_runner(CITY).scene() as City
	for shop in _city.shops:
		for clerk: Clerk in shop.staff():
			clerk.set_physics_process(false)
	await get_tree().physics_frame
	var sides := {}
	for shop in _city.shops:
		sides[signf(shop.global_basis.z.z)] = true
	assert_int(sides.size()).override_failure_message("servono negozi sui due lati").is_equal(2)


func _forward(node: Node3D) -> Vector3:
	return -node.global_basis.z


## L'angolo in orizzontale tra dove guarda e dove dovrebbe.
func _off(looks: Vector3, wanted: Vector3) -> float:
	return Vector2(looks.x, looks.z).angle_to(Vector2(wanted.x, wanted.z))


func _assert_looks(what: String, looks: Vector3, wanted: Vector3) -> void:
	assert_float(absf(_off(looks, wanted))).override_failure_message(
			"%s guarda %s invece di %s" % [what, looks, wanted]).is_less(TOLERANCE)


func test_counter_clerks_face_into_the_shop_on_both_sides() -> void:
	await _open(1)
	for shop in _city.shops:
		var clerk := shop.clerks[0]
		var inward := -shop.global_basis.z
		var name_ := "Il commesso del negozio %d" % shop.index
		_assert_looks(name_, _forward(clerk.get_node("Visual") as Node3D), inward)
		_assert_looks("Il cono: " + name_, clerk.cone.forward(), inward)


func test_wanderers_and_guards_face_where_they_walk_on_both_sides() -> void:
	await _open(3)
	var wanderers := 0
	var guards := 0
	for shop in _city.shops:
		for clerk: Clerk in shop.staff():
			if clerk is Guard:
				guards += 1
			elif clerk.patrol != null:
				wanderers += 1
			else:
				continue
			_assert_faces_the_way(shop, clerk)
	assert_int(wanderers).is_greater_equal(4)
	assert_int(guards).is_equal(4)


## Lo fa camminare e lo controlla quando va dritto da un po': di mezzo c'è sempre una curva.
func _assert_faces_the_way(shop: Shop, clerk: Clerk) -> void:
	var name_ := "%s del negozio %d" % [clerk.name, shop.index]
	var straight := 0
	var way := Vector3.ZERO
	for i in 40 * Engine.physics_ticks_per_second:
		var from := clerk.global_position
		clerk._physics_process(1.0 / Engine.physics_ticks_per_second)
		var moved := clerk.global_position - from
		moved.y = 0.0
		if moved.length() < 1e-3:
			straight = 0
			continue
		straight = straight + 1 if moved.normalized().dot(way) > 0.999 else 0
		way = moved.normalized()
		if straight >= 45:
			_assert_looks(name_, _forward(clerk.get_node("Visual") as Node3D), way)
			_assert_looks("Il cono: " + name_, clerk.cone.forward(), way)
			return
	fail("%s non ha mai camminato dritto" % name_)
