class_name Shop
extends Node3D
## Un negozio della città costruito dai dati (SPEC §3.7, §12.4): pavimento, muri con la porta
## e gli scaffali con le bustine vengono da `ShopData`, niente è piazzato a mano.
## L'origine è al centro del pavimento e la facciata con la porta guarda +Z.
## Ci mette anche i commessi (§4.4), gli specchi antitaccheggio (§4.1) e la griglia su cui i
## commessi trovano la strada tra scaffali e bancone.
## La scena non tocca i dati: chiede al Run il furto (mirando una bustina e tenendo premuto il
## tasto d'interazione), l'acquisto (afferrandola con F e pagandola al bancone) e rimette
## gli scaffali come dice la scorta nel Run. Quando un commesso ti coglie in flagrante chiede
## al Run il richiamo e rimanda la bustina sullo scaffale; al terzo richiamo parte la cacciata
## (`Ejection`) e la porta resta chiusa per te finché il Run dice che sei cacciato, e a
## negozi chiusi (§3.2): chi è dentro esce, poi la porta si chiude col cartello e la luce si spegne.

const SHELF_SCENE := preload("res://assets/models/shelf_small.glb")
const WALL_HEIGHT := 3.0
const WALL_THICKNESS := 0.2
const DOOR_WIDTH := 1.2
const DOOR_HEIGHT := 2.2
## Dalla porta in là lungo i muri laterali non si mettono scaffali: resta l'ingresso.
const ENTRANCE_DEPTH := 1.5
## Distanza tra i centri di due scaffali affiancati (larghi 1,2 m).
const SHELF_STEP := 1.4
const SHELF_DEPTH := 0.4
## Le isole a due facce: distanza tra le file e corridoio libero lungo i muri laterali.
const ISLAND_ROW_STEP := 2.4
const ISLAND_SIDE_AISLE := 1.6

## Strato fisico delle bustine: il raggio del giocatore le vede, il suo corpo ci passa.
const PACK_LAYER := 2
## La barra di furto di base (§3.5 B); "Mani veloci" la accorcerà.
const STEAL_SECONDS := 0.8
## Altezze dei 4 ripiani dello scaffale piccolo e posti per ripiano.
const SHELF_LEVELS: Array[float] = [1.3, 0.9, 0.5, 0.1]
const PACK_X: Array[float] = [-0.27, 0.27]
const PACK_SIZE := Vector3(0.15, 0.22, 0.025)
## La bustina sta sul bordo del ripiano; il suo corpo sporge di qualche centimetro oltre il
## fronte dello scaffale, così il raggio la colpisce prima della scatola dello scaffale.
const PACK_Z := SHELF_DEPTH / 2.0 - 0.04
const PACK_HITBOX := Vector3(0.17, 0.24, 0.14)
const PACK_COLORS: Array[Color] = [
	Color(0.25, 0.45, 0.85), Color(0.85, 0.3, 0.25), Color(0.95, 0.75, 0.2),
]
## Il bancone sta nell'ingresso, a sinistra entrando, lontano dalla porta e dagli scaffali:
## lungo la facciata, col lato del commesso verso la vetrina e quello dei clienti verso il fondo.
const COUNTER_SIZE := Vector3(2.0, 1.0, 0.6)
const COUNTER_WALL_GAP := 0.2
const COUNTER_FRONT_GAP := 0.7
## Il commesso sta tra il bancone e la vetrina, a questa distanza dal bancone.
const CLERK_COUNTER_GAP := 0.35
## Più commessi allo stesso bancone stanno a questa distanza l'uno dall'altro.
const COUNTER_CLERK_SPACING := 0.8
## Il Girovago si ferma a sistemare a questa distanza dal fronte dello scaffale.
const PATROL_AISLE_GAP := 0.6
## La griglia dei percorsi: lato di una cella e spazio da lasciare attorno agli ostacoli.
const PATH_CELL := 0.25
const PATH_CLEARANCE := 0.3
## Gli specchi: uno sopra uno scaffale ogni tre, a quest'altezza, inclinati verso il basso.
const MIRROR_EVERY := 3
const MIRROR_HEIGHT := 2.45
const MIRROR_TILT := deg_to_rad(25.0)
## La bustina del flagrante vola dalla tua mano al commesso e poi sullo scaffale.
const FLY_TO_CLERK := 0.35
const FLY_TO_SHELF := 0.5
## La porta: un battente che si apre verso fuori, cardini sul lato destro.
const DOOR_THICKNESS := 0.06
const DOOR_OPEN := PI / 2.0
## Cacciato, ti ritrovi sul marciapiede a questa distanza dalla porta (§4.2).
const SIDEWALK_DISTANCE := 1.6

var run: Run
var index := -1
var data: ShopData
var clerks: Array[Clerk] = []

var _packs: Array[StaticBody3D] = []
var _counter: StaticBody3D
var _grid := AStarGrid2D.new()
var _shelves: Array[Transform3D] = []
## Dopo un flagrante, per la durata della scena nessun altro commesso dà richiami (§4.4).
var _catch_left := 0.0
var _player_inside := false
var _door: Node3D
var _closed_sign: Node3D
## La cacciata in corso, se ce n'è una.
var ejection: Ejection
## Quello che del Run si vedeva all'ultimo `_sync`: se cambia, si rimette in pari la scena.
var _shown_state := []
var _mesh_cache: BoxMesh
var _material_cache: Array[StandardMaterial3D] = []


## Costruisce il negozio numero `shop_index` del Run e lo tiene allineato alla sua scorta.
func setup(p_run: Run, shop_index: int) -> void:
	assert(SHELF_LEVELS.size() * PACK_X.size() == ShopData.PACKS_PER_SHELF)
	run = p_run
	index = shop_index
	data = run.shops[index].data
	_build()
	_sync()


func _process(delta: float) -> void:
	_catch_left = maxf(0.0, _catch_left - delta)
	# Lo stato si legge dal Run: la scorta può cambiare anche senza passare da qui.
	if run != null and _run_state() != _shown_state:
		_sync()
	_track_player()


## Se `point` (nel mondo) è dentro il negozio, tra i suoi muri.
func contains(point: Vector3) -> bool:
	var local := to_local(point)
	var half := data.size / 2.0
	return absf(local.x) < half.x and absf(local.z) < half.y


## La strada a terra da `from` a `to` (nel mondo) che gira attorno a scaffali e bancone:
## i punti da raggiungere uno dopo l'altro, l'ultimo il più vicino possibile a `to`.
func path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var points := PackedVector3Array()
	var start := _nearest_free(_cell_of(to_local(from)))
	var goal := _nearest_free(_cell_of(to_local(to)))
	if start == Vector2i(-1, -1) or goal == Vector2i(-1, -1):
		return points
	var cells := _grid.get_id_path(start, goal, true)
	for i in range(1, cells.size()):
		points.append(to_global(_cell_center(cells[i])))
	var end := to_local(to)
	end.y = 0.0
	if not _grid.is_point_solid(_cell_of(end)):
		# L'ultima cella porta proprio dove si voleva andare.
		if not points.is_empty():
			points.remove_at(points.size() - 1)
		points.append(to_global(end))
	return points


## Dove sta il commesso al bancone: dietro il bancone, guardando verso il negozio (-Z).
func clerk_post() -> Transform3D:
	var counter := counter_position(data.size)
	return Transform3D(Basis.IDENTITY,
			Vector3(counter.x, 0, counter.z + COUNTER_SIZE.z / 2.0 + CLERK_COUNTER_GAP))


## Il corpo della bustina al posto `spot`.
func pack_body(spot: int) -> StaticBody3D:
	return _packs[spot]


## Commessi al lavoro o fermi al loro posto (§12.4): la città li fa ragionare solo nel
## negozio dove sei e in quelli accanto.
func set_clerks_active(active: bool) -> void:
	for clerk in clerks:
		clerk.process_mode = Node.PROCESS_MODE_INHERIT if active else Node.PROCESS_MODE_DISABLED


## Se i commessi stanno ragionando (vero anche in un negozio senza commessi).
func clerks_active() -> bool:
	return clerks.all(func(c: Clerk) -> bool: return c.process_mode != Node.PROCESS_MODE_DISABLED)


## Quante bustine si vedono sugli scaffali.
func visible_packs() -> int:
	return _packs.filter(func(p: StaticBody3D) -> bool: return p.visible).size()


## Dove vanno gli scaffali in un negozio di `size` metri: prima lungo il muro di fondo,
## poi lungo i muri laterali lasciando libero l'ingresso, poi a isole a due facce.
## Ogni trasformazione mette l'origine dello scaffale a terra col fronte verso la corsia.
static func shelf_transforms(size: Vector2, count: int) -> Array[Transform3D]:
	var spots: Array[Transform3D] = []
	var half := size / 2.0
	var wall_gap := SHELF_DEPTH / 2.0 + 0.02

	var back := floori((size.x - 2.0 * wall_gap) / SHELF_STEP)
	for i in back:
		var x := (i - (back - 1) / 2.0) * SHELF_STEP
		spots.append(Transform3D(Basis.IDENTITY, Vector3(x, 0, -half.y + wall_gap)))

	var side_start := -half.y + SHELF_DEPTH + 0.2
	var side_end := half.y - ENTRANCE_DEPTH
	var per_side := floori((side_end - side_start) / SHELF_STEP)
	for i in per_side:
		var z := side_start + SHELF_STEP / 2.0 + i * SHELF_STEP
		spots.append(Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(-half.x + wall_gap, 0, z)))
		spots.append(Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(half.x - wall_gap, 0, z)))

	var island_width := size.x - 2.0 * ISLAND_SIDE_AISLE
	var per_row := floori(island_width / SHELF_STEP)
	var row_z := -half.y + SHELF_DEPTH + ISLAND_ROW_STEP
	while per_row > 0 and row_z < half.y - ENTRANCE_DEPTH - SHELF_DEPTH:
		for i in per_row:
			var x := (i - (per_row - 1) / 2.0) * SHELF_STEP
			spots.append(Transform3D(Basis(Vector3.UP, PI), Vector3(x, 0, row_z - SHELF_DEPTH / 2.0)))
			spots.append(Transform3D(Basis.IDENTITY, Vector3(x, 0, row_z + SHELF_DEPTH / 2.0)))
		row_z += ISLAND_ROW_STEP

	if spots.size() < count:
		push_warning("Negozio %s: ci stanno %d scaffali, ne servono %d" % [size, spots.size(), count])
	return spots.slice(0, count)


## Il bancone, dove si paga la bustina afferrata.
func counter_body() -> StaticBody3D:
	return _counter


## Dove sta il bancone in un negozio di `size` metri: il centro della sua scatola.
static func counter_position(size: Vector2) -> Vector3:
	var half := size / 2.0
	return Vector3(-half.x + COUNTER_WALL_GAP + COUNTER_SIZE.x / 2.0, COUNTER_SIZE.y / 2.0,
			half.y - COUNTER_FRONT_GAP - COUNTER_SIZE.z / 2.0)


func _run_state() -> Array:
	return [run.pockets_full(), run.shops[index].stock(), run.held != null, run.held_shop, run.money,
			run.is_banned(index), run.shops_open(), _player_inside]


## Se la porta va tenuta chiusa per te: cacciato (§4.2), o a negozi chiusi (§3.2). Chi è
## dentro quando i negozi chiudono può ancora uscire: la porta si chiude alle sue spalle.
func _shut_for_player() -> bool:
	return run.is_banned(index) or (not run.shops_open() and not _player_inside)


func _sync() -> void:
	_shown_state = _run_state()
	var shop := run.shops[index]
	for spot in _packs.size():
		var present := shop.has_pack(spot)
		var body := _packs[spot]
		body.visible = present
		body.collision_layer = PACK_LAYER if present else 0
		(body.get_node("Interactable") as Interactable).enabled = run.can_steal(index, spot)
		(body.get_node("Grab") as Interactable).enabled = run.can_grab(index, spot)

	# Chiuso per te finché sei cacciato (§4.2) e a negozi chiusi (§3.2); durante la cacciata
	# la porta la sbatte la scena.
	if ejection == null and _shut_for_player() != is_door_closed():
		set_door_closed(_shut_for_player())
	(get_node("Lamp") as OmniLight3D).visible = run.shops_open()

	var pay := _counter.get_node("Interactable") as Interactable
	pay.enabled = run.held != null and run.held_shop == index
	if run.money >= run.held_price():
		pay.prompt_key = "PAY"
		pay.prompt_args = [MoneyText.text(run.held_price())]
	else:
		pay.prompt_key = "PAY_NOT_ENOUGH"
		pay.prompt_args = [MoneyText.text(run.held_price()), MoneyText.text(run.money)]


func _on_pack_used(_by: Node, spot: int) -> void:
	if run.steal_pack(index, spot):
		EventBus.pack_stolen.emit(index, spot)
	_sync()


func _on_pack_grabbed(_by: Node, spot: int) -> void:
	run.grab_pack(index, spot)
	_sync()


func _on_counter_used(_by: Node) -> void:
	var spot := run.held_spot
	if run.pay_held(index):
		EventBus.pack_bought.emit(index, spot)
	_sync()


func _build() -> void:
	_build_room()
	_build_counter()
	var shelves := Node3D.new()
	shelves.name = "Shelves"
	add_child(shelves)
	var spot := 0
	var placed := shelf_transforms(data.size, data.shelf_count())
	_shelves = placed
	for t in placed:
		var shelf: Node3D = SHELF_SCENE.instantiate()
		shelf.transform = t
		shelves.add_child(shelf)
		for y in SHELF_LEVELS:
			for x in PACK_X:
				if spot < data.packs:
					shelf.add_child(_pack(spot, Vector3(x, y, PACK_Z)))
				spot += 1
	_build_paths(placed)
	_build_mirrors(placed)
	_build_clerks()


## Dove vanno gli specchi: sopra uno scaffale ogni `MIRROR_EVERY`, contando dal secondo, alti
## e inclinati verso la corsia. Ogni trasformazione guarda col suo +Z verso il negozio.
static func mirror_transforms(shelves: Array[Transform3D]) -> Array[Transform3D]:
	var spots: Array[Transform3D] = []
	for i in shelves.size():
		if i % MIRROR_EVERY != 1 and not (shelves.size() == 1 and i == 0):
			continue
		var shelf := shelves[i]
		var tilted := shelf.basis * Basis(Vector3.RIGHT, MIRROR_TILT)
		spots.append(Transform3D(tilted, shelf.origin + Vector3(0, MIRROR_HEIGHT, 0)))
	return spots


func _build_mirrors(shelves: Array[Transform3D]) -> void:
	var mirrors := Node3D.new()
	mirrors.name = "Mirrors"
	add_child(mirrors)
	for t in mirror_transforms(shelves):
		var mirror := AntiTheftMirror.new()
		mirror.transform = t
		mirrors.add_child(mirror)


func _build_clerks() -> void:
	var at_counter := 0
	var wanderers := 0
	for kind in data.clerks:
		if kind == ShopData.ClerkKind.WANDERER:
			wanderers += 1
		else:
			at_counter += 1
	var counter_i := 0
	var wanderer_i := 0
	var stops := patrol_stops().size()
	for kind in data.clerks:
		var clerk := Clerk.new()
		clerk.name = "Clerk%d" % clerks.size()
		add_child(clerk)
		if kind == ShopData.ClerkKind.WANDERER:
			# I Girovaghi partono da punti diversi del giro, distanti tra loro.
			clerk.setup(self, Transform3D.IDENTITY, kind, null, floori(float(wanderer_i * stops) / wanderers))
			wanderer_i += 1
		else:
			var post := clerk_post()
			post.origin.x += (counter_i - (at_counter - 1) / 2.0) * COUNTER_CLERK_SPACING
			clerk.setup(self, post, kind)
			counter_i += 1
		clerk.caught.connect(_on_clerk_caught)
		clerks.append(clerk)


## Le soste del giro dei Girovaghi (§4.4), nel mondo: una nella corsia davanti a ogni
## scaffale, guardandolo (-Z), in ordine attorno al negozio così che il giro faccia un anello.
func patrol_stops() -> Array[Transform3D]:
	var stops: Array[Transform3D] = []
	for shelf in _shelves:
		var at := shelf.origin + shelf.basis.z * (SHELF_DEPTH / 2.0 + PATROL_AISLE_GAP)
		stops.append(Transform3D(shelf.basis, at))
	stops.sort_custom(func(a: Transform3D, b: Transform3D) -> bool:
		return atan2(a.origin.x, a.origin.z) < atan2(b.origin.x, b.origin.z))
	var world: Array[Transform3D] = []
	for stop in stops:
		world.append(global_transform * stop)
	return world


## La griglia dei percorsi: pavimento a celle, con scaffali, bancone e muri allargati di
## `PATH_CLEARANCE` perché il commesso non ci strusci contro.
func _build_paths(shelves: Array[Transform3D]) -> void:
	var cells := Vector2i(floori(data.size.x / PATH_CELL), floori(data.size.y / PATH_CELL))
	_grid.region = Rect2i(Vector2i.ZERO, cells)
	_grid.cell_size = Vector2.ONE * PATH_CELL
	_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_grid.update()
	var obstacles: Array[Rect2] = []
	for t in shelves:
		obstacles.append(_footprint(t, Vector2(1.2, SHELF_DEPTH)))
	var counter := counter_position(data.size)
	obstacles.append(_footprint(Transform3D(Basis.IDENTITY, counter), Vector2(COUNTER_SIZE.x, COUNTER_SIZE.z)))
	var half := data.size / 2.0
	for x in cells.x:
		for y in cells.y:
			var center := _cell_center(Vector2i(x, y))
			var p := Vector2(center.x, center.z)
			var solid := absf(p.x) > half.x - PATH_CLEARANCE or absf(p.y) > half.y - PATH_CLEARANCE
			for rect in obstacles:
				if rect.grow(PATH_CLEARANCE).has_point(p):
					solid = true
					break
			_grid.set_point_solid(Vector2i(x, y), solid)


## L'ingombro a terra (x, z) di una scatola larga `size` messa con la trasformazione `t`.
static func _footprint(t: Transform3D, size: Vector2) -> Rect2:
	var rect := Rect2()
	var first := true
	for corner in [Vector3(-1, 0, -1), Vector3(1, 0, -1), Vector3(-1, 0, 1), Vector3(1, 0, 1)]:
		var p: Vector3 = t * (corner * Vector3(size.x, 0, size.y) / 2.0)
		if first:
			rect = Rect2(Vector2(p.x, p.z), Vector2.ZERO)
			first = false
		else:
			rect = rect.expand(Vector2(p.x, p.z))
	return rect


func _cell_of(local: Vector3) -> Vector2i:
	var half := data.size / 2.0
	return Vector2i(floori((local.x + half.x) / PATH_CELL), floori((local.z + half.y) / PATH_CELL))


func _cell_center(cell: Vector2i) -> Vector3:
	var half := data.size / 2.0
	return Vector3((cell.x + 0.5) * PATH_CELL - half.x, 0, (cell.y + 0.5) * PATH_CELL - half.y)


## La cella libera più vicina a `cell`; (-1, -1) se non ce n'è.
func _nearest_free(cell: Vector2i) -> Vector2i:
	var region := _grid.region
	cell = cell.clamp(region.position, region.end - Vector2i.ONE)
	for radius in maxi(region.size.x, region.size.y):
		var best := Vector2i(-1, -1)
		var best_distance := INF
		for dx in range(-radius, radius + 1):
			for dy in range(-radius, radius + 1):
				if maxi(absi(dx), absi(dy)) != radius:
					continue
				var c := cell + Vector2i(dx, dy)
				if region.has_point(c) and not _grid.is_point_solid(c):
					var d := Vector2(dx, dy).length()
					if d < best_distance:
						best = c
						best_distance = d
		if best != Vector2i(-1, -1):
			return best
	return Vector2i(-1, -1)


## Entrando e uscendo dal negozio lo si dice sull'EventBus: l'HUD mostra i suoi richiami.
func _track_player() -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	var inside := player != null and data != null and contains(player.global_position)
	if inside == _player_inside:
		return
	_player_inside = inside
	if inside:
		EventBus.shop_entered.emit(index)
	else:
		EventBus.shop_left.emit(index)


## Flagrante (§4.2): la bustina che stavi rubando ti scappa di mano, vola al commesso e torna
## sullo scaffale; il negozio prende un richiamo. Le bustine in tasca restano tue.
## Con più commessi conta solo chi ti becca per primo: durante la scena nessun altro dà
## richiami (§4.4).
func _on_clerk_caught(clerk: Clerk) -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player == null or _catch_left > 0.0:
		return
	var spot := _packs.find(player.focused.get_parent()) if player.focused != null else -1
	player.cancel_steal()
	_catch_left = ClerkBrain.CAUGHT_SECONDS
	if run.catch_red_handed(index):
		EventBus.caught_red_handed.emit(index, run.shops[index].strikes)
	if spot >= 0:
		_fly_back(spot, player, clerk)
	if run.is_banned(index) and ejection == null and contains(player.global_position):
		_eject(player, clerk)


## Cacciata (§4.2): al terzo richiamo il commesso ti porta fuori. La prima della giornata è
## la scena accompagnata, le altre quella lampo.
func _eject(player: Player, clerk: Clerk) -> void:
	var escorted := run.ejections_today <= 1
	EventBus.ejected.emit(index, escorted)
	ejection = Ejection.new()
	ejection.name = "Ejection"
	add_child(ejection)
	ejection.finished.connect(func() -> void:
		ejection.queue_free()
		ejection = null
		_sync())
	ejection.start(self, clerk, player, escorted)


## Un punto appena dentro la porta, a terra (nel mondo).
func door_inside() -> Vector3:
	return to_global(Vector3(_door_center_x(), 0, data.size.y / 2.0 - 0.5))


## Il marciapiede davanti alla porta, dove finisci cacciato (nel mondo).
func sidewalk() -> Vector3:
	return to_global(Vector3(_door_center_x(), 0, data.size.y / 2.0 + SIDEWALK_DISTANCE))


## Il centro della porta, all'altezza del cartello (nel mondo).
func door_point() -> Vector3:
	return to_global(Vector3(_door_center_x(), DOOR_HEIGHT * 0.6, data.size.y / 2.0 + WALL_THICKNESS / 2.0))


func is_door_closed() -> bool:
	return is_equal_approx(_door.rotation.y, 0.0)


## Chiude o apre la porta; in `seconds` se non è subito. Chiudendola appende il cartello
## "CHIUSO", che dondola se la porta sbatte.
func set_door_closed(closed: bool, seconds := 0.0) -> void:
	var angle := 0.0 if closed else DOOR_OPEN
	_closed_sign.visible = closed
	if seconds <= 0.0:
		_door.rotation.y = angle
		return
	var tween := create_tween()
	tween.tween_property(_door, "rotation:y", angle, seconds).set_trans(Tween.TRANS_QUAD) \
			.set_ease(Tween.EASE_IN)
	if closed:
		_closed_sign.rotation.z = 0.5
		var swing := create_tween()
		swing.tween_interval(seconds)
		for i in 4:
			var side := -1.0 if i % 2 == 0 else 1.0
			swing.tween_property(_closed_sign, "rotation:z", side * 0.4 / (i + 1), 0.35) \
					.set_trans(Tween.TRANS_SINE)
		swing.tween_property(_closed_sign, "rotation:z", 0.0, 0.3).set_trans(Tween.TRANS_SINE)


func _door_center_x() -> float:
	return data.size.x / 2.0 - 1.4


func _fly_back(spot: int, player: Player, clerk: Clerk) -> void:
	var real := _packs[spot].get_child(0) as MeshInstance3D
	var ghost := MeshInstance3D.new()
	ghost.name = "FlyingPack"
	ghost.mesh = real.mesh
	ghost.material_override = real.material_override
	ghost.top_level = true
	add_child(ghost)
	var look := -player.global_basis.z
	ghost.global_position = player.eyes() + look * 0.45 + Vector3(0, -0.15, 0)
	real.visible = false
	var tween := create_tween()
	tween.tween_property(ghost, "global_position", clerk.hand_position(), FLY_TO_CLERK) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(ghost, "global_position", real.global_position, FLY_TO_SHELF) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	tween.tween_callback(func() -> void:
		real.visible = true
		ghost.queue_free())


func _pack(spot: int, at: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = "Pack%d" % spot
	body.position = at
	body.collision_layer = PACK_LAYER
	body.collision_mask = 0

	var mesh := MeshInstance3D.new()
	mesh.mesh = _pack_mesh()
	mesh.material_override = _pack_material(spot % PACK_COLORS.size())
	mesh.position.y = PACK_SIZE.y / 2.0
	body.add_child(mesh)

	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = PACK_HITBOX
	shape.shape = box
	shape.position = Vector3(0, PACK_SIZE.y / 2.0, PACK_HITBOX.z / 2.0 - PACK_SIZE.z)
	body.add_child(shape)

	var interactable := Interactable.new()
	interactable.name = "Interactable"
	interactable.prompt_key = "STEAL"
	interactable.hold_seconds = STEAL_SECONDS
	interactable.is_theft = true
	interactable.interacted.connect(_on_pack_used.bind(spot))
	body.add_child(interactable)

	# Comprare non si spiega mai (§3.5): F afferra la bustina ma non compare a schermo.
	var grab := Interactable.new()
	grab.name = "Grab"
	grab.input_action = "grab"
	grab.show_prompt = false
	grab.interacted.connect(_on_pack_grabbed.bind(spot))
	body.add_child(grab)

	_packs.append(body)
	return body


func _build_counter() -> void:
	_counter = StaticBody3D.new()
	_counter.name = "Counter"
	_counter.position = counter_position(data.size)
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = COUNTER_SIZE
	box.material = _flat(Color(0.55, 0.35, 0.22))
	mesh.mesh = box
	_counter.add_child(mesh)
	var shape := CollisionShape3D.new()
	var box_shape := BoxShape3D.new()
	box_shape.size = COUNTER_SIZE
	shape.shape = box_shape
	_counter.add_child(shape)
	# La cassa, a sinistra del commesso: ci guarda quando batte gli scontrini (§4.4).
	var register := MeshInstance3D.new()
	register.name = "Register"
	var register_box := BoxMesh.new()
	register_box.size = Vector3(0.4, 0.25, 0.35)
	register_box.material = _flat(Color(0.3, 0.32, 0.36))
	register.mesh = register_box
	register.position = Vector3(-COUNTER_SIZE.x / 2.0 + 0.35, COUNTER_SIZE.y / 2.0 + 0.125, 0)
	_counter.add_child(register)
	# Si paga al bancone, mirandolo.
	var pay := Interactable.new()
	pay.name = "Interactable"
	pay.prompt_key = "PAY"
	pay.enabled = false
	pay.interacted.connect(_on_counter_used)
	_counter.add_child(pay)
	add_child(_counter)


func _pack_mesh() -> BoxMesh:
	if _mesh_cache == null:
		_mesh_cache = BoxMesh.new()
		_mesh_cache.size = PACK_SIZE
	return _mesh_cache


func _pack_material(i: int) -> StandardMaterial3D:
	if _material_cache.is_empty():
		for c in PACK_COLORS:
			var m := StandardMaterial3D.new()
			m.albedo_color = c
			m.roughness = 0.4
			_material_cache.append(m)
	return _material_cache[i]


func _build_room() -> void:
	var half := data.size / 2.0
	var t := WALL_THICKNESS
	var floor_material := _flat(Color(0.72, 0.54, 0.36))
	var wall_material := _flat(Color(0.91, 0.85, 0.71))
	_block("Floor", Vector3(0, -0.1, 0), Vector3(data.size.x, 0.2, data.size.y), floor_material)
	_block("BackWall", Vector3(0, WALL_HEIGHT / 2.0, -half.y - t / 2.0),
			Vector3(data.size.x + 2.0 * t, WALL_HEIGHT, t), wall_material)
	_block("LeftWall", Vector3(-half.x - t / 2.0, WALL_HEIGHT / 2.0, 0),
			Vector3(t, WALL_HEIGHT, data.size.y), wall_material)
	_block("RightWall", Vector3(half.x + t / 2.0, WALL_HEIGHT / 2.0, 0),
			Vector3(t, WALL_HEIGHT, data.size.y), wall_material)

	# Facciata: la porta sta a destra guardando il negozio da fuori.
	var door_center := _door_center_x()
	var door_left := door_center - DOOR_WIDTH / 2.0
	var door_right := door_center + DOOR_WIDTH / 2.0
	var front_z := half.y + t / 2.0
	var left_width := door_left + half.x + t
	_block("FrontWall", Vector3(-half.x - t + left_width / 2.0, WALL_HEIGHT / 2.0, front_z),
			Vector3(left_width, WALL_HEIGHT, t), wall_material)
	var right_width := half.x + t - door_right
	_block("FrontWallRight", Vector3(door_right + right_width / 2.0, WALL_HEIGHT / 2.0, front_z),
			Vector3(right_width, WALL_HEIGHT, t), wall_material)
	_block("Lintel", Vector3(door_center, (DOOR_HEIGHT + WALL_HEIGHT) / 2.0, front_z),
			Vector3(DOOR_WIDTH, WALL_HEIGHT - DOOR_HEIGHT, t), wall_material)
	_build_door(Vector3(door_right, 0, front_z))

	var lamp := OmniLight3D.new()
	lamp.name = "Lamp"
	lamp.position = Vector3(0, WALL_HEIGHT - 0.3, 0)
	lamp.omni_range = data.size.length()
	lamp.light_energy = 0.8
	add_child(lamp)


## Il battente gira sui cardini in `hinge`: chiuso riempie la porta, aperto sta di taglio
## verso il marciapiede. Fuori ha il cartello "CHIUSO", appeso solo quando sei cacciato.
func _build_door(hinge: Vector3) -> void:
	_door = Node3D.new()
	_door.name = "Door"
	_door.position = hinge
	_door.rotation.y = DOOR_OPEN
	add_child(_door)
	var panel := StaticBody3D.new()
	panel.name = "Panel"
	panel.position = Vector3(-DOOR_WIDTH / 2.0, DOOR_HEIGHT / 2.0, 0)
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(DOOR_WIDTH, DOOR_HEIGHT, DOOR_THICKNESS)
	box.material = _flat(Color(0.36, 0.5, 0.42))
	mesh.mesh = box
	panel.add_child(mesh)
	var shape := CollisionShape3D.new()
	var box_shape := BoxShape3D.new()
	box_shape.size = box.size
	shape.shape = box_shape
	panel.add_child(shape)
	_door.add_child(panel)

	# Il cartello pende da un chiodo in alto: dondola attorno a quello.
	_closed_sign = Node3D.new()
	_closed_sign.name = "ClosedSign"
	_closed_sign.position = Vector3(0, DOOR_HEIGHT * 0.25, DOOR_THICKNESS / 2.0 + 0.01)
	_closed_sign.visible = false
	panel.add_child(_closed_sign)
	var board := MeshInstance3D.new()
	var board_box := BoxMesh.new()
	board_box.size = Vector3(0.5, 0.2, 0.015)
	board_box.material = _flat(Color(0.96, 0.93, 0.84))
	board.mesh = board_box
	board.position = Vector3(0, -0.15, 0)
	_closed_sign.add_child(board)
	var words := Label3D.new()
	words.name = "Words"
	words.text = "SHOP_CLOSED"
	words.font_size = 40
	words.pixel_size = 0.0025
	words.modulate = Color(0.78, 0.13, 0.11)
	words.outline_size = 0
	words.position = Vector3(0, -0.15, 0.009)
	_closed_sign.add_child(words)


func _block(block_name: String, at: Vector3, size: Vector3, material: Material) -> void:
	var body := StaticBody3D.new()
	body.name = block_name
	body.position = at
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	box.material = material
	mesh.mesh = box
	body.add_child(mesh)
	var shape := CollisionShape3D.new()
	var box_shape := BoxShape3D.new()
	box_shape.size = size
	shape.shape = box_shape
	body.add_child(shape)
	add_child(body)


func _flat(color: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	return m
