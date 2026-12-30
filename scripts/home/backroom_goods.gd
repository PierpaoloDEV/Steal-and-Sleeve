class_name BackroomGoods
extends Node3D
## Come si vede la logistica del retrobottega (SPEC §6.7): solo una **vista** della simulazione
## (`BackroomSim`), che sta nel `Run`. Legge lo stato a ogni fotogramma e interpola le posizioni
## tra un tick e l'altro con `Game.tick_fraction()`; da dove il retrobottega non si può
## vedere (`can_see`) non disegna niente, ma la logica è la stessa.
## - **Bustine e carte** sono istanze di due `MultiMesh`, non nodi: bustine del colore del set,
##   carte del colore della rarità, con le sue stelle. Sui nastri seguono il percorso della cella, dal lato da cui
##   sono entrate al lato davanti, così le curve si vedono. Dove il nastro si incastra in un macchinario il
##   percorso si allunga fin dentro la bocca o la fessura dello scivolo: ci spariscono dentro, non davanti.
## - **Nei macchinari** la bustina della baia e della scrivania sta sopra il piano, le carte che
##   escono dalla scrivania in un mazzetto, quelle della cassetta, o del cestino della
##   scrivania, in una pila che cresce.
## - **Nei macchinari** la merce sta sul segnaposto `Goods` della loro scena.
## - **Lo sbustatore** sta in mezzo alla scrivania (§6.1, colli di bottiglia solo a vista): lavora,
##   dorme a testa bassa ("z Z") se non ha bustine, si guarda intorno ("?") se l'uscita è bloccata.
##   Una scrivania senza sbustatore resta vuota.
## - **Il vassoio** sotto la carta che lo Smistatore programmabile ha già destinato (§6.4): del
##   colore dell'uscita e con la forma del suo simbolo, un disco ●, un triangolo ▲ o un quadrato
##   ■, così non si legge solo dal colore.
## - **Il timbro "COPIA"** (§6.8): una striscia rossa storta sopra le copie del Duplicatore, che
##   si riconoscono anche sul nastro.
## Sta nello spazio della stanza, come `BackroomBuilder` che la crea.

const CARD_SHADER := preload("res://assets/shaders/rarity_card.gdshader")
## La bustina sdraiata, 0,22 × 0,03 × 0,3 m: la stagnola prende il colore dell'istanza.
const PACK_MESH := preload("res://assets/meshes/pack_goods.tres")
const CARD_SIZE := Vector3(0.16, 0.006, 0.22)
## Quanto è largo un vassoio e quanto sta sotto la carta.
const TRAY_SIZE := 0.3
const TRAY_DROP := 0.012
## Il timbro rosso delle copie: quanto è grande, quanto sta sopra la carta e quanto è storto.
const STAMP_SIZE := Vector3(0.15, 0.004, 0.05)
const STAMP_LIFT := 0.005
const STAMP_TILT := -0.35
## A che altezza scorre la merce sui nastri.
const BELT_TOP := 0.11
## Quanto si allunga il percorso oltre il bordo della cella, dentro un macchinario: la faccia più lontana è a
## 0,28 m e una bustina, lunga 0,3, ci sparisce tutta.
const INSIDE := 0.42
## Un nastro dritto che non tocca niente.
const NO_JOINTS: PackedFloat32Array = []
## Lo scivolo: dove comincia a salire, oltre il labbro, a che altezza lì sta la merce, e fin dove sale.
const CHUTE_FROM := 0.03
const CHUTE_LOW := 0.14
const CHUTE_TO := 0.36
## Chi si immette di fianco in un nastro dritto ne scavalca la sponda, come il pezzo `Side` del modello: di quanto
## sale, a che distanza dal centro è in cima e da dove ricade sulla gomma.
const SIDE_RISE := 0.055
const SIDE_TOP := 0.43
const SIDE_DROP := 0.28
## Metà di una bustina: sullo scivolo si inclina quanto il fondo fra la sua testa e la sua coda.
const HALF_PACK := 0.15
## Lo sbustatore è un tuo dipendente, vestito come il commesso del negozio; ogni scrivania ne ha uno diverso.
const WORKER := preload("res://scenes/npc/visual/your_clerk_model.tscn")
## Di quanto china la testa dormendo e quanto la gira quando si guarda intorno, in radianti.
const NOD := -0.55
const LOOK_AROUND := 0.9
## Il locale davanti, dal muro di mezzo alla strada, e il bordo più lontano del passaggio nel muro di mezzo
## (`your_shop_building.tscn`): da lì, attraverso la vetrina, il retrobottega si vede anche dalla strada.
const FRONT_DEPTH := 8.4
const PASSAGE_EDGE := 2.4
## La piazzola e la stradina dietro il muro di fondo (`backroom_yard.tscn`).
const YARD_DEPTH := 14.0

var run: Run
## Per i test: disegna da qualunque punto si guardi.
var always_draw := false

var _packs: MultiMeshInstance3D
var _cards: MultiMeshInstance3D
var _stamps: MultiMeshInstance3D
## I vassoi, uno per uscita dello smistatore: ●, ▲, ■.
var _trays: Array[MultiMeshInstance3D] = []
## Gli sbustatori, uno per scrivania: [pezzo, nodo, etichetta].
var _workers: Array[Array] = []
var _workers_version := -1
## Le curve e gli incastri dei nastri che ne hanno (`_joints_of`), per pezzo, rifatti quando la disposizione cambia.
var _joints := {}
var _joints_version := -1
var _joints_layout: BackroomLayout
var _clock := 0.0
## La tinta di ogni carta, per set e per numero: la rarità si conta a ogni richiesta, qui serve a ogni fotogramma.
var _tints := {}


func setup(p_run: Run) -> void:
	run = p_run
	_packs = _multi("Packs", Vector3.ZERO, PACK_MESH)
	_cards = _multi("Cards", CARD_SIZE)
	var face := ShaderMaterial.new()
	face.shader = CARD_SHADER
	face.set_shader_parameter("card", Vector2(CARD_SIZE.x, CARD_SIZE.z))
	face.set_shader_parameter("lying", true)
	_cards.material_override = face
	_stamps = _multi("Stamps", STAMP_SIZE)
	for exit in SorterRules.BOXES:
		_trays.append(_multi("Trays%d" % exit, Vector3.ZERO, _tray_mesh(exit)))


## Quanti timbri "COPIA" si vedono adesso (per i test).
func shown_stamps() -> int:
	return _stamps.multimesh.visible_instance_count if _stamps.visible else 0


## Quanti vassoi dell'uscita `exit` (0–2) si vedono adesso (per i test).
func shown_trays(exit: int) -> int:
	return _trays[exit].multimesh.visible_instance_count if _trays[exit].visible else 0


## Il vassoio dell'uscita `exit`, sottile: un disco, un triangolo o un quadrato.
static func _tray_mesh(exit: int) -> PrimitiveMesh:
	var height := 0.008
	match exit:
		0, 1:
			var disc := CylinderMesh.new()
			disc.top_radius = TRAY_SIZE / 2.0
			disc.bottom_radius = TRAY_SIZE / 2.0
			disc.height = height
			# Un cilindro con 3 lati è un triangolo.
			disc.radial_segments = 24 if exit == 0 else 3
			disc.rings = 1
			return disc
	var square := BoxMesh.new()
	square.size = Vector3(TRAY_SIZE * 0.85, height, TRAY_SIZE * 0.85)
	return square


## Quante bustine e quante carte si vedono adesso (per i test).
func shown_packs() -> int:
	return _packs.multimesh.visible_instance_count if _packs.visible else 0


func shown_cards() -> int:
	return _cards.multimesh.visible_instance_count if _cards.visible else 0


## Lo sbustatore della scrivania con la cella in alto a sinistra in `origin`, se si vede.
func worker_at(origin: Vector2i) -> Node3D:
	for worker in _workers:
		var piece: BackroomLayout.Piece = worker[0]
		if piece.origin == origin and (worker[1] as Node3D).visible:
			return worker[1]
	return null


## La scritta sopra lo sbustatore di `origin`: "z Z", "?" o niente.
func worker_mark(origin: Vector2i) -> String:
	for worker in _workers:
		if (worker[0] as BackroomLayout.Piece).origin == origin:
			return (worker[2] as Label3D).text
	return ""


## Dove si vede `goods` sul nastro `piece` di `layout` dopo `fraction` del tick, nello spazio della stanza.
static func belt_point(layout: BackroomLayout, piece: BackroomLayout.Piece, goods: Goods, fraction: float) -> Vector3:
	var center := Backroom.cell_center(piece.origin) + Vector3(0, BELT_TOP, 0)
	var came := _dir3(BackroomLayout.DIRS[goods.entered])
	var steps := lerpf(goods.last_progress, goods.progress, fraction)
	var joints := _joints_of(layout, piece)
	if joints.is_empty():
		return _along(center, came, _dir3(piece.facing()), steps)
	return _along_joined(joints, goods.entered, Basis.IDENTITY, center, came, _dir3(piece.facing()), steps).origin


## Il punto a `steps` passi in una cella col centro in `center`: si entra andando verso `came` e si esce verso
## `goes`.
static func _along(center: Vector3, came: Vector3, goes: Vector3, steps: float) -> Vector3:
	var past := (steps - BackroomSim.SPACING) / BackroomSim.SPACING * Backroom.CELL / 2.0
	return center + (came if past < 0.0 else goes) * past


## Come sta la merce a `steps` passi in un nastro che non è solo un tratto dritto: `joints` viene da `_joints_of`,
## `entered` è il verso in cui è entrata, il resto è come in `_along`. In curva segue l'arco della gomma e gira con
## lei; oltre i bordi incastrati la mezza cella dura gli stessi passi ma arriva `INSIDE` più in là; sullo scivolo
## scende inclinata, e chi si immette di fianco scavalca la sponda.
static func _along_joined(joints: PackedFloat32Array, entered: int, turned: Basis, center: Vector3, came: Vector3,
		goes: Vector3, steps: float) -> Transform3D:
	var half := Backroom.CELL / 2.0
	var across := absf(came.dot(goes)) < 0.5
	var bends := across and joints[5] > 0.0
	var length := half * PI / 2.0 if bends else Backroom.CELL
	var rise := joints[entered]
	var part := steps / BackroomSim.SPACING
	# Quanta strada ha fatto dal bordo da cui è entrata.
	var gone := lerpf(-INSIDE if rise >= 0.0 else 0.0, length / 2.0, part) if part < 1.0 \
			else lerpf(length / 2.0, length + (INSIDE if joints[4] >= 0.0 else 0.0), part - 1.0)
	var at := Transform3D(turned, center)
	if bends:
		var angle := clampf(gone / half, 0.0, PI / 2.0)
		at.basis = Basis(Vector3.UP, signf(came.cross(goes).y) * (angle - PI / 2.0)) * turned
		at.origin += (goes - came) * half - goes * half * cos(angle) + came * half * sin(angle)
		at.origin += came * minf(gone, 0.0) + goes * maxf(gone - length, 0.0)
	else:
		at.origin += (came if gone < half else goes) * (gone - half)
		if across and gone < half:
			at.origin.y += _side_height(half - gone)
	if rise > 0.0 and -gone > -HALF_PACK:
		var head := _chute_height(-gone - HALF_PACK, rise)
		var tail := _chute_height(-gone + HALF_PACK, rise)
		at.origin.y += (head + tail) / 2.0
		at.basis = Basis(came.cross(Vector3.UP), atan2(head - tail, HALF_PACK * 2.0)) * at.basis
	return at


## Di quanto è più alta del nastro la merce che si immette di fianco, a `away` metri dal suo centro.
static func _side_height(away: float) -> float:
	if away >= SIDE_TOP:
		return SIDE_RISE * clampf((Backroom.CELL / 2.0 - away) / (Backroom.CELL / 2.0 - SIDE_TOP), 0.0, 1.0)
	return SIDE_RISE * clampf(away / SIDE_DROP, 0.0, 1.0)


## Di quanto è più alto del nastro lo scivolo che sale di `rise`, a `beyond` metri oltre il bordo della cella.
static func _chute_height(beyond: float, rise: float) -> float:
	if beyond <= 0.0:
		return 0.0
	if beyond < CHUTE_FROM:
		return (CHUTE_LOW - BELT_TOP) * beyond / CHUTE_FROM
	return CHUTE_LOW - BELT_TOP + rise * (minf(beyond, CHUTE_TO) - CHUTE_FROM)


## Curva e incastri del nastro `piece` di `layout`, pronti per il percorso della merce: per ognuno dei quattro
## versi in cui può essere entrata quanto sale da lì (0 da una bocca, -1 se non c'è un macchinario), poi 0 se
## davanti c'è una bocca e -1 se no, e per ultimo 1 se è una curva. Vuoto se è dritto e non tocca niente.
static func _joints_of(layout: BackroomLayout, piece: BackroomLayout.Piece) -> PackedFloat32Array:
	var sides := layout.belt_joints(piece)
	var bends := layout.belt_shape(piece) != BackroomLayout.BeltShape.STRAIGHT
	if not bends and sides.count(BackroomLayout.Joint.NONE) == sides.size():
		return PackedFloat32Array()
	var out := PackedFloat32Array([-1, -1, -1, -1, -1, 1 if bends else 0])
	if sides[0] != BackroomLayout.Joint.NONE:
		out[4] = 0.0
	for side in range(1, 4):
		# Chi arriva da dietro si muove nel verso del nastro, chi da un lato nel verso opposto a quel lato.
		var toward := (piece.turns + side) % 4
		var entered := (toward + 2) % 4
		match sides[side]:
			BackroomLayout.Joint.MOUTH:
				out[entered] = 0.0
			BackroomLayout.Joint.CHUTE:
				out[entered] = MachineView.chute_slope(
						layout.piece_at(piece.origin + BackroomLayout.DIRS[toward]).data())
	return out


func _sync_joints() -> void:
	if _joints_layout == run.layout and _joints_version == run.layout.version:
		return
	_joints_layout = run.layout
	_joints_version = run.layout.version
	_joints.clear()
	for piece in run.layout.pieces:
		if piece.data().belt:
			var joints := _joints_of(run.layout, piece)
			if not joints.is_empty():
				_joints[piece] = joints


## Se adesso si disegna: da dove sta la camera il retrobottega si può vedere.
func is_drawing() -> bool:
	if always_draw:
		return true
	var camera := get_viewport().get_camera_3d() if is_inside_tree() else null
	return camera != null and can_see(run.backroom_level, to_local(camera.global_position))


## Se da `point`, nello spazio della stanza, si può vedere dentro il retrobottega di livello `level`: dalla
## stanza e dalla piazzola dietro, dal locale davanti, e dalla strada fin dove una linea dritta passa dalla
## vetrina e dal passaggio nel muro di mezzo. Conta dove sei, non dove guardi: girandosi non cambia niente.
static func can_see(level: int, point: Vector3) -> bool:
	if point.z <= 0.0:
		var room := Backroom.size(level)
		return absf(point.x - Backroom.center_x(level)) <= room.x / 2.0 and point.z >= -room.y - YARD_DEPTH
	var half := City.YOUR_SHOP_WIDTH / 2.0
	var outside := maxf(0.0, point.z - FRONT_DEPTH)
	return outside <= City.STREET_HALF * 2.0 \
			and absf(point.x) <= half + outside * (half + PASSAGE_EDGE) / FRONT_DEPTH + 0.5


## Quanto è passato dall'ultimo tick, da 0 a 1, per interpolare.
func tick_fraction() -> float:
	return Game.tick_fraction() if Game.run == run else 0.0


func _process(delta: float) -> void:
	if run == null:
		return
	_clock += delta
	var shown := is_drawing()
	_packs.visible = shown
	_cards.visible = shown
	_stamps.visible = shown
	for tray in _trays:
		tray.visible = shown
	_sync_workers()
	if not shown:
		for worker in _workers:
			_show_worker(worker[1], false)
		return
	_sync_joints()
	var fraction := tick_fraction()
	# Qui si passa per ogni bustina e ogni carta a ogni fotogramma: quello che è uguale per tutto il nastro si
	# calcola una volta sola, e le istanze si scrivono subito al loro posto.
	var most := 0
	for piece in run.layout.pieces:
		most += piece.goods.size() + mini(1, piece.basket.size())
	var packs := _room_for(_packs.multimesh, most)
	var cards := _room_for(_cards.multimesh, most)
	var pack_count := 0
	var card_count := 0
	var stamps: Array[Transform3D] = []
	var trays: Array[Array] = [[], [], []]
	var ways: Array[Vector3] = []
	var bases: Array[Basis] = []
	for turns in 4:
		ways.append(_dir3(BackroomLayout.DIRS[turns]))
		bases.append(Basis(Vector3.UP, MachineView.yaw(turns)))
	for piece in run.layout.pieces:
		if not piece.basket.is_empty():
			var under := MachineView.center(piece.data(), piece.origin, piece.turns) \
					+ bases[piece.turns] * MachineView.basket_spot(piece.data())
			cards.set_instance_transform(card_count, _pile(piece.basket.size(), bases[piece.turns], under))
			cards.set_instance_color(card_count, _tint(piece.basket.back().card))
			card_count += 1
		if piece.goods.is_empty():
			continue
		var belt := piece.data().belt
		var joints: PackedFloat32Array = _joints.get(piece, NO_JOINTS)
		var boxed := piece.id == BackroomSim.CARD_BOX_ID
		var at: Transform3D
		var turned := bases[piece.turns]
		var center: Vector3
		var goes: Vector3
		if belt:
			goes = ways[piece.turns]
			center = Backroom.cell_center(piece.origin) + Vector3(0, BELT_TOP, 0)
			at.basis = turned
		else:
			center = MachineView.center(piece.data(), piece.origin, piece.turns) \
					+ turned * MachineView.goods_spot(piece.data())
		# Nella cassetta la pila è una sola.
		for i in (1 if boxed else piece.goods.size()):
			var goods := piece.goods[i]
			if belt:
				var steps := lerpf(goods.last_progress, goods.progress, fraction)
				if joints.is_empty():
					at.origin = _along(center, ways[goods.entered], goes, steps)
				else:
					at = _along_joined(joints, goods.entered, turned, center, ways[goods.entered], goes, steps)
			else:
				at = _inside(piece, i, turned, center)
			if goods.pack != null:
				packs.set_instance_transform(pack_count, at)
				packs.set_instance_color(pack_count, goods.pack.card_set.pack_color())
				pack_count += 1
			else:
				cards.set_instance_transform(card_count, at)
				cards.set_instance_color(card_count, _tint(goods.card))
				card_count += 1
				if goods.card.is_copy and not boxed:
					stamps.append(at.translated_local(Vector3(0, STAMP_LIFT, 0)).rotated_local(Vector3.UP, STAMP_TILT))
			if goods.tray >= 0:
				trays[goods.tray].append(at.translated(Vector3(0, -TRAY_DROP, 0)))
	packs.visible_instance_count = pack_count
	cards.visible_instance_count = card_count
	var stamp_colors: Array[Color] = []
	stamp_colors.resize(stamps.size())
	stamp_colors.fill(Cartoleria.STAMP_RED)
	_fill(_stamps.multimesh, stamps, stamp_colors)
	for exit in _trays.size():
		var at: Array[Transform3D] = []
		at.assign(trays[exit])
		var colors: Array[Color] = []
		colors.resize(at.size())
		colors.fill(SorterRules.EXIT_COLORS[exit])
		_fill(_trays[exit].multimesh, at, colors)
	_show_workers()


func _tint(card: Card) -> Color:
	var tints: Dictionary = _tints.get_or_add(card.card_set, {})
	if not tints.has(card.index):
		tints[card.index] = CardFace.rarity_tint(card.rarity())
	return tints[card.index]


## Dove sta l'oggetto numero `index` dentro il macchinario `piece`, girato di `turned`: sul suo `Goods`, che
## nella stanza è in `top`. Nella cassetta le carte sono una pila sola, alta quanto sono.
static func _inside(piece: BackroomLayout.Piece, index: int, turned: Basis, top: Vector3) -> Transform3D:
	if piece.id == BackroomSim.CARD_BOX_ID:
		return _pile(piece.goods.size(), turned, top)
	if piece.id == BackroomSim.LINE_ID:
		return _on_line(piece, index, turned, top)
	return Transform3D(turned * Basis(Vector3.UP, index * 0.3), top + Vector3(0, index * 0.012, 0))


## La pila di `count` carte girata di `turned` e appoggiata in `top`: una scatola sola, alta quanto sono.
static func _pile(count: int, turned: Basis, top: Vector3) -> Transform3D:
	var height := maxf(1.0, count * 0.5)
	return Transform3D(turned.scaled_local(Vector3(1, height, 1)),
			top + Vector3(0, CARD_SIZE.y * height / 2.0, 0))


## Sulla linea automatica (§6.5) le bustine in lavorazione stanno in fila dal fondo verso le
## uscite, le carte che escono in tre mazzetti sopra le tre aperture.
static func _on_line(piece: BackroomLayout.Piece, index: int, turned: Basis, top: Vector3) -> Transform3D:
	var size := Vector2(piece.data().footprint) * Backroom.CELL
	if not piece.goods[index].is_pack():
		var lane := (index % 3 - 1) * Backroom.CELL
		return Transform3D(turned, top + turned * Vector3(lane, index / 3 * 0.012, -size.y * 0.4))
	# L'ultima bustina è la più indietro.
	var back := piece.goods.size() - 1 - index
	return Transform3D(turned, top + turned * Vector3(0, 0, size.y * 0.4 - back * Backroom.CELL * 0.8))


# --- gli sbustatori -------------------------------------------------------------------------

func _sync_workers() -> void:
	if _workers_version == run.layout.version:
		return
	_workers_version = run.layout.version
	for worker in _workers:
		(worker[1] as Node).queue_free()
	_workers.clear()
	for piece in run.layout.pieces:
		if piece.id != BackroomSim.DESK_ID:
			continue
		var data := piece.data()
		var body := WORKER.instantiate() as ClerkModel
		body.name = "Worker"
		var yaw := MachineView.yaw(piece.turns)
		body.position = MachineView.center(data, piece.origin, piece.turns) \
				+ MachineView.worker_spot(data).rotated(Vector3.UP, yaw)
		body.rotation.y = yaw
		MachineView.drop_shadows(body)
		body.set_person(_workers.size() * 5 + 3)
		body.set_skin(CharacterModel.SKIN_TONES[(_workers.size() * 2 + 3) % CharacterModel.SKIN_TONES.size()])
		var mark := Label3D.new()
		mark.name = "Mark"
		mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		mark.font_size = 64
		mark.outline_size = 12
		mark.position.y = 2.15
		body.add_child(mark)
		add_child(body)
		_workers.append([piece, body, mark])


func _show_workers() -> void:
	for worker in _workers:
		var piece: BackroomLayout.Piece = worker[0]
		var body: ClerkModel = worker[1]
		var mark: Label3D = worker[2]
		var state := run.desk_state(piece)
		_show_worker(body, state != BackroomSim.DeskState.NO_WORKER)
		var head := body.get_node("Head") as Node3D
		head.rotation = Vector3.ZERO
		match state:
			BackroomSim.DeskState.SLEEPING:
				mark.text = "z Z"
				head.rotation.x = NOD + sin(_clock * 1.5) * 0.05
				body.set_motion(CharacterModel.Motion.IDLE)
			BackroomSim.DeskState.BLOCKED:
				mark.text = "?"
				head.rotation.y = sin(_clock * 2.5) * LOOK_AROUND
				body.set_motion(CharacterModel.Motion.IDLE)
			_:
				mark.text = ""
				head.rotation.x = NOD / 2.0
				body.set_motion(CharacterModel.Motion.WORK)


## Accende o spegne lo sbustatore `body`: spento non fa girare nemmeno le animazioni.
static func _show_worker(body: Node3D, shown: bool) -> void:
	body.visible = shown
	body.process_mode = Node.PROCESS_MODE_INHERIT if shown else Node.PROCESS_MODE_DISABLED


# --- disegno ---------------------------------------------------------------------------------

## Una `MultiMesh` di scatole grandi `size`, o di `shape` se c'è, colorate istanza per istanza. Un
## modello tiene i suoi materiali.
func _multi(node_name: String, size: Vector3, shape: Mesh = null) -> MultiMeshInstance3D:
	var mesh := shape
	if mesh == null:
		var box := BoxMesh.new()
		box.size = size
		mesh = box
	if mesh is PrimitiveMesh:
		var material := StandardMaterial3D.new()
		material.vertex_color_use_as_albedo = true
		material.roughness = 0.6
		(mesh as PrimitiveMesh).material = material
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.mesh = mesh
	var node := MultiMeshInstance3D.new()
	node.name = node_name
	node.multimesh = multi
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	return node


## `multi` con posto per almeno `count` istanze: cresce a blocchi.
static func _room_for(multi: MultiMesh, count: int) -> MultiMesh:
	if multi.instance_count < count:
		multi.instance_count = (count / 64 + 1) * 64
	return multi


## Mette in `multi` le istanze `at` coi colori `colors` e nasconde il resto.
static func _fill(multi: MultiMesh, at: Array[Transform3D], colors: Array[Color]) -> void:
	_room_for(multi, at.size())
	for i in at.size():
		multi.set_instance_transform(i, at[i])
		multi.set_instance_color(i, colors[i])
	multi.visible_instance_count = at.size()


static func _dir3(step: Vector2i) -> Vector3:
	return Vector3(step.x, 0, -step.y)
