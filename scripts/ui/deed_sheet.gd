class_name DeedSheet
extends Control
## Il **Rogito** (SPEC §2.1): l'"Atto di acquisto" dell'obiettivo finale, un foglio stampato riga per
## riga come lo scontrino serale, coi numeri che salgono; in fondo sbatte il timbro rosso "VENDUTO" e
## compare la firma a scarabocchio. Accanto, su un post-it, le fasce del bonus velocità con la tua
## cerchiata e la Notorietà che prenderesti cambiando città (§9.8). Spazio (o un clic) stampa tutto.
## Si apre in tre modi (`Mode`): la prima volta, che a foglio finito porta ai titoli di coda; con la
## **scelta**, due post-it sotto il foglio; in lettura, dalla Mensola dei trofei.
## Chi lo apre blocca il giocatore e lo sblocca dopo.

## Il primo Rogito è finito, o si è premuto "Titoli di coda": si va ai titoli.
signal credits_asked
## "Continua in questa città".
signal continue_chosen
## "Cambia città".
signal change_city_asked
## Chiuso dopo averlo riletto.
signal closed

enum Mode { FIRST, CHOICE, READ }
enum State { HIDDEN, PRINTING, DONE }

const ROW_SECONDS := 0.95
## Quanto ci mette il numero di una riga a salire.
const COUNT_SECONDS := 0.7
const HEAD_SECONDS := 0.6
const STAMP_SECONDS := 0.7
const SIGN_SECONDS := 1.1
## Quanto aspetta la scelta prima di rispondere alla tastiera: chi preme Spazio in fretta non sceglie
## per sbaglio.
const FOCUS_DELAY := 1.0
## Il disegno è pensato per questo spazio: su uno schermo più piccolo si rimpicciolisce.
const DESIGN := Vector2(1120, 690)
const WIDTH := 480.0
const SHADE := Color(0.05, 0.04, 0.03, 0.28)

var state := State.HIDDEN
var mode := Mode.CHOICE

var _deed: Deed
var _board: Control
var _paper: PanelContainer
var _where: Label
var _rows: VBoxContainer
## Le righe: `node`, `label`, `value`, `kind`, `start`.
var _printed: Array[Dictionary] = []
var _stamp: Label
var _signature: Control
var _speed: PanelContainer
var _speed_lines: VBoxContainer
var _choices: Control
var _continue: Button
var _leave: Button
var _credits: Button
var _hint: Label
var _hint_box: PanelContainer
var _sound: AudioStreamPlayer
var _t := 0.0
var _stamp_at := 0.0
var _sign_at := 0.0
var _end := 0.0
var _mouse_before := Input.MOUSE_MODE_VISIBLE
var _opened_frame := -1


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	visible = false
	Settings.changed.connect(func(key: String) -> void:
		# A stampa finita il promemoria resta fermo: cambiando i tasti si riscrive.
		if key == Settings.KEYS and visible:
			_refresh())


## Mostra `deed`; `at_once` se è già stampato (chi torna dai titoli di coda, o lo rilegge).
func show_deed(deed: Deed, p_mode: Mode, at_once := false) -> void:
	_deed = deed
	mode = p_mode
	_opened_frame = Engine.get_process_frames()
	if not visible:
		_mouse_before = Input.mouse_mode
	visible = true
	_fill()
	_t = _end if at_once else 0.0
	state = State.PRINTING
	_refresh()


func close() -> void:
	if not visible:
		return
	visible = false
	state = State.HIDDEN
	Audio.paper.stop_printing()
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before


## Spazio o clic: mentre stampa stampa subito tutto; poi, se non c'è una scelta da fare, va avanti.
func press() -> void:
	if state == State.PRINTING:
		Audio.paper.stop_printing()
		if _t <= _stamp_at:
			Audio.play(_sound)
		_t = _end
		_refresh()
	elif state == State.DONE and mode == Mode.FIRST:
		credits_asked.emit()
	elif state == State.DONE and mode == Mode.READ:
		close()
		closed.emit()


## Quanto dura la stampa intera, in secondi.
func print_seconds() -> float:
	return _end


## Le righe già stampate come si leggono adesso ("Bustine rubate  41.000").
func shown_lines() -> PackedStringArray:
	var out := PackedStringArray()
	for line in _printed:
		if (line.node as Control).visible:
			out.append(line.text if line.label == null else "%s  %s" % [tr(line.text), (line.label as Label).text])
	return out


func is_stamped() -> bool:
	return _stamp.visible


## Se si vedono i due post-it della scelta.
func is_choosing() -> bool:
	return visible and _choices.visible


func _process(delta: float) -> void:
	if state != State.PRINTING:
		return
	var before := _t
	_t += delta
	for line in _printed:
		if before <= line.start and line.start < _t:
			Audio.paper.print_row(COUNT_SECONDS)
	if before <= _stamp_at and _stamp_at < _t:
		Audio.play(_sound)
	if before <= _sign_at and _sign_at < _t:
		Audio.paper.signature()
	_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if not visible or Engine.get_process_frames() == _opened_frame:
		return
	var click: bool = event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT
	var out: bool = mode == Mode.READ and (event.is_action_pressed("interact")
			or event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause"))
	if event.is_action_pressed("jump") or out or (click and state == State.PRINTING):
		press()
		get_viewport().set_input_as_handled()


func _refresh() -> void:
	for line in _printed:
		(line.node as Control).visible = _t >= line.start
		var done := clampf((_t - line.start) / COUNT_SECONDS, 0.0, 1.0)
		var shown: int = line.value if done >= 1.0 else roundi(line.value * (1.0 - (1.0 - done) * (1.0 - done)))
		if line.label != null:
			(line.label as Label).text = _value_text(shown, line.kind)
	_stamp.visible = _t >= _stamp_at
	_stamp.scale = Vector2.ONE * lerpf(2.2, 1.0, clampf((_t - _stamp_at) / 0.12, 0.0, 1.0))
	_signature.visible = _t >= _sign_at
	_signature.queue_redraw()
	if state == State.PRINTING and _t >= _end:
		_finish()
	var key := InputKeys.label_for("jump")
	if state == State.PRINTING:
		_hint.text = tr("REPORT_PRINT_ALL") % key
	elif mode == Mode.FIRST:
		_hint.text = tr("DEED_TO_CREDITS") % key
	else:
		_hint.text = tr("DEED_CLOSE") % key
	_hint_box.visible = state == State.PRINTING or mode != Mode.CHOICE
	_fit()


func _finish() -> void:
	state = State.DONE
	_speed.visible = true
	_speed.size = _speed.get_combined_minimum_size()
	if mode != Mode.CHOICE:
		if mode == Mode.FIRST:
			Cartoleria.drop_in([_speed])
		return
	_choices.visible = true
	_credits.visible = true
	Cartoleria.drop_in([_speed, _continue, _leave, _credits])
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().create_timer(FOCUS_DELAY).timeout.connect(func() -> void:
		if is_choosing():
			_continue.grab_focus())


func _fit() -> void:
	var room := get_viewport_rect().size
	_board.scale = Vector2.ONE * minf(1.0, minf(room.x / DESIGN.x, room.y / DESIGN.y))
	_board.position = (room - DESIGN) / 2.0


func _value_text(value: int, kind: Deed.Value) -> String:
	match kind:
		Deed.Value.MONEY, Deed.Value.CARD:
			return MoneyText.text(value)
		Deed.Value.TIME:
			@warning_ignore("integer_division")
			return tr("DEED_TIME") % [value / 3600, value / 60 % 60]
	return NumberText.thousands(value)


func _fill() -> void:
	for child in _rows.get_children():
		_rows.remove_child(child)
		child.queue_free()
	_printed.clear()
	_where.text = "%s · %s" % [tr(CityTheme.of_city(_deed.city).goal_key), _deed.city_name()]
	var t := HEAD_SECONDS
	for line in _deed.lines():
		var column := VBoxContainer.new()
		column.mouse_filter = Control.MOUSE_FILTER_IGNORE
		column.add_theme_constant_override("separation", -4)
		var row := HBoxContainer.new()
		row.mouse_filter = Control.MOUSE_FILTER_IGNORE
		column.add_child(row)
		var left := _text(line.text, 18)
		left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(left)
		var right := _text("", 18)
		row.add_child(right)
		if line.kind == Deed.Value.CARD and _deed.stats.best_card != null:
			var card := _text(_deed.stats.best_card.printed_name(), 14, Color(Cartoleria.INK, 0.6))
			card.name = "BestCard"
			column.add_child(card)
		_rows.add_child(column)
		_printed.append({"node": column, "label": right, "text": line.text, "value": line.value,
				"kind": line.kind, "start": t})
		t += ROW_SECONDS
	_fill_total(t)
	if _deed.has_total():
		t += ROW_SECONDS
	_stamp_at = t
	_sign_at = t + STAMP_SECONDS
	_end = _sign_at + SIGN_SECONDS
	_speed.visible = false
	_choices.visible = false
	_credits.visible = false
	_fill_speed()


## Dalla seconda città, sotto le righe, quella di tutta la partita (§2.1).
func _fill_total(start: float) -> void:
	if not _deed.has_total():
		return
	@warning_ignore("integer_division")
	var hours := _deed.total_ticks / TickClock.TICKS_PER_SECOND / 3600
	var line := _text(tr("DEED_TOTAL") % [_deed.total_days, hours, NumberText.thousands(_deed.total_stolen)], 15)
	line.name = "Total"
	line.auto_translate_mode = AUTO_TRANSLATE_MODE_DISABLED
	line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_rows.add_child(line)
	_printed.append({"node": line, "label": null, "text": line.text, "value": 0, "kind": Deed.Value.COUNT, "start": start})


## Il post-it del bonus velocità: le tre fasce, la tua cerchiata, e la Notorietà.
func _fill_speed() -> void:
	for child in _speed_lines.get_children():
		_speed_lines.remove_child(child)
		child.queue_free()
	var title := Cartoleria.ink_label(18)
	title.text = "DEED_SPEED"
	_speed_lines.add_child(title)
	var fast := Notoriety.fast_day(_deed.city)
	var quick := Notoriety.quick_day(_deed.city)
	var mine := Notoriety.bonus_percent(_deed.city, _deed.day)
	for tier: Array in [[tr("DEED_WITHIN") % fast, Notoriety.FAST_PERCENT],
			[tr("DEED_WITHIN") % quick, Notoriety.QUICK_PERCENT], [tr("DEED_AFTER"), 0]]:
		var label := Cartoleria.ink_label(17)
		label.text = tr("DEED_TIER") % [tier[0], NumberText.percent("+%d" % tier[1])]
		if tier[1] == mine:
			label.name = "Mine"
			label.draw.connect(_circle.bind(label))
		_speed_lines.add_child(label)
	var total := Cartoleria.ink_label(17, Cartoleria.STAMP_RED)
	total.name = "Notoriety"
	total.text = tr("DEED_NOTORIETY") % Notoriety.earned(_deed.city, _deed.day)
	total.custom_minimum_size.x = 218
	total.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_speed_lines.add_child(total)


## Cerchiato a penna rossa, un po' storto e più largo della scritta.
static func _circle(label: Label) -> void:
	var points := PackedVector2Array()
	var center := label.size / 2.0
	var wide := label.get_minimum_size().x / 2.0 + 10.0
	center.x = wide - 8.0
	for i in 34:
		var angle := TAU * i / 31.0 - 2.0
		points.append(center + Vector2(cos(angle) * wide, sin(angle) * (label.size.y * 0.52 + i * 0.09)))
	label.draw_polyline(points, Cartoleria.STAMP_RED, 2.5, true)


## La firma a scarabocchio, che si scrive piano.
func _draw_signature() -> void:
	var done := clampf((_t - _sign_at) / SIGN_SECONDS, 0.0, 1.0)
	var points := PackedVector2Array()
	var count := 90
	for i in int(count * done):
		var u := float(i) / count
		points.append(Vector2(8.0 + u * 165.0 + sin(u * 47.0) * 9.0,
				26.0 + sin(u * 31.0) * (17.0 - 11.0 * u) + sin(u * 74.0) * 5.0))
	if points.size() > 1:
		_signature.draw_polyline(points, Color(0.12, 0.18, 0.5), 2.2, true)
	_signature.draw_line(Vector2(0, 52), Vector2(185, 52), Color(Cartoleria.INK, 0.4), 1.0)


func _text(text: String, font_size: int, color := Cartoleria.INK) -> Label:
	var label := Label.new()
	label.text = text
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_override("font", DayReceipt.receipt_font())
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


func _build() -> void:
	var shade := ColorRect.new()
	shade.color = SHADE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	_board = Control.new()
	_board.name = "Board"
	_board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_board.size = DESIGN
	_board.pivot_offset = DESIGN / 2.0
	add_child(_board)
	_paper = PanelContainer.new()
	_paper.name = "Paper"
	_paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := Cartoleria.paper(Vector2(28, 16), Cartoleria.CARD)
	style.shadow_size = 10
	style.shadow_offset = Vector2(4, 6)
	style.border_color = Color(Cartoleria.STAMP_RED, 0.55)
	style.set_border_width_all(2)
	_paper.add_theme_stylebox_override("panel", style)
	_paper.position = Vector2((DESIGN.x - WIDTH) / 2.0, 6)
	_paper.custom_minimum_size.x = WIDTH
	_board.add_child(_paper)
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 3)
	_paper.add_child(column)
	var title := _text("DEED_TITLE", 30)
	title.uppercase = true
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(title)
	_where = _text("", 17, Color(Cartoleria.INK, 0.7))
	_where.name = "Where"
	_where.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_where)
	column.add_child(_rule())
	_rows = VBoxContainer.new()
	_rows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rows.add_theme_constant_override("separation", 2)
	# Il foglio è già lungo com'è: si riempie, non si allunga.
	_rows.custom_minimum_size.y = 262
	column.add_child(_rows)
	column.add_child(_rule())
	var foot := Control.new()
	foot.custom_minimum_size.y = 78
	foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(foot)
	_signature = Control.new()
	_signature.name = "Signature"
	_signature.position = Vector2(8, 16)
	_signature.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_signature.draw.connect(_draw_signature)
	foot.add_child(_signature)
	_stamp = Cartoleria.ink_label(40, Cartoleria.STAMP_RED)
	_stamp.name = "Stamp"
	_stamp.text = "VILLA_SOLD"
	_stamp.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stamp.size = Vector2(230, 62)
	_stamp.position = Vector2(196, 4)
	_stamp.pivot_offset = Vector2(115, 31)
	_stamp.rotation_degrees = -9.0
	var frame := StyleBoxFlat.new()
	frame.bg_color = Color(0, 0, 0, 0)
	frame.border_color = Cartoleria.STAMP_RED
	frame.set_border_width_all(4)
	frame.set_corner_radius_all(6)
	_stamp.add_theme_stylebox_override("normal", frame)
	foot.add_child(_stamp)
	_speed = Cartoleria.sheet(Vector2(16, 16), Cartoleria.POST_IT, 3.0)
	_speed.name = "Speed"
	_speed.position = Vector2(836, 96)
	_speed.custom_minimum_size.x = 250
	_board.add_child(_speed)
	_speed_lines = VBoxContainer.new()
	_speed_lines.add_theme_constant_override("separation", 8)
	_speed.add_child(_speed_lines)
	_choices = Control.new()
	_choices.name = "Choices"
	_choices.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_board.add_child(_choices)
	_continue = _post_it("DEED_CONTINUE", Vector2(300, 584), -2.0)
	_continue.name = "Continue"
	_continue.pressed.connect(func() -> void: continue_chosen.emit())
	_choices.add_child(_continue)
	_leave = _post_it("DEED_CHANGE_CITY", Vector2(570, 586), 2.0)
	_leave.name = "ChangeCity"
	_leave.pressed.connect(func() -> void: change_city_asked.emit())
	_choices.add_child(_leave)
	_credits = Cartoleria.button("DEED_CREDITS", 20)
	_credits.name = "Credits"
	_credits.theme = Cartoleria.theme()
	_credits.add_theme_stylebox_override("normal", Cartoleria.paper(Vector2(14, 6)))
	_credits.position = Vector2(64, 606)
	_credits.rotation_degrees = -2.0
	_credits.pressed.connect(func() -> void: credits_asked.emit())
	_board.add_child(_credits)
	_hint_box = Cartoleria.sheet(Vector2(14, 8), Cartoleria.PAPER, -1.5, false)
	_hint_box.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_hint_box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_hint_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_hint_box.offset_top = -20.0
	_hint_box.offset_bottom = -20.0
	add_child(_hint_box)
	_hint = Cartoleria.ink_label(18)
	_hint_box.add_child(_hint)
	_sound = Audio.flat(self, "Stamp", &"stamp")


func _rule() -> Label:
	var rule := _text("- ".repeat(21), 16)
	rule.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return rule


## Uno dei due post-it della scelta.
func _post_it(key: String, at: Vector2, tilt: float) -> Button:
	var note := Cartoleria.button(key, 21)
	note.position = at
	note.size = Vector2(250, 98)
	note.rotation_degrees = tilt
	note.alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.clip_text = false
	for color in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]:
		note.add_theme_color_override(color, Cartoleria.INK)
	note.add_theme_color_override("font_disabled_color", Cartoleria.FADED_INK)
	for button_state in ["normal", "hover", "pressed", "focus", "disabled"]:
		var paper := Cartoleria.paper(Vector2(12, 10), Cartoleria.POST_IT)
		if button_state == "disabled":
			paper.bg_color = Cartoleria.POST_IT.lerp(Cartoleria.PAPER, 0.6)
		elif button_state != "normal":
			paper.border_color = Cartoleria.STAMP_RED
			paper.set_border_width_all(3)
		note.add_theme_stylebox_override(button_state, paper)
	Cartoleria.tape(note)
	return note
