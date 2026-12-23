class_name PolaroidPrint
extends Control
## Una Polaroid sull'interfaccia (SPEC §2.3): il foglio bianco, l'immagine e la scritta a penna col
## giorno. La usano la Bacheca in primo piano e i titoli di coda. Finché l'immagine non è sviluppata
## resta grigia.

## Altezza del foglio sulla sua larghezza, e i bordi in parti della larghezza.
const RATIO := 1.2
const EDGE := 0.06
const PAPER := Color(0.97, 0.96, 0.93)
const BLANK := Color(0.33, 0.35, 0.33)
const PEN := Color(0.13, 0.16, 0.32)
## La scritta più lunga sta su due righe.
const CAPTION_SIZE := 0.066

var photo: Polaroid

var _studio: PolaroidStudio
var _image: TextureRect


## La stampa di `p_photo` larga `width`; l'immagine viene da `studio`.
static func of(p_photo: Polaroid, studio: PolaroidStudio, width: float) -> PolaroidPrint:
	var out := PolaroidPrint.new()
	out.photo = p_photo
	out._studio = studio
	out._build(width)
	return out


## La scritta sul bordo.
func caption() -> String:
	return (get_node("Caption") as Label).text


func _process(_delta: float) -> void:
	if _image.texture == null and _studio != null:
		_image.texture = _studio.texture(photo)


func _build(width: float) -> void:
	custom_minimum_size = Vector2(width, width * RATIO)
	size = custom_minimum_size
	pivot_offset = size / 2.0
	mouse_filter = Control.MOUSE_FILTER_STOP
	var sheet := Panel.new()
	sheet.name = "Sheet"
	sheet.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2.ZERO, PAPER))
	sheet.size = size
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(sheet)
	var side := width * (1.0 - 2.0 * EDGE)
	var film := ColorRect.new()
	film.name = "Film"
	film.color = BLANK
	film.position = Vector2.ONE * width * EDGE
	film.size = Vector2(side, side)
	film.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(film)
	_image = TextureRect.new()
	_image.name = "Image"
	_image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_image.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_image.size = film.size
	_image.mouse_filter = Control.MOUSE_FILTER_IGNORE
	film.add_child(_image)
	var words := Cartoleria.ink_label(maxi(8, roundi(width * CAPTION_SIZE)), PEN)
	words.name = "Caption"
	words.text = photo.caption()
	words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	words.add_theme_constant_override("line_spacing", -roundi(width * 0.012))
	words.position = Vector2(width * EDGE, width * EDGE + side)
	words.size = Vector2(side, size.y - words.position.y)
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(words)
