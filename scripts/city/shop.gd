class_name Shop
extends Node3D
## Un negozio della città costruito dai dati (SPEC §3.7, §12.4): pavimento, muri con la porta
## e gli scaffali con le bustine vengono da `ShopData`, niente è piazzato a mano.
## L'origine è al centro del pavimento e la facciata con la porta guarda +Z.
## La scena non tocca i dati: chiede al Run il furto (mirando una bustina e tenendo premuto il
## tasto d'interazione), l'acquisto (afferrandola con F e pagandola al bancone) e rimette
## gli scaffali come dice la scorta nel Run.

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

var run: Run
var index := -1
var data: ShopData

var _packs: Array[StaticBody3D] = []
var _counter: StaticBody3D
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


func _process(_delta: float) -> void:
	# Lo stato si legge dal Run: la scorta può cambiare anche senza passare da qui.
	if run != null and _run_state() != _shown_state:
		_sync()


## Il corpo della bustina al posto `spot`.
func pack_body(spot: int) -> StaticBody3D:
	return _packs[spot]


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
	return [run.pockets_full(), run.shops[index].stock(), run.held != null, run.held_shop, run.money]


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
	for t in shelf_transforms(data.size, data.shelf_count()):
		var shelf: Node3D = SHELF_SCENE.instantiate()
		shelf.transform = t
		shelves.add_child(shelf)
		for y in SHELF_LEVELS:
			for x in PACK_X:
				if spot < data.packs:
					shelf.add_child(_pack(spot, Vector3(x, y, PACK_Z)))
				spot += 1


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
	# Il commesso non c'è ancora: si paga direttamente al bancone.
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
	var door_center := half.x - 1.4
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

	var lamp := OmniLight3D.new()
	lamp.name = "Lamp"
	lamp.position = Vector3(0, WALL_HEIGHT - 0.3, 0)
	lamp.omni_range = data.size.length()
	lamp.light_energy = 0.8
	add_child(lamp)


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
