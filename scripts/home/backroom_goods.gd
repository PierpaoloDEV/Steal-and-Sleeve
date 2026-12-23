class_name BackroomGoods
extends Node3D
## Come si vede la logistica del retrobottega (SPEC §6.7): solo una **vista** della simulazione
## (`BackroomSim`), che sta nel `Run`. Legge lo stato a ogni fotogramma e interpola le posizioni
## tra un tick e l'altro con `Game.tick_fraction()`; quando non sei nel retrobottega non disegna
## niente, ma la logica è la stessa.
## - **Bustine e carte** sono istanze di due `MultiMesh`, non nodi: bustine del colore del set,
##   carte del colore della rarità, con le sue stelle. Sui nastri seguono il percorso della cella, dal lato da cui
##   sono entrate al lato davanti, così le curve si vedono.
## - **Nei macchinari** la bustina della baia e della scrivania sta sopra il piano, le carte che
##   escono dalla scrivania in un mazzetto, quelle della cassetta in una pila che cresce.
## - **Lo sbustatore** siede alla scrivania (§6.1, colli di bottiglia solo a vista): lavora
##   dondolando, dorme ("z Z") se non ha bustine, si guarda intorno ("?") se l'uscita è bloccata.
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
const WORKER_COLOR := Color(0.95, 0.62, 0.35)

var run: Run
## Per i test: disegna anche se il giocatore non è nel retrobottega.
var always_draw := false

var _packs: MultiMeshInstance3D
var _cards: MultiMeshInstance3D
var _stamps: MultiMeshInstance3D
## I vassoi, uno per uscita dello smistatore: ●, ▲, ■.
var _trays: Array[MultiMeshInstance3D] = []
## Gli sbustatori, uno per scrivania: [pezzo, nodo, etichetta].
var _workers: Array[Array] = []
var _workers_version := -1
var _clock := 0.0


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


## Dove si vede `goods` sul nastro `piece` dopo `fraction` del tick, nello spazio della stanza.
static func belt_point(piece: BackroomLayout.Piece, goods: Goods, fraction: float) -> Vector3:
	var steps := lerpf(goods.last_progress, goods.progress, fraction)
	var half := float(BackroomSim.SPACING)
	var center := Backroom.cell_center(piece.origin) + Vector3(0, BELT_TOP, 0)
	var came := _dir3(BackroomLayout.DIRS[goods.entered])
	var goes := _dir3(piece.facing())
	if steps < half:
		return center - came * Backroom.CELL / 2.0 * (1.0 - steps / half)
	return center + goes * Backroom.CELL / 2.0 * ((steps - half) / half)


func _process(delta: float) -> void:
	if run == null:
		return
	_clock += delta
	var shown := always_draw or _player_inside()
	_packs.visible = shown
	_cards.visible = shown
	_stamps.visible = shown
	for tray in _trays:
		tray.visible = shown
	_sync_workers()
	for worker in _workers:
		(worker[1] as Node3D).visible = false
	if not shown:
		return
	var fraction := Game.tick_fraction() if Game.run == run else 0.0
	var packs: Array[Transform3D] = []
	var pack_colors: Array[Color] = []
	var cards: Array[Transform3D] = []
	var card_colors: Array[Color] = []
	var stamps: Array[Transform3D] = []
	var trays: Array[Array] = [[], [], []]
	for piece in run.layout.pieces:
		var data := piece.data()
		for i in piece.goods.size():
			var goods := piece.goods[i]
			var at: Transform3D
			if data.belt:
				var yaw := atan2(-_dir3(piece.facing()).x, -_dir3(piece.facing()).z)
				at = Transform3D(Basis(Vector3.UP, yaw), belt_point(piece, goods, fraction))
			else:
				at = _inside(piece, i)
			if goods.is_pack():
				packs.append(at)
				pack_colors.append(goods.pack.card_set.pack_color())
			elif piece.id != BackroomSim.CARD_BOX_ID or i == 0:
				cards.append(at)
				card_colors.append(CardFace.rarity_tint(goods.card.rarity()))
				if goods.card.is_copy and piece.id != BackroomSim.CARD_BOX_ID:
					stamps.append(at.translated_local(Vector3(0, STAMP_LIFT, 0)).rotated_local(Vector3.UP, STAMP_TILT))
			if goods.tray >= 0:
				trays[goods.tray].append(at.translated(Vector3(0, -TRAY_DROP, 0)))
	_fill(_packs.multimesh, packs, pack_colors)
	_fill(_cards.multimesh, cards, card_colors)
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


## Dove sta l'oggetto numero `index` dentro il macchinario `piece`: sopra il piano. Nella cassetta
## le carte sono una pila sola, alta quanto sono.
func _inside(piece: BackroomLayout.Piece, index: int) -> Transform3D:
	var data := piece.data()
	var top := MachineView.center(data, piece.origin, piece.turns) + Vector3(0, data.height + 0.05, 0)
	if piece.id == BackroomSim.CARD_BOX_ID:
		var count := piece.goods.size()
		var height := maxf(1.0, count * 0.5)
		return Transform3D(Basis().scaled(Vector3(1, height, 1)),
				top + Vector3(0, -0.2 + CARD_SIZE.y * height / 2.0, 0))
	if piece.id == BackroomSim.LINE_ID:
		return _on_line(piece, index, top)
	return Transform3D(Basis(Vector3.UP, index * 0.3), top + Vector3(0, index * 0.012, 0.25))


## Sulla linea automatica (§6.5) le bustine in lavorazione stanno in fila dal fondo verso le
## uscite, le carte che escono in tre mazzetti sopra le tre aperture.
func _on_line(piece: BackroomLayout.Piece, index: int, top: Vector3) -> Transform3D:
	var turned := Basis(Vector3.UP, MachineView.yaw(piece.turns))
	var size := Vector2(piece.data().footprint) * Backroom.CELL
	if not piece.goods[index].is_pack():
		var lane := (index % 3 - 1) * Backroom.CELL
		return Transform3D(turned, top + turned * Vector3(lane, index / 3 * 0.012, -size.y * 0.4))
	# L'ultima bustina è la più indietro.
	var back := piece.goods.size() - 1 - index
	return Transform3D(turned, top + turned * Vector3(0, 0, size.y * 0.4 - back * Backroom.CELL * 0.8))


func _player_inside() -> bool:
	if not is_inside_tree():
		return false
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Node3D
	return player != null and Backroom.in_room(run.backroom_level,
			Backroom.cell_at(to_local(player.global_position)))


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
		var body := Node3D.new()
		body.name = "Worker"
		body.position = MachineView.center(piece.data(), piece.origin, piece.turns) \
				+ Vector3(0, piece.data().height, 0)
		var torso := MeshInstance3D.new()
		var capsule := CapsuleMesh.new()
		capsule.radius = 0.16
		capsule.height = 0.6
		torso.mesh = capsule
		torso.position.y = 0.3
		var material := StandardMaterial3D.new()
		material.albedo_color = WORKER_COLOR
		torso.material_override = material
		body.add_child(torso)
		var mark := Label3D.new()
		mark.name = "Mark"
		mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		mark.font_size = 64
		mark.outline_size = 12
		mark.position.y = 0.85
		body.add_child(mark)
		add_child(body)
		_workers.append([piece, body, mark])


func _show_workers() -> void:
	for worker in _workers:
		var piece: BackroomLayout.Piece = worker[0]
		var body: Node3D = worker[1]
		var mark: Label3D = worker[2]
		var state := run.desk_state(piece)
		body.visible = state != BackroomSim.DeskState.NO_WORKER
		body.rotation = Vector3.ZERO
		match state:
			BackroomSim.DeskState.SLEEPING:
				mark.text = "z Z"
				body.rotation.x = 0.35
			BackroomSim.DeskState.BLOCKED:
				mark.text = "?"
				body.rotation.y = sin(_clock * 2.5) * 0.9
			_:
				mark.text = ""
				body.rotation.z = sin(_clock * 9.0) * 0.08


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


## Mette in `multi` le istanze `at` coi colori `colors`; cresce a blocchi e nasconde il resto.
static func _fill(multi: MultiMesh, at: Array[Transform3D], colors: Array[Color]) -> void:
	if multi.instance_count < at.size():
		multi.instance_count = (at.size() / 64 + 1) * 64
	for i in at.size():
		multi.set_instance_transform(i, at[i])
		multi.set_instance_color(i, colors[i])
	multi.visible_instance_count = at.size()


static func _dir3(step: Vector2i) -> Vector3:
	return Vector3(step.x, 0, -step.y)
