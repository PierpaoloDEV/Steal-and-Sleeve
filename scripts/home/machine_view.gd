class_name MachineView
extends RefCounted
## Come si vedono i pezzi del retrobottega (SPEC §6.1) finché non arrivano i modelli veri: un
## blocco del colore del tipo di macchinario, alto quanto dicono i dati, con una fessura scura
## sul davanti dove esce la merce; i nastri sono piatti, coi bordi e le frecce gialle del verso,
## e curvi quando la merce gli arriva da un lato.
## Ogni vista guarda il suo -Z (il davanti, da dove esce la merce) ed è centrata sull'ingombro.
## Le **frecce per terra** (`arrows`) dicono dove entra e dove esce la merce: chevron verdi che
## puntano dentro all'ingresso, frecce piene arancioni che puntano fuori all'uscita.

const INPUT_GREEN := Color(0.3, 0.85, 0.35)
const OUTPUT_ORANGE := Color(1.0, 0.55, 0.12)
const BELT_YELLOW := Color(0.95, 0.75, 0.25)
const RAIL_GREY := Color(0.6, 0.63, 0.67)
const SLOT_DARK := Color(0.1, 0.09, 0.08)
## Quanto stanno fuori dall'ingombro le frecce per terra, e a che altezza.
const ARROW_GAP := 0.42
const ARROW_LIFT := 0.03
## I lati di un pezzo nel suo spazio, in quarti di giro dal davanti in senso orario: davanti,
## destra, dietro, sinistra.
const SIDES: Array[Vector3] = [Vector3(0, 0, -1), Vector3(1, 0, 0), Vector3(0, 0, 1), Vector3(-1, 0, 0)]

## Mesh e materiali in comune fra tutte le viste (`_shared`).
static var _made := {}


## La rotazione attorno a Y che fa guardare a un pezzo girato di `turns` il suo verso.
static func yaw(turns: int) -> float:
	return -turns * PI / 2.0


## Dove va il centro di un pezzo nello spazio della stanza.
static func center(data: MachineData, origin: Vector2i, turns: int) -> Vector3:
	var size := data.size_turned(turns)
	var low := Backroom.cell_center(origin)
	var high := Backroom.cell_center(origin + size - Vector2i.ONE)
	return (low + high) / 2.0


## La vista di `data`; per un nastro `shape` dice se è dritto o curvo.
static func build(data: MachineData,
		shape := BackroomLayout.BeltShape.STRAIGHT) -> Node3D:
	var root := Node3D.new()
	root.name = data.id
	if data.belt:
		_belt(root, data, shape)
	else:
		_machine(root, data)
	return root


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
		var arrow := MeshInstance3D.new()
		arrow.name = ("In%d_%d" if inward else "Out%d_%d") % [side, i]
		arrow.mesh = _chevron_mesh() if inward else _arrow_mesh()
		arrow.material_override = _flat(INPUT_GREEN if inward else OUTPUT_ORANGE)
		arrow.position = normal * reach + along * offset + Vector3(0, ARROW_LIFT, 0)
		# La freccia è disegnata verso -Z: la si gira verso fuori, o verso dentro all'ingresso.
		var pointing := -normal if inward else normal
		arrow.rotation.y = atan2(-pointing.x, -pointing.z)
		arrow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(arrow)


static func _machine(root: Node3D, data: MachineData) -> void:
	var size := Vector2(data.footprint) * Backroom.CELL
	var block := Vector3(size.x * 0.9, data.height, size.y * 0.9)
	_box(root, "Block", block, Vector3(0, data.height / 2.0, 0), data.color)
	_box(root, "Lid", Vector3(block.x * 0.96, 0.04, block.z * 0.96),
			Vector3(0, data.height + 0.02, 0), data.color.lightened(0.25))
	# La fessura dove esce la merce, sul davanti (le aperture del modello, §6.1).
	if data.ports in [MachineData.Ports.STRAIGHT, MachineData.Ports.SPLIT,
			MachineData.Ports.MERGE, MachineData.Ports.OUT_ONLY]:
		var slot_height := minf(0.3, data.height * 0.5)
		# La linea automatica ne ha una per cella, affiancate (§6.1).
		var slots := data.footprint.x if data.ports == MachineData.Ports.OUT_ONLY else 1
		for i in slots:
			var across := (i - (slots - 1) / 2.0) * Backroom.CELL
			_box(root, "Slot%d" % i if i > 0 else "Slot",
					Vector3(block.x * 0.6 / slots, slot_height, 0.04),
					Vector3(across, slot_height / 2.0 + 0.08, -block.z / 2.0 - 0.01), SLOT_DARK)


static func _belt(root: Node3D, data: MachineData, shape: BackroomLayout.BeltShape) -> void:
	var cell := Backroom.CELL
	_box(root, "Bed", Vector3(cell * 0.98, 0.1, cell * 0.98), Vector3(0, 0.05, 0), data.color)
	# I bordi stanno dove la merce non entra né esce: ai lati se è dritto, dietro e sul lato
	# opposto a quello da cui arriva se è curvo.
	var rail := cell * 0.98
	var walls: Array[int] = [1, 3]
	match shape:
		BackroomLayout.BeltShape.FROM_LEFT:
			walls = [1, 2]
		BackroomLayout.BeltShape.FROM_RIGHT:
			walls = [3, 2]
	for side in walls:
		var normal := SIDES[side]
		var size := Vector3(0.07, 0.18, rail) if side % 2 == 1 else Vector3(rail, 0.18, 0.07)
		_box(root, "Rail%d" % side, size, normal * cell * 0.46 + Vector3(0, 0.09, 0), RAIL_GREY)
	var from := SIDES[2]
	match shape:
		BackroomLayout.BeltShape.FROM_LEFT:
			from = SIDES[3]
		BackroomLayout.BeltShape.FROM_RIGHT:
			from = SIDES[1]
	# Le frecce gialle seguono la merce: da dove entra al centro, poi verso il davanti.
	# Più il nastro è veloce più ce n'è, una, due o tre alla volta: i tre nastri non si distinguono
	# solo dal colore (§10.2).
	var many := belt_chevrons(data)
	for step in [[from * (0.4 if many == 1 else 0.27), -from], [SIDES[0] * (0.35 if many == 1 else 0.27), SIDES[0]]]:
		var pointing: Vector3 = step[1]
		for i in many:
			var arrow := MeshInstance3D.new()
			arrow.name = "Chevron"
			arrow.mesh = _chevron_mesh(0.45 if many == 1 else 0.36)
			arrow.material_override = _flat(BELT_YELLOW)
			arrow.position = (step[0] as Vector3) + pointing * (i - (many - 1) / 2.0) * 0.14 + Vector3(0, 0.105, 0)
			arrow.rotation.y = atan2(-pointing.x, -pointing.z)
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


static func _box(root: Node3D, box_name: String, size: Vector3, at: Vector3,
		color: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = box_name
	node.mesh = _shared("box %s" % size, func() -> Resource:
		var mesh := BoxMesh.new()
		mesh.size = size
		return mesh)
	node.position = at
	node.material_override = _shared("paint %s" % color.to_html(), func() -> Resource:
		var material := StandardMaterial3D.new()
		material.albedo_color = color
		material.roughness = 0.7
		return material)
	root.add_child(node)
	return node


static func _flat(color: Color) -> StandardMaterial3D:
	return _shared("flat %s" % color.to_html(), func() -> Resource:
		var material := StandardMaterial3D.new()
		material.albedo_color = color
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		return material)


## La mesh o il materiale `key`, uguale per tutti i pezzi: lo fa `make` la prima volta. Con le
## risorse in comune centinaia di nastri si disegnano in pochi colpi. Nessuno le modifica.
static func _shared(key: String, make: Callable) -> Resource:
	if not _made.has(key):
		_made[key] = make.call()
	return _made[key]


## La freccia d'uscita: un'asta e una punta piena, sdraiate per terra, verso -Z.
static func _arrow_mesh() -> ArrayMesh:
	return _shared("arrow", _make_arrow)


static func _make_arrow() -> ArrayMesh:
	var points := PackedVector3Array([
		# L'asta.
		Vector3(-0.08, 0, 0.22), Vector3(0.08, 0, 0.22), Vector3(0.08, 0, -0.02),
		Vector3(-0.08, 0, 0.22), Vector3(0.08, 0, -0.02), Vector3(-0.08, 0, -0.02),
		# La punta.
		Vector3(-0.22, 0, -0.02), Vector3(0.22, 0, -0.02), Vector3(0, 0, -0.26),
	])
	return _triangles(points)


## Il chevron d'ingresso (e quello dei nastri): una V vuota sdraiata per terra, verso -Z.
static func _chevron_mesh(size := 0.5) -> ArrayMesh:
	return _shared("chevron %s" % size, _make_chevron.bind(size))


static func _make_chevron(size: float) -> ArrayMesh:
	var s := size
	var w := s * 0.22
	var tip := Vector3(0, 0, -s * 0.35)
	var left := Vector3(-s * 0.45, 0, s * 0.2)
	var right := Vector3(s * 0.45, 0, s * 0.2)
	var points := PackedVector3Array([
		left, left + Vector3(0, 0, w), tip + Vector3(0, 0, w),
		left, tip + Vector3(0, 0, w), tip,
		tip, tip + Vector3(0, 0, w), right + Vector3(0, 0, w),
		tip, right + Vector3(0, 0, w), right,
	])
	return _triangles(points)


static func _triangles(points: PackedVector3Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	var normals := PackedVector3Array()
	for i in points.size():
		normals.append(Vector3.UP)
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
