class_name PocketsHud
extends Control
## Le tasche in basso nell'HUD (SPEC §3.3, §10, Cartoleria): un sacchetto di carta per posto,
## con dentro la bustina quando è pieno. A tasche piene compare un foglietto con un timbro
## rosso che dice di tornare al tuo negozio (§3.4): la scritta dice la stessa cosa del colore.
## Legge lo stato dal Run in corso; senza un Run è nascosto.

const PAPER := Color(0.96, 0.93, 0.85)
const KRAFT := Color(0.78, 0.64, 0.45)
const INK := Color(0.2, 0.17, 0.14)
const STAMP_RED := Color(0.75, 0.12, 0.1)
const SLOT_SIZE := Vector2(44, 56)

var _slots: HBoxContainer
var _full_note: PanelContainer
var _shown_filled := -1
var _shown_slots := -1


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	show_pockets(0, 0)


func _process(_delta: float) -> void:
	var run: Run = Game.run
	if run == null:
		show_pockets(0, 0)
	else:
		show_pockets(run.pockets.size(), run.pocket_slots)


## Disegna `filled` bustine in `slots` posti; con 0 posti le tasche sono nascoste.
func show_pockets(filled: int, slots: int) -> void:
	if filled == _shown_filled and slots == _shown_slots:
		return
	_shown_filled = filled
	_shown_slots = slots
	for child in _slots.get_children():
		_slots.remove_child(child)
		child.queue_free()
	for i in slots:
		_slots.add_child(_slot(i < filled))
	_slots.visible = slots > 0
	_full_note.visible = slots > 0 and filled >= slots
	_place.call_deferred()


## Quante bustine si vedono in tasca.
func shown_filled() -> int:
	return maxi(_shown_filled, 0) if _slots.visible else 0


## Se si vede l'avviso delle tasche piene.
func shows_full() -> bool:
	return _full_note.visible


func _build() -> void:
	_slots = HBoxContainer.new()
	_slots.name = "Slots"
	_slots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_slots.add_theme_constant_override("separation", 8)
	add_child(_slots)

	_full_note = PanelContainer.new()
	_full_note.name = "FullNote"
	_full_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_full_note.rotation_degrees = 2.0
	var paper := StyleBoxFlat.new()
	paper.bg_color = PAPER
	paper.border_color = STAMP_RED
	paper.set_border_width_all(2)
	paper.set_content_margin_all(6)
	paper.content_margin_left = 10
	paper.content_margin_right = 10
	paper.shadow_color = Color(0, 0, 0, 0.35)
	paper.shadow_size = 3
	paper.shadow_offset = Vector2(2, 3)
	_full_note.add_theme_stylebox_override("panel", paper)
	var text := Label.new()
	text.name = "Text"
	text.text = "POCKETS_FULL"
	text.add_theme_color_override("font_color", STAMP_RED)
	text.add_theme_font_size_override("font_size", 20)
	_full_note.add_child(text)
	add_child(_full_note)


func _slot(filled: bool) -> Control:
	var bag := Panel.new()
	bag.custom_minimum_size = SLOT_SIZE
	bag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = KRAFT if filled else Color(KRAFT, 0.45)
	style.border_color = INK
	style.set_border_width_all(2)
	style.corner_radius_bottom_left = 4
	style.corner_radius_bottom_right = 4
	bag.add_theme_stylebox_override("panel", style)
	if filled:
		# La bustina che spunta dal sacchetto.
		var pack := ColorRect.new()
		pack.name = "Pack"
		pack.color = Color(0.25, 0.45, 0.85)
		pack.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pack.size = Vector2(SLOT_SIZE.x - 16, SLOT_SIZE.y - 14)
		pack.position = Vector2(8, -6)
		pack.rotation_degrees = -4.0
		bag.add_child(pack)
	return bag


## In basso al centro, con l'avviso appena sopra.
func _place() -> void:
	_slots.reset_size()
	_slots.position = Vector2((size.x - _slots.size.x) / 2.0, size.y - _slots.size.y - 24.0)
	_full_note.reset_size()
	_full_note.pivot_offset = _full_note.size / 2.0
	_full_note.position = Vector2((size.x - _full_note.size.x) / 2.0, _slots.position.y - _full_note.size.y - 14.0)
