class_name SettingsSheet
extends Control
## Le impostazioni nello stile Cartoleria (SPEC §10.2): un foglio grande al centro con le
## schede Generale, Audio, Video, Controlli e Accessibilità come post-it in cima. Ogni voce
## cambia subito e resta (`Settings`), comune alle 3 partite. Si apre dal menu principale e
## da quello di pausa; Esc o "Indietro" la chiudono.
## I tasti dei comandi stanno sotto le voci di Controlli (`KeyBindingsList`). Una scheda lunga scorre.

signal closed

const SHEET_SIZE := Vector2(820, 540)
## Quanto resta fuori dal foglio (bordi e linguette), e sotto quanto non si accorcia più.
const SHEET_ROOM := Vector2(60, 90)
const SHEET_LEAST := Vector2(640, 340)
## I nomi delle lingue si scrivono sempre nella loro lingua.
const LANGUAGE_NAMES := {
	"it": "Italiano", "en": "English", "es": "Español", "fr": "Français", "de": "Deutsch",
	"pt_BR": "Português (Brasil)",
}
const QUALITY_KEYS: Array[String] = ["QUALITY_LOW", "QUALITY_MEDIUM", "QUALITY_HIGH"]
const SHADOW_KEYS: Array[String] = ["SHADOWS_OFF", "SHADOWS_REDUCED", "SHADOWS_FULL"]

var _sheet: PanelContainer
var _tabs: HBoxContainer
var _rows: GridContainer
var _scroll: ScrollContainer
## I tasti dei comandi, in fondo alla scheda Controlli.
var key_list: KeyBindingsList
var _back: Button
var _tab := "general"


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false


func open(tab := "general") -> void:
	visible = true
	show_tab(tab)
	await get_tree().process_frame
	if is_inside_tree():
		Cartoleria.drop_in([_sheet] + _tabs.get_children())


func close() -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	closed.emit()


## La scheda che si vede.
func current_tab() -> String:
	return _tab


## Mostra le voci della scheda `tab`.
func show_tab(tab: String) -> void:
	_tab = tab
	for child in _rows.get_children():
		_rows.remove_child(child)
		child.queue_free()
	for key in GameSettings.keys_in(tab):
		var label := Cartoleria.ink_label(22)
		label.text = "SETTING_" + key.to_upper()
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.custom_minimum_size = Vector2(380, 0)
		_rows.add_child(label)
		var control := _control_for(key)
		control.name = key
		_rows.add_child(control)
	key_list.visible = tab == "controls"
	_scroll.scroll_vertical = 0
	if tab == "accessibility":
		# "Mai solo colore" è una regola fissa, non un'opzione (§10.2): la si dice qui.
		var note := Cartoleria.ink_label(18, Cartoleria.FADED_INK)
		note.text = "ACCESSIBILITY_COLOR_NOTE"
		note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		note.custom_minimum_size = Vector2(300, 0)
		_rows.add_child(Control.new())
		_rows.add_child(note)
	for tab_button: Button in _tabs.get_children():
		var on := tab_button.name == tab
		tab_button.add_theme_stylebox_override("normal", _post_it(on))
		tab_button.add_theme_stylebox_override("hover", _post_it(on, true))
		tab_button.add_theme_stylebox_override("focus", _post_it(on, true))
		tab_button.add_theme_stylebox_override("pressed", _post_it(on, true))


## Cambiata la lingua, le voci si riscrivono: scelte e numeri non si traducono da soli.
func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_rewrite_tab.call_deferred()


func _rewrite_tab() -> void:
	var focused := get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	var key := focused.name if focused != null and focused.get_parent() == _rows else &""
	var scrolled := _scroll.scroll_vertical
	show_tab(_tab)
	if key != &"" and control(key) != null:
		control(key).grab_focus()
	# La lunghezza delle righe nuove si sa solo dopo l'impaginazione.
	if not is_inside_tree():
		return
	await get_tree().process_frame
	_scroll.scroll_vertical = scrolled


## Il controllo della voce `key` nella scheda aperta; null se non c'è.
func control(key: String) -> Control:
	return _rows.get_node_or_null(key) as Control


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		close()
		get_viewport().set_input_as_handled()


func _control_for(key: String) -> Control:
	var field: Dictionary = GameSettings.FIELDS[key]
	var value: Variant = Settings.get_value(key)
	if field.default is bool:
		var box := CheckBox.new()
		box.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		box.button_pressed = value
		box.toggled.connect(func(on: bool) -> void: Settings.set_value(key, on))
		return box
	if field.has("choices"):
		var pick := OptionButton.new()
		pick.add_theme_font_override("font", Cartoleria.hand_font())
		var choices: Array = Array(field.choices)
		for i in choices.size():
			pick.add_item(_choice_text(key, choices[i]), i)
			if choices[i] == value:
				pick.select(i)
		pick.item_selected.connect(func(i: int) -> void: Settings.set_value(key, choices[i]))
		return pick
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	var slider := HSlider.new()
	slider.name = "Slider"
	slider.min_value = field.min
	slider.max_value = field.max
	slider.step = field.step
	slider.value = value
	slider.custom_minimum_size = Vector2(220, 28)
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(slider)
	var shown := Cartoleria.ink_label(20)
	shown.name = "Value"
	shown.custom_minimum_size = Vector2(70, 0)
	shown.text = value_text(key, value)
	row.add_child(shown)
	slider.value_changed.connect(func(v: float) -> void:
		Settings.set_value(key, v)
		shown.text = value_text(key, Settings.get_value(key)))
	return row


## Come si legge il valore di una voce a numero: "80%", "75°", "×1,25".
static func value_text(key: String, value: Variant) -> String:
	match key:
		"fov":
			return "%d°" % value
		"mouse_sensitivity":
			return "×" + NumberText.decimal("%.2f" % value)
	return NumberText.percent(str(roundi(float(value) * 100.0)))


func _choice_text(key: String, choice: Variant) -> String:
	match key:
		"language":
			return LANGUAGE_NAMES.get(choice, choice)
		"max_fps":
			return tr("FPS_UNLIMITED") if choice == 0 else str(choice)
		"quality":
			return tr(QUALITY_KEYS[choice])
		"shadows":
			return tr(SHADOW_KEYS[choice])
		"burst_stop":
			return tr(CardSetData.RARITY_KEYS[choice])
		"resolution":
			return (choice as String).replace("x", " × ")
	return str(choice)


func _build() -> void:
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.45)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", -6)
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(column)

	_tabs = HBoxContainer.new()
	_tabs.name = "Tabs"
	_tabs.add_theme_constant_override("separation", 6)
	_tabs.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(_tabs)
	for tab in GameSettings.TABS:
		var b := Cartoleria.button("TAB_" + tab.to_upper(), 22)
		b.name = tab
		b.alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.pressed.connect(show_tab.bind(tab))
		_tabs.add_child(b)

	_sheet = Cartoleria.sheet(Vector2(40, 22), Cartoleria.PAPER, -0.8, false)
	_sheet.name = "Sheet"
	_sheet.custom_minimum_size = SHEET_SIZE
	column.add_child(_sheet)
	var inside := VBoxContainer.new()
	inside.add_theme_constant_override("separation", 12)
	inside.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sheet.add_child(inside)
	var title := Cartoleria.ink_label(38)
	title.text = "MENU_SETTINGS"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	# "Indietro" sta accanto al titolo: alle voci resta più posto.
	var head := HBoxContainer.new()
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	inside.add_child(head)
	head.add_child(title)
	_rows = GridContainer.new()
	_rows.name = "Rows"
	_rows.columns = 2
	_rows.add_theme_constant_override("h_separation", 16)
	_rows.add_theme_constant_override("v_separation", 14)
	_scroll = ScrollContainer.new()
	_scroll.name = "Scroll"
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.follow_focus = true
	inside.add_child(_scroll)
	var page := VBoxContainer.new()
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	page.add_theme_constant_override("separation", 22)
	page.mouse_filter = Control.MOUSE_FILTER_PASS
	_scroll.add_child(page)
	page.add_child(_rows)
	key_list = KeyBindingsList.new()
	key_list.name = "Keys"
	key_list.visible = false
	page.add_child(key_list)
	_back = Cartoleria.button("SETTINGS_BACK", 26)
	_back.name = "Back"
	_back.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_back.pressed.connect(close)
	head.add_child(_back)
	resized.connect(_size_sheet)
	_size_sheet()
	UiFit.keep_inside(center, column)


## In una finestra piccola, o con l'interfaccia ingrandita, il foglio si accorcia e la scheda scorre: il
## testo resta grande quanto si è chiesto.
func _size_sheet() -> void:
	if size.x > 0.0:
		_sheet.custom_minimum_size = SHEET_SIZE.min(size - SHEET_ROOM).max(SHEET_LEAST)


## La linguetta di una scheda: un post-it giallo, più chiaro e più alto se è quella aperta.
func _post_it(on: bool, hover := false) -> StyleBoxFlat:
	var style := Cartoleria.paper(Vector2(18, 6), Cartoleria.POST_IT if on else Cartoleria.POST_IT.darkened(0.12))
	style.content_margin_bottom = 14 if on else 6
	if hover:
		style.border_color = Cartoleria.STAMP_RED
		style.set_border_width_all(2)
	return style
