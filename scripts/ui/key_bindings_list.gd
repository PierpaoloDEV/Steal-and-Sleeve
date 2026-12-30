class_name KeyBindingsList
extends VBoxContainer
## L'elenco dei comandi nella scheda Controlli (SPEC §10.1): ogni comando col suo tasto in un
## quadratino. Cliccandolo aspetta il tasto nuovo ("Premi un tasto…"); Esc lascia tutto com'era,
## tranne per la Pausa, che su Esc ci può stare. Se due comandi che si usano insieme finiscono sullo
## stesso tasto la riga lo dice con ⚠ e il nome dell'altro.

const WARNING := "⚠"

var _rows := {}
## Il comando e il posto che aspettano un tasto; vuoto se nessuno.
var _waiting := ""
var _slot := 0


func _ready() -> void:
	add_theme_constant_override("separation", 6)
	var title := Cartoleria.ink_label(26)
	title.text = "KEYS_TITLE"
	add_child(title)
	for action: String in KeyBindings.ACTIONS:
		add_child(_row(action))
	var reset := Cartoleria.button("KEYS_RESET", 22)
	reset.name = "Reset"
	reset.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	reset.pressed.connect(func() -> void:
		_waiting = ""
		Settings.reset_keys())
	add_child(reset)
	Settings.changed.connect(func(key: String) -> void:
		if key == Settings.KEYS:
			_refresh())
	visibility_changed.connect(func() -> void:
		if not is_visible_in_tree():
			_stop_waiting())
	_refresh()


## Il pulsante del tasto numero `slot` di `action`.
func key_button(action: String, slot := 0) -> Button:
	return _rows[action].buttons[slot]


## L'avviso sulla riga di `action`; vuoto se il suo tasto è solo suo.
func warning(action: String) -> String:
	return (_rows[action].warning as Label).text


## Se sta aspettando un tasto.
func is_waiting() -> bool:
	return not _waiting.is_empty()


## Aspetta il tasto nuovo per il posto `slot` di `action`.
func wait_for(action: String, slot := 0) -> void:
	_waiting = action
	_slot = slot
	_refresh()


## Prima di chiunque altro: il tasto scelto non deve fare anche il suo mestiere.
func _input(event: InputEvent) -> void:
	if not is_waiting():
		return
	var pressed: bool = (event is InputEventKey and event.pressed and not event.echo) \
			or (event is InputEventMouseButton and event.pressed)
	if not pressed:
		# Finché aspetta, nemmeno i rilasci arrivano ai pulsanti sotto il mouse.
		if event is InputEventKey or event is InputEventMouseButton:
			get_viewport().set_input_as_handled()
		return
	get_viewport().set_input_as_handled()
	if event is InputEventKey and (event as InputEventKey).physical_keycode == KEY_ESCAPE \
			and _waiting != "pause":
		_stop_waiting()
		return
	var input := KeyBindings.encode(event)
	if not KeyBindings.accepts(_waiting, input):
		return
	var action := _waiting
	_waiting = ""
	Settings.rebind(action, _slot, input)


func _stop_waiting() -> void:
	if is_waiting():
		_waiting = ""
		_refresh()


func _row(action: String) -> Control:
	var row := HBoxContainer.new()
	row.name = action
	row.add_theme_constant_override("separation", 10)
	var label := Cartoleria.ink_label(20)
	label.text = "ACTION_" + action.to_upper()
	label.custom_minimum_size = Vector2(270, 0)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(label)
	var buttons: Array[Button] = []
	for slot in KeyBindings.defaults(action).size():
		var b := Cartoleria.button("", 20)
		b.name = "Key%d" % slot
		b.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		b.alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.custom_minimum_size = Vector2(76, 0)
		b.add_theme_stylebox_override("normal", _square(Cartoleria.INK))
		for state in ["hover", "focus", "pressed"]:
			b.add_theme_stylebox_override(state, _square(Cartoleria.STAMP_RED))
		b.pressed.connect(wait_for.bind(action, slot))
		row.add_child(b)
		buttons.append(b)
	var note := Cartoleria.ink_label(17, Cartoleria.STAMP_RED)
	note.name = "Warning"
	note.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(note)
	_rows[action] = {"buttons": buttons, "warning": note}
	return row


func _refresh() -> void:
	for action: String in _rows:
		var clashing: Array[String] = []
		var inputs := Settings.keys().inputs(action)
		for slot in inputs.size():
			var waiting := _waiting == action and _slot == slot
			(_rows[action].buttons[slot] as Button).text = tr("KEYS_PRESS") if waiting \
					else InputKeys.event_label(KeyBindings.decode(inputs[slot]))
			for other in Settings.keys().conflicts(action, slot):
				if not other in clashing:
					clashing.append(other)
		var names := clashing.map(func(other: String) -> String: return tr("ACTION_" + other.to_upper()))
		(_rows[action].warning as Label).text = "" if names.is_empty() \
				else "%s %s" % [WARNING, tr("KEYS_CONFLICT") % ", ".join(names)]


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and not _rows.is_empty():
		_refresh()


static func _square(border: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(1, 1, 1, 0.6)
	style.border_color = border
	style.set_border_width_all(2)
	style.set_corner_radius_all(3)
	style.content_margin_left = 8
	style.content_margin_right = 8
	return style
