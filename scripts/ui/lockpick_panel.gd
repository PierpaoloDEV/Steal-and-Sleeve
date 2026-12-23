class_name LockpickPanel
extends CanvasLayer
## Il minigioco del Grimaldello a schermo (SPEC §9.1): un foglietto sotto il mirino con la
## serratura, la zona verde, la punta e i perni già scattati. Il tasto d'interazione dà il colpo;
## muovendosi si smette. Chi la apre ferma il giocatore e ascolta il rumore.

## Un colpo, giusto o sbagliato, che si sente fino a `heard_from` metri.
signal noise(heard_from: float)
signal opened
signal gave_up

const BAR := Vector2(320, 26)
const GREEN := Color(0.35, 0.68, 0.35)
const MOVES: Array[StringName] = [&"move_left", &"move_right", &"move_forward", &"move_back"]

var game := LockpickGame.new()

var _bar: Control
var _slipped := 0.0
## Il tasto che ha aperto il pannello, e i passi già in corso, vanno prima lasciati.
var _ready_to_strike := false
var _ready_to_move := false


func _ready() -> void:
	layer = 9
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.offset_top = 220
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var note := PanelContainer.new()
	note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(20, 14)))
	note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(note)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	note.add_child(column)
	_bar = Control.new()
	_bar.custom_minimum_size = Vector2(BAR.x, BAR.y + 26)
	_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_bar.draw.connect(_draw_bar)
	column.add_child(_bar)
	var hint := Cartoleria.ink_label(16)
	column.add_child(hint)
	var write := func(_key := "") -> void:
		hint.text = tr("LOCKPICK_HINT") % InputKeys.label_for("interact")
	write.call()
	Settings.changed.connect(write)


func _physics_process(delta: float) -> void:
	game.update(delta)
	_slipped = maxf(0.0, _slipped - delta)
	_bar.queue_redraw()
	var moving := MOVES.any(func(action: StringName) -> bool: return Input.is_action_pressed(action))
	if not moving:
		_ready_to_move = true
	elif _ready_to_move:
		gave_up.emit()
		return
	if not Input.is_action_pressed("interact"):
		_ready_to_strike = true
	elif _ready_to_strike:
		_ready_to_strike = false
		strike()


## Il colpo: scatta un perno o scivola. All'ultimo perno la serratura è aperta.
func strike() -> void:
	if game.strike():
		noise.emit(LockpickGame.CLICK_HEARD_FROM)
		if game.is_open():
			opened.emit()
	else:
		_slipped = 0.25
		noise.emit(LockpickGame.SLIP_HEARD_FROM)


func _draw_bar() -> void:
	var rect := Rect2(Vector2.ZERO, BAR)
	_bar.draw_rect(rect, Color(1, 1, 1, 0.5))
	# La zona buona ha anche un bordo e le righe: non si riconosce solo dal verde (§10.2).
	var zone := Rect2(game.zone * BAR.x, 0, game.zone_width() * BAR.x, BAR.y)
	_bar.draw_rect(zone, GREEN)
	var stripe := zone.position.x + 7.0
	while stripe < zone.end.x:
		_bar.draw_line(Vector2(stripe, 0), Vector2(stripe - 6.0, BAR.y), Color(Cartoleria.INK, 0.45), 1.5)
		stripe += 7.0
	_bar.draw_rect(zone, Cartoleria.INK, false, 2.0)
	_bar.draw_rect(rect, Cartoleria.STAMP_RED if _slipped > 0.0 else Cartoleria.INK, false, 2.0)
	var x := game.tip * BAR.x
	_bar.draw_line(Vector2(x, -5), Vector2(x, BAR.y + 5), Cartoleria.INK, 4.0)
	if _slipped > 0.0:
		# Scivolato: una croce sulla punta, oltre al bordo rosso.
		for side: float in [-1.0, 1.0]:
			_bar.draw_line(Vector2(x - 9.0 * side, BAR.y / 2.0 - 9.0), Vector2(x + 9.0 * side, BAR.y / 2.0 + 9.0),
					Cartoleria.STAMP_RED, 4.0)
	for i in LockpickGame.PINS:
		var at := Vector2(BAR.x / 2.0 + (i - 1) * 24.0, BAR.y + 18.0)
		_bar.draw_arc(at, 7.0, 0.0, TAU, 20, Cartoleria.INK, 2.0)
		if i < game.pins:
			_bar.draw_circle(at, 5.0, GREEN)
