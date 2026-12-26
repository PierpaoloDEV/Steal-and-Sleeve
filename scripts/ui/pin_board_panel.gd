class_name PinBoardPanel
extends Control
## La Bacheca in primo piano (SPEC §2.3): i 12 posti sul sughero e, a destra, la scatola.
## - **Clic** su una Polaroid la ingrandisce; un altro clic la rimette giù.
## - **Trascinandola** si sposta in un altro posto, si scambia con quella che c'è già o si mette nella
##   scatola; dalla scatola si riappende allo stesso modo. I posti possono restare vuoti.
## Niente elenco di quello che manca: si vedono solo le foto che ci sono. **E** o **Esc** chiudono.
## Chi lo apre blocca il giocatore e lo sblocca quando si chiude.

## Chiuso; `changed` se qualche foto ha cambiato posto.
signal closed(changed: bool)

const COLUMNS := 4
const PRINT_WIDTH := 142.0
const BOX_PRINT_WIDTH := 112.0
const ZOOM_WIDTH := 470.0
const ZOOM_MARGIN := 18.0
const GAP := 16
const CORK := Color(0.71, 0.53, 0.34)
const WOOD := Color(0.42, 0.29, 0.2)
const CARDBOARD := Color(0.8, 0.64, 0.43)
const VEIL := Color(0, 0, 0, 0.55)
## Più di così il mouse si è mosso: era un trascinamento, non un clic.
const CLICK_SLOP := 8.0

var run: Run
var studio: PolaroidStudio

var _slots: Array[Control] = []
var _box: Control
var _box_grid: GridContainer
var _zoom: Control
var _hint: Label
var _changed := false
var _pressed_at := Vector2.INF
var _mouse_before := Input.MOUSE_MODE_CAPTURED
var _opened_frame := -1


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false


func open(p_run: Run, p_studio: PolaroidStudio) -> void:
	run = p_run
	studio = p_studio
	_changed = false
	_opened_frame = Engine.get_process_frames()
	visible = true
	_mouse_before = Input.mouse_mode
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_hint.text = tr("PIN_BOARD_HINT") % InputKeys.label_for("interact")
	put_down()
	refresh()


func close() -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	put_down()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	closed.emit(_changed)


# --- quello che fa il giocatore (anche per i test) -------------------------------------------

## Mette `photo` al posto `spot`, scambiandola con quella che c'è.
func hang(photo: Polaroid, spot: int) -> void:
	_moved(run.polaroids.move(photo, spot))


## Mette `photo` nella scatola; lasciata sopra `other`, una di quelle che ci stanno già, le due si
## scambiano.
func put_away(photo: Polaroid, other: Polaroid = null) -> void:
	if other != null and photo.spot != Polaroid.IN_BOX:
		_moved(run.polaroids.move(other, photo.spot))
	else:
		_moved(run.polaroids.move(photo, Polaroid.IN_BOX))


## Ingrandisce `photo`.
func look_at_photo(photo: Polaroid) -> void:
	put_down()
	# Con l'interfaccia ingrandita (§10.2) la foto si ferma a quanto è alto lo schermo.
	var room := (_zoom.size.y - ZOOM_MARGIN * 2.0) / PolaroidPrint.RATIO
	var big := PolaroidPrint.of(photo, studio, clampf(room, PRINT_WIDTH, ZOOM_WIDTH))
	big.name = "Big"
	big.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_zoom.add_child(big)
	big.position = (_zoom.size - big.size) / 2.0
	big.rotation_degrees = -1.5
	_zoom.visible = true
	big.scale = Vector2.ONE * 0.6
	create_tween().tween_property(big, "scale", Vector2.ONE, 0.16) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Rimette giù la foto ingrandita. False se non ce n'era una.
func put_down() -> bool:
	if not _zoom.visible:
		return false
	_zoom.visible = false
	for child in _zoom.get_children():
		_zoom.remove_child(child)
		child.queue_free()
	return true


## La foto ingrandita; null se non ce n'è.
func zoomed() -> Polaroid:
	return (_zoom.get_child(0) as PolaroidPrint).photo if _zoom.visible else null


## Le foto che si vedono: ai 12 posti (null dove è vuoto) e nella scatola.
func shown_at(spot: int) -> Polaroid:
	for child in _slots[spot].get_children():
		if child is PolaroidPrint:
			return child.photo
	return null


func shown_in_box() -> Array[Polaroid]:
	var out: Array[Polaroid] = []
	for child in _box_grid.get_children():
		out.append((child as PolaroidPrint).photo)
	return out


# --- vista -------------------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	# La E che l'ha aperta non la richiude nello stesso fotogramma.
	if not visible or Engine.get_process_frames() == _opened_frame:
		return
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause") \
			or event.is_action_pressed("interact"):
		if not put_down():
			close()
		get_viewport().set_input_as_handled()


func _moved(done: bool) -> void:
	if done:
		_changed = true
		refresh()


## Rifà le stampe da come sono adesso Bacheca e scatola.
func refresh() -> void:
	for slot in _slots:
		_empty(slot)
	_empty(_box_grid)
	for photo in run.polaroids.photos:
		if not run.can_see_polaroid(photo):
			continue
		var boxed := photo.spot == Polaroid.IN_BOX
		var shown := PolaroidPrint.of(photo, studio, BOX_PRINT_WIDTH if boxed else PRINT_WIDTH)
		if not boxed:
			shown.rotation_degrees = sin(photo.spot * 2.4) * 2.0
		shown.gui_input.connect(_on_print_input.bind(photo))
		shown.set_drag_forwarding(_drag.bind(shown), _can_drop, _drop.bind(photo.spot, photo))
		(_box_grid if boxed else _slots[photo.spot]).add_child(shown)


static func _empty(parent: Control) -> void:
	for child in parent.get_children():
		if child is PolaroidPrint:
			parent.remove_child(child)
			child.queue_free()


func _on_print_input(event: InputEvent, photo: Polaroid) -> void:
	var click := event as InputEventMouseButton
	if click == null or click.button_index != MOUSE_BUTTON_LEFT:
		return
	if click.pressed:
		_pressed_at = click.global_position
	elif _pressed_at.distance_to(click.global_position) < CLICK_SLOP:
		look_at_photo(photo)


func _drag(_at: Vector2, from: PolaroidPrint) -> Variant:
	var held := Control.new()
	var copy := PolaroidPrint.of(from.photo, studio, PRINT_WIDTH)
	copy.position = -copy.size / 2.0
	copy.rotation_degrees = 4.0
	held.add_child(copy)
	from.set_drag_preview(held)
	return from.photo


func _can_drop(_at: Vector2, data: Variant) -> bool:
	return data is Polaroid


## Una foto lasciata sul posto `spot`, o sopra `on` (nella scatola, se è lì).
func _drop(_at: Vector2, data: Variant, spot: int, on: Polaroid = null) -> void:
	if spot == Polaroid.IN_BOX:
		put_away(data, on)
	else:
		hang(data, spot)


func _build() -> void:
	var veil := ColorRect.new()
	veil.name = "Veil"
	veil.color = VEIL
	veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(veil)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	center.add_child(column)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 26)
	column.add_child(row)
	var board := PanelContainer.new()
	board.name = "Board"
	board.add_theme_stylebox_override("panel", _surface(CORK, WOOD, 12))
	row.add_child(board)
	var grid := GridContainer.new()
	grid.columns = COLUMNS
	grid.add_theme_constant_override("h_separation", GAP)
	grid.add_theme_constant_override("v_separation", GAP)
	board.add_child(grid)
	for spot in Polaroids.SPOTS:
		var slot := Control.new()
		slot.name = "Slot%d" % spot
		slot.custom_minimum_size = Vector2(PRINT_WIDTH, PRINT_WIDTH * PolaroidPrint.RATIO)
		slot.set_drag_forwarding(Callable(), _can_drop, _drop.bind(spot))
		grid.add_child(slot)
		_slots.append(slot)
	_box = PanelContainer.new()
	_box.name = "Box"
	_box.add_theme_stylebox_override("panel", _surface(CARDBOARD, CARDBOARD.darkened(0.25), 6))
	_box.set_drag_forwarding(Callable(), _can_drop, _drop.bind(Polaroid.IN_BOX))
	row.add_child(_box)
	var inside := VBoxContainer.new()
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_box.add_child(inside)
	var title := Cartoleria.ink_label(26)
	title.text = "PIN_BOARD_BOX"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	inside.add_child(title)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size.x = 2 * BOX_PRINT_WIDTH + 40
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.set_drag_forwarding(Callable(), _can_drop, _drop.bind(Polaroid.IN_BOX))
	inside.add_child(scroll)
	_box_grid = GridContainer.new()
	_box_grid.columns = 2
	_box_grid.add_theme_constant_override("h_separation", 12)
	_box_grid.add_theme_constant_override("v_separation", 12)
	_box_grid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	scroll.add_child(_box_grid)
	var note := Cartoleria.sheet(Vector2(16, 6), Cartoleria.PAPER, -0.5, false)
	note.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	column.add_child(note)
	_hint = Cartoleria.ink_label(18)
	_hint.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	note.add_child(_hint)
	UiFit.keep_inside(center, column)
	_zoom = ColorRect.new()
	_zoom.name = "Zoom"
	(_zoom as ColorRect).color = VEIL
	_zoom.set_anchors_preset(Control.PRESET_FULL_RECT)
	_zoom.visible = false
	_zoom.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed:
			put_down())
	add_child(_zoom)


static func _surface(color: Color, edge: Color, border: int) -> StyleBoxFlat:
	var style := Cartoleria.paper(Vector2(22, 18), color)
	style.border_color = edge
	style.set_border_width_all(border)
	return style
