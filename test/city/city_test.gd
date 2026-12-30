extends GdUnitTestSuite
## La città in un'unica scena (SPEC §3.1, §12.4): i negozi del Run nei loro lotti, le
## distanze dalla tua porta, la villa in vista, porte libere e commessi attivi solo vicino.

const CITY := "res://scenes/city/city.tscn"
const LEVEL_1 := preload("res://data/shops/shop_level_1.tres")
const LEVEL_2 := preload("res://data/shops/shop_level_2.tres")

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player


func _load(run: Run) -> void:
	Game.start(run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	await _physics_frames(3)


func after_test() -> void:
	Game.run = null


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _put_player(at: Vector3) -> void:
	_player.global_position = at
	_player.velocity = Vector3.ZERO
	await _physics_frames(3)
	# I negozi guardano dove sei in `_process`: serve anche qualche fotogramma.
	for i in 3:
		await get_tree().process_frame


## Il primo oggetto colpito da un raggio da `from` a `to`, o null.
func _first_hit(from: Vector3, to: Vector3) -> Object:
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [_player.get_rid()]
	# Lo sguardo passa dai muri che fermano solo il giocatore (strato 4).
	query.collision_mask = ~8
	var hit := _city.get_world_3d().direct_space_state.intersect_ray(query)
	return hit.get("collider")


func test_shops_come_from_the_run_as_shop_scenes() -> void:
	var run := Run.new_game()
	await _load(run)
	assert_int(_city.shops.size()).is_equal(Run.STARTING_SHOPS)
	for i in _city.shops.size():
		var shop := _city.shops[i]
		assert_str(shop.scene_file_path).is_equal(City.SHOP_SCENE.resource_path)
		assert_int(shop.index).is_equal(i)
		assert_object(shop.data).is_same(run.shops[i].data)
		assert_bool(shop.get_parent() == _city).is_true()


## Le palazzine ci sono in ogni lotto dal primo giorno, e i cartelli Affittasi da nessuna parte.
func test_every_lot_has_its_houses_from_day_one() -> void:
	await _load(Run.new_game())
	for lot in range(1, City.all_lots() + 1):
		var row := _city.get_node_or_null("Lots/Houses%d" % lot) as Palazzine
		assert_object(row).override_failure_message("lotto %d" % lot).is_not_null()
		assert_int(row.houses.size()).is_greater_equal(2)
	assert_array(_city.find_children("ForRent*", "", true, false)).is_empty()


func test_distances_from_your_door() -> void:
	# §3.1: negozi a 25 e 47 m lungo la strada, cancello a ~122 m, Ferramenta a ~15 m.
	assert_float(City.lot_front(1).x - City.YOUR_DOOR.x).is_equal_approx(25.0, 0.01)
	assert_float(City.lot_front(2).x - City.YOUR_DOOR.x).is_equal_approx(47.0, 0.01)
	assert_float(City.gate_position().distance_to(City.YOUR_DOOR)).is_between(117.0, 125.0)
	assert_float(2.0 * City.STREET_HALF).is_equal_approx(15.0, 0.01)
	# I lotti sono 8, 4 per lato, larghi 20 m e mai uno sopra l'altro o sulle traverse.
	var sides := {1: 0, -1: 0}
	for a in range(1, City.lot_count() + 1):
		sides[int(signf(City.lot_front(a).z))] += 1
		for x: float in [City.COMICS_STREET_X, City.GALLERY_X]:
			assert_float(absf(City.lot_front(a).x - x)) \
					.is_greater_equal(City.LOT_WIDTH / 2.0 + City.CROSS_STREET_WIDTH / 2.0)
		for b in range(a + 1, City.lot_count() + 1):
			var fa := City.lot_front(a)
			var fb := City.lot_front(b)
			if signf(fa.z) == signf(fb.z):
				assert_float(absf(fa.x - fb.x)).is_greater_equal(City.LOT_WIDTH + 2.0)
	assert_int(sides[1]).is_equal(4)
	assert_int(sides[-1]).is_equal(4)


func test_shop_sits_in_its_lot_with_the_facade_on_the_sidewalk() -> void:
	await _load(Run.new_game())
	for i in _city.shops.size():
		var shop := _city.shops[i]
		var front := City.lot_front(i + 1)
		# Il marciapiede davanti alla porta è in strada, l'ingresso è dentro il negozio.
		assert_float(absf(shop.sidewalk().z)).is_less(City.STREET_HALF)
		assert_bool(shop.contains(shop.door_inside())).is_true()
		assert_bool(shop.contains(shop.sidewalk())).is_false()
		assert_float(absf(shop.global_position.x - front.x)).is_less(0.01)


func test_shops_are_as_big_inside_as_outside() -> void:
	await _load(Run.new_game())
	for shop in _city.shops:
		var floor_mesh := shop.get_node("Interior/Floor").get_child(0) as MeshInstance3D
		var box := shop.global_transform * floor_mesh.get_aabb()
		var size := shop.data.size
		# Il pavimento, cioè lo spazio dentro i muri, è grande quanto dicono i dati.
		assert_float(box.size.x).is_equal_approx(size.x, 0.01)
		assert_float(box.size.z).is_equal_approx(size.y, 0.01)


func test_you_walk_out_of_your_shop_and_into_the_shops_without_loading() -> void:
	await _load(Run.new_game())
	var eyes := Vector3(0, 1.2, 0)
	# Dalla tua porta alla strada non c'è niente in mezzo.
	assert_object(_first_hit(Vector3(0, 1.2, City.STREET_HALF + 2.0), Vector3(0, 1.2, 0))).is_null()
	var entered: Array[int] = []
	var on_entered := func(shop: int) -> void: entered.append(shop)
	EventBus.shop_entered.connect(on_entered)
	for shop in _city.shops:
		assert_object(_first_hit(shop.sidewalk() + eyes, shop.door_inside() + eyes)).is_null()
		await _put_player(shop.sidewalk())
		await _put_player(shop.door_inside())
		assert_object(_city.shop_with_player()).is_same(shop)
	EventBus.shop_entered.disconnect(on_entered)
	assert_array(entered).contains_exactly([0, 1])
	# È sempre la stessa scena: nessun caricamento.
	assert_bool(is_instance_valid(_city) and _city.is_inside_tree()).is_true()


func test_villa_is_seen_from_your_door() -> void:
	await _load(Run.new_game())
	var door_eyes := City.YOUR_DOOR + Vector3(0, Player.STAND_EYES, -0.3)
	var villa_center := _city.villa.global_position
	assert_object(_first_hit(door_eyes, villa_center)).is_same(_city.villa)
	assert_float(villa_center.y).is_greater(City.HILL_HEIGHT)


func test_clerks_reason_only_in_your_shop_and_the_ones_next_to_it() -> void:
	var run := Run.new_game()
	run.add_shop(LEVEL_1)
	run.add_shop(LEVEL_2)
	await _load(run)
	assert_int(_city.shops.size()).is_equal(4)
	# Nel primo negozio (lotto 1, 25 m): accesi lui e quello di fronte poco più avanti.
	await _put_player(_city.shops[0].door_inside())
	assert_array(_active()).contains_exactly([true, true, false, false])
	# Nell'ultimo (lotto 4, 99 m): accesi lui e il terzo, il più vicino.
	await _put_player(_city.shops[3].door_inside())
	assert_array(_active()).contains_exactly([false, false, true, true])
	# I commessi spenti restano fermi al loro posto.
	var clerk := _city.shops[0].clerks[0]
	var at := clerk.global_position
	await _physics_frames(10)
	assert_vector(clerk.global_position).is_equal(at)


func test_minimap_draws_the_city_in_the_hud() -> void:
	await _load(Run.new_game())
	var map := _city.minimap
	assert_object(map).is_not_null()
	assert_bool(map.is_visible_in_tree()).is_true()
	var card := Rect2(Vector2.ZERO, Minimap.CARD)
	for point: Vector3 in [City.YOUR_DOOR, City.gate_position(), City.lot_front(1), City.lot_front(8),
			Vector3(City.WEST_SQUARE.position.x, 0, City.WEST_SQUARE.position.y)]:
		assert_bool(card.has_point(map.to_map(point))).override_failure_message(str(point)).is_true()
	assert_float(map.to_map(City.lot_front(2)).x).is_greater(map.to_map(City.lot_front(1)).x)


func _active() -> Array:
	return _city.shops.map(func(s: Shop) -> bool: return s.clerks_active())
