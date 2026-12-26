class_name AchievementsPanel
extends Control
## La Lavagnetta dei traguardi da vicino (SPEC §2.4): l'ardesia riempie lo schermo, col conteggio in
## cima e una riga per ognuno dei 32. Quelli sbloccati hanno il nome a gessetto, la frase buffa e la
## spunta nel cerchio; gli altri sono "???" sbiaditi. I nuovi sono in gessetto colorato, coi raggi
## attorno alla spunta: guardandoli da vicino non sono più nuovi.
## Si scorre con la rotella o W/S; **E** o **Esc** chiudono.

## Chiuso; `changed` se c'erano traguardi nuovi, adesso visti.
signal closed(changed: bool)

const SLATE := Color(0.17, 0.2, 0.2)
const WOOD := Color(0.42, 0.29, 0.2)
const CHALK := Color(0.93, 0.93, 0.89)
const FRESH_CHALK := Color(1.0, 0.82, 0.36)
const FADED_CHALK := Color(0.93, 0.93, 0.89, 0.32)
const FRAME := 22
const COLUMN_WIDTH := 760.0
const SIDE_MARGIN := 28
const TICK_SIZE := 52.0
## Quanto scorre uno scatto di rotella, e quanto al secondo tenendo W o S.
const WHEEL_STEP := 110
const KEY_SPEED := 900.0
## L'ardesia compare mentre la telecamera arriva.
const FADE_DELAY := 0.2
const FADE_SECONDS := 0.2

var run: Run

var _count: Label
var _hint: Label
var _rows: VBoxContainer
var _scroll: ScrollContainer
var _at := 0.0
var _changed := false
var _opened_frame := -1


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false


func open(p_run: Run) -> void:
	run = p_run
	_opened_frame = Engine.get_process_frames()
	_fill()
	visible = true
	Audio.paper.sheet()
	_scroll_to(0.0)
	_show_first_new.call_deferred(run.achievements.unseen.duplicate())
	_changed = run.achievements.see_all()
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, FADE_SECONDS).set_delay(FADE_DELAY)


func close() -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	closed.emit(_changed)


## Il conteggio in cima: "7 / 32".
static func count_text(p_run: Run) -> String:
	return "%d / %d" % [p_run.achievements.unlocked.size(), Achievements.all().size()]


## Le righe, dall'alto: il nome che si legge su ognuna.
func shown_titles() -> Array[String]:
	var out: Array[String] = []
	for row in _rows.get_children():
		out.append((row.find_child("Title", true, false) as Label).text)
	return out


# --- vista -------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if visible:
		var push := Input.get_axis("move_forward", "move_back")
		if push != 0.0:
			_scroll_to(_at + push * KEY_SPEED * delta)


## La rotella si legge qui: col mouse catturato non è sopra l'elenco.
func _input(event: InputEvent) -> void:
	var wheel := event as InputEventMouseButton
	if not visible or wheel == null or not wheel.pressed:
		return
	if wheel.button_index == MOUSE_BUTTON_WHEEL_DOWN:
		_scroll_to(_at + WHEEL_STEP)
	elif wheel.button_index == MOUSE_BUTTON_WHEEL_UP:
		_scroll_to(_at - WHEEL_STEP)
	else:
		return
	get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	# La E che l'ha aperta non la richiude nello stesso fotogramma.
	if not visible or Engine.get_process_frames() == _opened_frame:
		return
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause") \
			or event.is_action_pressed("interact"):
		close()
		get_viewport().set_input_as_handled()


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and visible and run != null:
		_fill()


## Se c'è un traguardo nuovo più in basso si parte già da lì, con un po' di riga sopra.
func _show_first_new(fresh: Array[String]) -> void:
	if fresh.is_empty() or not visible:
		return
	await get_tree().process_frame
	for row: Control in _rows.get_children():
		if fresh.has(String(row.name)):
			if row.position.y + row.size.y > _scroll.size.y:
				_scroll_to(row.position.y - _scroll.size.y / 3.0)
			return


func _scroll_to(at: float) -> void:
	_at = clampf(at, 0.0, maxf(0.0, _rows.get_combined_minimum_size().y - _scroll.size.y))
	_scroll.scroll_vertical = roundi(_at)


func _fill() -> void:
	_count.text = count_text(run)
	_hint.text = tr("ACHIEVEMENTS_HINT") % [InputKeys.label_for("move_forward"),
			InputKeys.label_for("move_back"), InputKeys.label_for("interact")]
	for row in _rows.get_children():
		_rows.remove_child(row)
		row.queue_free()
	for id in Achievements.all():
		_rows.add_child(_row(id))


func _row(id: String) -> Control:
	var mine := run.achievements.has(id)
	var fresh := run.achievements.unseen.has(id)
	var chalk := FRESH_CHALK if fresh else CHALK if mine else FADED_CHALK
	var row := HBoxContainer.new()
	row.name = id
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 18)
	var tick := Control.new()
	tick.name = "Tick"
	tick.custom_minimum_size = Vector2.ONE * TICK_SIZE
	tick.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tick.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tick.draw.connect(_draw_tick.bind(tick, mine, fresh, chalk))
	row.add_child(tick)
	var words := VBoxContainer.new()
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.add_theme_constant_override("separation", -2)
	row.add_child(words)
	var title := Cartoleria.ink_label(34, chalk)
	title.name = "Title"
	title.text = Achievements.title(id) if mine else "???"
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_child(title)
	if mine:
		var joke := Cartoleria.ink_label(22, Color(chalk, 0.8))
		joke.name = "Joke"
		joke.text = Achievements.joke(id)
		joke.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		words.add_child(joke)
	return row


## Il cerchio a gessetto, con la spunta se è tuo e i raggi se è nuovo.
static func _draw_tick(tick: Control, mine: bool, fresh: bool, chalk: Color) -> void:
	var center := tick.size / 2.0
	var radius := TICK_SIZE * 0.32
	# Fatto a mano: il cerchio non si chiude del tutto.
	tick.draw_arc(center, radius, -1.2, TAU - 1.5, 28, chalk, 3.0, true)
	if mine:
		tick.draw_polyline([center + Vector2(-8, 0), center + Vector2(-2, 8), center + Vector2(13, -13)],
				chalk, 4.0, true)
	if fresh:
		for i in 8:
			var out := Vector2.from_angle(TAU * i / 8.0 + 0.2)
			tick.draw_line(center + out * (radius + 4.0), center + out * (radius + 10.0), chalk, 2.5, true)


func _build() -> void:
	var slate := Panel.new()
	slate.name = "Slate"
	slate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	slate.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var look := StyleBoxFlat.new()
	look.bg_color = SLATE
	look.border_color = WOOD
	look.set_border_width_all(FRAME)
	slate.add_theme_stylebox_override("panel", look)
	add_child(slate)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 6)
	add_child(column)
	# Al centro, larga quanto serve; in una finestra piccola prende quello che c'è.
	var place := func() -> void:
		var margin := FRAME + SIDE_MARGIN
		var width := minf(COLUMN_WIDTH, size.x - margin * 2.0)
		column.position = Vector2((size.x - width) / 2.0, FRAME + 12)
		column.size = Vector2(width, size.y - FRAME * 2.0 - 20)
	resized.connect(place)
	place.call()
	var title := Cartoleria.ink_label(30, CHALK)
	title.name = "Heading"
	title.text = "ACHIEVEMENTS_TITLE"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(title)
	_count = Cartoleria.ink_label(54, CHALK)
	_count.name = "Count"
	_count.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_count)
	_scroll = ScrollContainer.new()
	_scroll.name = "Scroll"
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(_scroll)
	_rows = VBoxContainer.new()
	_rows.name = "Rows"
	_rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_rows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rows.add_theme_constant_override("separation", 12)
	_scroll.add_child(_rows)
	_hint = Cartoleria.ink_label(20, Color(CHALK, 0.7))
	_hint.name = "Hint"
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(_hint)
