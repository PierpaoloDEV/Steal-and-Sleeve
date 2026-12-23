class_name PinBoard
extends Node3D
## La **Bacheca** (SPEC §2.2, §2.3): il pannello di sughero appeso sopra il banco da lavoro.
## Ci sta il Foglietto quando non è in mano: a inizio partita, prima di staccarlo, e quando le
## cinque cose sono tutte cancellate. Le Polaroid arriveranno col loro ticket.
## L'origine è al centro del pannello e il fronte guarda +Z, verso chi sta al banco.
## La scena non tocca i dati: legge il primo giorno dal Run e si rimette in pari.

## Il pannello di sughero, in metri.
const SIZE := Vector3(1.1, 0.7, 0.03)
const CORK := Color(0.71, 0.53, 0.34)
const FRAME := Color(0.42, 0.29, 0.2)
## Il Foglietto appeso: un foglio a righe, poco storto, in alto a sinistra.
const NOTE_SIZE := Vector2(0.15, 0.2)
const NOTE_SPOT := Vector3(-0.3, 0.08, SIZE.z / 2.0 + 0.002)
const NOTE_TILT := -6.0
## Quanto ci mette il Foglietto a volare dalla Bacheca alla mano, all'inizio.
const TAKE_SECONDS := 0.7
## Dove sta chi guarda la Bacheca, a terra e davanti al banco.
const FRONT_DISTANCE := 1.5
const FLOOR_DROP := 1.55

var run: Run
## Il Foglietto appeso (anche mentre vola verso la mano).
var note: Node3D

var _flying: Tween


func setup(p_run: Run) -> void:
	run = p_run
	_build()
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


## Se il Foglietto è appeso qui adesso: il primo giorno c'è ancora, e non è in mano.
func note_pinned() -> bool:
	var first := run.first_day_here()
	return first != null and (not first.note_taken or first.finished())


## Dove sta chi guarda la Bacheca (nel mondo): a terra, davanti al banco da lavoro.
func front_spot() -> Vector3:
	return to_global(Vector3(0, -FLOOR_DROP, FRONT_DISTANCE))


## Il Foglietto si stacca e vola verso `camera` (§2.2); `done` quando è in mano. Il primo
## giorno lo segna subito come staccato, così salvando a metà non si riattacca.
func take_note(camera: Camera3D, done: Callable) -> void:
	var first := run.first_day_here()
	if first == null or first.note_taken:
		return
	first.note_taken = true
	if _flying != null:
		_flying.kill()
	note.visible = true
	var target := camera.global_position - camera.global_basis.z * 0.3 if camera != null \
			else note.global_position
	_flying = create_tween()
	_flying.tween_property(note, "global_position", target, TAKE_SECONDS) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	_flying.parallel().tween_property(note, "scale", Vector3.ONE * 0.4, TAKE_SECONDS)
	_flying.tween_callback(func() -> void:
		note.visible = false
		note.position = NOTE_SPOT
		note.scale = Vector3.ONE
		done.call())


func is_taking() -> bool:
	return _flying != null and _flying.is_running()


func _sync() -> void:
	if not is_taking():
		note.visible = note_pinned()


func _build() -> void:
	var frame := MeshInstance3D.new()
	frame.name = "Frame"
	var frame_box := BoxMesh.new()
	frame_box.size = SIZE + Vector3(0.06, 0.06, -0.005)
	frame.mesh = frame_box
	frame.material_override = _flat(FRAME)
	frame.position.z = -0.005
	add_child(frame)
	var cork := MeshInstance3D.new()
	cork.name = "Cork"
	var cork_box := BoxMesh.new()
	cork_box.size = SIZE
	cork.mesh = cork_box
	cork.material_override = _flat(CORK)
	add_child(cork)
	note = Node3D.new()
	note.name = "Note"
	note.position = NOTE_SPOT
	note.rotation_degrees.z = NOTE_TILT
	add_child(note)
	var sheet := MeshInstance3D.new()
	sheet.name = "Sheet"
	var quad := QuadMesh.new()
	quad.size = NOTE_SIZE
	sheet.mesh = quad
	sheet.material_override = _flat(Cartoleria.PAPER)
	note.add_child(sheet)
	var words := FittedSign.new()
	words.name = "Words"
	words.text = "NOTE_TITLE"
	words.font = Cartoleria.hand_font()
	words.font_size = 28
	words.pixel_size = 0.0012
	words.modulate = Cartoleria.INK
	words.outline_size = 0
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.width = NOTE_SIZE.x * 0.85 / words.pixel_size
	words.max_width = NOTE_SIZE.x * 0.85
	words.max_height = NOTE_SIZE.y * 0.7
	# sotto la puntina
	words.position = Vector3(0, -NOTE_SIZE.y * 0.06, 0.001)
	note.add_child(words)
	var pin := MeshInstance3D.new()
	pin.name = "Pin"
	var head := SphereMesh.new()
	head.radius = 0.012
	head.height = 0.024
	pin.mesh = head
	pin.material_override = _flat(Cartoleria.STAMP_RED)
	pin.position = Vector3(0, NOTE_SIZE.y / 2.0 - 0.02, 0.008)
	note.add_child(pin)


static func _flat(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	return material
