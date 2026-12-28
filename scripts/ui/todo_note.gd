class_name TodoNote
extends Control
## Il **Foglietto** in mano (SPEC §2.2): "Cose da fare per diventare ricco", scritto a penna,
## in basso a sinistra. Le cinque cose hanno ognuna il suo tasto (quello attuale, anche dopo
## la rimappatura) e si cancellano con una riga di penna quando le fai: le ascolta
## dall'`EventBus` e le chiede al Run. Con J si abbassa e si riprende, e il tasto è scritto in
## cima al foglio; mentre lo leggi si cammina e il gioco non va in pausa. Finite tutte e
## cinque torna sulla Bacheca (`finished`) e J non serve più.

## Le cinque cose sono cancellate: il Foglietto è tornato appeso.
signal finished

## Quanto ci mette a salire o scendere, e quanto ne resta in vista da abbassato.
const SLIDE_SECONDS := 0.3
const LOWERED_PEEK := 48.0
const MARGIN := 28.0
## Quanto dura la riga di penna, e quanto si aspetta dopo l'ultima prima di riappenderlo.
const STRIKE_SECONDS := 0.35
const LAST_PAUSE := 1.2
## Chi sta sopra di lui a schermo lo trova qui, per fargli posto (`BundleHud`).
const GROUP := &"todo_note"

var run: Run
## Abbassato con J: ne resta in vista solo il bordo in alto.
var lowered := false

var _sheet: PanelContainer
## Il tasto che lo muove, in cima: resta in vista anche da abbassato.
var _hint: Label
var _title: Label
var _lines: Array[Label] = []
## Quanto è avanti la riga di penna su ogni cosa, da 0 a 1.
var _strike: Array[float] = []
## Da 0 (in mano, tutto in vista) a 1 (abbassato); oltre, fuori dallo schermo.
var _slide := 2.0
var _sliding: Tween
var _leaving := false


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_to_group(GROUP)
	_build()
	visible = false


## Il Foglietto del Run: già in mano se lo si era staccato, altrimenti aspetta `take`.
func setup(p_run: Run) -> void:
	run = p_run
	Settings.changed.connect(func(key: String) -> void:
		if key == Settings.KEYS:
			_refresh())
	EventBus.pack_stolen.connect(_did.bind(FirstDay.Task.STEAL).unbind(2))
	EventBus.pocket_picked.connect(_did.bind(FirstDay.Task.STEAL).unbind(2))
	EventBus.passerby_robbed.connect(_did.bind(FirstDay.Task.STEAL))
	EventBus.pockets_emptied.connect(_did.bind(FirstDay.Task.CHUTE).unbind(1))
	EventBus.packs_opened.connect(_did.bind(FirstDay.Task.OPEN).unbind(1))
	EventBus.vehicle_sold.connect(_did.bind(FirstDay.Task.SELL).unbind(1))
	EventBus.upgrade_bought.connect(_did.bind(FirstDay.Task.UPGRADE).unbind(2))
	EventBus.shop_leveled.connect(_did.bind(FirstDay.Task.UPGRADE).unbind(2))
	_refresh()
	var first := run.first_day_here()
	if run.note_in_hand() and first.note_taken:
		_set_slide(0.0)
		visible = true


## Il Foglietto arriva in mano dalla Bacheca e sale dal fondo dello schermo.
func take() -> void:
	if not run.note_in_hand():
		return
	lowered = false
	visible = true
	_refresh()
	Audio.paper.sheet()
	_slide_to(0.0)


## Se adesso si vede in mano (anche abbassato).
func in_hand() -> bool:
	return visible and not _leaving


## Fin dove arriva in alto, dal bordo dello schermo; tutto lo schermo è libero se non si vede.
func top() -> float:
	return _sheet.position.y + _sheet.size.y * (1.0 - _sheet.scale.y) / 2.0 if visible else size.y


## J: lo abbassa o lo riprende. False se non è in mano.
func toggle() -> bool:
	if not in_hand():
		return false
	lowered = not lowered
	_hint.text = hint_text()
	Audio.paper.sheet()
	_slide_to(1.0 if lowered else 0.0)
	return true


## Se la cosa `task` è cancellata sul Foglietto.
func is_crossed(task: FirstDay.Task) -> bool:
	return _strike[task] > 0.0


## Il testo della riga `task`, con il tasto: "Ruba una bustina [E]".
func line_text(task: FirstDay.Task) -> String:
	return "%s  [%s]" % [tr(FirstDay.TASK_KEYS[task]), InputKeys.label_for(FirstDay.TASK_ACTIONS[task])]


## Il tasto che muove il Foglietto: "Abbassa [J]", o "Riprendi [J]" se è abbassato.
func hint_text() -> String:
	return "%s  [%s]" % [tr("NOTE_RAISE" if lowered else "NOTE_LOWER"), InputKeys.label_for("note")]


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("note") and toggle():
		get_viewport().set_input_as_handled()


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and _sheet != null:
		_refresh()
	elif what == NOTIFICATION_RESIZED and _sheet != null:
		_place()


## Fatta la cosa `task`: il Run la cancella, e qui la si riga a penna. Con l'ultima il
## Foglietto torna sulla Bacheca.
func _did(task: FirstDay.Task) -> void:
	if run == null or not run.cross_out(task):
		return
	if visible and not lowered:
		_strike[task] = 0.01
		Audio.paper.pen()
		create_tween().tween_method(_strike_to.bind(task), 0.0, 1.0, STRIKE_SECONDS)
	else:
		_strike_to(1.0, task)
	if not run.note_in_hand():
		_leave()


func _leave() -> void:
	_leaving = true
	if not visible:
		finished.emit()
		return
	if _sliding != null:
		_sliding.kill()
	_sliding = create_tween()
	_sliding.tween_interval(LAST_PAUSE)
	_sliding.tween_method(_set_slide, _slide, 2.0, SLIDE_SECONDS)
	_sliding.tween_callback(func() -> void:
		visible = false
		finished.emit())


func _slide_to(target: float) -> void:
	if _sliding != null:
		_sliding.kill()
	_sliding = create_tween()
	_sliding.tween_method(_set_slide, _slide, target, SLIDE_SECONDS) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


func _set_slide(value: float) -> void:
	_slide = value
	_place()


## In basso a sinistra: tutto in vista a 0, solo il bordo a 1, fuori dallo schermo a 2.
func _place() -> void:
	var height := _sheet.get_combined_minimum_size().y
	var shown := size.y - height - MARGIN
	var peek := size.y - LOWERED_PEEK
	var y := lerpf(shown, peek, _slide) if _slide <= 1.0 \
			else lerpf(peek, size.y + MARGIN, _slide - 1.0)
	_sheet.size = _sheet.get_combined_minimum_size()
	# Con l'interfaccia ingrandita in una finestra piccola (§10.2) resta a sinistra delle tasche.
	var room := size.x / 2.0 - PocketsHud.HALF_WIDTH - MARGIN * 2.0
	var fit := UiFit.scale_for(Vector2(_sheet.size.x, 1.0), Vector2(maxf(room, 1.0), 1.0))
	_sheet.scale = Vector2.ONE * fit
	# Si rimpicciolisce attorno al centro: lo si riporta nell'angolo.
	_sheet.position = Vector2(MARGIN, y) + Vector2(-1.0, 1.0 - 2.0 * clampf(_slide, 0.0, 1.0)) * _sheet.size * (1.0 - fit) / 2.0


func _strike_to(value: float, task: FirstDay.Task) -> void:
	_strike[task] = value
	_lines[task].queue_redraw()


func _refresh() -> void:
	_hint.text = hint_text()
	_title.text = tr("NOTE_TITLE")
	var first := run.first_day_here() if run != null else null
	for task in FirstDay.Task.size():
		_lines[task].text = line_text(task)
		if first != null and first.done[task] and _strike[task] == 0.0:
			_strike[task] = 1.0
		_lines[task].queue_redraw()
	_place.call_deferred()


func _build() -> void:
	_sheet = Cartoleria.sheet(Vector2(22, 14), Cartoleria.PAPER, -2.0)
	_sheet.name = "Sheet"
	add_child(_sheet)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 4)
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sheet.add_child(column)
	_hint = Cartoleria.ink_label(16)
	_hint.name = "Hint"
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_hint.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	column.add_child(_hint)
	_title = Cartoleria.ink_label(24)
	_title.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	column.add_child(_title)
	for task in FirstDay.Task.size():
		var line := Cartoleria.ink_label(20)
		line.name = "Line%d" % task
		line.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		line.draw.connect(_draw_strike.bind(task))
		column.add_child(line)
		_lines.append(line)
		_strike.append(0.0)


## La riga di penna sopra la cosa `task`, un po' storta, lunga quanto il suo avanzamento.
func _draw_strike(task: FirstDay.Task) -> void:
	if _strike[task] <= 0.0:
		return
	var line := _lines[task]
	var width := line.get_theme_font("font").get_string_size(line.text, HORIZONTAL_ALIGNMENT_LEFT,
			-1, line.get_theme_font_size("font_size")).x
	var mid := line.size.y / 2.0
	var from := Vector2(-4.0, mid + 2.0)
	var to := Vector2(width + 4.0, mid - 2.0)
	line.draw_line(from, from.lerp(to, _strike[task]), Cartoleria.INK, 2.5, true)
