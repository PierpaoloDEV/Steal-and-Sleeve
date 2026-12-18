class_name InteractionPrompt
extends Control
## Il mirino e, sotto, il foglietto col prompt dell'oggetto mirato (SPEC §10, Cartoleria):
## un pezzetto di carta crema un po' storto, il tasto in un quadratino e il verbo scritto
## accanto. Sotto il verbo, la barra delle azioni da tenere premute (il furto, §3.5 B).
## Segue i segnali `focus_changed` e `hold_changed` del giocatore.

const PAPER := Color(0.96, 0.93, 0.85)
const INK := Color(0.2, 0.17, 0.14)
const TILT_DEGREES := -2.5

var _note: PanelContainer
var _key: Label
var _verb: Label
var _bar: ProgressBar


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_crosshair()
	_build_note()
	show_for(null)


## Mostra il prompt di `interactable`, o lo nasconde se è null.
func show_for(interactable: Interactable) -> void:
	show_progress(0.0)
	if interactable == null:
		_note.visible = false
		return
	_key.text = interactable.key_label()
	_verb.text = interactable.verb()
	_note.visible = true
	_place_note.call_deferred()


## Riempie la barra sotto il verbo, da 0 (nascosta) a 1.
func show_progress(fraction: float) -> void:
	_bar.value = fraction
	_bar.visible = fraction > 0.0


## Quello che si legge sul foglietto, "[E] Interagisci"; vuoto se è nascosto.
func shown_text() -> String:
	return "[%s] %s" % [_key.text, _verb.text] if _note.visible else ""


## Quanto è piena la barra, 0 se è nascosta.
func shown_progress() -> float:
	return _bar.value if _bar.visible and _note.visible else 0.0


func _build_crosshair() -> void:
	var dot := ColorRect.new()
	dot.name = "Crosshair"
	dot.color = Color(1, 1, 1, 0.85)
	dot.size = Vector2(4, 4)
	dot.set_anchors_preset(Control.PRESET_CENTER)
	dot.position = -dot.size / 2.0
	dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dot)


func _build_note() -> void:
	_note = PanelContainer.new()
	_note.name = "Note"
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.rotation_degrees = TILT_DEGREES
	var paper := StyleBoxFlat.new()
	paper.bg_color = PAPER
	paper.set_content_margin_all(8)
	paper.content_margin_left = 12
	paper.content_margin_right = 14
	paper.shadow_color = Color(0, 0, 0, 0.35)
	paper.shadow_size = 3
	paper.shadow_offset = Vector2(2, 3)
	_note.add_theme_stylebox_override("panel", paper)
	add_child(_note)

	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	_note.add_child(column)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	column.add_child(row)

	_bar = ProgressBar.new()
	_bar.name = "HoldBar"
	_bar.max_value = 1.0
	_bar.step = 0.0
	_bar.show_percentage = false
	_bar.custom_minimum_size = Vector2(0, 8)
	_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var track := StyleBoxFlat.new()
	track.bg_color = Color(1, 1, 1, 0.5)
	track.border_color = INK
	track.set_border_width_all(1)
	_bar.add_theme_stylebox_override("background", track)
	var ink := StyleBoxFlat.new()
	ink.bg_color = INK
	_bar.add_theme_stylebox_override("fill", ink)
	column.add_child(_bar)

	var key_box := PanelContainer.new()
	var square := StyleBoxFlat.new()
	square.bg_color = Color(1, 1, 1, 0.6)
	square.border_color = INK
	square.set_border_width_all(2)
	square.set_corner_radius_all(3)
	square.content_margin_left = 7
	square.content_margin_right = 7
	key_box.add_theme_stylebox_override("panel", square)
	row.add_child(key_box)

	_key = _ink_label(20)
	_key.name = "Key"
	key_box.add_child(_key)
	_verb = _ink_label(22)
	_verb.name = "Verb"
	row.add_child(_verb)


func _ink_label(font_size: int) -> Label:
	var label := Label.new()
	label.add_theme_color_override("font_color", INK)
	label.add_theme_font_size_override("font_size", font_size)
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return label


## Centrato sotto il mirino.
func _place_note() -> void:
	_note.reset_size()
	_note.pivot_offset = _note.size / 2.0
	_note.position = size / 2.0 + Vector2(-_note.size.x / 2.0, 28.0)
