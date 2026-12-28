class_name Passersby
extends Node3D
## Chi passa per strada (SPEC §3.9): girano sui marciapiedi della strada principale, si fermano davanti
## alle vetrine, entrano nei negozi e altri ne escono. Di giorno qualcuno ha una bustina o una carta che
## sporge dalla tasca; la sera sono pochi e con le tasche vuote. Sono solo di scena: il Run riceve
## soltanto quello che gli rubi. Sta nell'origine della città, quindi le posizioni sono quelle del mondo.
## Le strade le trova una griglia a terra, che tiene conto di lampioni, panchine e porte aperte.

const BY_DAY := 8
const BY_EVENING := 3
## Dove girano: dalla piazzetta al cancello, da facciata a facciata.
const WEST := City.WEST_X + 2.0
const EAST := City.GATE_X - 4.0
const CELL := 0.3
## Il marciapiede: da dove comincia, e la striscia in mezzo dove si cammina più volentieri.
const SIDEWALK := 5.5
const LANE := Vector2(6.3, 6.9)
const ROAD_COST := 5.0
const EDGE_COST := 1.6
## L'ingombro di chi passa, per sapere dove c'è posto.
const BODY_RADIUS := 0.27
const BODY_HEIGHT := 1.2
## Cosa fa uno quando è arrivato: quante volte guarda un'altra vetrina e quante entra in un negozio;
## se no va fino in fondo alla strada e torna indietro dall'altro lato.
const WINDOW_CHANCE := 0.45
const ENTER_CHANCE := 0.35
const WINDOW_SECONDS := Vector2(4.0, 9.0)
const END_SECONDS := Vector2(0.5, 2.0)
## Quanto lontano sceglie la prossima vetrina.
const STROLL := Vector2(8.0, 30.0)
## Ogni quanti secondi, se manca qualcuno, ne esce uno da un negozio.
const NEXT_EVERY := Vector2(2.0, 7.0)
## Chi è di troppo sparisce solo se non lo si vede, o da così lontano; e chi compare in mezzo alla
## strada lo fa almeno così lontano.
const OUT_OF_SIGHT := 45.0
const ELBOW_ROOM := 1.2

var people: Array[Passerby] = []

var _city: City
var _dice := RandomNumberGenerator.new()
var _grid: AStarGrid2D
## I negozi con cui è stata fatta la griglia: crescendo cambiano le porte e l'arredo.
var _grid_of := []
var _settle := 0
var _next_in := 0.0
var _count := 0


func setup(city: City) -> void:
	_city = city
	# Un caso tutto suo: quello del Run decide le scorte e non va toccato.
	_dice.seed = hash([city.run.game_seed, city.run.day, "passersby"])


func _physics_process(delta: float) -> void:
	advance(delta)


## Va avanti di `delta` secondi (lo chiama anche il test).
func advance(delta: float) -> void:
	if not _ready_grid():
		return
	var player := _player_at()
	var run := _city.run
	var wanted := BY_EVENING if run.is_evening() else BY_DAY
	_fill(delta, wanted)
	for person: Passerby in people.duplicate():
		if run.is_evening():
			person.drop_loot()
		if people.size() > wanted and not is_seen(person.position):
			_remove(person)
			continue
		if person.entering >= 0 and not run.shops_open() and absf(person.position.z) < City.STREET_HALF:
			# Hanno chiuso prima che entrasse: va da un'altra parte. Si ferma, così se adesso non c'è posto
			# non tira dritto dentro: `_send` qui sotto ci riprova a ogni passo.
			person.entering = -1
			person.halt()
		if person.entering >= 0 and not person.is_walking():
			# È oltre la soglia: dentro non si vede. Niente dissolvenza: la prima volta la scheda video
			# si fermerebbe più di un secondo a preparare i materiali trasparenti.
			_remove(person)
			continue
		if person.is_done():
			_send(person)
		person.advance(delta, player, is_free)
		person.sync(player)


## Se in `at`, a terra, un passante ci sta. Sulla soglia di un negozio sì: ci si entra.
func is_free(at: Vector3) -> bool:
	if absf(at.z) >= City.STREET_HALF:
		return true
	var cell := _cell(at)
	return _grid.is_in_boundsv(cell) and not _grid.is_point_solid(cell)


## Se il giocatore può vedere qualcuno in `at`: dalla strada, davanti a lui e non troppo lontano.
func is_seen(at: Vector3) -> bool:
	var camera := get_viewport().get_camera_3d()
	if camera == null or camera.global_position.distance_to(at) > OUT_OF_SIGHT:
		return false
	return camera.is_position_in_frustum(at + Vector3.UP) or camera.global_position.distance_to(at) < 3.0


## Il giocatore; `Vector3.INF` se non c'è.
func _player_at() -> Vector3:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	return player.global_position if player != null else Vector3.INF


# --- chi c'è ------------------------------------------------------------------------------

## Se manca qualcuno ne arriva un altro: fuori dalla vista, o dalla porta di un negozio.
func _fill(delta: float, wanted: int) -> void:
	if people.size() >= wanted:
		return
	_next_in -= delta
	if _next_in > 0.0:
		return
	for attempt in 8:
		var spot := _window(_dice.randf_range(WEST, EAST), _side())
		if spot != Transform3D.IDENTITY and not is_seen(spot.origin) and _has_room(spot.origin):
			_add(spot, _dice.randf_range(0.0, WINDOW_SECONDS.x))
			return
	var doors := _doors()
	if not doors.is_empty():
		_come_out(doors[_dice.randi_range(0, doors.size() - 1)])
	_next_in = _dice.randf_range(NEXT_EVERY.x, NEXT_EVERY.y)


func _add(at: Transform3D, seconds: float) -> Passerby:
	var person := Passerby.new()
	person.name = "Passerby%d" % _count
	_count += 1
	add_child(person)
	# Persone di fila: finché sono meno delle persone diverse non ce ne sono due uguali.
	person.setup(CustomerModel.SEATED[_count % CustomerModel.SEATED.size()], at, seconds, _dice.randi())
	person.carry(_city.run, null if _city.run.is_evening() else StreetLoot.roll(_city.run, _dice))
	people.append(person)
	return person


## Uno esce dal negozio `index` e si incammina.
func _come_out(index: int) -> void:
	var shop := _city.shops[index]
	var inside := shop.door_inside()
	var out := shop.sidewalk()
	var person := _add(Transform3D(Basis.looking_at(out - inside), inside), 0.0)
	var to := _next_window(out)
	var path := _path(out, to.origin)
	if path.is_empty():
		path = [out]
		to.origin = out
	path.insert(0, out)
	person.walk(path, to, _dice.randf_range(WINDOW_SECONDS.x, WINDOW_SECONDS.y))


func _remove(person: Passerby) -> void:
	people.erase(person)
	person.queue_free()


# --- dove vanno ---------------------------------------------------------------------------

## Decide dove va `person` adesso; se non trova la strada ci riprova al prossimo passo.
func _send(person: Passerby) -> void:
	var chance := _dice.randf()
	var doors := _doors()
	if chance < ENTER_CHANCE and not doors.is_empty():
		doors.sort_custom(func(a: int, b: int) -> bool:
			return _city.shops[a].sidewalk().distance_to(person.position) < _city.shops[b].sidewalk().distance_to(person.position))
		var shop := _city.shops[doors[mini(_dice.randi_range(0, 1), doors.size() - 1)]]
		var inside := shop.door_inside()
		var path := _path(person.position, shop.sidewalk())
		if not path.is_empty():
			path.append(inside)
			person.walk(path, Transform3D(Basis.looking_at(inside - shop.sidewalk()), inside), 0.0)
			person.entering = shop.index
		return
	var to := _next_window(person.position)
	var seconds := WINDOW_SECONDS
	if chance > ENTER_CHANCE + WINDOW_CHANCE:
		# In fondo alla strada, sull'altro lato: poi si torna indietro.
		var end := EAST if person.position.x < (WEST + EAST) / 2.0 else WEST
		to = _window(end, -signf(person.position.z))
		seconds = END_SECONDS
	if to == Transform3D.IDENTITY or not _has_room(to.origin):
		return
	var way := _path(person.position, to.origin)
	if not way.is_empty():
		person.walk(way, to, _dice.randf_range(seconds.x, seconds.y))


## Una vetrina più in là sullo stesso lato di `from`.
func _next_window(from: Vector3) -> Transform3D:
	var step := _dice.randf_range(STROLL.x, STROLL.y) * _side()
	if from.x + step < WEST or from.x + step > EAST:
		step = -step
	return _window(from.x + step, signf(from.z))


## Il posto libero più vicino a `x` sul marciapiede dal lato `side`, girato verso la facciata;
## `Transform3D.IDENTITY` se non c'è.
func _window(x: float, side: float) -> Transform3D:
	for away in 12:
		for direction: float in [1.0, -1.0]:
			var at := Vector3(clampf(x + direction * away * CELL, WEST, EAST), 0, side * LANE.y)
			if is_free(at):
				return Transform3D(Basis.looking_at(Vector3(0, 0, side)), at)
	return Transform3D.IDENTITY


func _side() -> float:
	return 1.0 if _dice.randf() < 0.5 else -1.0


func _has_room(at: Vector3) -> bool:
	return people.all(func(other: Passerby) -> bool:
		return other.goal.origin.distance_to(at) >= ELBOW_ROOM and other.position.distance_to(at) >= ELBOW_ROOM)


## I negozi della strada principale in cui si entra adesso. In quello dove sei no: lì dentro si
## vedrebbero sparire.
func _doors() -> Array:
	var player := _player_at()
	return range(mini(_city.shops.size(), City.lot_count())).filter(func(i: int) -> bool:
		var shop := _city.shops[i]
		return _city.run.shops_open() and not shop.is_door_closed() and not shop.contains(player))


# --- la griglia ---------------------------------------------------------------------------

## Fa la griglia la prima volta e quando i negozi cambiano. I corpi fisici appena messi si trovano solo
## dopo qualche passo. Falso finché non c'è.
func _ready_grid() -> bool:
	var now := _city.shops.map(func(shop: Shop) -> int: return shop.get_instance_id())
	if now != _grid_of:
		_grid_of = now
		_settle = 3
	if _settle > 0:
		_settle -= 1
		if _settle == 0:
			_build_grid()
	return _grid != null


func _build_grid() -> void:
	_grid = AStarGrid2D.new()
	var start := Vector2i(floori(WEST / CELL), floori(-City.STREET_HALF / CELL))
	_grid.region = Rect2i(start, Vector2i(ceili(EAST / CELL), ceili(City.STREET_HALF / CELL)) - start + Vector2i.ONE)
	_grid.cell_size = Vector2.ONE * CELL
	_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_grid.update()
	var query := PhysicsShapeQueryParameters3D.new()
	var body := CylinderShape3D.new()
	body.radius = BODY_RADIUS
	body.height = BODY_HEIGHT
	query.shape = body
	query.collision_mask = 1
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player != null:
		query.exclude = [player.get_rid()]
	var space := get_world_3d().direct_space_state
	for x in range(_grid.region.position.x, _grid.region.end.x):
		for y in range(_grid.region.position.y, _grid.region.end.y):
			var cell := Vector2i(x, y)
			var z := absf(y * CELL)
			if z < SIDEWALK - CELL:
				# Sulla strada non c'è niente: si attraversa, ma non ci si passeggia.
				_grid.set_point_weight_scale(cell, ROAD_COST)
				continue
			query.transform.origin = Vector3(x * CELL, 0.2 + BODY_HEIGHT / 2.0, y * CELL)
			if not space.intersect_shape(query, 1).is_empty():
				_grid.set_point_solid(cell)
			elif z < LANE.x or z > LANE.y:
				_grid.set_point_weight_scale(cell, EDGE_COST)


func _cell(at: Vector3) -> Vector2i:
	return Vector2i(roundi(at.x / CELL), roundi(at.z / CELL))


## La strada da `from` a `to`, senza i punti in mezzo ai tratti dritti; vuota se non c'è.
func _path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var a := _nearest(_cell(from))
	var b := _nearest(_cell(to))
	var out := PackedVector3Array()
	var cells := _grid.get_id_path(a, b)
	if cells.is_empty():
		return out
	for i in range(1, cells.size() - 1):
		if cells[i] - cells[i - 1] != cells[i + 1] - cells[i]:
			out.append(Vector3(cells[i].x * CELL, 0, cells[i].y * CELL))
	out.append(to)
	return out


## La cella libera più vicina a `cell`.
func _nearest(cell: Vector2i) -> Vector2i:
	cell = cell.clamp(_grid.region.position, _grid.region.end - Vector2i.ONE)
	if not _grid.is_point_solid(cell):
		return cell
	for ring in range(1, 5):
		for x in range(-ring, ring + 1):
			for y in range(-ring, ring + 1):
				var near := cell + Vector2i(x, y)
				if _grid.is_in_boundsv(near) and not _grid.is_point_solid(near):
					return near
	return cell
