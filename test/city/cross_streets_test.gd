extends GdUnitTestSuite
## Le traverse e la Fiera nella città (SPEC §3.1, §7.1): la grata che sparisce, il nastro da
## spezzare, i negozi nel lotto libero più vicino all'incrocio, il tendone solo la domenica.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _run: Run
var _player: Player
var _opened: Array[int] = []
var _visited: Array = []


func before_test() -> void:
	_opened.clear()
	_visited.clear()
	EventBus.cross_street_opened.connect(_on_opened)
	EventBus.cross_street_visited.connect(_on_visited)


func after_test() -> void:
	EventBus.cross_street_opened.disconnect(_on_opened)
	EventBus.cross_street_visited.disconnect(_on_visited)
	Game.run = null


func _on_opened(street: int) -> void:
	_opened.append(street)


func _on_visited(street: int, opening_day: bool) -> void:
	_visited.append([street, opening_day])


## La sera del giorno `day`, col retrobottega `backroom`.
func _evening(day: int, backroom: int, shops := 2) -> void:
	_run = Run.new_game(80)
	_run.first_day = null
	while _run.shops.size() < shops:
		_run.add_shop(ShopData.for_level(1))
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.day = day
	_run.backroom_level = backroom
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_player.set_physics_process(false)
	await _frames(3)


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _go(at: Vector3) -> void:
	_player.global_position = at
	await _frames(2)


func _first_hit(from: Vector3, to: Vector3) -> Object:
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [_player.get_rid()]
	return _city.get_world_3d().direct_space_state.intersect_ray(query).get("collider")


## Da un capo all'altro della via `street`, passaggio compreso, all'altezza del petto.
func _is_way_free(street: int, deep: float) -> bool:
	var side := CrossStreet.SIDE[street]
	# Un po' di lato: in mezzo alla Galleria ci sono le fioriere.
	var x := CrossStreet.X[street] + 1.2
	return _first_hit(Vector3(x, 1.2, side * 6.0), Vector3(x, 1.2, side * deep)) == null


func test_the_street_opens_in_the_morning_with_a_ribbon_to_break() -> void:
	await _evening(9, 5)
	var comics := _city.cross_streets[Run.CrossStreets.COMICS]
	assert_object(comics.ribbon).is_null()
	assert_bool(_is_way_free(0, 100.0)).is_false()
	_run.open_shop()
	await _frames(3)
	assert_array(_opened).contains_exactly([Run.CrossStreets.COMICS])
	assert_object(comics.ribbon).is_not_null()
	assert_bool(_is_way_free(0, 100.0)).is_true()
	# La Galleria è ancora chiusa.
	assert_bool(_is_way_free(1, 100.0)).is_false()
	assert_object(_city.cross_streets[1].ribbon).is_null()
	await _go(Vector3(62, 0, -3))
	assert_array(_visited).is_empty()
	await _go(Vector3(62, 0, -9))
	assert_array(_visited).contains_exactly([[Run.CrossStreets.COMICS, true]])
	assert_object(comics.ribbon).is_null()
	await _go(Vector3(62, 0, 0))
	await _go(Vector3(62, 0, -9))
	assert_int(_visited.size()).is_equal(1)


func test_visiting_later_is_not_the_opening_day() -> void:
	await _evening(9, 6)
	_run.open_shop()
	await _frames(2)
	assert_array(_opened).contains_exactly([0, 1])
	_run.day += 1
	await _go(Vector3(114, 0, 9))
	assert_array(_visited).contains_exactly([[Run.CrossStreets.GALLERY, false]])


func test_lots_go_from_the_crossing_outwards_and_never_overlap() -> void:
	assert_int(City.all_lots()).is_equal(20)
	for street in 2:
		var last := 0.0
		for n in CrossStreet.LOTS:
			var lot := City.lot_count() + street * CrossStreet.LOTS + n + 1
			assert_int(City.lot_street(lot)).is_equal(street)
			var deep := CrossStreet.depth(street, City.lot_front(lot))
			assert_float(deep).is_greater_equal(last)
			last = deep
	var rects: Array[Rect2] = []
	for lot in range(1, City.all_lots() + 1):
		var t := City.lot_transform(lot, Vector2(City.LOT_WIDTH, City.LOT_DEPTH))
		var a := t * Vector3(-City.LOT_WIDTH / 2.0, 0, -City.LOT_DEPTH / 2.0)
		var b := t * Vector3(City.LOT_WIDTH / 2.0, 0, City.LOT_DEPTH / 2.0)
		var rect := Rect2(Vector2(a.x, a.z), Vector2(b.x - a.x, b.z - a.z)).abs()
		for other in rects:
			assert_bool(rect.intersects(other)).override_failure_message("lotto %d" % lot).is_false()
		rects.append(rect)


func test_new_shops_take_the_free_lot_nearest_to_the_crossing() -> void:
	await _evening(9, 5, 8)
	_run.open_shop()
	await _frames(2)
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.money = 100_000_000_00
	var houses := _city.get_node("Lots/Houses9")
	for i in 2:
		assert_bool(_run.buy_upgrade(Upgrades.NEW_SHOP_ID)).is_true()
	await _frames(2)
	for i in [8, 9]:
		var shop := _city.shops[i]
		assert_float(shop.sidewalk().distance_to(City.lot_front(i + 1))).is_less(10.0)
		assert_float(absf(shop.sidewalk().z + 65.5)).is_less(10.0)
		assert_bool(CrossStreet.contains(0, shop.sidewalk())).is_true()
		assert_str((shop.get_node("Front/Sign/Words") as Label3D).text).is_equal(_run.shops[i].shop_name)
	assert_bool(is_instance_valid(houses)).is_false()
	assert_object(_city.get_node_or_null("Lots/Houses11")).is_not_null()
	_run.open_shop()
	await _frames(2)
	for shop: Shop in [_city.shops[8], _city.shops[9]]:
		assert_object(_first_hit(shop.sidewalk() + Vector3.UP * 1.2, shop.door_inside() + Vector3.UP * 1.2)).is_null()
	# Nella traversa i commessi ragionano solo se ci sei.
	assert_bool(_city.shops[8].clerks_active()).is_false()
	await _go(City.lot_front(9) + Vector3(3, 0, 0))
	assert_bool(_city.shops[8].clerks_active()).is_true()
	assert_bool(_city.shops[0].clerks_active()).is_false()
	assert_bool(_city.shops[8].visible).is_true()
	await _go(Vector3(10, 0, 0))
	assert_bool(_city.shops[8].visible).is_false()


## Lo Scivolo è uno solo, nel tuo negozio (§3.1).
func test_no_chute_in_the_cross_streets() -> void:
	await _evening(6, 6, 20)
	_run.open_shop()
	await _frames(2)
	var chutes := 0
	for node in _city.find_children("*", "", true, false):
		if node.scene_file_path == "res://scenes/home/visual/chute.tscn":
			chutes += 1
			assert_int(City.street_at((node as Node3D).global_position)).is_equal(-1)
	assert_int(chutes).is_equal(1)


func test_the_tent_is_up_on_sunday_and_the_poster_the_other_days() -> void:
	await _evening(6, 6)
	_run.upgrades[Upgrades.FAIR_ID] = 1
	var poster := _city.get_node("CrossStreet1/Scenery/Beyond/FairPoster") as Node3D
	assert_object(_city.fair).is_null()
	assert_bool(poster.visible).is_true()
	assert_str((poster.get_node("Words") as Label3D).text).is_equal("FAIR_NEXT")
	# Senza tendone la piazza è chiusa in fondo alla Galleria: la transenna non si scavalca neanche saltando.
	for x: float in [-4.5, 0.0, 4.5]:
		for y: float in [0.3, 1.2, 4.0]:
			var middle := Vector3(CrossStreet.X[1] + x, y, CrossStreet.SQUARE_Z - 3.0)
			assert_object(_first_hit(middle, middle + Vector3(0, 0, 6.0))).is_not_null()
	_run.open_shop()
	await _frames(3)
	var fair := _city.fair
	assert_object(fair).is_not_null()
	assert_bool(poster.visible).is_false()
	assert_int(fair.visible_packs()).is_equal(2500)
	assert_int(fair.cameras.size()).is_equal(8)
	assert_int(fair.guards.size()).is_equal(4)
	assert_int(fair.clerks.size()).is_equal(5)
	assert_object(fair.get_node_or_null("OldEditionsSign")).is_null()
	# La porta dà sulla piazza, in fondo alla Galleria, e ci si arriva a piedi.
	assert_bool(CrossStreet.contains(1, fair.sidewalk())).is_true()
	assert_bool(_is_way_free(1, CrossStreet.FAIR_FRONT_Z - 1.0)).is_true()
	assert_object(_first_hit(fair.sidewalk() + Vector3.UP * 1.2, fair.door_inside() + Vector3.UP * 1.2)).is_null()
	assert_bool(fair.clerks_active()).is_false()
	await _go(fair.door_inside())
	assert_object(_city.shop_with_player()).is_same(fair)
	assert_bool(fair.clerks_active()).is_true()
	# Lunedì non c'è più.
	await _go(_city.your_shop.home_spot())
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.open_shop()
	await _frames(3)
	assert_object(_city.fair).is_null()
	assert_bool(poster.visible).is_true()


func test_the_minimap_turns_page_in_the_cross_streets() -> void:
	await _evening(9, 6)
	_run.open_shop()
	await _frames(2)
	var sheet := Rect2(Vector2.ZERO, Minimap.CARD)
	for street in 2:
		var side := CrossStreet.SIDE[street]
		await _go(Vector3(CrossStreet.X[street], 0, side * 60.0))
		var near := _city.minimap.to_map(Vector3(CrossStreet.X[street], 0, side * City.STREET_HALF))
		var far := _city.minimap.to_map(Vector3(CrossStreet.X[street], 0, side * CrossStreet.END[street]))
		assert_bool(sheet.has_point(near) and sheet.has_point(far)).is_true()
		assert_float(near.distance_to(far)).is_greater(80.0)


## Chi va e viene per strada (corrieri, droni) passa dai passaggi, mai attraverso gli edifici.
func test_roads_go_through_the_passages() -> void:
	var points := Road.between(Vector3(10, 0, 0), Vector3(60, 0, -100))
	assert_array(points).contains_exactly([Vector3(10, 0, 0), Vector3(62, 0, -7.5),
			Vector3(62, 0, -55.5), Vector3(60, 0, -100)])
	assert_int(Road.between(Vector3(60, 0, -100), Vector3(116, 0, 100)).size()).is_equal(6)
	assert_int(Road.between(Vector3(10, 0, 0), Vector3(90, 0, 2)).size()).is_equal(2)
	# Nella piazzetta si entra dall'imbocco, senza tagliare le case d'angolo.
	assert_int(Road.between(City.YOUR_DOOR, Vector3(-20, 0, 12)).size()).is_equal(3)
	assert_int(Road.between(Vector3(-20, 0, 12), Vector3(60, 0, -100)).size()).is_equal(5)
	assert_int(Road.between(Vector3(-20, 0, 12), Vector3(-30, 0, 12)).size()).is_equal(2)
	assert_vector(Road.at(points, 10_000.0)).is_equal(Vector3(60, 0, -100))
	assert_vector(Road.at(points, 0.0)).is_equal(Vector3(10, 0, 0))


## Finché è chiusa, dall'incrocio la via si vede già tutta dietro la grata, ma non ci si passa (§3.1).
func test_a_closed_street_is_seen_through_the_grate() -> void:
	await _evening(2, 1)
	_run.open_shop()
	await _frames(2)
	for street in 2:
		var side := CrossStreet.SIDE[street]
		var x := CrossStreet.X[street] + 1.2
		var cross := _city.cross_streets[street]
		assert_bool(cross.is_open()).is_false()
		await _go(Vector3(x, 0, side * (City.STREET_HALF - 1.0)))
		assert_bool((cross.scenery.get_node("Passage") as Node3D).is_visible_in_tree()).is_true()
		assert_bool((cross.scenery.get_node("Beyond") as Node3D).is_visible_in_tree()).is_true()
		assert_bool((cross.scenery.get_node("Sign") as Node3D).is_visible_in_tree()).is_false()
		# La prima cosa che si tocca è la grata, da un muro all'altro; dietro, la via è libera.
		for off: float in [-4.5, 0.0, 4.5]:
			var at := CrossStreet.X[street] + off
			var hit := _first_hit(Vector3(at, 1.2, 0), Vector3(at, 1.2, side * 12.0)) as Node
			assert_str(String(hit.get_parent().name)).is_equal("Grate")
		assert_object(_first_hit(Vector3(x, 1.2, side * (City.STREET_HALF + 1.5)), Vector3(x, 1.2, side * 100.0))).is_null()
		# Da lontano i suoi lotti non si disegnano.
		await _go(Vector3(CrossStreet.X[street] - 20.0, 0, 0))
		assert_bool((cross.scenery.get_node("Beyond") as Node3D).is_visible_in_tree()).is_false()


## L'incrocio è largo quasi come la strada principale, e quanto la via a cui porta.
func test_the_mouths_are_almost_as_wide_as_the_street() -> void:
	assert_float(City.CROSS_STREET_WIDTH).is_equal(2.0 * CrossStreet.HALF)
	assert_float(City.CROSS_STREET_WIDTH).is_between(City.STREET_HALF * 1.2, City.STREET_HALF * 1.9)
