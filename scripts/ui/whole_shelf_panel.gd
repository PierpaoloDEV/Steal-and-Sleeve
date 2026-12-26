class_name WholeShelfPanel
extends Control
## La schermata di Tutto lo scaffale al bancone (SPEC §3.5): un foglietto al centro con un
## cursore per ogni set esposto, che dice quante bustine prendere (non quali: le sceglie il
## commesso). I cursori si fermano a quanto puoi pagare, contando anche gli altri; sotto si
## legge il totale già scontato da Parlantina e Saldi. Niente Radar qui.
## Mentre è aperta il mouse è libero; Esc chiude senza comprare. Chi la apre blocca il
## giocatore e lo sblocca quando si chiude.

## Comprato: `counts` bustine per fila, già pagate e nel Deposito.
signal bought(shop: int, counts: Array[int])
## Chiusa, comprando o no.
signal closed

var run: Run
var shop := -1

var _lines: Array[WholeShelfLine] = []
var _sliders: Array[HSlider] = []
var _amounts: Array[Label] = []
var _rows: VBoxContainer
var _total: Label
var _buy: Button
var _mouse_before := Input.MOUSE_MODE_VISIBLE
var _adjusting := false


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false


## Apre la schermata per il negozio `p_shop` del Run `p_run`, coi cursori a zero.
func open(p_run: Run, p_shop: int) -> void:
	run = p_run
	shop = p_shop
	_lines = run.whole_shelf_lines(shop)
	for child in _rows.get_children():
		_rows.remove_child(child)
		child.queue_free()
	_sliders.clear()
	_amounts.clear()
	for line in _lines:
		_rows.add_child(_row(line))
	visible = true
	_mouse_before = Input.mouse_mode
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()


## Quante bustine dice ogni cursore adesso.
func counts() -> Array[int]:
	var out: Array[int] = []
	for slider in _sliders:
		out.append(int(slider.value))
	return out


## Mette il cursore della fila `index` a `count`, fermandolo a quanto puoi pagare.
func set_count(index: int, count: int) -> void:
	_sliders[index].value = count
	_refresh()


## Fin dove arriva il cursore della fila `index` adesso, con gli altri dove sono.
func max_for(index: int) -> int:
	var others := 0
	var picked := counts()
	for i in _lines.size():
		if i != index:
			others += _lines[i].unit_price * picked[i]
	return Run.whole_shelf_max(_lines[index], run.money - others)


## Il totale che si legge, già scontato.
func total() -> int:
	return run.whole_shelf_total(shop, counts())


## Compra quello che dicono i cursori e chiude. False, senza chiudere, se non si può.
func confirm() -> bool:
	var picked := counts()
	if not run.buy_whole_shelf(shop, picked):
		return false
	_close()
	bought.emit(shop, picked)
	return true


## Chiude senza comprare.
func cancel() -> void:
	_close()


func _close() -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause"):
		cancel()
		get_viewport().set_input_as_handled()


func _refresh() -> void:
	if _adjusting:
		return
	_adjusting = true
	for i in _sliders.size():
		var top := max_for(i)
		if _sliders[i].value > top:
			_sliders[i].value = top
	for i in _sliders.size():
		_amounts[i].text = tr("WHOLE_SHELF_COUNT") % [int(_sliders[i].value), _lines[i].stock]
	_adjusting = false
	var sum := total()
	_total.text = tr("WHOLE_SHELF_TOTAL") % MoneyText.text(sum)
	if Perks.counter_discount(run) > 0.0:
		_total.text += " (%s)" % NumberText.percent("−%d" % roundi(Perks.counter_discount(run) * 100.0))
	_buy.disabled = sum <= 0 or sum > run.money


func _row(line: WholeShelfLine) -> Control:
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 2)
	var head := HBoxContainer.new()
	column.add_child(head)
	var name_label := Cartoleria.ink_label(20)
	name_label.text = line.card_set.display_name()
	# Lo scaffale Vecchie edizioni (§7.1) si riconosce anche qui.
	if line.old:
		name_label.text = tr("OLD_EDITIONS_LINE") % line.card_set.display_name()
	if line.boxes:
		name_label.text = tr("WHOLE_SHELF_BOXES") % line.card_set.display_name()
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(name_label)
	var price := Cartoleria.ink_label(16, Cartoleria.FADED_INK)
	price.text = tr("WHOLE_SHELF_EACH") % MoneyText.text(line.unit_price)
	head.add_child(price)
	var slider_line := HBoxContainer.new()
	slider_line.add_theme_constant_override("separation", 10)
	column.add_child(slider_line)
	var slider := HSlider.new()
	slider.name = "Slider%d" % _sliders.size()
	slider.min_value = 0
	slider.max_value = line.stock
	slider.step = 1
	slider.custom_minimum_size = Vector2(320, 24)
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.value_changed.connect(func(_v: float) -> void: _refresh())
	slider_line.add_child(slider)
	var amount := Cartoleria.ink_label(18)
	amount.custom_minimum_size = Vector2(80, 0)
	amount.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	slider_line.add_child(amount)
	_sliders.append(slider)
	_amounts.append(amount)
	return column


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
	var note := PanelContainer.new()
	note.name = "Note"
	note.rotation_degrees = 1.0
	note.resized.connect(func() -> void: note.pivot_offset = note.size / 2.0)
	Cartoleria.tape(note)
	note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(28, 20)))
	center.add_child(note)
	UiFit.keep_inside(center, note)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	note.add_child(column)
	var title := Cartoleria.ink_label(28)
	title.text = "WHOLE_SHELF_TITLE"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(title)
	_rows = VBoxContainer.new()
	_rows.name = "Rows"
	_rows.add_theme_constant_override("separation", 10)
	column.add_child(_rows)
	_total = Cartoleria.ink_label(22, Cartoleria.STAMP_RED)
	_total.name = "Total"
	_total.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_total)
	var buttons := HBoxContainer.new()
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 24)
	column.add_child(buttons)
	_buy = Cartoleria.button("WHOLE_SHELF_BUY", 24)
	_buy.name = "Buy"
	_buy.pressed.connect(confirm)
	buttons.add_child(_buy)
	var back := Cartoleria.button("WHOLE_SHELF_CANCEL", 24)
	back.name = "Cancel"
	back.pressed.connect(cancel)
	buttons.add_child(back)
