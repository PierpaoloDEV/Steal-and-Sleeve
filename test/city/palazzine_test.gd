extends GdUnitTestSuite
## La strada piena di palazzine (SPEC §3.1): nessun varco lungo la strada e nelle traverse, dal
## primo giorno e con negozi di ogni livello, in tutti i temi. I raggi partono dal centro della via e
## devono fermarsi sul filo delle facciate.

const CITY := "res://scenes/city/city.tscn"
const LEVELS := 6
## Ogni quanti metri si cerca un varco, e a quali altezze: ginocchia, occhi, sopra le insegne, piani alti.
const STEP := 0.1
const HEIGHTS: Array[float] = [0.4, 1.62, 2.9, 3.05, 4.5, 5.9]
## Di quanto dietro il filo delle facciate può stare un muro (le porte).
const RECESS := 0.7

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player


func after_test() -> void:
	Game.run = null


## La città `theme` (1–4) di giorno; `shops` negozi di livello `level`, con le traverse aperte se `open`.
func _load(theme: int, level := 1, shops := 2, open := false) -> void:
	var run := Run.new_game(134)
	run.first_day = null
	run.shops.clear()
	for i in shops:
		run.add_shop(ShopData.for_level(level))
	run.city = theme
	run._apply_city()
	if open:
		for street in run.cross_street_days.size():
			run.cross_street_days[street] = 1
	Game.start(run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_player.set_physics_process(false)
	for i in 3:
		await get_tree().physics_frame


func _hit(from: Vector3, to: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [_player.get_rid()]
	# Lo sguardo passa dai muri che fermano solo il giocatore (strato 4).
	query.collision_mask = ~8
	return _city.get_world_3d().direct_space_state.intersect_ray(query)


## Se `at`, sul filo delle facciate, è nel vano della porta di un negozio, del tuo o della Ferramenta: da
## lì si vede dentro, non fuori.
func _is_doorway(at: Vector3) -> bool:
	if at.y > 2.7:
		return false
	if absf(at.x) < 1.6 and absf(at.z) < City.STREET_HALF + 1.0:
		return true
	for shop in _city.shops:
		var sill := shop.sidewalk().lerp(shop.door_inside(), 0.5)
		if Vector2(at.x - sill.x, at.z - sill.z).length() < Shop.DOOR_WIDTH + 0.3:
			return true
	return false


## I varchi tra `from` e `to`, sul filo delle facciate che guardano verso `out`: i punti dove un raggio
## lanciato da `reach` metri davanti non trova un muro.
func _gaps(from: Vector3, to: Vector3, out: Vector3, reach: float, heights := HEIGHTS) -> Array[Vector3]:
	var gaps: Array[Vector3] = []
	var steps := ceili(from.distance_to(to) / STEP)
	for i in steps:
		for height in heights:
			var at := from.lerp(to, (i + 0.5) / steps) + Vector3.UP * height
			if _hit(at + out * reach, at - out * RECESS).is_empty() and not _is_doorway(at):
				gaps.append(at)
	return gaps


func _street_gaps() -> Array[Vector3]:
	var gaps: Array[Vector3] = []
	for side: float in [-1.0, 1.0]:
		for x: Vector2 in _street_stretches(side):
			gaps.append_array(_gaps(Vector3(x.x, 0, side * City.STREET_HALF), Vector3(x.y, 0, side * City.STREET_HALF),
					Vector3(0, 0, -side), 4.0))
	gaps.append_array(_west_square_gaps())
	return gaps


## In fondo a ovest la strada finisce nella piazzetta, chiusa dalle case sugli altri lati e alle spalle.
func _west_square_gaps() -> Array[Vector3]:
	var gaps: Array[Vector3] = []
	var a := City.WEST_SQUARE.position
	var b := City.WEST_SQUARE.end
	gaps.append_array(_gaps(Vector3(a.x, 0, a.y), Vector3(a.x, 0, b.y), Vector3.RIGHT, 1.0))
	gaps.append_array(_gaps(Vector3(a.x, 0, a.y), Vector3(b.x, 0, a.y), Vector3.BACK, 1.0))
	gaps.append_array(_gaps(Vector3(a.x, 0, b.y), Vector3(b.x, 0, b.y), Vector3.FORWARD, 1.0))
	for z: Vector2 in [Vector2(a.y, -City.STREET_HALF), Vector2(City.STREET_HALF, b.y)]:
		gaps.append_array(_gaps(Vector3(b.x, 0, z.x), Vector3(b.x, 0, z.y), Vector3.LEFT, 1.0))
	return gaps


## Tutta la strada da un lato, tranne l'imbocco della traversa: aperto o chiuso, da lì si vede la via.
func _street_stretches(side: float) -> Array[Vector2]:
	var from := City.WEST_X
	var out: Array[Vector2] = []
	for street in CrossStreet.X.size():
		if CrossStreet.SIDE[street] == side:
			out.append(Vector2(from, CrossStreet.X[street] - City.CROSS_STREET_WIDTH / 2.0))
			from = CrossStreet.X[street] + City.CROSS_STREET_WIDTH / 2.0
	out.append(Vector2(from, City.GATE_X))
	return out


## Passaggio, spalle, via e, nella Galleria, il lato della piazza verso la via.
func _cross_street_gaps(street: int) -> Array[Vector3]:
	var gaps: Array[Vector3] = []
	var x := CrossStreet.X[street]
	var side := CrossStreet.SIDE[street]
	var half := City.CROSS_STREET_WIDTH / 2.0
	for wall: float in [-1.0, 1.0]:
		var out := Vector3(-wall, 0, 0)
		gaps.append_array(_gaps(Vector3(x + wall * half, 0, side * City.STREET_HALF),
				Vector3(x + wall * half, 0, side * CrossStreet.START), out, half - 0.2))
		gaps.append_array(_gaps(Vector3(x + wall * half, 0, side * CrossStreet.START),
				Vector3(x + wall * CrossStreet.HALF, 0, side * CrossStreet.START), Vector3(0, 0, side), 1.0))
		gaps.append_array(_gaps(Vector3(x + wall * CrossStreet.HALF, 0, side * CrossStreet.START),
				Vector3(x + wall * CrossStreet.HALF, 0, side * CrossStreet.SQUARE_Z), out, 3.0))
		if street == Run.CrossStreets.GALLERY:
			gaps.append_array(_gaps(Vector3(x + wall * CrossStreet.HALF, 0, CrossStreet.SQUARE_Z),
					Vector3(x + wall * 25.0, 0, CrossStreet.SQUARE_Z), Vector3.BACK, 1.0))
	return gaps


func _assert_full(gaps: Array[Vector3], what: String) -> void:
	assert_array(gaps.slice(0, 5)).override_failure_message("%s: %d varchi, il primo a %s" \
			% [what, gaps.size(), "" if gaps.is_empty() else str(gaps[0])]).is_empty()


@warning_ignore("unused_parameter")
func test_no_gaps_on_day_one_in_every_city(theme: int, test_parameters := [[1], [2], [3], [4]]) -> void:
	await _load(theme)
	_assert_full(_street_gaps(), "città %d" % theme)
	# La villa (o quello che c'è al suo posto) si vede ancora dalla tua porta.
	var eyes := City.YOUR_DOOR + Vector3(0, Player.STAND_EYES, -0.3)
	var seen := false
	for up: float in [0.0, 1.5, 3.0]:
		var to := _city.villa.global_position + Vector3.UP * up
		seen = seen or _hit(eyes, to + (to - eyes) * 0.1).get("collider") == _city.villa
	assert_bool(seen).is_true()


## Tutti e 20 i lotti con negozi dello stesso livello e le traverse aperte, a turno nei quattro temi.
@warning_ignore("unused_parameter")
func test_no_gaps_with_shops_of_every_level(level: int, test_parameters := [[1], [2], [3], [4], [5], [6]]) -> void:
	await _load(1 + level % 4, level, City.all_lots(), true)
	_assert_full(_street_gaps(), "livello %d" % level)
	for street in CrossStreet.X.size():
		_assert_full(_cross_street_gaps(street), "livello %d, traversa %d" % [level, street])
	# Le palazzine non chiudono né le porte né le vie.
	var chest := Vector3.UP * 1.2
	for shop in _city.shops:
		assert_dict(_hit(shop.sidewalk() + chest, shop.door_inside() + chest)) \
				.override_failure_message("livello %d: porta %d" % [level, shop.index]).is_empty()
	for street in CrossStreet.X.size():
		var side := CrossStreet.SIDE[street]
		for off: float in [-1.4, 1.4]:
			assert_dict(_hit(Vector3(CrossStreet.X[street] + off, 1.2, 0),
					Vector3(CrossStreet.X[street] + off, 1.2, side * (CrossStreet.SQUARE_Z - 1.0)))).is_empty()


## Le traverse aperte ma ancora senza negozi: tutte palazzine.
func test_no_gaps_in_the_cross_streets_without_shops() -> void:
	await _load(1, 1, 2, true)
	for street in CrossStreet.X.size():
		_assert_full(_cross_street_gaps(street), "traversa %d" % street)


## Dietro la grata degli imbocchi chiusi la via è già piena di palazzine, e in fondo è chiusa (§3.1).
func test_no_gaps_behind_the_grates() -> void:
	await _load(1)
	for street in CrossStreet.X.size():
		assert_bool(_city.cross_streets[street].is_open()).is_false()
		_assert_full(_cross_street_gaps(street), "traversa chiusa %d" % street)
		var side := CrossStreet.SIDE[street]
		for off: float in [-4.0, 1.2, 4.0]:
			var x := CrossStreet.X[street] + off
			assert_dict(_hit(Vector3(x, 3.0, side * 60.0), Vector3(x, 3.0, side * 180.0))).is_not_empty()


## Salendo di livello il negozio si allarga e le palazzine ai lati si stringono, fino al Megastore che si
## prende il lotto; il lotto resta sempre pieno da un capo all'altro.
func test_side_houses_shrink_level_after_level() -> void:
	await _load(1)
	_city.run.backroom_level = Upgrades.MAX_BACKROOM
	_city.run.close_shops()
	_city.run.arrive_home()
	_city.run.report = null
	_city.run.money = 100_000_000_000_00
	var span := City.lot_span(1)
	var before := INF
	for level in range(1, LEVELS + 1):
		if level > 1:
			assert_bool(_city.run.level_up_shop(0)).is_true()
			for i in 2:
				await get_tree().physics_frame
		var row := _city.houses[1] as Palazzine
		var shop := _city.shops[0].data.size.x + 2.0 * Shop.WALL_THICKNESS
		var sides := 0.0
		var over := 0.0
		for house in row.houses:
			if is_zero_approx(house.base):
				sides += house.to - house.from
				assert_bool(house.to <= -shop / 2.0 + 0.001 or house.from >= shop / 2.0 - 0.001).is_true()
			else:
				over += house.to - house.from
		assert_float(sides + shop).is_equal_approx(span.y - span.x, 0.06)
		assert_float(over).is_greater_equal(shop - 0.01)
		assert_float(sides).is_less(before)
		before = sides
	assert_float(before).is_less(2.5)


## I lotti vicini si toccano: dove finisce il tratto di uno comincia l'altro, o un imbocco.
func test_lots_touch_each_other() -> void:
	for lot in range(1, City.all_lots() + 1):
		var span := City.lot_span(lot)
		for end: float in [span.x, span.y]:
			var at := City.lot_front(lot) + City.lot_basis(lot) * Vector3(end, 0, 0)
			assert_bool(_is_met(lot, at)).override_failure_message("lotto %d a %s" % [lot, at]).is_true()


func _is_met(lot: int, at: Vector3) -> bool:
	for other in range(1, City.all_lots() + 1):
		var span := City.lot_span(other)
		for end: float in [span.x, span.y]:
			if other != lot and at.distance_to(City.lot_front(other) \
					+ City.lot_basis(other) * Vector3(end, 0, 0)) < 0.01:
				return true
	if City.lot_street(lot) >= 0:
		var deep := absf(at.z)
		return is_equal_approx(deep, CrossStreet.START) or is_equal_approx(deep, CrossStreet.SQUARE_Z) \
				or is_equal_approx(deep, CrossStreet.SQUARE_Z - CrossStreet.SQUARE_HOUSES)
	for street in CrossStreet.X.size():
		if is_equal_approx(absf(at.x - CrossStreet.X[street]), City.CROSS_STREET_WIDTH / 2.0):
			return true
	return is_equal_approx(at.x, City.LOT_COLUMNS[0] - City.LOT_REACH) \
			or is_equal_approx(at.x, City.LOT_COLUMNS[-1] + City.LOT_REACH)


## Due palazzine attaccate non hanno mai lo stesso colore, e la strada ha altezze e forme diverse.
func test_houses_are_varied() -> void:
	await _load(1)
	var heights := {}
	var looks := {}
	var count := 0
	var tall := 0
	for lot: int in _city.houses:
		var last := -1
		for house in (_city.houses[lot] as Palazzine).houses:
			if is_zero_approx(house.base) and lot > _city.shops.size():
				assert_int(house.wall).is_not_equal(last)
				last = house.wall
				heights[house.floors] = true
				count += 1
				tall += int(house.floors > 3)
				looks[[house.wall, house.accent, house.floors, house.ground, house.first, house.flat]] = true
	# Case basse e palazzi alti, fino a cinque piani; quelli alti restano i meno.
	assert_bool(heights.has(2) and heights.has(3) and heights.has(4) and heights.has(5)).is_true()
	assert_float(float(tall) / count).is_between(0.1, 0.5)
	assert_int(looks.size()).is_greater(25)


## Le palazzine non fanno ombra alle lampade dentro i negozi, che le ridisegnerebbero per niente.
func test_shop_lamps_skip_the_houses() -> void:
	await _load(1)
	for lamp: Light3D in _city.shops[0].find_children("*", "Light3D", true, false):
		assert_int(lamp.shadow_caster_mask & Palazzine.SHADOW_LAYER).is_equal(0)
