extends "res://prototypes/card_direction/main.gd"
## PROTOTIPO, da buttare (#228): tre impaginazioni a inchiostro per le illustrazioni disegnate,
## accanto alla Scrigno (#221). Le cornici sono SVG scritti qui, con le linee un po' tremate.
##   godot --path . res://prototypes/card_creatures/layouts.tscn -- --out=C:/tmp/carte
## V = Vignetta, G = Grande scena, F = Figurina.

const CARDS: Array[int] = [0, 50, 82, 104, 112, 118]
const SCENES: Array[String] = ["porta", "scale", "ascensore"]
## Quale scena mostra ogni carta: ce ne sono solo tre, le altre rarità le riusano.
const PICK: Array[int] = [0, 1, 1, 0, 2, 2]
const LAYOUTS := {"V": "1 · Vignetta", "G": "2 · Grande scena", "F": "3 · Figurina"}
const LINE := "#1c1424"
const PAPER := "#fff6e2"
const WINDOWS := {"V": Rect2(30, 66, 452, 432), "G": Rect2(20, 20, 472, 540), "F": Rect2(104, 20, 388, 536)}
## Larghezza dell'illustrazione nella carta, per porta, scale e ascensore.
const ZOOM := {"V": [690, 640, 512], "G": [760, 680, 520], "F": [640, 600, 476]}
const FOCUS: Array[Vector2] = [Vector2(0.48, 0.5), Vector2(0.4, 0.47), Vector2(0.5, 0.5)]
## Fin dove la creatura può uscire dalla finestra (dalla Rara in su).
const OUT := {"V": Rect2(8, 80, 496, 440), "G": Rect2(6, 6, 500, 580), "F": Rect2(104, 6, 402, 560)}

var _rng := RandomNumberGenerator.new()
var _images := {}


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.trim_prefix("--out=")
	TranslationServer.set_locale("it")
	var erica := FontFile.new()
	erica.load_dynamic_font(ProjectSettings.globalize_path("res://.claude/skills/canvas-design/canvas-fonts/EricaOne-Regular.ttf"))
	_fonts = {"card": load("res://assets/fonts/card.tres"), "big": erica}
	var sheet := _paper(Vector2(3 * 540 + 28, 3 * 800))
	var six := _paper(Vector2(6 * 276 + 20, 3 * 440))
	var tiny := _paper(Vector2(6 * 140 + 20, 3 * 194))
	var y := 0
	for layout: String in LAYOUTS:
		_text(sheet, LAYOUTS[layout], Rect2(28, y * 800 + 6, 1500, 60), 44, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
		_text(six, LAYOUTS[layout], Rect2(20, y * 440 + 4, 900, 44), 30, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
		for i in 6:
			var texture := await _compose(layout, Card.new(CardSets.base_set(), CARDS[i]), i)
			_card_at(six, texture, Vector2(20 + i * 276, y * 440 + 52), 256)
			_card_at(tiny, texture, Vector2(20 + i * 140, y * 194 + 8), 128)
			if i in [0, 2, 5]:
				_card_at(sheet, texture, Vector2(28 + [0, 2, 5].find(i) * 540, y * 800 + 70), 512)
		y += 1
	(await _render(sheet, Vector2i(sheet.size), false)).get_image().save_png(_out.path_join("layout.png"))
	(await _render(six, Vector2i(six.size), false)).get_image().save_png(_out.path_join("layout_rarita.png"))
	(await _render(tiny, Vector2i(tiny.size), false)).get_image().save_png(_out.path_join("layout_piccole.png"))
	print("FATTO ", _out)
	get_tree().quit()


func _picture(file: String) -> Texture2D:
	if not _images.has(file):
		var image := Image.load_from_file(ProjectSettings.globalize_path("res://prototypes/card_creatures/renders/%s.webp" % file))
		image.generate_mipmaps()
		_images[file] = ImageTexture.create_from_image(image)
	return _images[file]


func _compose(layout: String, card: Card, slot: int) -> Texture2D:
	_rng.seed = card.index + 1
	var scene := PICK[slot]
	var rarity := card.rarity()
	var window: Rect2 = WINDOWS[layout]
	var size := Vector2(1, 1200.0 / 1024.0) * float(ZOOM[layout][scene])
	var focus := FOCUS[scene]
	if layout != "V" and scene > 0:
		focus.y += 0.05
	var at := window.get_center() - focus * size
	at = at.clamp(window.end - size, window.position)
	var art := Rect2(at, size)
	var root := Control.new()
	root.size = S
	root.add_child(_cropped(_picture(SCENES[scene] + "_alta_full"), art, window))
	root.add_child(_svg(call("_%s_under" % layout.to_lower(), rarity)))
	# chi sbircia dalla porta resta dentro: in `_cut` le linee nascoste passano sopra l'anta
	if rarity >= CardSetData.Rarity.RARE and scene != 0:
		var out: Rect2 = OUT[layout]
		if scene == 1:
			# sulle scale esce solo la mano: la coda resta dentro
			out.end.x = 360
		root.add_child(_cropped(_picture(SCENES[scene] + "_alta_cut"), art, out))
	root.add_child(_svg(call("_%s_over" % layout.to_lower(), rarity)))
	call("_%s_texts" % layout.to_lower(), root, card)
	var mask := Panel.new()
	var box := StyleBoxFlat.new()
	box.set_corner_radius_all(32)
	box.corner_detail = 10
	mask.add_theme_stylebox_override("panel", box)
	mask.size = S
	mask.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
	mask.add_child(root)
	return await _render(mask, Vector2i(S))


## L'illustrazione, che nella carta occupa `art`, ritagliata al riquadro `window`.
func _cropped(texture: Texture2D, art: Rect2, window: Rect2) -> TextureRect:
	var shown := art.intersection(window)
	var part := AtlasTexture.new()
	var k := texture.get_size() / art.size
	part.atlas = texture
	part.region = Rect2((shown.position - art.position) * k, shown.size * k)
	var rect := TextureRect.new()
	_place(rect, part, shown)
	return rect


# ---------------------------------------------------------------- disegno

func _svg(body: String) -> TextureRect:
	var image := Image.new()
	image.load_svg_from_string("<svg xmlns='http://www.w3.org/2000/svg' width='512' height='716' viewBox='0 0 512 716'>%s</svg>" % body, 2.0)
	image.generate_mipmaps()
	var rect := TextureRect.new()
	_place(rect, ImageTexture.create_from_image(image), Rect2(Vector2.ZERO, S))
	return rect


func _hex(color: Color) -> String:
	return "#" + color.to_html(false)


func _rarity_color(rarity: int) -> Color:
	return CardFace.RARITY_COLORS[rarity]


## Il percorso di un poligono coi lati un po' tremati, come tirati a mano.
func _path(points: Array, shake := 1.3) -> String:
	var out := ""
	for i in points.size():
		var a: Vector2 = points[i]
		var b: Vector2 = points[(i + 1) % points.size()]
		var steps := maxi(1, int(a.distance_to(b) / 45.0))
		for k in steps:
			var p := a.lerp(b, float(k) / steps)
			if k > 0:
				p += Vector2(_rng.randf_range(-shake, shake), _rng.randf_range(-shake, shake))
			out += "%s%.1f %.1f " % ["M" if out.is_empty() else "L", p.x, p.y]
	return out + "Z "


func _shape(points: Array, fill: String, width := 5.0, shake := 1.3) -> String:
	return "<path d='%s' fill='%s' stroke='%s' stroke-width='%.1f' stroke-linejoin='round'/>" % [_path(points, shake), fill, LINE, width]


## Fascia piena con un buco: quello che resta è la cornice.
func _hole(hole: Array, fill: String) -> String:
	return "<path fill-rule='evenodd' d='M0 0L512 0L512 716L0 716Z %s' fill='%s'/>" % [_path(hole, 0.0), fill]


func _rect_points(r: Rect2) -> Array:
	return [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]


func _round(r: Rect2, radius: float) -> Array:
	var out := []
	for c: Array in [[Vector2(r.end.x - radius, r.position.y + radius), -90], [r.end - Vector2.ONE * radius, 0],
			[Vector2(r.position.x + radius, r.end.y - radius), 90], [r.position + Vector2.ONE * radius, 180]]:
		for k in 6:
			out.append(c[0] + Vector2.from_angle(deg_to_rad(c[1] + k * 18.0)) * radius)
	return out


func _dots(area: Rect2, color: String, step: float, grow_up: bool) -> String:
	var out := "<g fill='%s'>" % color
	var row := 0
	var y := area.position.y
	while y < area.end.y:
		var t := (y - area.position.y) / area.size.y
		var r := step * 0.42 * (1.0 - t if grow_up else t)
		var x := area.position.x + (step / 2 if row % 2 else 0.0)
		while x < area.end.x and r > 0.6:
			out += "<circle cx='%.1f' cy='%.1f' r='%.1f'/>" % [x, y, r]
			x += step
		y += step * 0.866
		row += 1
	return out + "</g>"


func _star(at: Vector2, r: float, fill := "#ffd23f", width := 4.0) -> String:
	var points := []
	for i in 10:
		points.append(at + Vector2.from_angle(-PI / 2 + i * PI / 5) * (r if i % 2 == 0 else r * 0.5))
	return _shape(points, fill, width, 0.4)


func _burst(at: Vector2, r: float, spikes: int, fill: String, width := 5.0) -> String:
	var points := []
	for i in spikes * 2:
		var k := r * (_rng.randf_range(0.92, 1.12) if i % 2 == 0 else 0.76)
		points.append(at + Vector2.from_angle(-PI / 2 + i * PI / spikes) * k)
	return _shape(points, fill, width, 0.6)


func _shield(at: Vector2, r: float, fill := "#3f8fe0", width := 5.0) -> String:
	var d := "M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1f L%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1fZ"
	var p := [Vector2(-0.88, -0.72), Vector2(-0.4, -0.66), Vector2(0, -0.98), Vector2(0.4, -0.66), Vector2(0.88, -0.72),
			Vector2(0.88, 0.05), Vector2(0.8, 0.72), Vector2(0, 1.06), Vector2(-0.8, 0.72), Vector2(-0.88, 0.05)]
	var values := []
	for v: Vector2 in p:
		values.append_array([at.x + v.x * r, at.y + v.y * r])
	var shape := d % values
	var shine := "M%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f Z" % [at.x - r * 0.68, at.y - r * 0.5, at.x - r * 0.3, at.y - r * 0.52, at.x - r * 0.52, at.y + r * 0.42, at.x - r * 0.68, at.y + r * 0.15]
	return "<path d='%s' fill='%s' stroke='%s' stroke-width='%.1f' stroke-linejoin='round'/><path d='%s' fill='#ffffff' fill-opacity='0.35'/>" % [shape, fill, LINE, width, shine]


func _stars_row(rarity: int, center: Vector2, r: float, gap: float) -> String:
	var out := ""
	for i in rarity + 1:
		out += _star(center + Vector2((i - rarity / 2.0) * gap, 0), r)
	return out


func _edge(width := 14.0) -> String:
	return "<path d='%s' fill='none' stroke='%s' stroke-width='%.1f'/>" % [_path(_round(Rect2(1, 1, 510, 714), 31), 0.0), LINE, width]


func _facts(root: Control, card: Card, title: Rect2, title_size: int, title_color: Color, number: Rect2, number_color: Color, with_set := true) -> void:
	_text(root, tr(card.card_set.title_key(card.info().title)), title, title_size, "card", title_color)
	var code := "%s %d/%d" % [card.card_set.code(), card.index + 1, CardSetData.CARD_COUNT]
	_text(root, "%s · %s" % [card.card_set.display_name(), code] if with_set else code, number, 20, "card", number_color)


func _numbers(root: Control, card: Card, attack: Vector2, defense: Vector2, size: int) -> void:
	var stats := card.printed_stats()
	_text(root, str(stats.x), Rect2(attack - Vector2(48, 40), Vector2(96, 80)), size, "card", Color.WHITE, 14)
	_text(root, str(stats.y), Rect2(defense - Vector2(44, 44), Vector2(88, 80)), size, "card", Color.WHITE, 14)


# ---------------------------------------------------------------- 1 · Vignetta: pagina di fumetto

const TILT := [Vector2(30, 84), Vector2(482, 66), Vector2(476, 484), Vector2(36, 498)]


func _v_under(rarity: int) -> String:
	var c := _rarity_color(rarity)
	var out := _hole(TILT, _hex(c))
	# il retino sta solo sulle fasce fuori dalla vignetta
	out += _dots(Rect2(0, 500, 512, 216), _hex(c.darkened(0.22)), 15, false)
	out += _dots(Rect2(0, 0, 512, 62), _hex(c.lightened(0.35)), 15, true)
	out += "<path d='%s' fill='none' stroke='%s' stroke-width='20' stroke-linejoin='round'/>" % [_path(TILT, 0.0), LINE]
	out += "<path d='%s' fill='none' stroke='%s' stroke-width='11' stroke-linejoin='round'/>" % [_path(TILT, 0.6), PAPER]
	return out + _edge()


func _v_over(rarity: int) -> String:
	var out := ""
	# targhetta del nome, storta sopra la vignetta
	out += _shape([Vector2(26, 30), Vector2(408, 18), Vector2(414, 82), Vector2(20, 96)], LINE, 5)
	out += _shape([Vector2(20, 24), Vector2(402, 12), Vector2(408, 76), Vector2(14, 90)], PAPER, 5)
	# tipo in uno scoppio
	out += _burst(Vector2(456, 54), 46, 12, "#ffffff")
	# didascalia
	out += _shape([Vector2(118, 566), Vector2(398, 560), Vector2(394, 680), Vector2(114, 676)], LINE, 5)
	out += _shape([Vector2(112, 560), Vector2(392, 554), Vector2(388, 674), Vector2(108, 670)], PAPER, 5)
	out += _stars_row(rarity, Vector2(256, 532), 25, 47)
	out += _burst(Vector2(66, 614), 64, 11, "#ff7a2e")
	out += _shield(Vector2(446, 614), 58)
	return out


func _v_texts(root: Control, card: Card) -> void:
	_text(root, card.printed_name(), Rect2(34, 20, 358, 62), 44, "big", INK, 0, HORIZONTAL_ALIGNMENT_CENTER, -0.031)
	_type(root, card, Vector2(456, 54), 0.86)
	_text(root, tr(card.card_set.title_key(card.info().title)), Rect2(138, 564, 238, 44), 30, "card", INK)
	_text(root, card.card_set.display_name(), Rect2(130, 606, 240, 28), 20, "card", Color("6b5138"))
	_text(root, "%s %d/%d" % [card.card_set.code(), card.index + 1, CardSetData.CARD_COUNT], Rect2(130, 634, 240, 28), 20, "card", Color("6b5138"))
	_numbers(root, card, Vector2(66, 614), Vector2(446, 614), 46)


# ---------------------------------------------------------------- 2 · Grande scena: tutta illustrazione

func _g_under(rarity: int) -> String:
	var c := _rarity_color(rarity)
	var hole := _round(Rect2(20, 20, 472, 560), 18)
	var out := _hole(hole, _hex(c))
	out += "<path d='%s' fill='none' stroke='%s' stroke-width='6'/>" % [_path(hole, 0.0), LINE]
	return out + _edge()


func _g_over(rarity: int) -> String:
	var c := _rarity_color(rarity)
	var out := ""
	# foglio in basso, con l'orlo strappato
	var torn := []
	for i in 17:
		torn.append(Vector2(20 + i * 29.5, 556 + (6 if i % 2 else -5) + _rng.randf_range(-3, 3)))
	torn += [Vector2(492, 690), Vector2(484, 697), Vector2(28, 697), Vector2(20, 690)]
	out += _shape(torn, PAPER, 5, 0.0)
	# nastro del nome, piatto e curvo
	for s: float in [-1.0, 1.0]:
		var x := func(v: float) -> float: return 256 + s * v
		out += _shape([Vector2(x.call(200), 520), Vector2(x.call(252), 512), Vector2(x.call(236), 542), Vector2(x.call(254), 574), Vector2(x.call(200), 580)], _hex(c.darkened(0.35)), 5)
	var band := "M36 512 Q256 484 476 512 L472 578 Q256 550 40 578Z"
	out += "<path d='%s' fill='%s' stroke='%s' stroke-width='5' stroke-linejoin='round'/>" % [band, _hex(c), LINE]
	out += "<path d='M48 520 Q256 493 464 520' fill='none' stroke='%s' stroke-width='4' stroke-linecap='round'/>" % _hex(c.lightened(0.5))
	out += _stars_row(rarity, Vector2(256, 594), 20, 40)
	out += _burst(Vector2(66, 634), 54, 11, "#ff7a2e")
	out += _shield(Vector2(446, 634), 50)
	out += "<circle cx='452' cy='60' r='33' fill='%s' stroke='%s' stroke-width='5'/>" % [PAPER, LINE]
	return out


func _g_texts(root: Control, card: Card) -> void:
	_text(root, card.printed_name(), Rect2(62, 500, 388, 64), 47, "big", Color.WHITE, 13)
	_type(root, card, Vector2(452, 60), 0.92)
	_facts(root, card, Rect2(124, 612, 264, 42), 30, INK, Rect2(124, 654, 264, 28), Color("6b5138"))
	_numbers(root, card, Vector2(66, 634), Vector2(446, 634), 40)


# ---------------------------------------------------------------- 3 · Figurina: tutto sul lato sinistro

func _f_under(rarity: int) -> String:
	var c := _rarity_color(rarity)
	var hole := _round(Rect2(104, 20, 388, 540), 16)
	var out := _hole(hole, _hex(c))
	out += _dots(Rect2(0, 0, 100, 420), _hex(c.lightened(0.3)), 15, true)
	out += "<path d='%s' fill='none' stroke='%s' stroke-width='6'/>" % [_path(hole, 0.0), LINE]
	return out + _edge()


func _f_over(rarity: int) -> String:
	var c := _rarity_color(rarity)
	var out := ""
	out += _shape([Vector2(5, 576), Vector2(507, 556), Vector2(507, 640), Vector2(5, 648)], LINE, 5)
	out += "<path d='M8 646 L504 638 L504 646 L8 655Z' fill='%s'/>" % _hex(c.lightened(0.45))
	out += "<circle cx='53' cy='58' r='36' fill='%s' stroke='%s' stroke-width='5'/>" % [PAPER, LINE]
	for i in rarity + 1:
		out += _star(Vector2(53, 124 + i * 47), 25)
	out += _burst(Vector2(55, 436), 50, 11, "#ff7a2e")
	out += _shield(Vector2(55, 528), 44)
	return out


func _f_texts(root: Control, card: Card) -> void:
	_type(root, card, Vector2(53, 58), 1.0)
	_text(root, card.printed_name(), Rect2(24, 566, 464, 74), 58, "big", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_CENTER, -0.028)
	var light := CardFace.RARITY_COLORS[card.rarity()].get_luminance() > 0.45
	_text(root, tr(card.card_set.title_key(card.info().title)), Rect2(26, 654, 270, 42), 28, "card", INK if light else Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
	_text(root, "%s %d/%d" % [card.card_set.code(), card.index + 1, CardSetData.CARD_COUNT], Rect2(330, 658, 154, 36), 22, "card", INK if light else Color.WHITE, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	_numbers(root, card, Vector2(55, 436), Vector2(55, 530), 38)
