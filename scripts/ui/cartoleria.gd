class_name Cartoleria
extends RefCounted
## I materiali comuni dell'aspetto Cartoleria (SPEC §10): carta crema, inchiostro scuro,
## rosso dei timbri, e il foglietto un po' in rilievo con la sua ombra.

const PAPER := Color(0.96, 0.93, 0.85)
const INK := Color(0.2, 0.17, 0.14)
const STAMP_RED := Color(0.75, 0.12, 0.1)


## Un foglietto di carta crema con l'ombra; `margin` è lo spazio dal bordo allo scritto.
static func paper(margin: Vector2) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = PAPER
	style.content_margin_left = margin.x
	style.content_margin_right = margin.x
	style.content_margin_top = margin.y
	style.content_margin_bottom = margin.y
	style.shadow_color = Color(0, 0, 0, 0.35)
	style.shadow_size = 3
	style.shadow_offset = Vector2(2, 3)
	return style


## Una scritta a mano in inchiostro.
static func ink_label(font_size: int, color := INK) -> Label:
	var label := Label.new()
	label.add_theme_color_override("font_color", color)
	label.add_theme_font_size_override("font_size", font_size)
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return label
