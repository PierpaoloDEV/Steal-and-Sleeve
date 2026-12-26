class_name CityChangeSheet
extends Control
## La schermata del **cambio città** (SPEC §9.8): quattro fogli uno dopo l'altro.
## 1. la Notorietà guadagnata, stampata riga per riga come lo scontrino serale;
## 2. l'anteprima della prossima città: nome, tema, modellino e prezzo dell'obiettivo, difficoltà a
##    parole, soglie del bonus velocità;
## 3. i bonus da comprare, che si possono togliere;
## 4. cosa si perde e cosa si tiene, e "Parti".
## Su ogni foglio si torna indietro o si chiude tutto: finché non si preme "Parti" il Run non cambia
## (`CityChange` è solo un foglio di appunti). Chi la apre blocca il giocatore e lo sblocca dopo.

## Chiusa senza partire: le scelte dei bonus sono perse.
signal closed
## "Parti", con le scelte fatte.
signal left(change: CityChange)

enum Page { NOTORIETY, PREVIEW, BONUSES, SUMMARY }

const DESIGN := Vector2(1120, 740)
const PAPER_SIZE := Vector2(760, 690)
const ROW_SECONDS := 0.7
const COUNT_SECONDS := 0.5
const SHADE := Color(0.05, 0.04, 0.03, 0.45)
const LOSES: Array[String] = ["CHANGE_LOSE_SHOPS", "CHANGE_LOSE_MONEY", "CHANGE_LOSE_STOCK",
		"CHANGE_LOSE_UPGRADES", "CHANGE_LOSE_MACHINES"]
const KEEPS: Array[String] = ["CHANGE_KEEP_NOTORIETY", "CHANGE_KEEP_BOARD", "CHANGE_KEEP_ALBUM",
		"CHANGE_KEEP_SHELF", "CHANGE_KEEP_CHALKBOARD", "CHANGE_KEEP_STATUE"]

var page := Page.NOTORIETY
var change: CityChange

var _run: Run
var _board: Control
var _paper: PanelContainer
var _title: Label
var _content: VBoxContainer
var _back: Button
var _next: Button
var _close: Button
## Le righe che si stampano: `node`, `label`, `value` (da contare, o -1), `format`, `start`.
var _printed: Array[Dictionary] = []
var _t := 0.0
var _points: Label
## Le righe dei bonus per id: `level`, `add`, `remove`, `price`.
var _bonus_rows := {}
var _model: Node3D
var _mouse_before := Input.MOUSE_MODE_VISIBLE
var _opened_frame := -1


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false


## Apre il primo foglio per il Run `run`, senza bonus scelti. False se non si può cambiare città.
func open(run: Run) -> bool:
	if visible or not run.can_change_city():
		return false
	_run = run
	change = CityChange.new(run)
	_opened_frame = Engine.get_process_frames()
	_mouse_before = Input.mouse_mode
	visible = true
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	turn_to(Page.NOTORIETY)
	return true


## Chiude tutto: non è cambiato niente.
func close() -> void:
	if _put_away():
		closed.emit()


## Il foglio dopo; dall'ultimo si parte.
func next() -> void:
	if is_printing():
		print_all()
	elif page == Page.SUMMARY:
		var chosen := change
		if _put_away():
			left.emit(chosen)
	else:
		turn_to((page + 1) as Page)


## Il foglio prima; dal primo si chiude.
func back() -> void:
	if page == Page.NOTORIETY:
		close()
	else:
		turn_to((page - 1) as Page)


func turn_to(to: Page) -> void:
	page = to
	for child in _content.get_children():
		_content.remove_child(child)
		child.queue_free()
	_printed.clear()
	_bonus_rows.clear()
	_model = null
	_points = null
	_t = 0.0
	match page:
		Page.NOTORIETY:
			_title.text = "CHANGE_NOTORIETY"
			_fill_notoriety()
		Page.PREVIEW:
			_title.text = "CHANGE_PREVIEW"
			_fill_preview()
		Page.BONUSES:
			_title.text = "CHANGE_BONUSES"
			_fill_bonuses()
		Page.SUMMARY:
			_title.text = "CHANGE_SUMMARY"
			_fill_summary()
	_next.text = "CHANGE_LEAVE" if page == Page.SUMMARY else "CHANGE_NEXT"
	_refresh_print()
	_paper.rotation_degrees = 0.0
	Cartoleria.drop_in([_paper], 0.0)
	# Sull'ultimo foglio Invio non deve far partire per sbaglio.
	(_back if page == Page.SUMMARY else _next).grab_focus()


func is_printing() -> bool:
	return not _printed.is_empty() and _t < _printed.back().start + COUNT_SECONDS


func print_all() -> void:
	if not _printed.is_empty():
		Audio.paper.stop_printing()
		_t = _printed.back().start + COUNT_SECONDS
		_refresh_print()


## Tutto quello che si legge sul foglio aperto (per i test).
func shown_text() -> String:
	var out := PackedStringArray()
	for label: Label in _content.find_children("*", "Label", true, false):
		if label.is_visible_in_tree():
			out.append(tr(label.text) if label.auto_translate_mode != AUTO_TRANSLATE_MODE_DISABLED else label.text)
	return "\n".join(out)


func _put_away() -> bool:
	if not visible:
		return false
	visible = false
	change = null
	Audio.paper.stop_printing()
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	return true


func _process(delta: float) -> void:
	if not visible:
		return
	_fit()
	if is_printing():
		for line in _printed:
			if _t <= line.start and line.start < _t + delta:
				Audio.paper.print_row(COUNT_SECONDS)
		_t += delta
		_refresh_print()
	if _model != null:
		_model.rotation.y += delta * 0.5


func _unhandled_input(event: InputEvent) -> void:
	if not visible or Engine.get_process_frames() == _opened_frame:
		return
	if event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
	elif event.is_action_pressed("jump") and is_printing():
		get_viewport().set_input_as_handled()
		print_all()


func _fit() -> void:
	var room := get_viewport_rect().size
	_board.scale = Vector2.ONE * minf(1.0, minf(room.x / DESIGN.x, room.y / DESIGN.y))
	_board.position = (room - DESIGN) / 2.0
	# I testi a capo chiedono troppo spazio finché non sanno quanto sono larghi: il foglio, cresciuto,
	# da solo non si restringerebbe più.
	if _paper.size != PAPER_SIZE:
		_paper.size = PAPER_SIZE


# --- 1. la Notorietà ----------------------------------------------------------------------

func _fill_notoriety() -> void:
	var speed := change.speed_percent()
	var limit := Notoriety.fast_day(change.city) if speed == Notoriety.FAST_PERCENT \
			else Notoriety.quick_day(change.city)
	var why := tr("CHANGE_SPEED_WHY") % [change.bought_day, limit] if speed > 0 \
			else tr("CHANGE_SPEED_LATE") % change.bought_day
	_print_row(tr("CHANGE_BASE"), change.base(), "%d")
	_print_row(tr("CHANGE_DIFFICULTY"), -1, factor_text(change.difficulty_factor()))
	_print_row(tr("DEED_SPEED"), -1, NumberText.percent("+%d" % speed), why)
	_content.add_child(_rule())
	_print_row(tr("CHANGE_TOTAL"), change.earned(), "%d", "", 26)
	_content.add_child(_rule())
	_print_row(tr("CHANGE_LEFT_OVER"), change.left_over, "%d")
	_print_row(tr("CHANGE_TO_SPEND"), change.left_over + change.earned(), "%d", "", 26)
	var note := Cartoleria.sheet(Vector2(20, 14), Cartoleria.POST_IT, -1.5)
	note.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var words := _ink(tr("CHANGE_MULTIPLIER") % factor_text(change.multiplier()), 22)
	note.add_child(words)
	var space := Control.new()
	space.custom_minimum_size.y = 14
	_content.add_child(space)
	_content.add_child(note)
	_printed.append({"node": note, "label": null, "value": -1, "format": "",
			"start": _printed.back().start + ROW_SECONDS})


## Una riga stampata: a destra `value` che sale scritto con `format`, o `format` com'è se è -1.
func _print_row(text: String, value: int, format: String, under := "", font_size := 21) -> void:
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", -2)
	var row := HBoxContainer.new()
	column.add_child(row)
	var left_label := _receipt(text, font_size)
	left_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(left_label)
	var right := _receipt(format if value < 0 else "", font_size)
	row.add_child(right)
	if not under.is_empty():
		column.add_child(_receipt(under, 16, Color(Cartoleria.INK, 0.65)))
	_content.add_child(column)
	var start: float = 0.3 if _printed.is_empty() else _printed.back().start + ROW_SECONDS
	_printed.append({"node": column, "label": right, "value": value, "format": format, "start": start})


func _refresh_print() -> void:
	for line in _printed:
		(line.node as Control).modulate.a = 1.0 if _t >= line.start else 0.0
		if line.value >= 0:
			var done := clampf((_t - line.start) / COUNT_SECONDS, 0.0, 1.0)
			(line.label as Label).text = line.format % roundi(line.value * done)


# --- 2. la prossima città -----------------------------------------------------------------

func _fill_preview() -> void:
	var city := change.next_city
	var theme_data := CityTheme.of_city(city)
	var curve := DifficultyCurve.shared()
	var town := _ink(CityNames.name_of(_run.game_seed, city), 38, Cartoleria.STAMP_RED)
	town.name = "Town"
	town.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_content.add_child(town)
	var kind := _ink(tr(theme_data.name_key), 21)
	kind.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_content.add_child(kind)
	_content.add_child(_model_view(load(theme_data.trophy)))
	var price := roundi(Balance.shared().villa_price * curve.cost(city))
	var goal := _ink("%s · %s" % [tr(theme_data.goal_key), MoneyText.text(price)], 23)
	goal.name = "Goal"
	goal.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_content.add_child(goal)
	var hard := _wrapped(tr("CHANGE_HARDER") % [factor_text(curve.cost(city)), factor_text(curve.income(city))], 19)
	hard.name = "Difficulty"
	_content.add_child(hard)
	if curve.level(city) == curve.level(change.city):
		_content.add_child(_wrapped(tr("CHANGE_HARDEST"), 19, Cartoleria.STAMP_RED))
	_content.add_child(_wrapped(speed_text(city), 19))


## Le soglie del bonus velocità della città `city`, in una riga.
static func speed_text(city: int) -> String:
	return TranslationServer.translate("SPEED_LIMITS") % [Notoriety.FAST_PERCENT, Notoriety.fast_day(city),
			Notoriety.QUICK_PERCENT, Notoriety.quick_day(city)]


## Il modellino che gira piano, in una finestrella.
func _model_view(scene: PackedScene) -> Control:
	var box := SubViewportContainer.new()
	box.stretch = true
	box.custom_minimum_size = Vector2(360, 140)
	box.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var view := SubViewport.new()
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_4X
	box.add_child(view)
	_model = scene.instantiate()
	view.add_child(_model)
	var plate := _model.get_node_or_null("Words") as Label3D
	if plate != null:
		plate.visible = false
	var camera := Camera3D.new()
	camera.fov = 32.0
	camera.transform = Transform3D(Basis.IDENTITY, Vector3(0, 0.3, 0.82)).looking_at(Vector3(0, 0.13, 0))
	view.add_child(camera)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.8, 0.6, 0)
	sun.light_energy = 1.3
	view.add_child(sun)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color(0.9, 0.92, 1.0)
	world.environment.ambient_light_energy = 0.7
	view.add_child(world)
	return box


# --- 3. i bonus ---------------------------------------------------------------------------

func _fill_bonuses() -> void:
	_points = _ink("", 24, Cartoleria.STAMP_RED)
	_points.name = "Points"
	_points.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_content.add_child(_points)
	var scroll := ScrollContainer.new()
	scroll.name = "List"
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	_content.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 6)
	scroll.add_child(list)
	# L'ordine è quello di quando si apre il foglio: comprando le righe non saltano via dal mouse.
	for row in change.rows():
		list.add_child(_bonus_row(row))
	_refresh_bonuses()


func _bonus_row(row: CityChange.Row) -> Control:
	var id := row.bonus.id
	var card := Cartoleria.sheet(Vector2(12, 5), Cartoleria.CARD, 0.0, false)
	card.name = id
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 8)
	card.add_child(line)
	var words := VBoxContainer.new()
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.add_theme_constant_override("separation", -4)
	line.add_child(words)
	words.add_child(_ink(tr(row.bonus.name_key), 19))
	words.add_child(_wrapped(tr(row.bonus.effect_key), 15, Color(Cartoleria.INK, 0.7)))
	var level_label := _ink("", 17)
	level_label.name = "Level"
	line.add_child(level_label)
	var remove := Cartoleria.button("CHANGE_REMOVE", 17)
	remove.name = "Remove"
	remove.pressed.connect(func() -> void:
		change.take_back(id)
		_refresh_bonuses())
	line.add_child(remove)
	var add := Cartoleria.button("", 19)
	add.name = "Add"
	add.custom_minimum_size.x = 108
	add.alignment = HORIZONTAL_ALIGNMENT_CENTER
	add.auto_translate_mode = AUTO_TRANSLATE_MODE_DISABLED
	add.add_theme_stylebox_override("normal", Cartoleria.paper(Vector2(10, 4), Cartoleria.POST_IT))
	add.pressed.connect(func() -> void:
		change.add(id)
		_refresh_bonuses())
	line.add_child(add)
	_bonus_rows[id] = {"card": card, "level": level_label, "add": add, "remove": remove}
	return card


func _refresh_bonuses() -> void:
	_points.text = tr("CHANGE_POINTS") % change.points()
	for row in change.rows():
		var nodes: Dictionary = _bonus_rows[row.bonus.id]
		var level := row.owned + row.chosen
		var level_label := nodes.level as Label
		level_label.text = str(level) if row.bonus.endless else "%d/%d" % [level, row.bonus.prices.size()]
		level_label.add_theme_color_override("font_color", Cartoleria.GAIN_GREEN if row.chosen > 0 else Cartoleria.INK)
		var remove := nodes.remove as Button
		var add := nodes.add as Button
		remove.modulate.a = 1.0 if row.chosen > 0 else 0.0
		remove.disabled = row.chosen == 0
		add.disabled = row.is_maxed() or row.price > change.points()
		add.text = tr("CHANGE_MAX") if row.is_maxed() else tr("CHANGE_PRICE") % row.price
		(nodes.card as Control).modulate = Color(1, 1, 1, 0.6) if row.is_maxed() and row.chosen == 0 else Color.WHITE


# --- 4. il riepilogo ----------------------------------------------------------------------

func _fill_summary() -> void:
	var where := _ink(tr("CHANGE_TOWARDS") % [_run.city_name(), CityNames.name_of(_run.game_seed, change.next_city)], 24)
	where.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_content.add_child(where)
	var columns := HBoxContainer.new()
	columns.size_flags_vertical = Control.SIZE_EXPAND_FILL
	columns.add_theme_constant_override("separation", 22)
	_content.add_child(columns)
	for side: Array in [["CHANGE_LOSE", LOSES, "✗", Cartoleria.STAMP_RED, Cartoleria.KRAFT],
			["CHANGE_KEEP", KEEPS, "✓", Cartoleria.GAIN_GREEN, Cartoleria.POST_IT]]:
		var note := Cartoleria.sheet(Vector2(18, 20), side[4])
		note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		note.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		columns.add_child(note)
		var list := VBoxContainer.new()
		list.add_theme_constant_override("separation", 7)
		note.add_child(list)
		list.add_child(_ink(tr(side[0]), 25, side[3]))
		for key: String in side[1]:
			if key == "CHANGE_KEEP_STATUE" and change.level(PrestigeBonuses.STATUE_ID) == 0:
				continue
			list.add_child(_wrapped("%s %s" % [side[2], tr(key)], 18))
	var warning := _wrapped(tr("CHANGE_NO_RETURN"), 18, Cartoleria.STAMP_RED)
	warning.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_content.add_child(warning)


# --- pezzi comuni -------------------------------------------------------------------------

## Un moltiplicatore come si legge: "×2,5", "×0,85".
static func factor_text(factor: float) -> String:
	return NumberText.factor(factor)


## Testo già tradotto, a mano.
func _ink(text: String, font_size: int, color := Cartoleria.INK) -> Label:
	var label := Cartoleria.ink_label(font_size, color)
	label.auto_translate_mode = AUTO_TRANSLATE_MODE_DISABLED
	label.text = text
	return label


func _wrapped(text: String, font_size: int, color := Cartoleria.INK) -> Label:
	var label := _ink(text, font_size, color)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size.x = 120
	return label


## Testo già tradotto, col carattere dello scontrino.
func _receipt(text: String, font_size: int, color := Cartoleria.INK) -> Label:
	var label := _ink(text, font_size, color)
	label.add_theme_font_override("font", DayReceipt.receipt_font())
	return label


func _rule() -> Label:
	var rule := _receipt("- ".repeat(30), 15)
	rule.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return rule


func _build() -> void:
	var shade := ColorRect.new()
	shade.color = SHADE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	_board = Control.new()
	_board.name = "Board"
	_board.size = DESIGN
	_board.pivot_offset = DESIGN / 2.0
	_board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_board)
	_paper = Cartoleria.sheet(Vector2(34, 22))
	_paper.name = "Paper"
	_paper.position = (DESIGN - PAPER_SIZE) / 2.0
	_paper.custom_minimum_size = PAPER_SIZE
	_paper.size = PAPER_SIZE
	_board.add_child(_paper)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	_paper.add_child(column)
	var head := HBoxContainer.new()
	column.add_child(head)
	_title = Cartoleria.ink_label(32)
	_title.name = "Title"
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	_close = Cartoleria.button("CHANGE_CLOSE", 18)
	_close.name = "Close"
	_close.pressed.connect(close)
	head.add_child(_close)
	_content = VBoxContainer.new()
	_content.name = "Content"
	_content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_content.add_theme_constant_override("separation", 7)
	column.add_child(_content)
	var foot := HBoxContainer.new()
	column.add_child(foot)
	_back = Cartoleria.button("CHANGE_BACK", 23)
	_back.name = "Back"
	_back.pressed.connect(back)
	foot.add_child(_back)
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_child(gap)
	_next = Cartoleria.button("CHANGE_NEXT", 25)
	_next.name = "Next"
	_next.add_theme_stylebox_override("normal", Cartoleria.paper(Vector2(18, 6), Cartoleria.POST_IT))
	_next.pressed.connect(next)
	foot.add_child(_next)
