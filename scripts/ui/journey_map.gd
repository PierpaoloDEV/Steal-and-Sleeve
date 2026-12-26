class_name JourneyMap
extends Control
## Il viaggio (SPEC §9.8): una cartina di carta con la linea tratteggiata che va da una città all'altra,
## circa 3 secondi. Spazio, Esc o un clic saltano. La partita è già salvata: qui non si tocca niente.

signal finished

const SECONDS := 3.0
const DESIGN := Vector2(1000, 600)
const DASH := 16.0
const LAND := Color(0.8, 0.84, 0.66)
const SEA := Color(0.72, 0.84, 0.88)

var _board: Control
var _t := 0.0
var _done := false
var _opened_frame := -1
var _from := ""
var _to := ""
var _path := PackedVector2Array()


## La cartina dalla città `from` alla città `to` (i nomi, già pronti da leggere).
func setup(from: String, to: String) -> void:
	_from = from
	_to = to


func _ready() -> void:
	Audio.music.listen({PlaceMusic.MENU: 0.0})
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_opened_frame = Engine.get_process_frames()
	var desk := ColorRect.new()
	desk.color = Cartoleria.DESK
	desk.mouse_filter = Control.MOUSE_FILTER_IGNORE
	desk.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(desk)
	var curve := Curve2D.new()
	curve.add_point(Vector2(190, 400), Vector2.ZERO, Vector2(150, -190))
	curve.add_point(Vector2(520, 330), Vector2(-110, 80), Vector2(110, -80))
	curve.add_point(Vector2(800, 190), Vector2(-120, 110), Vector2.ZERO)
	_path = curve.tessellate_even_length(5, 4.0)
	_board = Control.new()
	_board.name = "Map"
	_board.size = DESIGN
	_board.pivot_offset = DESIGN / 2.0
	_board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_board.draw.connect(_draw_map)
	add_child(_board)
	for town: Array in [[_from, Vector2(190, 400)], [_to, Vector2(800, 190)]]:
		var name_label := Cartoleria.ink_label(30)
		name_label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		name_label.text = town[0]
		name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		name_label.size = Vector2(300, 44)
		name_label.position = town[1] + Vector2(-150, 26)
		_board.add_child(name_label)
	_fit()


func _exit_tree() -> void:
	Audio.music.listen({})


func _process(delta: float) -> void:
	advance(delta)


## Va avanti di `delta` secondi (lo chiama anche il test).
func advance(delta: float) -> void:
	if _done:
		return
	_t += delta
	_fit()
	_board.queue_redraw()
	if _t >= SECONDS:
		skip()


func skip() -> void:
	if not _done:
		_done = true
		finished.emit()


func _unhandled_input(event: InputEvent) -> void:
	if Engine.get_process_frames() == _opened_frame:
		return
	var click: bool = event is InputEventMouseButton and event.pressed
	if click or event.is_action_pressed("jump") or event.is_action_pressed("pause") \
			or event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		skip()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		accept_event()
		skip()


func _fit() -> void:
	var room := get_viewport_rect().size
	_board.scale = Vector2.ONE * minf(1.0, minf(room.x / DESIGN.x, room.y / DESIGN.y) * 0.94)
	_board.position = (room - DESIGN) / 2.0
	_board.rotation_degrees = -1.2


func _draw_map() -> void:
	_board.draw_rect(Rect2(Vector2(8, 10), DESIGN), Color(0, 0, 0, 0.3))
	_board.draw_rect(Rect2(Vector2.ZERO, DESIGN), Cartoleria.PAPER)
	_board.draw_rect(Rect2(Vector2(24, 24), DESIGN - Vector2(48, 48)), SEA)
	for shape: Array in [[Vector2(230, 400), 175.0, 1.35, 3], [Vector2(770, 210), 165.0, 1.3, 8], [Vector2(520, 500), 46.0, 1.5, 5]]:
		var coast := _blob(shape[0], shape[1], shape[2], shape[3])
		_board.draw_colored_polygon(coast, LAND)
		coast.append(coast[0])
		_board.draw_polyline(coast, Color(Cartoleria.INK, 0.6), 3.0, true)
	# Le pieghe della cartina.
	for x: float in [250.0, 500.0, 750.0]:
		_board.draw_line(Vector2(x, 0), Vector2(x, DESIGN.y), Color(Cartoleria.INK, 0.1), 2.0)
	_board.draw_line(Vector2(0, 300), Vector2(DESIGN.x, 300), Color(Cartoleria.INK, 0.1), 2.0)
	var shown := int(_path.size() * smoothstep(0.0, 1.0, clampf(_t / (SECONDS * 0.85), 0.0, 1.0)))
	var gone := 0.0
	for i in range(1, shown):
		gone += _path[i].distance_to(_path[i - 1])
		if fmod(gone, DASH * 2.0) < DASH:
			_board.draw_line(_path[i - 1], _path[i], Cartoleria.STAMP_RED, 5.0, true)
	_board.draw_circle(_path[0], 11.0, Cartoleria.INK)
	var end := _path[_path.size() - 1]
	if shown >= _path.size():
		for angle: float in [PI / 4, -PI / 4]:
			_board.draw_line(end - Vector2.from_angle(angle) * 17, end + Vector2.from_angle(angle) * 17, Cartoleria.STAMP_RED, 7.0, true)
	else:
		_board.draw_arc(end, 11.0, 0, TAU, 24, Cartoleria.INK, 3.0, true)
	if shown > 0 and shown < _path.size():
		_board.draw_circle(_path[shown - 1], 9.0, Cartoleria.STAMP_RED)


## Una terra dai bordi storti attorno a `center`.
static func _blob(center: Vector2, radius: float, wide: float, twist: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in 40:
		var a := TAU * i / 40.0
		var r := radius * (1.0 + 0.1 * sin(a * 3 + twist) + 0.06 * sin(a * 7 + twist * 2.0))
		var p := center + Vector2(cos(a) * r * wide, sin(a) * r * 0.85)
		out.append(p.clamp(Vector2(24, 24), DESIGN - Vector2(24, 24)))
	return out
