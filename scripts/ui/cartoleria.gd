class_name Cartoleria
extends RefCounted
## I materiali comuni dell'aspetto Cartoleria (SPEC §10): carta crema, post-it gialli, schede
## bianche, nastro adesivo, inchiostro scuro scritto a mano e rosso dei timbri; i fogli che
## cadono storti e si raddrizzano, i numeri riscritti con un tremolio e le scritte che salgono.
## Prototipo: branch `prototype/ui-style`.

const PAPER := Color(0.96, 0.93, 0.85)
const POST_IT := Color(1.0, 0.9, 0.5)
const CARD := Color(1.0, 0.99, 0.96)
const KRAFT := Color(0.91, 0.86, 0.74)
const TAPE := Color(1.0, 0.97, 0.75, 0.6)
## Il piano di legno su cui stanno i fogli del menu.
const DESK := Color(0.42, 0.29, 0.2)
const INK := Color(0.2, 0.17, 0.14)
const FADED_INK := Color(0.2, 0.17, 0.14, 0.5)
const STAMP_RED := Color(0.75, 0.12, 0.1)
const GAIN_GREEN := Color(0.18, 0.54, 0.24)
## Le righe azzurre e il margine rosso del quaderno.
const RULE_BLUE := Color(0.45, 0.6, 0.85, 0.35)
const MARGIN_RED := Color(0.85, 0.3, 0.3, 0.45)

## I caratteri a mano già presenti sul sistema, in ordine di preferenza. Quelli veri, con
## licenza libera e tutte le lettere delle 6 lingue, arrivano col ticket delle lingue (§11):
## basterà cambiarli qui.
const HAND_FONTS: PackedStringArray = ["Segoe Print", "Comic Sans MS", "Chalkboard SE", "Noteworthy",
		"Comic Neue", "sans-serif"]

static var _hand: Font
static var _theme: Theme


## Il carattere scritto a mano.
static func hand_font() -> Font:
	if _hand == null:
		var font := SystemFont.new()
		font.font_names = HAND_FONTS
		font.font_weight = 700
		_hand = font
	return _hand


## Un foglietto di carta (crema, se non si dice altro) con l'ombra; `margin` è lo spazio dal
## bordo allo scritto.
static func paper(margin: Vector2, color := PAPER) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.content_margin_left = margin.x
	style.content_margin_right = margin.x
	style.content_margin_top = margin.y
	style.content_margin_bottom = margin.y
	style.shadow_color = Color(0, 0, 0, 0.35)
	style.shadow_size = 3
	style.shadow_offset = Vector2(2, 3)
	return style


## Un foglio già pronto: un PanelContainer di carta `color`, storto di `tilt` gradi, con una
## striscia di nastro adesivo in cima se `taped`.
static func sheet(margin: Vector2, color := PAPER, tilt := 0.0, taped := true) -> PanelContainer:
	var note := PanelContainer.new()
	note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	note.add_theme_stylebox_override("panel", paper(margin, color))
	note.rotation_degrees = tilt
	note.resized.connect(func() -> void: note.pivot_offset = note.size / 2.0)
	if taped:
		tape(note)
	return note


## Attacca una striscia di nastro adesivo in cima a `control`, un po' storta.
static func tape(control: Control) -> void:
	control.draw.connect(func() -> void:
		var strip := Vector2(minf(72.0, control.size.x * 0.4), 20.0)
		var center := Vector2(control.size.x / 2.0, 0.0)
		control.draw_set_transform(center, deg_to_rad(-4.0))
		control.draw_rect(Rect2(-strip / 2.0, strip), TAPE)
		control.draw_set_transform(Vector2.ZERO))


## Una scritta a mano in inchiostro.
static func ink_label(font_size: int, color := INK) -> Label:
	var label := Label.new()
	label.add_theme_font_override("font", hand_font())
	label.add_theme_color_override("font_color", color)
	label.add_theme_font_size_override("font_size", font_size)
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label


## Il tema delle schermate di carta (menu, pausa, impostazioni): scritto a mano in inchiostro;
## la voce sotto il mouse o il tasto è cerchiata in rosso, come a penna.
static func theme() -> Theme:
	if _theme != null:
		return _theme
	var t := Theme.new()
	t.default_font = hand_font()
	t.default_font_size = 24
	for type in ["Label", "Button", "CheckBox", "OptionButton", "PopupMenu"]:
		t.set_color("font_color", type, INK)
	for type in ["Button", "CheckBox", "OptionButton"]:
		for state in ["font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
			t.set_color(state, type, INK)
		t.set_color("font_disabled_color", type, FADED_INK)
	var plain := _box(Color(0, 0, 0, 0), Color(0, 0, 0, 0))
	var circled := _box(Color(0, 0, 0, 0), STAMP_RED)
	for type in ["Button", "CheckBox", "OptionButton"]:
		t.set_stylebox("normal", type, plain)
		t.set_stylebox("disabled", type, plain)
		t.set_stylebox("hover", type, circled)
		t.set_stylebox("pressed", type, circled)
		t.set_stylebox("hover_pressed", type, circled)
		t.set_stylebox("focus", type, circled)
	var popup := paper(Vector2(10, 8), CARD)
	popup.border_color = INK
	popup.set_border_width_all(2)
	t.set_stylebox("panel", "PopupMenu", popup)
	t.set_stylebox("hover", "PopupMenu", _box(Color(POST_IT, 0.8), Color(0, 0, 0, 0)))
	t.set_color("font_hover_color", "PopupMenu", INK)
	# Le barre dei volumi: una riga a penna con un pallino rosso.
	var groove := StyleBoxLine.new()
	groove.color = INK
	groove.thickness = 3
	t.set_stylebox("slider", "HSlider", groove)
	var filled := StyleBoxLine.new()
	filled.color = STAMP_RED
	filled.thickness = 3
	t.set_stylebox("grabber_area", "HSlider", filled)
	t.set_stylebox("grabber_area_highlight", "HSlider", filled)
	t.set_icon("grabber", "HSlider", _dot(9, STAMP_RED))
	t.set_icon("grabber_highlight", "HSlider", _dot(11, STAMP_RED))
	t.set_icon("checked", "CheckBox", _check_box(true))
	t.set_icon("unchecked", "CheckBox", _check_box(false))
	t.set_color("font_color", "TabBar", FADED_INK)
	_theme = t
	return t


## Fa cadere i pezzi `pieces` uno dopo l'altro, un po' storti, finché si raddrizzano al loro
## posto (§10). Da chiamare quando sono già al loro posto.
static func drop_in(pieces: Array, step := 0.07) -> void:
	var delay := 0.0
	for piece: Control in pieces:
		if not is_instance_valid(piece):
			continue
		var at := piece.position
		var tilt := piece.rotation_degrees
		piece.pivot_offset = piece.size / 2.0
		piece.position = at + Vector2(0, -40)
		piece.rotation_degrees = tilt + 8.0
		piece.modulate.a = 0.0
		var tween := piece.create_tween().set_parallel()
		tween.tween_property(piece, "modulate:a", 1.0, 0.12).set_delay(delay)
		tween.tween_property(piece, "position", at, 0.35).set_delay(delay) \
				.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tween.tween_property(piece, "rotation_degrees", tilt, 0.4).set_delay(delay) \
				.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		delay += step


## Riscrive `label` con il testo nuovo e un piccolo tremolio, come cancellato e riscritto.
static func rewrite(label: Label, text: String) -> void:
	label.text = text
	label.pivot_offset = label.size / 2.0
	var tween := label.create_tween()
	tween.tween_property(label, "rotation_degrees", 4.0, 0.05)
	tween.tween_property(label, "rotation_degrees", -4.0, 0.08)
	tween.tween_property(label, "rotation_degrees", 0.0, 0.08)


## Una scritta a mano che sale accanto a `beside` e sparisce: "+350 €" in verde se `good`,
## altrimenti in rosso. Il segno davanti dice la stessa cosa del colore (§10.2).
static func float_text(beside: Control, text: String, good: bool) -> Label:
	var label := ink_label(24, GAIN_GREEN if good else STAMP_RED)
	label.name = "Floater"
	label.text = text
	label.rotation_degrees = -6.0
	label.z_index = 10
	beside.add_child(label)
	label.position = Vector2(beside.size.x + 8.0, -6.0)
	var tween := label.create_tween().set_parallel()
	tween.tween_property(label, "position:y", label.position.y - 50.0, 1.0) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(label, "modulate:a", 0.0, 0.4).set_delay(0.8)
	tween.chain().tween_callback(label.queue_free)
	return label


## Un bottone scritto a mano, con la chiave di traduzione `key`.
static func button(key: String, font_size := 26) -> Button:
	var b := Button.new()
	b.text = key
	b.flat = false
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_override("font", hand_font())
	b.add_theme_font_size_override("font_size", font_size)
	b.focus_mode = Control.FOCUS_ALL
	return b


static func _box(bg: Color, border: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = bg
	style.border_color = border
	style.set_border_width_all(2 if border.a > 0.0 else 0)
	style.set_corner_radius_all(22)
	style.content_margin_left = 14
	style.content_margin_right = 14
	style.content_margin_top = 4
	style.content_margin_bottom = 4
	return style


static func _dot(radius: int, color: Color) -> ImageTexture:
	var side := radius * 2 + 2
	var image := Image.create_empty(side, side, false, Image.FORMAT_RGBA8)
	var center := Vector2(side, side) / 2.0
	for y in side:
		for x in side:
			var d := Vector2(x + 0.5, y + 0.5).distance_to(center)
			image.set_pixel(x, y, Color(color, clampf(radius + 0.5 - d, 0.0, 1.0)))
	return ImageTexture.create_from_image(image)


## La casella delle opzioni sì/no: un quadratino a penna, con la croce rossa se è attiva.
static func _check_box(checked: bool) -> ImageTexture:
	var side := 24
	var image := Image.create_empty(side, side, false, Image.FORMAT_RGBA8)
	for i in side:
		for w in 2:
			image.set_pixel(i, w, INK)
			image.set_pixel(i, side - 1 - w, INK)
			image.set_pixel(w, i, INK)
			image.set_pixel(side - 1 - w, i, INK)
	if checked:
		for i in range(5, side - 5):
			for w in 3:
				var j := clampi(i + w - 1, 0, side - 1)
				image.set_pixel(i, j, STAMP_RED)
				image.set_pixel(side - 1 - i, j, STAMP_RED)
	return ImageTexture.create_from_image(image)
