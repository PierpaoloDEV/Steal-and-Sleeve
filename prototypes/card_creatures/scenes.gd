extends "res://prototypes/card_direction/main.gd"
## PROTOTIPO, da buttare (#228): illustrazioni intere caricate dal disco. Tre carte del set base,
## in 3D e disegnate, nella cornice Scrigno (#221). Il gioco ci mette solo cornice e testi.
##   godot --path . res://prototypes/card_creatures/scenes.tscn -- --out=C:/tmp/carte

const CARDS: Array[int] = [0, 82, 118]
const SCENES: Array[String] = ["porta", "scale", "ascensore"]
const LOOKS: Array[String] = ["3d", "disegno"]
## L'illustrazione copre la parte alta della carta; la cornice la ritaglia ad arco.
const ART := Rect2(0, 0, 512, 470)
const WINDOW := Rect2(60, 36, 392, 420)
## Dove la creatura può uscire dalla cornice: sulle scale solo a sinistra, la coda resta dentro.
const OUT: Array[Rect2] = [Rect2(), Rect2(0, 0, 300, 470), ART]


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.trim_prefix("--out=")
	TranslationServer.set_locale("it")
	var erica := FontFile.new()
	erica.load_dynamic_font(ProjectSettings.globalize_path("res://.claude/skills/canvas-design/canvas-fonts/EricaOne-Regular.ttf"))
	_fonts = {"card": load("res://assets/fonts/card.tres"), "big": erica}
	var cards: Array[Card] = []
	for i in CARDS:
		cards.append(Card.new(CardSets.base_set(), i))
	var rows: Array = [await _today(cards)]
	for look in LOOKS:
		var row: Array[Texture2D] = []
		for i in 3:
			row.append(await _compose(cards[i], "%s_%s" % [SCENES[i], look], i))
		rows.append(row)
	var sheet := _paper(Vector2(3 * 540 + 28, 3 * 800))
	var tiny := _paper(Vector2(28 + 3 * 140, 3 * 200))
	for y in 3:
		_text(sheet, ["Oggi nel gioco", "Scena in 3D", "Scena disegnata"][y], Rect2(28, y * 800 + 6, 1500, 60), 44, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
		for i in 3:
			_card_at(sheet, rows[y][i], Vector2(28 + i * 540, y * 800 + 70), 512)
			_card_at(tiny, rows[y][i], Vector2(20 + i * 140, y * 200 + 10), 128)
	(await _render(sheet, Vector2i(sheet.size), false)).get_image().save_png(_out.path_join("scene.png"))
	(await _render(tiny, Vector2i(tiny.size), false)).get_image().save_png(_out.path_join("scene_piccole.png"))
	_time()
	print("FATTO ", _out)
	get_tree().quit()


func _path(file: String) -> String:
	return ProjectSettings.globalize_path("res://prototypes/card_creatures/renders/%s.webp" % file)


func _load(file: String) -> Texture2D:
	var image := Image.load_from_file(_path(file))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## Il pezzo dell'illustrazione che cade nel riquadro `at` della carta.
func _part(texture: Texture2D, at: Rect2) -> Texture2D:
	var part := AtlasTexture.new()
	var k := texture.get_size() / ART.size
	part.atlas = texture
	part.region = Rect2(at.position * k, at.size * k)
	return part


func _compose(card: Card, file: String, tier: int) -> Texture2D:
	var root := Control.new()
	root.size = S
	var full := TextureRect.new()
	_place(full, _part(_load(file + "_full"), WINDOW), WINDOW)
	root.add_child(full)
	root.add_child(_frame("A", card.rarity(), "under"))
	# dalla Rara in su la creatura esce dalla cornice
	if tier > 0:
		var cut := TextureRect.new()
		_place(cut, _part(_load(file + "_cut"), OUT[tier]), OUT[tier])
		root.add_child(cut)
	root.add_child(_frame("A", card.rarity(), "over"))
	_texts(root, "A", card, tier)
	var mask := Panel.new()
	var box := StyleBoxFlat.new()
	box.set_corner_radius_all(32)
	box.corner_detail = 10
	mask.add_theme_stylebox_override("panel", box)
	mask.size = S
	mask.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
	mask.add_child(root)
	return await _render(mask, Vector2i(S))


## Quanto costa leggere e aprire un'illustrazione dal disco (il file è già nella cache di Windows).
func _time() -> void:
	for kind: String in ["_full", "_cut"]:
		var start := Time.get_ticks_usec()
		for k in 30:
			Image.load_from_file(_path("%s_%s%s" % [SCENES[k % 3], LOOKS[k % 2], kind]))
		print("APERTURA %s: %.1f ms" % [kind, (Time.get_ticks_usec() - start) / 30000.0])
