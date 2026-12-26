class_name DayReceipt
extends Control
## Il resoconto serale come scontrino da cassa (SPEC §5.5, §10): al centro dello schermo,
## sopra il negozio scurito, si stampa riga per riga e si allunga mentre stampa. Ogni riga
## compare in ~0,3 s col suo numero che sale da 0, il TOTALE sale in ~1 s; sulle righe dei
## record sbatte il timbro rosso "RECORD!" con sotto il record di prima. Spazio (o clic)
## stampa subito tutto; a scontrino finito Spazio lo strappa: vola via ed esce `torn`.
## Le righe, il loro ordine e i gruppi da saltare vengono dal `DayReport`; qui solo come si
## stampano. Chi lo apre blocca il giocatore e lo sblocca a `torn`.

## Lo scontrino è volato via: la giornata dopo può cominciare.
signal torn

## Quanto ci mette a comparire ogni tipo di riga, in secondi (§5.5).
const ROW_SECONDS := 0.3
const HEAD_SECONDS := 0.18
const RULE_SECONDS := 0.12
const TOTAL_SECONDS := 1.0
const STAR_SECONDS := 0.7
const FOOTER_SECONDS := 0.3
## Il tempo in più per il timbro "RECORD!", dopo che il numero ha finito di salire.
const STAMP_SECONDS := 0.4
## Quanto ci mette lo scontrino strappato a volare via.
const TEAR_SECONDS := 0.45
const WIDTH := 440.0
## Carta bianca da scontrino, un po' più fredda della carta crema dei foglietti.
const RECEIPT_PAPER := Color(0.985, 0.98, 0.96)
const SHADE := Color(0.05, 0.04, 0.03, 0.5)
const RECEIPT_FONT := preload("res://assets/fonts/receipt.tres")

enum State { HIDDEN, PRINTING, DONE, TEARING }

var state := State.HIDDEN

var _report: DayReport
var _shade: ColorRect
var _holder: Control
var _paper: PanelContainer
var _lines: VBoxContainer
var _hint_box: PanelContainer
var _hint: Label
## Le righe stampate, nell'ordine: `node`, `start`, `count` (quanto sale il numero),
## `value_label`, `value`, `value_kind`, `text` (la scritta delle righe TEXT), `stamp` (nodo del timbro o null), `stamp_at`.
var _printed: Array[Dictionary] = []
## Il tempo di stampa trascorso e quando lo scontrino è finito.
var _t := 0.0
var _end := 0.0
var _tear: Tween



func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	visible = false
	Settings.changed.connect(func(_key: String) -> void: _write_hint())


## Comincia a stampare lo scontrino del resoconto `report`.
func show_report(report: DayReport) -> void:
	_report = report
	if _tear != null:
		_tear.kill()
	_holder.position = Vector2.ZERO
	_holder.rotation = 0.0
	_shade.color = SHADE
	_fill()
	_t = 0.0
	state = State.PRINTING
	visible = true
	_refresh()


## Spazio o clic: mentre stampa stampa subito tutto, a scontrino finito lo strappa.
func press() -> void:
	match state:
		State.PRINTING:
			print_all()
		State.DONE:
			tear()


## Stampa subito tutto lo scontrino, numeri e timbri compresi.
func print_all() -> void:
	if state != State.PRINTING:
		return
	if _printed.any(func(line: Dictionary) -> bool: return line.stamp != null and _t <= line.stamp_at):
		Audio.paper.stamp()
	Audio.paper.stop_printing()
	_t = _end
	_refresh()


## Strappa lo scontrino finito: vola via, lo schermo torna chiaro ed esce `torn`.
func tear() -> void:
	if state != State.DONE:
		return
	state = State.TEARING
	Audio.paper.tear()
	_hint_box.visible = false
	_tear = create_tween().set_parallel()
	_tear.tween_property(_holder, "position:y", -size.y - 200.0, TEAR_SECONDS) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	_tear.tween_property(_holder, "rotation_degrees", -8.0, TEAR_SECONDS)
	_tear.tween_property(_shade, "color:a", 0.0, TEAR_SECONDS)
	_tear.chain().tween_callback(_torn)


## Quanto dura la stampa intera, in secondi.
func print_seconds() -> float:
	return _end


## Le righe già stampate come si leggono adesso, una stringa per riga ("Veicolo  34 €").
func shown_lines() -> PackedStringArray:
	var out := PackedStringArray()
	for line in _printed:
		var node: Control = line.node
		if not node.visible:
			continue
		var parts := PackedStringArray()
		var labels := node.find_children("*", "Label", true, false)
		if node is Label:
			labels.push_front(node)
		for label: Label in labels:
			if label.visible and label.text != "":
				parts.append(label.text)
		out.append("  ".join(parts))
	return out


## Se il timbro "RECORD!" si vede, e quante volte.
func shown_stamps() -> int:
	var count := 0
	for line in _printed:
		if line.stamp != null and (line.stamp as Control).visible:
			count += 1
	return count


func _process(delta: float) -> void:
	if state != State.PRINTING:
		return
	var before := _t
	_t += delta
	_sound(before)
	_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if state != State.PRINTING and state != State.DONE:
		return
	var click: bool = event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT
	# Il clic stampa tutto; a strappare è solo Spazio, come dice il suggerimento.
	if event.is_action_pressed("jump") or (click and state == State.PRINTING):
		press()
		get_viewport().set_input_as_handled()


## Righe, numeri e timbri come devono essere al tempo `_t`; a fine stampa passa a DONE.
func _refresh() -> void:
	for line in _printed:
		var node: Control = line.node
		node.visible = _t >= line.start
		if line.value_kind == DayReport.Value.TEXT:
			(line.value_label as Label).text = line.text
		elif line.value_label != null:
			var done := 1.0 if line.count <= 0.0 else clampf((_t - line.start) / line.count, 0.0, 1.0)
			var eased := 1.0 - (1.0 - done) * (1.0 - done)
			var shown: int = line.value if done >= 1.0 else roundi(line.value * eased)
			(line.value_label as Label).text = _value_text(shown, line.value_kind)
		if line.stamp != null:
			var stamp: Control = line.stamp
			stamp.visible = _t >= line.stamp_at
			# Il timbro sbatte: parte grande e in un attimo si appoggia sulla carta.
			var slam := clampf((_t - line.stamp_at) / 0.12, 0.0, 1.0)
			stamp.scale = Vector2.ONE * lerpf(1.8, 1.0, slam)
	_fit()
	if state == State.PRINTING and _t >= _end:
		state = State.DONE
	_write_hint()
	_hint_box.visible = state == State.PRINTING or state == State.DONE


## I suoni di quello che è comparso da `before` ad adesso: la stampante finché la riga si stampa, il
## timbro quando sbatte.
func _sound(before: float) -> void:
	for line in _printed:
		if before <= line.start and line.start < _t:
			Audio.paper.print_row(line.step)
		if line.stamp != null and before <= line.stamp_at and line.stamp_at < _t:
			Audio.paper.stamp()


## Cosa fa il tasto adesso, col suo nome attuale.
func _write_hint() -> void:
	_hint.text = tr("REPORT_TEAR" if state == State.DONE else "REPORT_PRINT_ALL") % InputKeys.label_for("jump")


## Uno scontrino lungo non esce dallo schermo: si rimpicciolisce quanto basta.
func _fit() -> void:
	var tall := _paper.get_combined_minimum_size().y
	var room := maxf(get_viewport_rect().size.y - 90.0, 100.0)
	var fit := minf(1.0, room / tall) if tall > 0.0 else 1.0
	_holder.scale = Vector2.ONE * fit
	_holder.pivot_offset = Vector2(get_viewport_rect().size.x / 2.0, 12.0)


func _torn() -> void:
	state = State.HIDDEN
	visible = false
	torn.emit()


## Le righe del resoconto, ognuna col suo momento per comparire.
func _fill() -> void:
	for child in _lines.get_children():
		_lines.remove_child(child)
		child.queue_free()
	_printed.clear()
	(_paper.get_node("Column/Day") as Label).text = tr("REPORT_TITLE") % _report.day
	var t := 0.0
	for line in _report.lines():
		var entry := _line(line)
		entry.start = t
		_lines.add_child(entry.node)
		t += entry.step
		if entry.stamp != null:
			entry.stamp_at = entry.start + entry.count
			t += STAMP_SECONDS
		_printed.append(entry)
	_end = t


## Il nodo di una riga e quanto ci mette a stamparsi.
func _line(line: Dictionary) -> Dictionary:
	var entry := {"node": null, "start": 0.0, "step": ROW_SECONDS, "count": 0.0,
			"value_label": null, "value": 0, "value_kind": DayReport.Value.COUNT, "text": "",
			"stamp": null, "stamp_at": 0.0}
	match line.kind:
		DayReport.Kind.HEAD:
			entry.node = _centered("· %s ·" % tr(line.text), 17, Color(Cartoleria.INK, 0.7))
			entry.step = HEAD_SECONDS
		DayReport.Kind.RULE:
			entry.node = _centered("= ".repeat(20), 17, Cartoleria.INK)
			entry.step = RULE_SECONDS
		DayReport.Kind.FOOTER:
			var footer := _centered(tr(line.text), 16, Color(Cartoleria.INK, 0.6))
			footer.custom_minimum_size.y = 44.0
			entry.node = footer
			entry.step = FOOTER_SECONDS
		DayReport.Kind.STAR:
			entry.node = _star_box(line)
			entry.step = STAR_SECONDS
		_:
			var total: bool = line.kind == DayReport.Kind.TOTAL
			var row := Control.new()
			row.custom_minimum_size = Vector2(0, 44 if total else 27)
			row.mouse_filter = Control.MOUSE_FILTER_IGNORE
			var name_text: String = line.arg if line.text == "" else tr(line.text)
			var left := _text(name_text, 26 if total else 18)
			left.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			row.add_child(left)
			var right := _text("", 30 if total else 18)
			right.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			right.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			row.add_child(right)
			entry.node = row
			entry.value = line.value
			entry.value_kind = line.value_kind
			entry.value_label = right
			if line.value_kind == DayReport.Value.TEXT:
				entry.count = 0.0
				entry.text = line.get("value_text", "")
			else:
				entry.count = TOTAL_SECONDS if total else ROW_SECONDS
			entry.step = TOTAL_SECONDS if total else ROW_SECONDS
			if line.record_before != DayReport.NO_RECORD:
				var before := MoneyText.text(line.record_before) if line.value_kind == DayReport.Value.MONEY \
						else NumberText.thousands(line.record_before)
				entry.stamp = _stamp(row, before, total)
	return entry


func _value_text(value: int, kind: DayReport.Value) -> String:
	match kind:
		DayReport.Value.MONEY:
			return MoneyText.text(value)
		DayReport.Value.SPENT:
			return MoneyText.text(-value)
		DayReport.Value.TREND:
			return NumberText.percent(("▲ +%d" if value >= 0 else "▼ %d") % value)
	return NumberText.thousands(value)


## Il timbro rosso "RECORD!" storto sulla riga, con sotto a mano il record di prima.
func _stamp(row: Control, before: String, total: bool) -> Control:
	var stamp := Control.new()
	stamp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stamp.position = Vector2(140.0 if total else 228.0, -10.0)
	stamp.rotation_degrees = -12.0
	stamp.pivot_offset = Vector2(60, 18)
	row.add_child(stamp)
	var word := Cartoleria.ink_label(28, Cartoleria.STAMP_RED)
	word.text = tr("REPORT_RECORD")
	word.add_theme_color_override("font_outline_color", Color(Cartoleria.STAMP_RED, 0.25))
	word.add_theme_constant_override("outline_size", 3)
	stamp.add_child(word)
	var note := Cartoleria.ink_label(15, Cartoleria.STAMP_RED)
	note.text = tr("REPORT_BEFORE") % before
	note.position = Vector2(14, 34)
	stamp.add_child(note)
	return stamp


## Un evento speciale nel suo riquadro con le stelle: "★ BUSTINA D'ORO! ★" e sotto la carta.
func _star_box(line: Dictionary) -> Control:
	var box := PanelContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var frame := StyleBoxFlat.new()
	frame.bg_color = Color(0, 0, 0, 0)
	frame.border_color = Cartoleria.INK
	frame.set_border_width_all(2)
	frame.content_margin_top = 4
	frame.content_margin_bottom = 4
	box.add_theme_stylebox_override("panel", frame)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 0)
	box.add_child(column)
	column.add_child(_centered("★ %s ★" % tr(line.text), 18, Cartoleria.INK))
	var detail: Array = line.detail
	var below: String = detail[0]
	if detail[1] != "":
		below = "%s · %s" % [detail[0], tr(detail[1])]
	column.add_child(_centered(below, 16, Cartoleria.INK))
	var spaced := MarginContainer.new()
	spaced.mouse_filter = Control.MOUSE_FILTER_IGNORE
	spaced.add_theme_constant_override("margin_top", 4)
	spaced.add_theme_constant_override("margin_bottom", 4)
	spaced.add_child(box)
	return spaced


func _centered(text: String, font_size: int, color: Color) -> Label:
	var label := _text(text, font_size, color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return label


func _text(text: String, font_size: int, color := Cartoleria.INK) -> Label:
	var label := Label.new()
	label.text = text
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_override("font", receipt_font())
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	return label


## Il carattere da scontrino (§10): Courier Prime, con i simboli ★ ▲ ▼ da Noto Sans
## Symbols 2 (`assets/fonts/README.md`).
static func receipt_font() -> Font:
	return RECEIPT_FONT


func _build() -> void:
	_shade = ColorRect.new()
	_shade.name = "Shade"
	_shade.color = SHADE
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_shade)
	_holder = Control.new()
	_holder.name = "Holder"
	_holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_holder.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_holder)
	_paper = PanelContainer.new()
	_paper.name = "Paper"
	_paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := Cartoleria.paper(Vector2(24, 16))
	style.bg_color = RECEIPT_PAPER
	style.shadow_size = 10
	style.shadow_offset = Vector2(4, 6)
	style.shadow_color = Color(0, 0, 0, 0.4)
	_paper.add_theme_stylebox_override("panel", style)
	_paper.custom_minimum_size.x = WIDTH
	_paper.anchor_left = 0.5
	_paper.anchor_right = 0.5
	_paper.offset_left = -WIDTH / 2.0
	_paper.offset_right = WIDTH / 2.0
	_paper.offset_top = 12.0
	_paper.grow_vertical = Control.GROW_DIRECTION_END
	_holder.add_child(_paper)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 0)
	_paper.add_child(column)
	column.add_child(_centered(tr("GAME_TITLE").to_upper(), 26, Cartoleria.INK))
	var day := _centered("", 17, Cartoleria.INK)
	day.name = "Day"
	column.add_child(day)
	column.add_child(_centered("- ".repeat(20), 17, Cartoleria.INK))
	_lines = VBoxContainer.new()
	_lines.name = "Lines"
	_lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_lines.add_theme_constant_override("separation", 0)
	column.add_child(_lines)
	var corner := PanelContainer.new()
	_hint_box = corner
	corner.name = "Hint"
	corner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	corner.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(14, 8)))
	corner.anchor_left = 0.5
	corner.anchor_right = 0.5
	corner.anchor_top = 1.0
	corner.anchor_bottom = 1.0
	corner.grow_horizontal = Control.GROW_DIRECTION_BOTH
	corner.grow_vertical = Control.GROW_DIRECTION_BEGIN
	corner.offset_bottom = -20.0
	corner.rotation_degrees = -1.5
	add_child(corner)
	_hint = Cartoleria.ink_label(18)
	corner.add_child(_hint)
