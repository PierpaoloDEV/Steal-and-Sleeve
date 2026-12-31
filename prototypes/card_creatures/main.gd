extends "res://prototypes/card_direction/main.gd"
## PROTOTIPO, da buttare (#228): sei creature nuove, fotografate in Blender e salvate come
## immagini, nella cornice Scrigno (#221). Sopra le stesse sei carte con la creatura di oggi.
##   godot --path . res://prototypes/card_creatures/main.tscn -- --out=C:/tmp/carte

const CARDS: Array[int] = [0, 50, 82, 104, 112, 118]
const NAMES_NEW: Array[String] = ["cane", "lumaca", "uccello", "idra", "ciclope", "drago"]
## Dove sta ogni creatura nella carta: il piede va sotto il nastro, che la copre.
const BOXES: Array[Rect2] = [Rect2(74, 122, 364, 312), Rect2(66, 118, 380, 312),
		Rect2(66, 40, 380, 500), Rect2(38, 62, 436, 380), Rect2(10, 84, 492, 392), Rect2(-10, 14, 532, 470)]

var _new := false


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.trim_prefix("--out=")
	TranslationServer.set_locale("it")
	_view = SubViewport.new()
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	add_child(_view)
	_studio = CardArt.STUDIO_SCENE.instantiate()
	_view.add_child(_studio)
	_rim = DirectionalLight3D.new()
	_studio.add_child(_rim)
	var erica := FontFile.new()
	erica.load_dynamic_font(ProjectSettings.globalize_path("res://.claude/skills/canvas-design/canvas-fonts/EricaOne-Regular.ttf"))
	_fonts = {"card": load("res://assets/fonts/card.tres"), "big": erica}
	var base := CardSets.base_set()
	var sheet := _paper(Vector2(6 * 540 + 28, 3 * 800))
	var tiny := _paper(Vector2(28 + 6 * 140, 3 * 200))
	var today: Array[Card] = []
	for i in CARDS:
		today.append(Card.new(base, i))
	var rows := [await _today(today)]
	for fresh: bool in [false, true]:
		_new = fresh
		var row: Array[Texture2D] = []
		for card in today:
			row.append(await _make("A", card))
		rows.append(row)
	for y in 3:
		var label: String = ["Oggi nel gioco", "Cornice Scrigno, creature di oggi", "Cornice Scrigno, creature nuove"][y]
		_text(sheet, label, Rect2(28, y * 800 + 6, 1600, 60), 44, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
		for i in 6:
			_card_at(sheet, rows[y][i], Vector2(28 + i * 540, y * 800 + 70), 512)
			_card_at(tiny, rows[y][i], Vector2(20 + i * 140, y * 200 + 10), 128)
	(await _render(sheet, Vector2i(sheet.size), false)).get_image().save_png(_out.path_join("confronto.png"))
	(await _render(tiny, Vector2i(tiny.size), false)).get_image().save_png(_out.path_join("piccole.png"))
	print("FATTO ", _out)
	get_tree().quit()


func _shoot(card: Card, creature: bool, size: Vector2i, cfg: Dictionary) -> ImageTexture:
	if not creature or not _new:
		return await super(card, creature, size, cfg)
	var path := "res://prototypes/card_creatures/renders/%s.webp" % NAMES_NEW[CARDS.find(card.index)]
	var image := Image.load_from_file(ProjectSettings.globalize_path(path))
	# attorno resta spazio per contorno e alone
	var used := image.get_used_rect()
	var room := Image.create_empty(used.size.x + 80, used.size.y + 80, false, image.get_format())
	room.blit_rect(image, used, Vector2i(40, 40))
	room.generate_mipmaps()
	return ImageTexture.create_from_image(room)


func _actor(texture: Texture2D, box: Rect2, tier: int, color: Color) -> TextureRect:
	return super(texture, _box(box), tier, color)


func _shadow(box: Rect2) -> Polygon2D:
	return super(_box(box))


var _slot := 0


func _make(dir: String, card: Card) -> Texture2D:
	_slot = CARDS.find(card.index)
	return await super(dir, card)


func _box(box: Rect2) -> Rect2:
	return BOXES[_slot] if _new else box
