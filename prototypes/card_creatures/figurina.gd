extends "res://prototypes/card_creatures/layouts.gd"
## PROTOTIPO, da buttare (#228): l'impaginazione scelta, Figurina, sui casi difficili: testi più
## lunghi nelle 6 lingue, varianti, errori di stampa, timbro, carta in mano.
##   godot --path . res://prototypes/card_creatures/figurina.tscn -- --out=C:/tmp/carte

const LOCALES: Array[String] = ["it", "en", "es", "fr", "de", "pt_BR"]
const TITLE := Rect2(26, 654, 300, 42)
const NUMBER := Rect2(336, 658, 150, 36)
const NAME := Rect2(24, 566, 464, 74)
const FULL := Rect2(0, 0, 512, 716)


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.trim_prefix("--out=")
	var erica := FontFile.new()
	erica.load_dynamic_font(ProjectSettings.globalize_path("res://.claude/skills/canvas-design/canvas-fonts/EricaOne-Regular.ttf"))
	_fonts = {"card": load("res://assets/fonts/card.tres"), "big": erica}
	var sheet := _paper(Vector2(6 * 380 + 20, 3 * 590))
	# i titoli più lunghi, lingua per lingua, tra tutti gli 11 set
	for i in LOCALES.size():
		TranslationServer.set_locale(LOCALES[i])
		var worst := _longest(func(c: Card) -> String: return tr(c.card_set.title_key(c.info().title)), "card", 28, TITLE.size.x)
		await _show(sheet, i, 0, LOCALES[i], worst, i % 3)
	TranslationServer.set_locale("it")
	var long_name := _longest(func(c: Card) -> String: return c.printed_name(), "big", 58, NAME.size.x)
	await _show(sheet, 0, 1, "Nome più lungo", long_name, 1)
	var base := CardSets.base_set()
	var holo := Card.new(base, 82)
	holo.holo = true
	await _show(sheet, 1, 1, "Olografica", holo, 1)
	var full := Card.new(base, 118)
	full.full_art = true
	await _show(sheet, 2, 1, "Full art Leggendaria", full, 2)
	var secret := Card.new(base, 112)
	secret.full_art = true
	await _show(sheet, 3, 1, "Full art Segreta", secret, 0)
	var both := Card.new(base, 118)
	both.full_art = true
	both.holo = true
	await _show(sheet, 4, 1, "Full art olografica", both, 2)
	var copy := Card.new(base, 104)
	copy.is_copy = true
	await _show(sheet, 5, 1, "Copia", copy, 1)
	for k in 3:
		var wrong := Card.new(base, [0, 82, 118][k])
		wrong.misprint = [Card.Misprint.NAME, Card.Misprint.STATS, Card.Misprint.ART][k]
		await _show(sheet, k, 2, ["Errore: nome", "Errore: numeri", "Errore: disegno"][k], wrong, k)
	var hand: Array[Texture2D] = []
	for k in 2:
		hand.append(await _card(Card.new(base, [82, 118][k]), k + 1))
	# _hand vuole righe di tre carte e usa la seconda e la terza
	await _hand({"F": [hand[0], hand[0], hand[1]] as Array[Texture2D]})
	(await _render(sheet, Vector2i(sheet.size), false)).get_image().save_png(_out.path_join("figurina.png"))
	print("FATTO ", _out)
	get_tree().quit()


## La carta col testo che si rimpicciolisce di più, e di quanto.
func _longest(read: Callable, font: String, size: int, width: float) -> Card:
	var worst: Card = null
	var most := 0.0
	for card_set in CardSets.first_city():
		for i in CardSetData.CARD_COUNT:
			var card := Card.new(card_set, i)
			var w := (_fonts[font] as Font).get_string_size(read.call(card), HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
			if w > most:
				most = w
				worst = card
	print("%s  %s  largo %.0f su %.0f: carattere %d -> %.0f" % [TranslationServer.get_locale(), read.call(worst), most, width, size, size * minf(1.0, width / most)])
	return worst


func _show(sheet: Control, x: int, y: int, label: String, card: Card, scene: int) -> void:
	var at := Vector2(20 + x * 380, y * 590)
	_text(sheet, label, Rect2(at, Vector2(360, 46)), 28, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
	var rect := TextureRect.new()
	_place(rect, await _card(card, scene), Rect2(at + Vector2(0, 48), S * 360 / S.x))
	if card.holo:
		var material := ShaderMaterial.new()
		material.shader = load("res://prototypes/card_creatures/holo_full.gdshader" if card.full_art else "res://assets/shaders/card_holo.gdshader")
		var w: Rect2 = WINDOWS["F"]
		material.set_shader_parameter("holo", 1.0)
		material.set_shader_parameter("tilt", 0.3)
		material.set_shader_parameter("area", Vector4(w.position.x / S.x, w.position.y / S.y, w.size.x / S.x, w.size.y / S.y))
		rect.material = material
	sheet.add_child(rect)


func _card(card: Card, scene: int) -> Texture2D:
	_rng.seed = card.index + 1
	var rarity := card.rarity()
	var window: Rect2 = FULL if card.full_art else WINDOWS["F"]
	var width := float([800, 760, 640][scene] if card.full_art else ZOOM["F"][scene])
	var size := Vector2(1, 1200.0 / 1024.0) * width
	var focus := FOCUS[scene] + Vector2(0, 0.05 if scene > 0 else 0.0)
	var aim := Vector2(290, 300) if card.full_art else window.get_center()
	var at := (aim - focus * size).clamp(window.end - size, window.position)
	var art := Rect2(at, size)
	var root := Control.new()
	root.size = S
	var picture := _cropped(_picture(SCENES[scene] + "_alta_full"), art, window)
	var upside := card.misprint == Card.Misprint.ART
	picture.flip_v = upside
	root.add_child(picture)
	if not card.full_art:
		root.add_child(_svg(_f_under(rarity)))
		if rarity >= CardSetData.Rarity.RARE and scene != 0 and not upside:
			var out: Rect2 = OUT["F"]
			if scene == 1:
				out.end.x = 360
			root.add_child(_cropped(_picture(SCENES[scene] + "_alta_cut"), art, out))
	root.add_child(_svg(_full_over(rarity) if card.full_art else _f_over(rarity)))
	_f_texts(root, card)
	if card.is_copy:
		_text(root, "COPIA", Rect2(120, 240, 360, 100), 92, "big", Color(0.85, 0.1, 0.12, 0.85), 0, HORIZONTAL_ALIGNMENT_CENTER, -0.35)
	var mask := Panel.new()
	var box := StyleBoxFlat.new()
	box.set_corner_radius_all(32)
	box.corner_detail = 10
	mask.add_theme_stylebox_override("panel", box)
	mask.size = S
	mask.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
	mask.add_child(root)
	return await _render(mask, Vector2i(S))


## Full art: niente colonna né fasce. Le stelle, più grandi, prendono il colore della rarità.
func _full_over(rarity: int) -> String:
	var c := _rarity_color(rarity)
	var out := "<defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='%s' stop-opacity='0'/><stop offset='1' stop-color='%s' stop-opacity='0.9'/></linearGradient></defs>" % [LINE, LINE]
	out += "<rect x='0' y='500' width='512' height='216' fill='url(#g)'/>"
	out += "<circle cx='53' cy='58' r='36' fill='%s' stroke='%s' stroke-width='5'/>" % [PAPER, LINE]
	for i in rarity + 1:
		var at := Vector2(53, 126 + i * 50)
		out += _star(at, 33, LINE, 6) + _star(at, 29, PAPER, 1) + _star(at, 22, _hex(c), 3)
	out += _burst(Vector2(55, 454), 50, 11, "#ff7a2e")
	out += _shield(Vector2(55, 546), 44)
	return out + _edge()


func _f_texts(root: Control, card: Card) -> void:
	_type(root, card, Vector2(53, 58), 1.0)
	var down := 18.0 if card.full_art else 0.0
	_text(root, card.printed_name(), NAME, 58, "big", Color.WHITE, 16 if card.full_art else 0, HORIZONTAL_ALIGNMENT_CENTER, -0.028)
	var light := CardFace.RARITY_COLORS[card.rarity()].get_luminance() > 0.45 and not card.full_art
	var color := INK if light else Color.WHITE
	_text(root, tr(card.card_set.title_key(card.info().title)), TITLE, 28, "card", color, 0, HORIZONTAL_ALIGNMENT_LEFT)
	_text(root, "%s %d/%d" % [card.card_set.code(), card.index + 1, CardSetData.CARD_COUNT], NUMBER, 22, "card", color, 0, HORIZONTAL_ALIGNMENT_RIGHT)
	_numbers(root, card, Vector2(55, 436 + down), Vector2(55, 530 + down), 38)
