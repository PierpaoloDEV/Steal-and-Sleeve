class_name CreditsRoll
extends Control
## I titoli di coda (SPEC §2.1): nomi scritti a mano su strisce di nastro adesivo che scorrono sopra
## la piscina vista dall'alto, in ~60 s; tenendo premuto Spazio vanno più in fretta. Le Polaroid che
## passano di lato arriveranno con la Bacheca (§2.3).

signal finished

const SECONDS := 60.0
const FAST := 6.0
const GAP := 26.0
const TAPE := Color(1.0, 0.97, 0.78, 0.94)
## Le strisce: testo (o chiave di traduzione) e quanto è grande. I nomi non si traducono.
const LINES: Array[Array] = [
	["GAME_TITLE", 54], ["", 40],
	["CREDITS_BY", 24], ["Domenico232", 34], ["PierpaoloDEV", 34], ["", 40],
	["CREDITS_CAST", 24], ["GUEST_CLERK", 30], ["GUEST_WANDERER", 30], ["GUEST_CURIOUS", 30],
	["GUEST_GUARD", 30], ["GUEST_CUSTOMER", 30], ["GUEST_RICH", 30], ["GUEST_INFLUENCER", 30],
	["GUEST_HOODED", 30], ["GUEST_THIEF", 30], ["GUEST_COURIER", 30], ["GUEST_AGENT", 30], ["", 40],
	["CREDITS_MADE_WITH", 24], ["Godot Engine", 30], ["Blender", 30], ["gdUnit4", 30], ["", 40],
	["CREDITS_FONTS", 24], ["Courier Prime", 30], ["Noto Sans Symbols 2", 30], ["", 40],
	["CREDITS_JOKE", 26], ["", 40],
	["CREDITS_THANKS", 40],
]

var _strips: VBoxContainer
var _hint: Label
var _hint_box: PanelContainer
var _t := 0.0
var _fast_once := PressOnce.new("once_skip")


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	_strips = VBoxContainer.new()
	_strips.name = "Strips"
	_strips.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_strips.add_theme_constant_override("separation", int(GAP))
	add_child(_strips)
	for i in LINES.size():
		_strips.add_child(_strip(LINES[i][0], LINES[i][1], i))
	_hint_box = Cartoleria.sheet(Vector2(14, 8), Cartoleria.PAPER, -1.5, false)
	_hint_box.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_hint_box.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_hint_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_hint_box.position += Vector2(-24, -20)
	add_child(_hint_box)
	_hint = Cartoleria.ink_label(18)
	_hint_box.add_child(_hint)
	visible = false
	Settings.changed.connect(func(_key: String) -> void: _write_hint())


## Fa partire i titoli.
func roll() -> void:
	_t = 0.0
	visible = true
	_fast_once.stop()
	_write_hint()
	_place()


func _write_hint() -> void:
	_hint.text = tr("CREDITS_FASTER_ONCE" if _fast_once.enabled() else "CREDITS_FASTER") \
			% InputKeys.label_for("jump")


func _process(delta: float) -> void:
	if visible:
		advance(delta * (FAST if _fast_once.read(&"jump") else 1.0))


## Va avanti di `delta` secondi di titoli (lo chiama anche il test).
func advance(delta: float) -> void:
	_t += delta
	_place()
	if _t >= SECONDS:
		visible = false
		finished.emit()


## Dal bordo di sotto fino a sparire sopra quello di sopra.
func _place() -> void:
	var room := get_viewport_rect().size
	_strips.size = Vector2(room.x, 0)
	_strips.position = Vector2(0, lerpf(room.y, -_strips.get_combined_minimum_size().y, _t / SECONDS))


func _strip(text: String, font_size: int, index: int) -> Control:
	if text == "":
		var gap := Control.new()
		gap.custom_minimum_size.y = font_size
		return gap
	var strip := Cartoleria.sheet(Vector2(30, 5), TAPE, sin(index * 2.4) * 2.2, false)
	strip.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var label := Cartoleria.ink_label(font_size)
	label.text = text
	strip.add_child(label)
	return strip
