class_name FittedSign
extends Label3D
## Una scritta su un cartello o una targa che non esce mai dal bordo (SPEC §11): se nella lingua
## in uso è più larga di `max_width` metri si rimpicciolisce quanto basta. Se va a capo conta anche
## `max_height`.

## Quanto spazio c'è, in metri.
@export var max_width := 1.0
## Per le scritte su più righe; 0 se l'altezza non conta.
@export var max_height := 0.0

## La dimensione scelta nella scena, quella di quando la scritta ci sta.
var _full_size := 0


func _ready() -> void:
	fit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		fit()


## Cambia la scritta (anche una chiave di traduzione) e la fa stare nel cartello.
func show_text(value: String) -> void:
	text = value
	fit()


func fit() -> void:
	if _full_size == 0:
		_full_size = font_size
	font_size = _full_size
	while font_size > 8 and not fits():
		font_size -= 1


func fits() -> bool:
	var written := written_size()
	return written.x <= max_width and (max_height == 0.0 or written.y <= max_height)


## Quanto è grande la scritta adesso, in metri.
func written_size() -> Vector2:
	var used := font if font != null else ThemeDB.fallback_font
	var line_width := width if autowrap_mode != TextServer.AUTOWRAP_OFF else -1.0
	return used.get_multiline_string_size(atr(text), HORIZONTAL_ALIGNMENT_LEFT, line_width, font_size) * pixel_size
