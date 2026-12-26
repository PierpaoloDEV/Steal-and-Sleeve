class_name SorterPanel
extends Control
## Il pannello dello Smistatore programmabile (SPEC §6.4), aperto con E guardando lo smistatore:
## tre cassette, una per uscita, e sotto il foglio degli 8 adesivi.
## - **Si trascina un adesivo** dal foglio su una delle prime due cassette; **clic** o rotella
##   sull'adesivo ne cambiano il valore, **clic destro** lo stacca. L'ultima cassetta prende
##   tutto il resto e non ha adesivi.
## - **◀ ▶** fra due cassette scambiano le loro uscite; le **configurazioni pronte** in alto
##   rimettono gli adesivi con un clic.
## - **Ogni cassetta** ha il numero (l'ordine), il simbolo e il colore della sua uscita e il nome
##   di ciò che c'è in fondo al suo nastro; un'uscita senza nastro è grigia.
## - **Il macchinario continua a lavorare:** la carta che entra compare in alto e vola nella sua
##   cassetta, dove restano in vista le ultime arrivate.
## Le modifiche valgono subito, senza "Salva". Mentre è aperto il mouse è libero; Esc o E
## chiudono. Chi lo apre blocca il giocatore e lo sblocca quando si chiude.

## Chiuso: le regole sono già nello smistatore.
signal closed

## Quante carte restano in vista in ogni cassetta.
const RECENT := 6
const CHIP := Vector2(22, 30)
const GREY := Color(0.55, 0.55, 0.55)

var run: Run
var piece: BackroomLayout.Piece

var _presets: HBoxContainer
var _boxes: HBoxContainer
var _sheet: HFlowContainer
var _incoming: Control
## Le ultime carte arrivate in ogni uscita (0–2), dalla più vecchia.
var _recent: Array[Array] = [[], [], []]
var _seen: Goods
var _mouse_before := Input.MOUSE_MODE_VISIBLE
var _opened_frame := -1


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false


## Apre il pannello sullo smistatore `p_piece` del Run `p_run`.
func open(p_run: Run, p_piece: BackroomLayout.Piece) -> void:
	run = p_run
	piece = p_piece
	_recent = [[], [], []]
	_seen = null
	_opened_frame = Engine.get_process_frames()
	visible = true
	_mouse_before = Input.mouse_mode
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()


func close() -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	closed.emit()


# --- quello che fa il giocatore (anche per i test) -----------------------------------------

## Attacca alla cassetta `box` un adesivo nuovo di tipo `kind`, come trascinandolo dal foglio.
func add_sticker(box: int, kind: SorterRules.Kind) -> bool:
	var added := piece.rules.add(box, kind) != null
	_refresh()
	return added


## Clic (`delta` 1, gira in tondo) o rotella (`wrap` falso, si ferma ai bordi) sull'adesivo
## numero `index` della cassetta `box`.
func shift_sticker(box: int, index: int, delta: int, wrap := true) -> void:
	(piece.rules.stickers[box][index] as SorterRules.Sticker).shift(delta, wrap)
	_refresh()


## Clic destro sull'adesivo: si stacca.
func remove_sticker(box: int, index: int) -> void:
	piece.rules.remove(box, index)
	_refresh()


## ◀ ▶ fra la cassetta `box` e quella dopo.
func swap(box: int) -> void:
	piece.rules.swap(box)
	_refresh()


func apply_preset(preset: SorterRules.Preset) -> void:
	piece.rules.apply(preset)
	_refresh()


## Il titolo che si legge sulla cassetta `box`: "1 ● Collezione".
func box_title(box: int) -> String:
	var exit := piece.rules.exits[box]
	var key := SorterRules.exit_name_key(run.layout, piece, exit)
	return "%d %s %s" % [box + 1, SorterRules.EXIT_SYMBOLS[exit],
			tr(key) if key != "" else tr("SORTER_DEST_NONE")]


## I testi degli adesivi della cassetta `box`.
func sticker_texts(box: int) -> Array[String]:
	var out: Array[String] = []
	if box < piece.rules.stickers.size():
		for sticker: SorterRules.Sticker in piece.rules.stickers[box]:
			out.append(sticker.text())
	return out


## Le ultime carte arrivate all'uscita `exit`, dalla più vecchia.
func recent(exit: int) -> Array:
	return _recent[exit]


# --- vista ---------------------------------------------------------------------------------

func _process(_delta: float) -> void:
	if not visible or piece == null:
		return
	# La carta appena entrata nello smistatore: in alto, e nella sua cassetta.
	var now: Goods = piece.goods[0] if not piece.goods.is_empty() else null
	if now == _seen:
		return
	_seen = now
	_show_incoming(now)
	if now != null and not now.is_pack() and now.tray >= 0:
		var list := _recent[now.tray]
		list.append(now.card)
		if list.size() > RECENT:
			list.pop_front()
		_refresh_boxes(now.tray)


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	# La E che l'ha aperto non lo richiude nello stesso fotogramma.
	if Engine.get_process_frames() == _opened_frame:
		return
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause") \
			or event.is_action_pressed("interact"):
		close()
		get_viewport().set_input_as_handled()


func _refresh() -> void:
	if piece == null:
		return
	# Gli adesivi del foglio si riscrivono: la lingua può essere cambiata.
	for kind in _sheet.get_child_count():
		(_sheet.get_child(kind).get_child(0) as Label).text = SorterRules.Sticker.new(kind).text()
	_refresh_boxes()


## Rifà le cassette; con `arrived` (un'uscita) la nuova carta vola nella sua cassetta.
func _refresh_boxes(arrived := -1) -> void:
	for child in _boxes.get_children():
		_boxes.remove_child(child)
		child.queue_free()
	var usable := run.layout.usable_exits(piece)
	for box in SorterRules.BOXES:
		if box > 0:
			_boxes.add_child(_swap_button(box - 1))
		_boxes.add_child(_box(box, usable[piece.rules.exits[box]], arrived))


func _box(box: int, usable: bool, arrived: int) -> Control:
	var exit := piece.rules.exits[box]
	var color := SorterRules.EXIT_COLORS[exit] if usable else GREY
	var panel := PanelContainer.new()
	panel.name = "Box%d" % box
	panel.custom_minimum_size = Vector2(230, 260)
	var style := Cartoleria.paper(Vector2(12, 10), Cartoleria.KRAFT)
	style.border_color = color
	style.set_border_width_all(4)
	style.border_width_top = 14
	panel.add_theme_stylebox_override("panel", style)
	if not usable:
		panel.modulate = Color(1, 1, 1, 0.55)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	panel.add_child(column)
	var title := Cartoleria.ink_label(22)
	title.name = "Title"
	title.text = box_title(box)
	column.add_child(title)
	if box < SorterRules.BOXES - 1:
		var stickers: Array = piece.rules.stickers[box]
		for i in stickers.size():
			column.add_child(_sticker(box, i, stickers[i]))
		if stickers.is_empty():
			var empty := Cartoleria.ink_label(16, Cartoleria.FADED_INK)
			empty.text = "SORTER_DROP_HERE"
			empty.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			column.add_child(empty)
		# Si lasciano cadere qui gli adesivi del foglio.
		panel.set_drag_forwarding(Callable(),
				func(_at: Vector2, data: Variant) -> bool:
					return data is Dictionary and (data as Dictionary).has("sticker"),
				func(_at: Vector2, data: Variant) -> void:
					add_sticker(box, (data as Dictionary).sticker))
	else:
		var rest := Cartoleria.ink_label(18, Cartoleria.FADED_INK)
		rest.text = "SORTER_REST"
		column.add_child(rest)
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(spacer)
	# Le ultime carte arrivate, una accanto all'altra.
	var row := HBoxContainer.new()
	row.name = "Recent"
	row.add_theme_constant_override("separation", 4)
	row.custom_minimum_size.y = CHIP.y
	column.add_child(row)
	var cards: Array = _recent[exit]
	for i in cards.size():
		var chip := _chip(cards[i])
		row.add_child(chip)
		if exit == arrived and i == cards.size() - 1:
			chip.modulate.a = 0.0
			var tween := chip.create_tween()
			tween.tween_property(chip, "modulate:a", 1.0, 0.25)
	return panel


func _sticker(box: int, index: int, sticker: SorterRules.Sticker) -> Control:
	var note := PanelContainer.new()
	note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(8, 4), Cartoleria.POST_IT))
	note.rotation_degrees = -1.5 if index % 2 == 0 else 1.0
	note.mouse_filter = Control.MOUSE_FILTER_STOP
	note.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	note.tooltip_text = "SORTER_STICKER_HINT"
	var label := Cartoleria.ink_label(18)
	label.text = sticker.text()
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.add_child(label)
	note.gui_input.connect(func(event: InputEvent) -> void:
		var button := event as InputEventMouseButton
		if button == null or not button.pressed:
			return
		match button.button_index:
			MOUSE_BUTTON_LEFT:
				if sticker.has_value():
					shift_sticker(box, index, 1)
			MOUSE_BUTTON_RIGHT:
				remove_sticker(box, index)
			MOUSE_BUTTON_WHEEL_UP:
				if sticker.has_value():
					shift_sticker(box, index, 1, false)
			MOUSE_BUTTON_WHEEL_DOWN:
				if sticker.has_value():
					shift_sticker(box, index, -1, false)
		note.accept_event())
	return note


func _swap_button(box: int) -> Button:
	var swap_button := Cartoleria.button("◀ ▶", 20)
	swap_button.name = "Swap%d" % box
	swap_button.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	swap_button.tooltip_text = "SORTER_SWAP"
	swap_button.pressed.connect(func() -> void: swap(box))
	return swap_button


## Una cartina col colore e le stelle della rarità, come le carte sui nastri.
func _chip(card: Card) -> Control:
	var chip := RarityChip.new()
	chip.custom_minimum_size = CHIP
	chip.show_rarity(card.rarity())
	chip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return chip


func _show_incoming(goods: Goods) -> void:
	for child in _incoming.get_children():
		_incoming.remove_child(child)
		child.queue_free()
	if goods == null or goods.is_pack():
		return
	var chip := _chip(goods.card)
	chip.custom_minimum_size = CHIP * 1.4
	_incoming.add_child(chip)
	var label := Cartoleria.ink_label(18)
	label.text = "%s %s" % [goods.card.info().name,
			SorterRules.EXIT_SYMBOLS[goods.tray] if goods.tray >= 0 else ""]
	_incoming.add_child(label)


func _build() -> void:
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.35)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var note := Cartoleria.sheet(Vector2(26, 20), Cartoleria.PAPER, -0.6)
	note.name = "Note"
	center.add_child(note)
	UiFit.keep_inside(center, note)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	note.add_child(column)
	var title := Cartoleria.ink_label(28)
	title.text = "MACHINE_PROGRAMMABLE_SORTER"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(title)
	_presets = HBoxContainer.new()
	_presets.name = "Presets"
	_presets.alignment = BoxContainer.ALIGNMENT_CENTER
	_presets.add_theme_constant_override("separation", 8)
	column.add_child(_presets)
	for preset in SorterRules.Preset.size():
		var b := Cartoleria.button(SorterRules.PRESET_KEYS[preset], 18)
		b.name = "Preset%d" % preset
		b.pressed.connect(func() -> void: apply_preset(preset))
		_presets.add_child(b)
	_incoming = HBoxContainer.new()
	_incoming.name = "Incoming"
	_incoming.alignment = BoxContainer.ALIGNMENT_CENTER
	_incoming.custom_minimum_size.y = CHIP.y * 1.4
	column.add_child(_incoming)
	_boxes = HBoxContainer.new()
	_boxes.name = "Boxes"
	_boxes.alignment = BoxContainer.ALIGNMENT_CENTER
	_boxes.add_theme_constant_override("separation", 8)
	column.add_child(_boxes)
	var sheet_title := Cartoleria.ink_label(18, Cartoleria.FADED_INK)
	sheet_title.text = "SORTER_STICKERS"
	column.add_child(sheet_title)
	_sheet = HFlowContainer.new()
	_sheet.name = "Sheet"
	_sheet.add_theme_constant_override("h_separation", 8)
	_sheet.add_theme_constant_override("v_separation", 8)
	_sheet.custom_minimum_size.x = 760
	column.add_child(_sheet)
	for kind in SorterRules.Kind.size():
		_sheet.add_child(_sheet_sticker(kind))
	var hint := Cartoleria.ink_label(15, Cartoleria.FADED_INK)
	hint.text = "SORTER_HINT"
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(hint)


## Un adesivo del foglio, da trascinare su una cassetta.
func _sheet_sticker(kind: SorterRules.Kind) -> Control:
	var note := PanelContainer.new()
	note.name = "Sticker%d" % kind
	note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(8, 4), Cartoleria.POST_IT))
	note.mouse_filter = Control.MOUSE_FILTER_STOP
	note.mouse_default_cursor_shape = Control.CURSOR_DRAG
	var label := Cartoleria.ink_label(17)
	note.add_child(label)
	note.set_drag_forwarding(func(_at: Vector2) -> Variant:
		var preview := note.duplicate() as Control
		preview.rotation_degrees = -4.0
		set_drag_preview(preview)
		return {"sticker": kind}, Callable(), Callable())
	return note
