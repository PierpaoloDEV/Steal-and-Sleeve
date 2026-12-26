class_name ConfirmNote
extends Control
## Una domanda sì/no su un foglietto al centro dello schermo (SPEC §10, Cartoleria), come
## "Apri il negozio e inizia la giornata?" quando giri il Cartello (§2). Mentre è aperta il
## mouse è libero per cliccare; si risponde anche coi tasti: interazione o Invio per sì,
## Esc per no. Chi la apre blocca il giocatore e lo sblocca alla risposta.

## La risposta: true per sì. Dopo, il foglietto è già chiuso.
signal answered(yes: bool)

var _question: Label
var _yes: Button
var _no: Button
var _mouse_before := Input.MOUSE_MODE_VISIBLE


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_build()
	visible = false


## Fa la domanda con la chiave di traduzione `key`; `yes_key` e `no_key` sono le due risposte.
func ask(key: String, yes_key := "CONFIRM_YES", no_key := "CONFIRM_NO") -> void:
	_question.text = key
	_yes.text = yes_key
	_no.text = no_key
	visible = true
	Audio.paper.sheet()
	_mouse_before = Input.mouse_mode
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_yes.grab_focus.call_deferred()


## Risponde come se avesse cliccato: true per sì.
func answer(yes: bool) -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	answered.emit(yes)


## La domanda che si legge; vuota se il foglietto è chiuso.
func shown_text() -> String:
	return tr(_question.text) if visible else ""


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("interact"):
		answer(true)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("ui_cancel"):
		answer(false)
		get_viewport().set_input_as_handled()


func _build() -> void:
	var shade := ColorRect.new()
	shade.name = "Shade"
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
	note.rotation_degrees = -1.5
	note.resized.connect(func() -> void: note.pivot_offset = note.size / 2.0)
	Cartoleria.tape(note)
	note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(28, 20)))
	center.add_child(note)
	UiFit.keep_inside(center, note)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 18)
	note.add_child(column)
	_question = Cartoleria.ink_label(28)
	_question.name = "Question"
	_question.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	# Le domande lunghe ("La giornata di oggi ricomincerà da capo…") vanno a capo.
	_question.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_question.custom_minimum_size = Vector2(460, 0)
	column.add_child(_question)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 24)
	column.add_child(row)
	_yes = _button("CONFIRM_YES", Cartoleria.STAMP_RED)
	_yes.name = "Yes"
	_yes.pressed.connect(answer.bind(true))
	row.add_child(_yes)
	_no = _button("CONFIRM_NO", Cartoleria.INK)
	_no.name = "No"
	_no.pressed.connect(answer.bind(false))
	row.add_child(_no)


func _button(key: String, color: Color) -> Button:
	var button := Button.new()
	button.text = key
	button.add_theme_font_override("font", Cartoleria.hand_font())
	button.add_theme_font_size_override("font_size", 24)
	button.add_theme_color_override("font_color", color)
	button.add_theme_color_override("font_hover_color", color)
	button.add_theme_color_override("font_focus_color", color)
	var paper := Cartoleria.paper(Vector2(16, 6))
	paper.border_color = color
	paper.set_border_width_all(2)
	paper.shadow_size = 0
	for state in ["normal", "hover", "pressed", "focus"]:
		button.add_theme_stylebox_override(state, paper)
	return button
