class_name City
extends Node3D
## La città in un'unica scena, senza caricamenti (SPEC §3.1, §12.4).
## La strada principale corre lungo +X, dritta, con le facciate a `STREET_HALF` metri dal
## centro: a sud (+Z) il tuo negozio al lotto 0, con locale e retrobottega; di fronte, a
## nord, la Ferramenta (chiusa per ora). Poi 8 lotti da 20 m, 4 per lato, separati da
## vicoletti da 2 m: i negozi posseduti vengono dal `Run`, ognuno un'istanza di `shop.tscn`
## al centro del suo lotto con la facciata sul marciapiede; i lotti ancora vuoti hanno il
## cartello "Affittasi". Gli imbocchi delle due traverse sono chiusi da recinzioni "Lavori in
## corso"; in fondo alla strada il cancello, ai piedi della collinetta con la villa.
## Tutto attorno edifici, siepi e la collina chiudono la città senza muri invisibili.
## Commessi attivi solo nel negozio dove sei e in quelli accanto (`ACTIVE_SPAN`).
## Segue il ciclo della giornata del Run (§2, §3.2): campanella, chiusura, rientro nel tuo
## negozio o ritorno a casa a tempo scaduto, luce del giorno e della sera, conferma del Cartello.
##
## Le distanze di §3.1 non stanno tutte insieme sulla pianta (con lotti da 20 m e vicoletti
## da 2 m le traverse a 50 e 95 m cadrebbero dentro i lotti): restano esatti i negozi di
## partenza (25 e 47 m) e il cancello (110 m); la Via delle fumetterie passa tra la seconda
## e la terza fila di lotti (~59 m) e la Galleria subito prima del cancello (~105 m), così
## la terza e la quarta fila scivolano a 71 e 93 m.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")

## Metà della strada da facciata a facciata: la Ferramenta è a ~15 m dalla tua porta.
const STREET_HALF := 7.5
## La tua porta, sul marciapiede: da qui si misurano le distanze di §3.1.
const YOUR_DOOR := Vector3(0, 0, STREET_HALF)
const LOT_WIDTH := 20.0
const LOT_DEPTH := 40.0
## Dove cadono i centri delle file di lotti lungo la strada, dalla tua porta.
const LOT_COLUMNS: Array[float] = [25.0, 47.0, 71.0, 93.0]
## In che ordine si riempiono gli 8 lotti (fila, lato): in alternanza tra i lati, prima
## avanzando lungo la strada, poi tornando indietro sull'altro lato. Lato +1 = sud, -1 = nord.
const LOT_ORDER: Array[Vector2i] = [
	Vector2i(0, 1), Vector2i(1, -1), Vector2i(2, 1), Vector2i(3, -1),
	Vector2i(0, -1), Vector2i(1, 1), Vector2i(2, -1), Vector2i(3, 1),
]
## Le due traverse (§3.1): dove incrociano la strada e quanto sono larghe.
const COMICS_STREET_X := 59.0
const GALLERY_X := 105.0
const CROSS_STREET_WIDTH := 4.0
## Il cancello della villa, in fondo alla strada, e la collinetta dietro.
const GATE_X := 110.0
const HILL_START := 113.0
const HILL_SLOPE := 7.0
const HILL_END := 175.0
const HILL_HEIGHT := 8.0
const VILLA_X := 140.0
const VILLA_SIZE := Vector3(16, 7, 12)
## Fin dove arriva la città: edifici in fondo ai lotti e oltre il tuo negozio.
const BACK_Z := STREET_HALF + LOT_DEPTH
const WEST_X := -12.0
const BUILDING_HEIGHT := 9.0
const HOARDING_HEIGHT := 2.6
## Il tuo negozio: il locale sulla strada e il retrobottega dietro (§3.1, §6).
const YOUR_SHOP_WIDTH := 12.0
const YOUR_LOCALE_DEPTH := 8.0
const YOUR_BACKROOM_DEPTH := 10.0
const YOUR_WALL_HEIGHT := 3.5
const YOUR_DOOR_WIDTH := 1.4
## La Ferramenta Industriale, di fronte (§6.3): per ora chiusa e al buio.
const HARDWARE_SIZE := Vector2(16, 12)
## I commessi ragionano nel negozio dove sei e in quelli accanto: quelli entro questa
## distanza lungo la strada (la stessa fila sull'altro lato e le file vicine).
const ACTIVE_SPAN := 26.0

const ASPHALT := Color(0.36, 0.36, 0.39)
const SIDEWALK := Color(0.66, 0.64, 0.6)
const LOT_GROUND := Color(0.55, 0.62, 0.42)
const HILL_GREEN := Color(0.42, 0.6, 0.33)
const BUILDING := Color(0.78, 0.7, 0.6)
const YOUR_WALLS := Color(0.95, 0.88, 0.74)
const HARDWARE_WALLS := Color(0.55, 0.58, 0.62)
const VILLA_WALLS := Color(0.97, 0.95, 0.9)
const ROOF := Color(0.7, 0.3, 0.22)
const HOARDING := Color(0.95, 0.78, 0.2)
const SIGN_RED := Color(0.78, 0.13, 0.11)

var run: Run
## I negozi del Run, nello stesso ordine: `shops[i]` è il negozio `i` del Run, al lotto i + 1.
var shops: Array[Shop] = []
var villa: StaticBody3D
var gate: Node3D
var minimap: Minimap
var your_shop: YourShop
## La domanda "Apri il negozio e inizia la giornata?", aperta quando giri il Cartello.
var confirm: ConfirmNote

var _player: Player
var _materials := {}
## La fase del Run e la campanella all'ultimo controllo: quando cambiano lo si dice
## sull'EventBus e la città si rimette in pari (luce, rientro a casa).
var _seen_phase := -1
var _seen_bell := false
var _seen_day := 0
var _bell: AudioStreamPlayer
var _fade: ColorRect


func _ready() -> void:
	if Game.run == null:
		Game.start(Run.new_game())
	setup(Game.run)


## Costruisce la città del Run: strada, tuo negozio, Ferramenta, lotti coi negozi posseduti,
## traverse chiuse, cancello e collinetta con la villa.
func setup(p_run: Run) -> void:
	run = p_run
	_build_ground()
	_build_your_shop()
	_build_hardware_store()
	_build_lots()
	_build_cross_street(COMICS_STREET_X)
	_build_cross_street(GALLERY_X)
	_build_edges()
	_build_hill()
	_build_minimap()
	_build_day_cycle()
	_update_clerks()
	_watch_day()


func _physics_process(_delta: float) -> void:
	_update_clerks()


func _process(_delta: float) -> void:
	_watch_day()


## Il ciclo della giornata visto dalla città (§2, §3.2): rientrando nel tuo negozio dopo la
## chiusura comincia la sera; ogni cambio di fase si annuncia sull'EventBus, cambia la luce
## e, se la sera ti trova fuori, ti riporta a casa.
func _watch_day() -> void:
	if run == null:
		return
	var player := _find_player()
	if run.phase == Run.Phase.CLOSING and player != null and your_shop.contains(player.global_position):
		run.arrive_home()
	if run.phase != _seen_phase or run.day != _seen_day:
		var first := _seen_phase == -1
		var was := _seen_phase
		_seen_phase = run.phase
		_seen_day = run.day
		_seen_bell = run.bell_rung
		_apply_light()
		if first:
			return
		match run.phase:
			Run.Phase.DAY:
				EventBus.day_started.emit(run.day)
			Run.Phase.CLOSING:
				EventBus.shops_closed.emit()
			Run.Phase.EVENING:
				EventBus.evening_started.emit(run.packs_lost_today)
				if was != Run.Phase.EVENING and player != null \
						and not your_shop.contains(player.global_position):
					_bring_home(player)
	elif run.bell_rung and not _seen_bell:
		_seen_bell = true
		_ring_bell()
		EventBus.closing_bell.emit()


## Di sera la strada è al buio e i negozi spenti; di giorno c'è il sole.
func _apply_light() -> void:
	var day := run.phase != Run.Phase.EVENING
	var sun := get_node_or_null("Sun") as DirectionalLight3D
	if sun != null:
		sun.light_energy = 1.0 if day else 0.12
	var world := get_node_or_null("Environment") as WorldEnvironment
	if world != null and world.environment != null:
		world.environment.ambient_light_energy = 0.6 if day else 0.2
		world.environment.background_energy_multiplier = 1.0 if day else 0.25


## Girato il Cartello (§2): prima di aprire si chiede conferma.
func _ask_to_open() -> void:
	var player := _find_player()
	if confirm.visible or player == null:
		return
	player.lock()
	confirm.ask("OPEN_SHOP_CONFIRM")


func _on_confirm_answered(yes: bool) -> void:
	var player := _find_player()
	if player != null:
		player.unlock()
	if yes:
		run.open_shop()
		_watch_day()


## La sera ti ha trovato fuori (§3.2): lo schermo si fa nero e sei di nuovo nel tuo negozio.
func _bring_home(player: Player) -> void:
	player.lock()
	var tween := create_tween()
	tween.tween_property(_fade, "color:a", 1.0, 0.4)
	tween.tween_callback(func() -> void:
		var spot := your_shop.home_spot()
		player.global_position = Vector3(spot.x, player.global_position.y, spot.z)
		player.velocity = Vector3.ZERO
		player.face(spot + Vector3(0, Player.STAND_EYES, -1.0)))
	tween.tween_interval(0.3)
	tween.tween_property(_fade, "color:a", 0.0, 0.5)
	tween.tween_callback(player.unlock)


func _ring_bell() -> void:
	if _bell.stream != null:
		_bell.play()


## La conferma del Cartello, il nero del rientro a casa e la campanella dei negozi.
func _build_day_cycle() -> void:
	# La luce cambia tra giorno e sera: l'ambiente è di questa città, non della scena salvata.
	var world := get_node_or_null("Environment") as WorldEnvironment
	if world != null and world.environment != null:
		world.environment = world.environment.duplicate()
	var hud := CanvasLayer.new()
	hud.name = "DayHud"
	hud.layer = 10
	add_child(hud)
	_fade = ColorRect.new()
	_fade.name = "Fade"
	_fade.color = Color(0, 0, 0, 0)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.add_child(_fade)
	confirm = ConfirmNote.new()
	confirm.name = "Confirm"
	hud.add_child(confirm)
	confirm.answered.connect(_on_confirm_answered)
	_bell = AudioStreamPlayer.new()
	_bell.name = "Bell"
	_bell.stream = _bell_sound()
	add_child(_bell)


## Il "drin" della campanella dei negozi: fatto qui finché non arrivano i suoni veri.
static func _bell_sound() -> AudioStreamWAV:
	var rate := 22050
	var samples := int(rate * 1.6)
	var data := PackedByteArray()
	data.resize(samples * 2)
	for i in samples:
		var t := float(i) / rate
		# Due colpi di campanello, uno dopo l'altro.
		var hit := fmod(t, 0.4)
		var ring := sin(TAU * 1320.0 * t) * 0.6 + sin(TAU * 1980.0 * t) * 0.3
		var value := ring * exp(-hit * 9.0) if t < 1.2 else ring * exp(-(t - 0.8) * 9.0)
		data.encode_s16(i * 2, int(clampf(value, -1.0, 1.0) * 20000.0))
	var sound := AudioStreamWAV.new()
	sound.format = AudioStreamWAV.FORMAT_16_BITS
	sound.mix_rate = rate
	sound.data = data
	return sound


## Il centro della facciata del lotto `lot` (1–8) sul marciapiede.
static func lot_front(lot: int) -> Vector3:
	var at := LOT_ORDER[lot - 1]
	return Vector3(LOT_COLUMNS[at.x], 0, at.y * STREET_HALF)


## Dove va un negozio grande `size` (facciata × profondità) nel lotto `lot`: al centro del
## lotto, con la facciata (il suo +Z) sul marciapiede e verso la strada.
static func lot_transform(lot: int, size: Vector2) -> Transform3D:
	var side := LOT_ORDER[lot - 1].y
	var front := lot_front(lot)
	var facing := Basis(Vector3.UP, PI) if side > 0 else Basis.IDENTITY
	return Transform3D(facing, front + Vector3(0, 0, side * (size.y / 2.0 + Shop.WALL_THICKNESS)))


## Quanti lotti ha la strada principale.
static func lot_count() -> int:
	return LOT_ORDER.size()


## Dove sta il cancello della villa, a terra in mezzo alla strada.
static func gate_position() -> Vector3:
	return Vector3(GATE_X, 0, 0)


## Il negozio dove ti trovi, o null se sei in strada.
func shop_with_player() -> Shop:
	var player := _find_player()
	if player == null:
		return null
	for shop in shops:
		if shop.contains(player.global_position):
			return shop
	return null


## Commessi accesi nel negozio dove sei e in quelli accanto, fermi al loro posto negli altri.
func _update_clerks() -> void:
	var player := _find_player()
	if player == null:
		return
	var at := player.global_position
	for i in shops.size():
		var shop := shops[i]
		var near := absf(at.x - lot_front(i + 1).x) <= ACTIVE_SPAN or shop.contains(at)
		if near != shop.clerks_active():
			shop.set_clerks_active(near)


func _find_player() -> Player:
	if _player == null or not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group(Player.GROUP) as Player
	return _player


func _build_lots() -> void:
	var lots := Node3D.new()
	lots.name = "Lots"
	add_child(lots)
	if run.shops.size() > lot_count():
		push_warning("La strada ha %d lotti, il Run ha %d negozi" % [lot_count(), run.shops.size()])
	for lot in range(1, lot_count() + 1):
		var i := lot - 1
		if i < run.shops.size():
			var shop: Shop = SHOP_SCENE.instantiate()
			shop.name = "Shop%d" % i
			add_child(shop)
			shop.transform = lot_transform(lot, run.shops[i].data.size)
			shop.setup(run, i)
			shops.append(shop)
		else:
			_for_rent_sign(lots, lot)


## Il cartello "Affittasi" su un palo, all'ingresso del lotto vuoto, girato verso la strada.
func _for_rent_sign(parent: Node3D, lot: int) -> void:
	var side := LOT_ORDER[lot - 1].y
	var board := Node3D.new()
	board.name = "ForRent%d" % lot
	board.position = lot_front(lot) + Vector3(0, 0, side * 1.5)
	board.rotation.y = PI if side > 0 else 0.0
	parent.add_child(board)
	_box(board, "Post", Vector3(0, 0.9, 0), Vector3(0.1, 1.8, 0.1), Color(0.45, 0.33, 0.22))
	_box(board, "Board", Vector3(0, 1.75, 0.07), Vector3(1.6, 0.6, 0.04), Cartoleria.PAPER, false)
	var words := _label("FOR_RENT", Vector3(0, 1.75, 0.1), 64, SIGN_RED)
	words.name = "Words"
	board.add_child(words)


func _build_ground() -> void:
	var ground := Node3D.new()
	ground.name = "Ground"
	add_child(ground)
	var size := Vector3(HILL_END - WEST_X + 20.0, 0.2, 2.0 * BACK_Z + 20.0)
	var center := Vector3((HILL_END + WEST_X) / 2.0, -0.1, 0)
	_box(ground, "Lots", center, size, LOT_GROUND)
	var length := GATE_X - WEST_X + 2.0
	var mid := (GATE_X + WEST_X) / 2.0
	_box(ground, "Street", Vector3(mid, 0.005, 0), Vector3(length, 0.01, 2.0 * STREET_HALF - 4.0),
			ASPHALT, false)
	for side: float in [-1.0, 1.0]:
		_box(ground, "Sidewalk", Vector3(mid, 0.02, side * (STREET_HALF - 1.0)),
				Vector3(length, 0.04, 2.0), SIDEWALK, false)


## Il tuo negozio (§3.1, `YourShop`): il locale con la porta sulla strada, sempre aperta, e dietro il
## retrobottega, collegato da un passaggio; dentro lo Scivolo e il Cartello. Arredi e magazzino arrivano
## coi loro ticket.
func _build_your_shop() -> void:
	var home := YourShop.new()
	home.name = "YourShop"
	add_child(home)
	var w := YOUR_SHOP_WIDTH
	var t := Shop.WALL_THICKNESS
	var h := YOUR_WALL_HEIGHT
	var front := STREET_HALF + t / 2.0
	var middle := STREET_HALF + t + YOUR_LOCALE_DEPTH + t / 2.0
	var back := middle + t / 2.0 + YOUR_BACKROOM_DEPTH + t / 2.0
	var depth := back - front
	_box(home, "Floor", Vector3(0, 0.01, (front + back) / 2.0), Vector3(w, 0.02, depth),
			Color(0.62, 0.45, 0.3), false)
	_wall_with_door(home, "FrontWall", front, w, h, YOUR_DOOR_WIDTH, YOUR_WALLS)
	_wall_with_door(home, "MiddleWall", middle, w, h, YOUR_DOOR_WIDTH, YOUR_WALLS)
	_box(home, "BackWall", Vector3(0, h / 2.0, back), Vector3(w, h, t), YOUR_WALLS)
	for x: float in [-w / 2.0 - t / 2.0, w / 2.0 + t / 2.0]:
		_box(home, "SideWall", Vector3(x, h / 2.0, (front + back) / 2.0), Vector3(t, h, depth + t),
				YOUR_WALLS)
	_box(home, "Roof", Vector3(0, h + 0.1, (front + back) / 2.0), Vector3(w + 0.6, 0.2, depth + 0.6),
			ROOF)
	# Il bancone del locale, dove arriveranno i clienti (§5.4).
	_box(home, "Counter", Vector3(-w / 2.0 + 2.0, 0.5, front + 4.0), Vector3(2.4, 1.0, 0.7),
			Color(0.55, 0.35, 0.22))
	var lamp := OmniLight3D.new()
	lamp.name = "LocaleLamp"
	lamp.position = Vector3(0, h - 0.4, front + YOUR_LOCALE_DEPTH / 2.0)
	lamp.omni_range = 9.0
	home.add_child(lamp)
	var back_lamp := OmniLight3D.new()
	back_lamp.name = "BackroomLamp"
	back_lamp.position = Vector3(0, h - 0.4, middle + YOUR_BACKROOM_DEPTH / 2.0)
	back_lamp.omni_range = 10.0
	back_lamp.light_energy = 0.6
	home.add_child(back_lamp)
	home.setup(run, w, front + t / 2.0, back - t / 2.0)
	home.open_requested.connect(_ask_to_open)
	your_shop = home


## La Ferramenta Industriale (§6.3), di fronte al tuo negozio: aprirà la sera con un altro
## ticket; per ora porta chiusa e insegna spenta.
func _build_hardware_store() -> void:
	var store := Node3D.new()
	store.name = "HardwareStore"
	add_child(store)
	var size := HARDWARE_SIZE
	var center_z := -STREET_HALF - size.y / 2.0
	_box(store, "Building", Vector3(0, 2.5, center_z), Vector3(size.x, 5.0, size.y), HARDWARE_WALLS)
	_box(store, "Door", Vector3(0, 1.2, -STREET_HALF + 0.03), Vector3(2.4, 2.4, 0.06),
			Color(0.3, 0.33, 0.36), false)
	_box(store, "SignBoard", Vector3(0, 4.0, -STREET_HALF + 0.06), Vector3(7.0, 1.0, 0.1),
			Color(0.22, 0.24, 0.27), false)
	var words := _label("HARDWARE_STORE", Vector3(0, 4.0, -STREET_HALF + 0.13), 120,
			Color(0.75, 0.75, 0.7))
	words.name = "Sign"
	store.add_child(words)


## Una traversa ancora chiusa (§3.1): l'imbocco da tutti e due i lati della strada ha la
## recinzione "Lavori in corso", e il cantiere è chiuso anche lungo i lotti accanto.
func _build_cross_street(x: float) -> void:
	var site := Node3D.new()
	site.name = "CrossStreet%d" % roundi(x)
	add_child(site)
	var half := CROSS_STREET_WIDTH / 2.0
	for side: float in [-1.0, 1.0]:
		var fence := Node3D.new()
		fence.name = "Roadworks"
		fence.position = Vector3(x, 0, side * STREET_HALF)
		fence.rotation.y = PI if side > 0 else 0.0
		site.add_child(fence)
		_box(fence, "Hoarding", Vector3(0, HOARDING_HEIGHT / 2.0, 0),
				Vector3(CROSS_STREET_WIDTH, HOARDING_HEIGHT, 0.1), HOARDING)
		for stripe in 3:
			_box(fence, "Stripe", Vector3(0, 0.4 + stripe * 0.8, 0.06),
					Vector3(CROSS_STREET_WIDTH, 0.2, 0.02), SIGN_RED, false)
		var words := _label("ROADWORKS", Vector3(0, 1.6, 0.08), 72, Cartoleria.INK)
		words.name = "Words"
		fence.add_child(words)
		var length := LOT_DEPTH
		var mid_z := side * (STREET_HALF + length / 2.0)
		for edge: float in [-half, half]:
			_box(site, "SideHoarding", Vector3(x + edge, HOARDING_HEIGHT / 2.0, mid_z),
					Vector3(0.1, HOARDING_HEIGHT, length), HOARDING)


## Edifici in fondo ai lotti e oltre il tuo negozio, siepe dal cancello ai lati: la città è
## chiusa da cose vere, senza muri invisibili (§3.1).
func _build_edges() -> void:
	var edges := Node3D.new()
	edges.name = "Edges"
	add_child(edges)
	var length := HILL_START - WEST_X + 8.0
	var mid := (HILL_START + WEST_X) / 2.0
	for side: float in [-1.0, 1.0]:
		_box(edges, "BackRow", Vector3(mid, BUILDING_HEIGHT / 2.0, side * (BACK_Z + 4.0)),
				Vector3(length, BUILDING_HEIGHT, 8.0), BUILDING)
	_box(edges, "WestRow", Vector3(WEST_X - 4.0, BUILDING_HEIGHT / 2.0, 0),
			Vector3(8.0, BUILDING_HEIGHT, 2.0 * BACK_Z + 16.0), BUILDING)
	# La siepe dal cancello ai palazzi in fondo, sui due lati della strada.
	for side: float in [-1.0, 1.0]:
		var hedge_length := BACK_Z - STREET_HALF
		_box(edges, "Hedge", Vector3(GATE_X, 1.5, side * (STREET_HALF + hedge_length / 2.0)),
				Vector3(1.2, 3.0, hedge_length), Color(0.25, 0.45, 0.22))
	gate = Node3D.new()
	gate.name = "Gate"
	gate.position = gate_position()
	edges.add_child(gate)
	for side: float in [-1.0, 1.0]:
		_box(gate, "Pillar", Vector3(0, 1.6, side * (STREET_HALF - 0.4)), Vector3(0.8, 3.2, 0.8),
				Color(0.85, 0.82, 0.75))
	var bars := 2.0 * STREET_HALF - 1.6
	_box(gate, "Bars", Vector3(0, 1.25, 0), Vector3(0.08, 2.5, bars), Color(0.15, 0.15, 0.17))
	for i in 12:
		var z := -bars / 2.0 + (i + 0.5) * bars / 12.0
		_box(gate, "Bar", Vector3(0, 1.4, z), Vector3(0.06, 2.8, 0.06), Color(0.15, 0.15, 0.17), false)


## La collinetta alta 8 m con la villa in vendita (§2.1), che si vede sopra i tetti già
## dalla tua porta.
func _build_hill() -> void:
	var hill := Node3D.new()
	hill.name = "Hill"
	add_child(hill)
	var width := 2.0 * BACK_Z + 16.0
	var top_start := HILL_START + HILL_SLOPE
	_box(hill, "Top", Vector3((top_start + HILL_END) / 2.0, HILL_HEIGHT / 2.0, 0),
			Vector3(HILL_END - top_start, HILL_HEIGHT, width), HILL_GREEN)
	# Il pendio davanti: un cuneo troppo ripido per salirci.
	var slope := StaticBody3D.new()
	slope.name = "Slope"
	slope.position = Vector3(HILL_START + HILL_SLOPE / 2.0, HILL_HEIGHT / 2.0, 0)
	hill.add_child(slope)
	var prism := PrismMesh.new()
	prism.left_to_right = 1.0
	prism.size = Vector3(HILL_SLOPE, HILL_HEIGHT, width)
	prism.material = _material(HILL_GREEN)
	var mesh := MeshInstance3D.new()
	mesh.mesh = prism
	slope.add_child(mesh)
	var shape := CollisionShape3D.new()
	shape.shape = prism.create_convex_shape()
	slope.add_child(shape)

	villa = _box(hill, "Villa", Vector3(VILLA_X, HILL_HEIGHT + VILLA_SIZE.y / 2.0, 0), VILLA_SIZE,
			VILLA_WALLS)
	var roof := PrismMesh.new()
	roof.size = Vector3(VILLA_SIZE.z + 1.0, 3.5, VILLA_SIZE.x + 1.0)
	roof.material = _material(ROOF)
	var roof_mesh := MeshInstance3D.new()
	roof_mesh.name = "Roof"
	roof_mesh.mesh = roof
	roof_mesh.rotation.y = PI / 2.0
	roof_mesh.position = Vector3(0, VILLA_SIZE.y / 2.0 + 1.75, 0)
	villa.add_child(roof_mesh)


## Un muro lungo `width` sul piano z = `z`, alto `height`, con al centro un vano porta.
func _wall_with_door(parent: Node3D, wall_name: String, z: float, width: float, height: float,
		door_width: float, color: Color) -> void:
	var t := Shop.WALL_THICKNESS
	var side_width := (width - door_width) / 2.0
	for side: float in [-1.0, 1.0]:
		_box(parent, wall_name, Vector3(side * (door_width + side_width) / 2.0, height / 2.0, z),
				Vector3(side_width, height, t), color)
	var lintel := height - Shop.DOOR_HEIGHT
	_box(parent, wall_name + "Lintel", Vector3(0, Shop.DOOR_HEIGHT + lintel / 2.0, z),
			Vector3(door_width, lintel, t), color)


## Una scatola colorata; con `solid` ha anche il corpo fisico ed è quello che restituisce.
func _box(parent: Node3D, box_name: String, at: Vector3, size: Vector3, color: Color,
		solid := true) -> StaticBody3D:
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	box.material = _material(color)
	mesh.mesh = box
	if not solid:
		mesh.name = box_name
		mesh.position = at
		parent.add_child(mesh)
		return null
	var body := StaticBody3D.new()
	body.name = box_name
	body.position = at
	body.add_child(mesh)
	var shape := CollisionShape3D.new()
	var box_shape := BoxShape3D.new()
	box_shape.size = size
	shape.shape = box_shape
	body.add_child(shape)
	parent.add_child(body)
	return body


func _label(key: String, at: Vector3, font_size: int, color: Color) -> Label3D:
	var label := Label3D.new()
	label.text = key
	label.font_size = font_size
	label.pixel_size = 0.005
	label.modulate = color
	label.outline_size = 0
	label.position = at
	return label


func _material(color: Color) -> StandardMaterial3D:
	if not _materials.has(color):
		var m := StandardMaterial3D.new()
		m.albedo_color = color
		_materials[color] = m
	return _materials[color]


## La minimappa disegnata a mano, in alto a destra nell'HUD.
func _build_minimap() -> void:
	var hud := CanvasLayer.new()
	hud.name = "MapHud"
	add_child(hud)
	minimap = Minimap.new()
	minimap.name = "Minimap"
	hud.add_child(minimap)
	minimap.setup(self)
	minimap.anchor_left = 1.0
	minimap.anchor_right = 1.0
	minimap.offset_left = -Minimap.CARD.x - 24.0
	minimap.offset_right = -24.0
	minimap.offset_top = 24.0
	minimap.offset_bottom = 24.0 + Minimap.CARD.y
