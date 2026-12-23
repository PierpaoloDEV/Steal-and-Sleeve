extends GdUnitTestSuite
## La città che cresce mentre giochi (SPEC §3.1, §6.1, §9.4): un negozio comprato compare al
## lotto libero più vicino al posto delle palazzine, uno potenziato viene rifatto più grande e
## più profondo, e il retrobottega espanso si allarga coi muri che si spostano.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _run: Run


## La città di sera, resoconto già strappato, coi soldi per tutto.
func _load() -> void:
	_run = Run.new_game(6363)
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.money = 1_000_000_00
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	await _frames(3)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func test_a_new_shop_takes_the_nearest_free_lot() -> void:
	await _load()
	_run.backroom_level = 2
	var lots := _city.get_node("Lots")
	var before := lots.get_node("Houses3") as Palazzine
	assert_bool(before.houses.any(_covers_the_middle)).is_true()
	assert_bool(_run.buy_upgrade(Upgrades.NEW_SHOP_ID)).is_true()
	await _frames(2)
	assert_int(_city.shops.size()).is_equal(3)
	var shop := _city.shops[2]
	assert_int(shop.index).is_equal(2)
	assert_float(absf(shop.global_position.x - City.lot_front(3).x)).is_less(0.01)
	assert_bool(shop.contains(shop.door_inside())).is_true()
	# La palazzina che stava lì non c'è più: restano quelle ai lati e i piani sopra.
	assert_bool(is_instance_valid(before) and before.is_inside_tree()).is_false()
	assert_bool((lots.get_node("Houses3") as Palazzine).houses.any(_covers_the_middle)).is_false()
	assert_bool((lots.get_node("Houses4") as Palazzine).houses.any(_covers_the_middle)).is_true()


## Se la palazzina `house` arriva a terra in mezzo al lotto, dove andrà la porta del negozio.
func _covers_the_middle(house: Dictionary) -> bool:
	return is_zero_approx(house.base) and house.from < 0.0 and house.to > 0.0


## Il negozio cresce soprattutto in profondità, con la facciata sempre sul marciapiede (§3.1).
func test_a_levelled_up_shop_is_rebuilt_bigger_and_deeper() -> void:
	await _load()
	_run.backroom_level = 3
	var before := _city.shops[0]
	var sidewalk := before.sidewalk()
	var depth_before := absf(before.global_position.z)
	assert_bool(_run.level_up_shop(0)).is_true()
	assert_bool(_run.level_up_shop(0)).is_true()
	await _frames(2)
	var after := _city.shops[0]
	assert_bool(after != before).is_true()
	assert_that(after.data.size).is_equal(Vector2(12, 14))
	assert_int(after.visible_packs()).is_equal(150)
	# La porta resta sullo stesso marciapiede: il negozio si è allungato verso il retro.
	assert_float(absf(after.sidewalk().z - sidewalk.z)).is_less(0.01)
	assert_float(absf(after.global_position.z)).is_greater(depth_before)
	assert_bool(after.contains(after.door_inside())).is_true()
	# Due commessi al livello 3 e la targa delle Vecchie edizioni.
	assert_int(after.clerks.size()).is_equal(2)
	assert_object(after.get_node_or_null("OldEditionsSign")).is_not_null()


func test_expanding_the_backroom_moves_its_walls() -> void:
	await _load()
	var home := _city.your_shop
	assert_vector(Vector3(home.backroom_size().x, 0, home.backroom_size().y)) \
			.is_equal_approx(Vector3(6, 0, 6), Vector3.ONE * 0.01)
	var bench := home.workbench.global_position
	var garage_before := home.garage.global_position
	assert_bool(_run.expand_backroom()).is_true()
	await _frames(1)
	assert_bool(home.is_growing()).is_true()
	# Appena comprata la stanza è ancora quella di prima: i muri devono ancora spostarsi.
	var left := home.backroom.get_node("LeftWall") as Node3D
	assert_float(absf(left.position.x)).is_less(Backroom.size(2).x / 2.0)
	await get_tree().create_timer(YourShop.GROW_SECONDS + 0.3).timeout
	assert_bool(home.is_growing()).is_false()
	assert_vector(Vector3(home.backroom_size().x, 0, home.backroom_size().y)) \
			.is_equal_approx(Vector3(9, 0, 9), Vector3.ONE * 0.01)
	assert_float(absf(left.position.x)).is_greater(Backroom.size(2).x / 2.0)
	# Il garage segue il muro di fondo; banco e leggio restano dove sono.
	assert_float(home.garage.global_position.distance_to(garage_before)).is_equal_approx(3.0, 0.05)
	assert_vector(home.workbench.global_position).is_equal_approx(bench, Vector3.ONE * 0.01)
	assert_bool(home.contains(home.garage.global_position)).is_true()
	assert_bool(home.contains(home.workbench.global_position)).is_true()


## Dal Grande magazzino la stanza va oltre il bordo della città di partenza: gli edifici le fanno
## posto, il primo negozio non viene toccato, e oltre il Capannone la stanza continua a crescere.
func test_the_city_makes_room_for_the_big_rooms() -> void:
	await _load()
	var home := _city.your_shop
	for level in [5, 6, 7, Upgrades.MAX_BACKROOM]:
		_run.backroom_level = level
		await _frames(1)
		await get_tree().create_timer(YourShop.GROW_SECONDS + 0.3).timeout
		var size := Backroom.size(level)
		assert_vector(Vector3(home.backroom_size().x, 0, home.backroom_size().y)) \
				.is_equal_approx(Vector3(size.x, 0, size.y), Vector3.ONE * 0.01)
		var room := _box_of(home.backroom)
		assert_float(room.size.x).is_equal_approx(size.x + 0.6, 0.2)
		assert_float(room.end.x).is_less(City.lot_front(1).x - City.LOT_WIDTH / 2.0)
		var edges := _city.get_node("Scenery/Edges")
		for row in ["WestRow", "HomeWest", "HomeSouth", "BackRow2"]:
			assert_bool(_box_of(edges.get_node(row)).intersects(room.grow(-0.05))) \
					.override_failure_message("%d: %s" % [level, row]).is_false()
		# Sotto la stanza c'è il terreno.
		var ground := _box_of(_city.get_node("Scenery/Ground/Lots"))
		assert_float(ground.position.x).is_less(room.position.x)
		assert_float(ground.end.z).is_greater(room.end.z)


## L'ingombro nel mondo di tutte le mesh sotto `node`, senza i veicoli del garage.
func _box_of(node: Node) -> AABB:
	var out := AABB()
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if _city.your_shop.garage.is_ancestor_of(mesh):
			continue
		var box := mesh.global_transform * mesh.get_aabb()
		out = box if out.size == Vector3.ZERO else out.merge(box)
	return out


func test_the_piccolo_magazzino_is_wider_than_the_shop_floor() -> void:
	await _load()
	_run.expand_backroom()
	_run.money = 1_000_000_00
	_run.expand_backroom()
	await get_tree().create_timer(YourShop.GROW_SECONDS + 0.3).timeout
	var home := _city.your_shop
	assert_int(home.backroom_level).is_equal(3)
	assert_vector(Vector3(home.backroom_size().x, 0, home.backroom_size().y)) \
			.is_equal_approx(Vector3(15, 0, 12), Vector3.ONE * 0.01)
	assert_object(home.backroom.get_node_or_null("FrontWallLeft")).is_not_null()
	# Un punto in fondo al retrobottega nuovo è dentro il tuo negozio.
	var far := home.to_global(Vector3(-7.0, 0, -8.4 - 11.5))
	assert_bool(home.contains(far)).is_true()
