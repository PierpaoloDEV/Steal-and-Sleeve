class_name HubPanel
extends Control
## Il pannello della Centralina di spedizione (SPEC §5.3), aperto con E guardandola: un foglietto
## con le tre regole, ognuna con ◀ ▶ per scorrere i valori, lo stato dei veicoli e
## "Parti adesso".
## - **Parti quando il carico è pieno almeno al X%**, **oppure ogni N minuti**, **ma non se
##   vale meno di X €**: "—" vuol dire che la regola è spenta.
## - **Parti adesso** fa partire a mano il veicolo che si sta caricando, come la cabina in
##   garage: solo di sera (§5.2).
## Le modifiche valgono subito, per tutti i veicoli. Mentre è aperto il mouse è libero; Esc o E
## chiudono. Chi lo apre blocca il giocatore e lo sblocca quando si chiude; la logistica intanto
## continua.

## Chiuso: le regole sono già nella flotta.
signal closed
## "Parti adesso": il veicolo è partito e ha incassato `income`.
signal departed(income: int)

const RULES: Array[ShippingRules.Rule] = [ShippingRules.Rule.FILL, ShippingRules.Rule.EVERY,
		ShippingRules.Rule.MIN_VALUE]
const RULE_KEYS: Array[String] = ["HUB_FILL", "HUB_EVERY", "HUB_MIN_VALUE"]

var run: Run

var _values: Array[Label] = []
var _vehicles: Label
var _depart: Button
var _mouse_before := Input.MOUSE_MODE_VISIBLE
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


## ◀ (`delta` -1) o ▶ (1) sulla regola `rule`.
func shift(rule: ShippingRules.Rule, delta: int) -> void:
	run.fleet.rules.shift(rule, delta)
	_refresh()


## Quello che si legge accanto alla regola `rule`: "75%", "5 min", "100 €" o "—".
func value_text(rule: ShippingRules.Rule) -> String:
	var value := run.fleet.rules.value(rule)
	if value <= 0:
		return tr("HUB_OFF")
	match rule:
		ShippingRules.Rule.FILL:
			return tr("HUB_PERCENT") % value
		ShippingRules.Rule.EVERY:
			return tr("HUB_MINUTES") % value
	return MoneyText.text(value)


## Le righe sullo stato dei veicoli: "Camion: 120/400" o "Camion: in viaggio, 12 s".
func vehicle_lines() -> Array[String]:
	var out: Array[String] = []
	for vehicle in run.fleet.vehicles:
		var vehicle_name := Vehicle.tier_name(vehicle.tier)
		if vehicle.is_away():
			out.append(tr("HUB_VEHICLE_AWAY") % [vehicle_name, vehicle.away_seconds()])
		else:
			out.append(tr("HUB_VEHICLE_LINE") % [vehicle_name, vehicle.used_slots(), vehicle.slots])
	return out


## "Parti adesso": parte il veicolo che si sta caricando. Restituisce l'incasso; 0 se non si può.
func depart_now() -> int:
	var earned := run.depart_vehicle()
	if earned > 0:
		departed.emit(earned)
	_refresh()
	return earned


func _process(_delta: float) -> void:
	if visible and run != null:
		_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	var interact := event.is_action_pressed("interact") \
			and Engine.get_process_frames() != _opened_frame
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause") or interact:
		close()
		get_viewport().set_input_as_handled()


func _refresh() -> void:
	for i in RULES.size():
		var text := value_text(RULES[i])
		if _values[i].text != text:
			_values[i].text = text
	var lines := "\n".join(vehicle_lines())
	if _vehicles.text != lines:
		_vehicles.text = lines
	_depart.disabled = not run.can_depart()
	_depart.tooltip_text = "" if run.is_evening() else tr("HUB_DEPART_EVENING")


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
	note.rotation_degrees = -1.0
	note.resized.connect(func() -> void: note.pivot_offset = note.size / 2.0)
	Cartoleria.tape(note)
	note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(28, 20)))
	center.add_child(note)
	UiFit.keep_inside(center, note)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	note.add_child(column)
	var title := Cartoleria.ink_label(28)
	title.text = "HUB_TITLE"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(title)
	for i in RULES.size():
		column.add_child(_rule_row(i))
	_vehicles = Cartoleria.ink_label(18, Cartoleria.FADED_INK)
	_vehicles.name = "Vehicles"
	_vehicles.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_vehicles)
	var buttons := HBoxContainer.new()
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 24)
	column.add_child(buttons)
	_depart = Cartoleria.button("HUB_DEPART_NOW", 24)
	_depart.name = "DepartNow"
	_depart.pressed.connect(depart_now)
	buttons.add_child(_depart)
	var back := Cartoleria.button("ALBUM_CLOSE", 24)
	back.name = "Close"
	back.pressed.connect(close)
	buttons.add_child(back)


func _rule_row(index: int) -> Control:
	var row := HBoxContainer.new()
	row.name = "Rule%d" % index
	row.add_theme_constant_override("separation", 10)
	var words := Cartoleria.ink_label(20)
	words.text = RULE_KEYS[index]
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(words)
	var less := Cartoleria.button("◀", 20)
	less.name = "Less"
	less.pressed.connect(shift.bind(RULES[index], -1))
	row.add_child(less)
	var value := Cartoleria.ink_label(22, Cartoleria.STAMP_RED)
	value.name = "Value"
	value.custom_minimum_size = Vector2(110, 0)
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	row.add_child(value)
	_values.append(value)
	var more := Cartoleria.button("▶", 20)
	more.name = "More"
	more.pressed.connect(shift.bind(RULES[index], 1))
	row.add_child(more)
	return row
