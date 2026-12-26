class_name MachineView
extends RefCounted
## Le viste dei pezzi del retrobottega (SPEC §6.1, §12.6): prende la scena visiva di ogni macchinario da
## `scenes/home/visual/machines/<id>.tscn` e la mette al suo posto. Le forme stanno tutte lì: qui ci sono
## solo dove va un pezzo, il suo corpo solido, quale forma del nastro serve, dritto o curvo, e i suoi incastri
## nei macchinari accanto.
## Ogni vista guarda il suo -Z (il davanti, da dove esce la merce) ed è centrata sull'ingombro.
## Le **frecce per terra** (`arrows`) dicono dove entra e dove esce la merce: chevron verdi che
## puntano dentro all'ingresso, frecce piene arancioni che puntano fuori all'uscita.

const SCENES := "res://scenes/home/visual/machines/%s.tscn"
const ARROW_IN := preload("res://scenes/home/visual/machines/floor_arrow_in.tscn")
const ARROW_OUT := preload("res://scenes/home/visual/machines/floor_arrow_out.tscn")
## Le forme nella scena di un nastro, una per `BackroomLayout.BeltShape`.
const BELT_SHAPES := {
	BackroomLayout.BeltShape.STRAIGHT: "Straight",
	BackroomLayout.BeltShape.FROM_LEFT: "FromLeft",
	BackroomLayout.BeltShape.FROM_RIGHT: "FromRight",
}
## Gli incastri nella scena di un nastro: quello davanti e, disegnati dietro, quelli da cui arriva la merce.
const INTO := "Into"
const FROM_JOINTS := {
	BackroomLayout.Joint.MOUTH: "OutOf",
	BackroomLayout.Joint.CHUTE: "Slide",
}
## Il tratto di chi si immette di fianco in un nastro dritto: arriva dal bordo della cella e scavalca la sponda.
const SIDE_JOINT := "Side"
## La gomma dei tre nastri: scorre con la simulazione (`run_belts`).
const BANDS: Array[ShaderMaterial] = [preload("res://assets/materials/belt_band.tres"),
		preload("res://assets/materials/fast_belt_band.tres"), preload("res://assets/materials/express_belt_band.tres")]
## Quanto stanno fuori dall'ingombro le frecce per terra, e a che altezza.
const ARROW_GAP := 0.42
const ARROW_LIFT := 0.03
## I lati di un pezzo nel suo spazio, in quarti di giro dal davanti in senso orario: davanti,
## destra, dietro, sinistra.
const SIDES: Array[Vector3] = [Vector3(0, 0, -1), Vector3(1, 0, 0), Vector3(0, 0, 1), Vector3(-1, 0, 0)]

## Le scene già caricate, per id, e i loro segnaposto già letti, per nome e per id.
static var _scenes := {}
static var _spots := {}
static var _slopes := {}


## La rotazione attorno a Y che fa guardare a un pezzo girato di `turns` il suo verso.
static func yaw(turns: int) -> float:
	return -turns * PI / 2.0


## Dove va il centro di un pezzo nello spazio della stanza.
static func center(data: MachineData, origin: Vector2i, turns: int) -> Vector3:
	var size := data.size_turned(turns)
	var low := Backroom.cell_center(origin)
	var high := Backroom.cell_center(origin + size - Vector2i.ONE)
	return (low + high) / 2.0


## La vista di `data`; per un nastro `shape` dice se è dritto o curvo e `joints` come si incastra nei
## macchinari accanto (`BackroomLayout.belt_joints`); senza, finisce ai bordi della cella.
static func build(data: MachineData, shape := BackroomLayout.BeltShape.STRAIGHT,
		joints: Array[BackroomLayout.Joint] = []) -> Node3D:
	var root := _scene(data.id).instantiate() as Node3D
	if data.belt:
		var model := root.get_node("Model")
		for other: int in BELT_SHAPES:
			if other != shape:
				model.get_node(BELT_SHAPES[other]).free()
		_join(model, shape, joints)
	return root


## Tiene nel nastro `model` solo gli incastri di `joints`, ognuno girato verso il suo lato.
static func _join(model: Node, shape: BackroomLayout.BeltShape, joints: Array[BackroomLayout.Joint]) -> void:
	for side in range(1, joints.size()):
		if joints[side] == BackroomLayout.Joint.NONE:
			continue
		if joints[side] in FROM_JOINTS:
			_add_joint(model, FROM_JOINTS[joints[side]], side)
		if side != 2 and shape == BackroomLayout.BeltShape.STRAIGHT:
			_add_joint(model, SIDE_JOINT, side)
	for drawn: String in FROM_JOINTS.values() + [SIDE_JOINT]:
		model.get_node(drawn).free()
	if joints.is_empty() or joints[0] == BackroomLayout.Joint.NONE:
		model.get_node(INTO).free()


static func _add_joint(model: Node, drawn: String, side: int) -> void:
	var joint := model.get_node(drawn).duplicate() as Node3D
	joint.name = "%s%d" % [drawn, side]
	joint.rotation.y = yaw(side - 2)
	model.add_child(joint)


## Toglie le ombre a `view`: nel retrobottega le lampade non ne fanno e il sole si ferma al tetto, ma disegnarle
## costerebbe lo stesso, e in un capannone pieno sono centinaia.
static func drop_shadows(view: Node3D) -> void:
	for mesh: MeshInstance3D in view.find_children("*", "MeshInstance3D", true, false):
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _scene(id: String) -> PackedScene:
	if not _scenes.has(id):
		_scenes[id] = load(SCENES % id)
	return _scenes[id]


## Dove sta la merce dentro il macchinario `data`, nel suo spazio: il `Goods` della sua scena.
static func goods_spot(data: MachineData) -> Vector3:
	return _spot(data, "Goods")


## Dove sta la pila di carte nel cestino della scrivania `data`.
static func basket_spot(data: MachineData) -> Vector3:
	return _spot(data, "Basket")


## Dove sta in piedi lo sbustatore, nello spazio della scrivania `data`.
static func worker_spot(data: MachineData) -> Vector3:
	return _spot(data, "Worker")


## Quanto salgono gli scivoli di `data`, in metri per metro.
static func chute_slope(data: MachineData) -> float:
	if not _slopes.has(data.id):
		var root := _scene(data.id).instantiate()
		_slopes[data.id] = (root as MachineModel).chute_slope if root is MachineModel else 0.0
		root.free()
	return _slopes[data.id]


static func _spot(data: MachineData, spot: String) -> Vector3:
	var spots: Dictionary = _spots.get_or_add(spot, {})
	if not spots.has(data.id):
		var root := _scene(data.id).instantiate()
		var marker := root.get_node_or_null(spot) as Node3D
		spots[data.id] = marker.position if marker != null else Vector3(0, data.height, 0)
		root.free()
	return spots[data.id]


## Fa scorrere la gomma di tutti i nastri a `seconds` della simulazione, insieme alla merce.
static func run_belts(seconds: float) -> void:
	for band in BANDS:
		band.set_shader_parameter(&"travel", fposmod(seconds, 1.0))


## Il corpo solido di un macchinario piazzato, perché non ci si passi attraverso e lo sguardo
## lo trovi. I nastri non ne hanno: ci si cammina sopra.
static func body(data: MachineData) -> StaticBody3D:
	var solid := StaticBody3D.new()
	solid.name = "Body"
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	var size := Vector2(data.footprint) * Backroom.CELL
	box.size = Vector3(size.x * 0.92, data.height, size.y * 0.92)
	shape.shape = box
	shape.position.y = data.height / 2.0
	solid.add_child(shape)
	return solid


## Le frecce per terra di `data`: dove entra (verdi) e dove esce (arancioni) la merce.
static func arrows(data: MachineData) -> Node3D:
	var root := Node3D.new()
	root.name = "Arrows"
	var ins: Array[int] = []
	var outs: Array[int] = []
	match data.ports:
		MachineData.Ports.STRAIGHT:
			ins = [2]
			outs = [0]
		MachineData.Ports.SPLIT:
			ins = [2]
			outs = [0, 1, 3]
		MachineData.Ports.MERGE:
			ins = [1, 2, 3]
			outs = [0]
		MachineData.Ports.OUT_ONLY:
			outs = [0]
		MachineData.Ports.IN_ANY:
			ins = [0, 1, 2, 3]
	for side in ins:
		_side_arrows(root, data, side, true)
	for side in outs:
		_side_arrows(root, data, side, false)
	return root


## Quante frecce d'ingresso e d'uscita ha la vista `arrows_node` (per i test).
static func count_arrows(arrows_node: Node3D, inputs: bool) -> int:
	var prefix := "In" if inputs else "Out"
	return arrows_node.get_children().filter(func(n: Node) -> bool:
		return n.name.begins_with(prefix)).size()


## Una freccia per ogni cella lungo il lato `side`, appena fuori dall'ingombro.
static func _side_arrows(root: Node3D, data: MachineData, side: int, inward: bool) -> void:
	var half := Vector2(data.footprint) * Backroom.CELL / 2.0
	var normal := SIDES[side]
	var along := SIDES[(side + 1) % 4]
	var cells := data.footprint.x if side % 2 == 0 else data.footprint.y
	var reach := (half.y if side % 2 == 0 else half.x) + ARROW_GAP
	for i in cells:
		var offset := (i - (cells - 1) / 2.0) * Backroom.CELL
		var arrow := (ARROW_IN if inward else ARROW_OUT).instantiate() as Node3D
		arrow.name = ("In%d_%d" if inward else "Out%d_%d") % [side, i]
		arrow.position = normal * reach + along * offset + Vector3(0, ARROW_LIFT, 0)
		# La freccia è disegnata verso -Z: la si gira verso fuori, o verso dentro all'ingresso.
		var pointing := -normal if inward else normal
		arrow.rotation.y = atan2(-pointing.x, -pointing.z)
		drop_shadows(arrow)
		root.add_child(arrow)


## Quante frecce alla volta ha il nastro `data`: 1 il normale, 2 il veloce, 3 l'express.
static func belt_chevrons(data: MachineData) -> int:
	return clampi(1 + roundi(log(maxf(data.speed, 1.0)) / log(2.0)), 1, 3)


## Una scritta che guarda sempre chi legge, sopra un pezzo: il suo nome, o un segno.
static func sign_text(text: String, height: float, size := 48) -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.font = Cartoleria.hand_font()
	label.font_size = size
	label.outline_size = size / 4
	label.pixel_size = 0.004
	label.modulate = Color.WHITE
	label.outline_modulate = Color(0, 0, 0, 0.85)
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = true
	label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	label.position.y = height
	return label

