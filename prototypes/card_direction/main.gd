extends Node
## PROTOTIPO, da buttare (#221): tre direzioni per la grafica delle carte, sulle stesse tre
## carte (Comune, Rara, Leggendaria), accanto a quelle di oggi. Salva i fogli e chiude:
##   godot --path . res://prototypes/card_direction/main.tscn -- --out=C:/tmp/carte
## A = Scrigno, B = Racconto, C = Manifesto. Le cornici escono da frames.py (vedi build.sh).

const PICKS: Array[int] = [0, 82, 118]
const S := Vector2(512, 716)
const DIR := "res://prototypes/card_direction/"
const INK := Color("241c2b")
const NAMES := {"A": "A · Scrigno", "B": "B · Racconto", "C": "C · Manifesto"}
## Frasi provvisorie: oggi le hanno solo Segrete e Leggendarie.
const QUIPS := {0: "Conosce tutti gli orari dell'ascensore. Prende sempre le scale.",
		82: "Ti ha visto. Ti ha riconosciuto. Ha guardato il telefono."}

var _out := "user://"
var _view: SubViewport
var _studio: CreatureStudio
var _rim: DirectionalLight3D
var _fonts := {}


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
	_fonts = {"card": load("res://assets/fonts/card.tres"), "serif": load("res://assets/fonts/gelasio/Gelasio-Variable.ttf")}
	var erica := FontFile.new()
	erica.load_dynamic_font(ProjectSettings.globalize_path("res://.claude/skills/canvas-design/canvas-fonts/EricaOne-Regular.ttf"))
	_fonts["big"] = erica
	var base := CardSets.base_set()
	var cards: Array[Card] = []
	for i in PICKS:
		cards.append(Card.new(base, i))
	if "--six" in OS.get_cmdline_user_args():
		await _six(base)
		get_tree().quit()
		return
	var rows := {}
	rows["oggi"] = await _today(cards)
	for dir: String in ["A", "B", "C"]:
		var row: Array[Texture2D] = []
		for card in cards:
			row.append(await _make(dir, card))
		rows[dir] = row
	for dir: String in rows:
		for i in 3:
			(rows[dir][i] as ImageTexture).get_image().save_png(_out.path_join("%s_%d.png" % [dir, i]))
	await _sheets(rows)
	print("FATTO ", _out)
	get_tree().quit()


func _today(cards: Array[Card]) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	for card in cards:
		CardArt.big_texture(card)
	while not cards.all(func(c: Card) -> bool: return CardArt.is_ready(c)):
		await get_tree().process_frame
	for card in cards:
		out.append(ImageTexture.create_from_image(CardArt.big_texture(card).get_image()))
	return out


## Fotografa: `creature` da sola su trasparente, altrimenti solo la scena dietro.
func _shoot(card: Card, creature: bool, size: Vector2i, cfg: Dictionary) -> ImageTexture:
	var recipe := CreatureRecipe.for_card(card.card_set, card.index)
	recipe.turn = cfg.get("turn", recipe.turn)
	_view.size = size
	_studio.show_recipe(recipe, false, float(size.y) / size.x)
	var root := _studio.get_node("Creature")
	var arms := 0
	for part: MeshInstance3D in root.get_children():
		var part_name: String = part.get_meta("part")
		var is_scene := part_name == "stage" or part_name.begins_with("background_")
		part.visible = is_scene != creature
		if part_name == "arm":
			var pose: Vector2 = cfg.get("arms", Vector2(24, 24))
			part.rotation_degrees.z = pose.x if arms == 0 else -pose.y
			arms += 1
	var env: Environment = (_studio.get_node("WorldEnvironment") as WorldEnvironment).environment
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.background_mode = Environment.BG_CLEAR_COLOR if creature else Environment.BG_COLOR
	_rim.visible = creature
	_rim.light_color = cfg.get("rim", Color.WHITE)
	_rim.light_energy = cfg.get("rim_energy", 1.5)
	_rim.rotation_degrees = Vector3(-25, 205, 0)
	var camera := _studio.get_node("Camera") as Camera3D
	camera.fov = cfg.get("fov", 34.0)
	if creature:
		camera.position = cfg.get("eye", Vector3(0, 1.4, 8.6))
		camera.look_at(Vector3(0, 1.5, 0))
	else:
		camera.position = cfg.get("back_eye", Vector3(1.2, 1.3, 7.0))
		camera.look_at(cfg.get("back_aim", Vector3(-0.2, 2.0, -2.0)))
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	var image := _view.get_texture().get_image()
	if creature:
		image = image.get_region(image.get_used_rect().grow(40))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _make(dir: String, card: Card) -> Texture2D:
	var rarity := card.rarity()
	var tier: int = [0, 0, 1, 1, 2, 2][rarity]
	var plus := dir == "D"
	dir = "A" if plus else dir
	var color := CardFace.RARITY_COLORS[rarity]
	# piu e rara, piu la scena si muove: posa, camera dal basso, luce, raggi
	var cfg: Dictionary = [
		{"arms": Vector2(30, 30), "eye": Vector3(0.6, 1.7, 8.6), "rim_energy": 0.8},
		{"arms": Vector2(40, 150), "turn": 20.0, "eye": Vector3(-0.9, 0.3, 7.4), "fov": 40.0,
				"rim": Color("7fc0ff"), "rim_energy": 4.0, "back_eye": Vector3(2.4, 0.9, 7.5), "back_aim": Vector3(-0.4, 2.0, -2)},
		{"arms": Vector2(155, 125), "turn": -14.0, "eye": Vector3(0.8, -0.5, 5.6), "fov": 52.0,
				"rim": Color("ffd257"), "rim_energy": 7.0, "back_eye": Vector3(0.6, 0.3, 5.0), "back_aim": Vector3(0, 2.8, -2)},
	][tier]
	var creature := await _shoot(card, true, Vector2i(1200, 1200), cfg)
	var art := {"A": Rect2(60, 36, 392, 420), "B": Rect2(30, 78, 452, 346), "C": Rect2(0, 0, 512, 590)}[dir] as Rect2
	if dir == "B" and tier == 2:
		art = Rect2(14, 14, 484, 422)
	var back := await _shoot(card, false, Vector2i(art.size * 2.0), cfg)
	var root := Control.new()
	root.size = S
	var scene := TextureRect.new()
	_place(scene, back, art)
	var material := ShaderMaterial.new()
	material.shader = load(DIR + "art.gdshader")
	material.set_shader_parameter("blur", [1.4, 1.8, 2.6][tier] if dir != "B" else [0.4, 1.0, 2.0][tier])
	material.set_shader_parameter("tint", [Color("e8b98c"), Color("3fae62"), Color("2a6fe0"), Color("8a3fe0"), Color("e0402f"), Color("f08a1c")][rarity])
	material.set_shader_parameter("tint_amount", [0.0, 0.6, 0.92, 0.92, 0.85, 0.75][rarity])
	material.set_shader_parameter("rays", [0.0, 0.1, 0.75][tier])
	material.set_shader_parameter("aspect", art.size.y / art.size.x)
	scene.material = material
	root.add_child(scene)
	var under := _frame("D" if plus else dir, rarity, "under")
	var over := _frame("D" if plus else dir, rarity, "over")
	# dove sta la creatura: in basso al centro di questo riquadro, grande quanto ci sta
	var box: Rect2 = {
		"A": [Rect2(88, 150, 336, 282), Rect2(64, 92, 384, 350), Rect2(16, 8, 480, 446)],
		"B": [Rect2(120, 150, 270, 262), Rect2(90, 96, 330, 322), Rect2(50, 62, 412, 362)],
		"C": [Rect2(100, 140, 380, 390), Rect2(84, 70, 420, 470), Rect2(34, 20, 480, 540)],
	}[dir][tier]
	var actor := _actor(creature, box, tier, color)
	var shadow := _shadow(box)
	# regola comune: la Comune sta dentro la cornice, dalla Rara in su ne esce
	if tier == 2:
		root.add_child(_sparks(card.index, art))
	if tier == 0:
		root.add_child(shadow)
		root.add_child(actor)
		root.add_child(under)
	else:
		root.add_child(under)
		root.add_child(shadow)
		root.add_child(actor)
	root.add_child(over)
	_texts(root, "D" if plus else dir, card, tier)
	# angoli arrotondati, come il cartoncino
	var mask := Panel.new()
	var box_style := StyleBoxFlat.new()
	box_style.set_corner_radius_all(32)
	box_style.corner_detail = 10
	mask.add_theme_stylebox_override("panel", box_style)
	mask.size = S
	mask.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
	mask.add_child(root)
	return await _render(mask, Vector2i(S))


func _place(rect: TextureRect, texture: Texture2D, at: Rect2) -> void:
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode = TextureRect.STRETCH_SCALE
	rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	rect.texture = texture
	rect.position = at.position
	rect.size = at.size


func _frame(dir: String, rarity: int, part: String) -> TextureRect:
	var image := Image.load_from_file(ProjectSettings.globalize_path(DIR + "frames/%s_%d_%s.png" % [dir, rarity, part]))
	image.generate_mipmaps()
	var rect := TextureRect.new()
	_place(rect, ImageTexture.create_from_image(image), Rect2(Vector2.ZERO, S))
	return rect


func _actor(texture: Texture2D, box: Rect2, tier: int, color: Color) -> TextureRect:
	var size := texture.get_size()
	var k := minf(box.size.x / size.x, box.size.y / size.y)
	var rect := TextureRect.new()
	_place(rect, texture, Rect2(box.position + Vector2((box.size.x - size.x * k) / 2, box.size.y - size.y * k), size * k))
	var material := ShaderMaterial.new()
	material.shader = load(DIR + "cutout.gdshader")
	material.set_shader_parameter("px", 3.0 / k)
	material.set_shader_parameter("halo", Color(color.lightened(0.4), [0.0, 0.35, 0.8][tier]))
	rect.material = material
	return rect


func _shadow(box: Rect2) -> Polygon2D:
	var shadow := Polygon2D.new()
	var points := PackedVector2Array()
	for i in 40:
		points.append(Vector2.from_angle(TAU * i / 40) * Vector2(box.size.x * 0.34, 16))
	shadow.polygon = points
	shadow.color = Color(0.08, 0.04, 0.1, 0.45)
	shadow.position = Vector2(box.get_center().x, box.end.y - 18)
	return shadow


func _sparks(index: int, art: Rect2) -> Node2D:
	var root := Node2D.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = index
	for i in 26:
		var spark := Polygon2D.new()
		var r := rng.randf_range(3, 11)
		var points := PackedVector2Array()
		for j in 8:
			points.append(Vector2.from_angle(TAU * j / 8) * (r if j % 2 == 0 else r * 0.28))
		spark.polygon = points
		spark.color = Color(1, 0.96, 0.7, rng.randf_range(0.6, 1.0))
		spark.position = art.position + Vector2(rng.randf(), rng.randf_range(0, 0.8)) * art.size
		root.add_child(spark)
	return root


func _text(root: Control, text: String, at: Rect2, size: int, font: String, color: Color, line := 0,
		align := HORIZONTAL_ALIGNMENT_CENTER, turn := 0.0, wrap := false) -> void:
	var label := Label.new()
	var settings := LabelSettings.new()
	settings.font = _fonts[font]
	while not wrap and size > 12 and settings.font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x > at.size.x:
		size -= 1
	settings.font_size = size
	settings.font_color = color
	settings.outline_size = line
	settings.outline_color = INK
	label.label_settings = settings
	label.text = text
	label.horizontal_alignment = align
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	if wrap:
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.position = at.position
	label.size = at.size
	label.pivot_offset = at.size / 2
	label.rotation = turn
	root.add_child(label)


func _type(root: Control, card: Card, at: Vector2, size: float) -> void:
	var face := CardArt.FACE_SCENE.instantiate() as CardFace
	add_child(face)
	face.show_card(card)
	var icon := face.get_node("Type").duplicate() as Node2D
	face.queue_free()
	icon.position = at
	icon.scale = Vector2.ONE * size
	root.add_child(icon)


func _texts(root: Control, dir: String, card: Card, tier: int) -> void:
	var info := card.info()
	var stats := card.printed_stats()
	var title := tr(card.card_set.title_key(info.title))
	var number := "%s %d/%d" % [card.card_set.code(), card.index + 1, CardSetData.CARD_COUNT]
	var card_name := card.printed_name()
	var quip: String = QUIPS.get(card.index, tr(card.card_set.quip_key(card.index)))
	match dir:
		"A":
			_text(root, card_name, Rect2(56, 404, 400, 60), 46, "big", Color.WHITE, 12)
			_text(root, title, Rect2(100, 526, 312, 44), 31, "card", INK)
			_text(root, card.card_set.display_name(), Rect2(136, 594, 240, 30), 21, "card", Color("6b5138"))
			_text(root, number, Rect2(156, 628, 200, 30), 21, "card", Color("6b5138"))
			_text(root, str(stats.x), Rect2(12, 594, 120, 80), 52, "card", Color.WHITE, 14)
			_text(root, str(stats.y), Rect2(384, 588, 112, 80), 48, "card", Color.WHITE, 14)
			_type(root, card, Vector2(452, 60), 1.05)
		"D":
			_text(root, card_name, Rect2(56, 404, 400, 60), 46, "big", Color.WHITE, 12)
			var real_quip := card.card_set.quip_key(card.index)
			if real_quip.is_empty():
				_text(root, title, Rect2(92, 514, 328, 48), 34, "card", INK)
				_text(root, card.card_set.display_name(), Rect2(136, 594, 240, 30), 21, "card", Color("6b5138"))
			else:
				_text(root, title, Rect2(92, 484, 328, 40), 28, "card", INK)
				_text(root, tr(real_quip), Rect2(96, 522, 320, 76), 20, "serif", Color("3a2b20"), 0, HORIZONTAL_ALIGNMENT_CENTER, 0.0, true)
			_text(root, number, Rect2(156, 634, 200, 30), 21, "card", Color("6b5138"))
			_text(root, str(stats.x), Rect2(12, 594, 120, 80), 52, "card", Color.WHITE, 14)
			_text(root, str(stats.y), Rect2(384, 588, 112, 80), 48, "card", Color.WHITE, 14)
			_type(root, card, Vector2(452, 60), 1.05)
		"B":
			_text(root, card_name, Rect2(48, 25, 370, 52), 34, "card", INK, 0, HORIZONTAL_ALIGNMENT_LEFT)
			_type(root, card, Vector2(456, 54), 0.72)
			_text(root, title, Rect2(48, 410, 260, 48), 25, "card", INK, 0, HORIZONTAL_ALIGNMENT_LEFT)
			_text(root, quip, Rect2(64, 468, 384, 142), 25, "serif", Color("3a2b20"), 0, HORIZONTAL_ALIGNMENT_CENTER, 0.0, true)
			_text(root, str(stats.x), Rect2(318, 620, 48, 54), 32, "card", Color.WHITE, 8)
			_text(root, str(stats.y), Rect2(412, 620, 58, 54), 32, "card", Color.WHITE, 8)
			_text(root, number, Rect2(40, 632, 196, 26), 21, "card", Color.WHITE, 7, HORIZONTAL_ALIGNMENT_LEFT)
			_text(root, card.card_set.display_name(), Rect2(40, 656, 196, 26), 18, "card", Color.WHITE, 7, HORIZONTAL_ALIGNMENT_LEFT)
		"C":
			var slope := -atan(72.0 / 512.0)
			_text(root, card_name, Rect2(36, 526, 440, 80), 58, "big", Color.WHITE, 16, HORIZONTAL_ALIGNMENT_CENTER, slope)
			_text(root, title, Rect2(112, 622, 288, 40), 28, "card", Color.WHITE, 10)
			_text(root, number, Rect2(156, 660, 200, 28), 20, "card", Color.WHITE, 8)
			_text(root, str(stats.x), Rect2(8, 622, 100, 80), 38, "card", Color.WHITE, 12)
			_text(root, str(stats.y), Rect2(404, 618, 100, 80), 36, "card", Color.WHITE, 12)
			_type(root, card, Vector2(458, 54), 1.0)


func _render(root: Control, size: Vector2i, transparent := true) -> ImageTexture:
	var view := SubViewport.new()
	view.size = size
	view.transparent_bg = transparent
	view.disable_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	view.add_child(root)
	add_child(view)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	view.queue_free()
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _sheets(rows: Dictionary) -> void:
	var gap := 28.0
	var size := Vector2i(int(3 * (S.x + gap) + gap), int(4 * (S.y + 76) + gap))
	var big := _paper(size)
	# piccole: 128 px (la miniatura vera del gioco), 64 px (vassoi) e 34 px (da lontano)
	var small := _paper(Vector2i(1000, 660))
	var y := 0
	for dir: String in rows:
		var label: String = NAMES.get(dir, "Oggi")
		_text(big, label, Rect2(gap, y * (S.y + 76) + 8, 900, 54), 40, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
		var corner := Vector2(24 + (y % 2) * 490, 12 + (y / 2) * 322)
		_text(small, label, Rect2(corner, Vector2(460, 40)), 28, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
		for i in 3:
			_card_at(big, rows[dir][i], Vector2(gap + i * (S.x + gap), y * (S.y + 76) + 70), S.x)
			_card_at(small, rows[dir][i], corner + Vector2(i * 138, 48), 128)
			_card_at(small, rows[dir][i], corner + Vector2(i * 72, 236), 60)
			_card_at(small, rows[dir][i], corner + Vector2(236 + i * 44, 236), 34)
		y += 1
	(await _render(big, size, false)).get_image().save_png(_out.path_join("confronto.png"))
	(await _render(small, Vector2i(1000, 660), false)).get_image().save_png(_out.path_join("piccole.png"))
	await _hand(rows)


func _paper(size: Vector2) -> ColorRect:
	var paper := ColorRect.new()
	paper.color = Color("3a3644")
	paper.size = size
	return paper


func _card_at(root: Control, texture: Texture2D, at: Vector2, width: float) -> void:
	var rect := TextureRect.new()
	_place(rect, texture, Rect2(at, S * width / S.x))
	root.add_child(rect)


## In mano: stesso punto, inclinazione, campo visivo e shader del mazzetto vero (HeldBundle),
## a 1920x1080, ritagliato in basso a sinistra.
func _hand(rows: Dictionary) -> void:
	var view := SubViewport.new()
	view.own_world_3d = true
	view.size = Vector2i(1920, 1080)
	view.msaa_3d = Viewport.MSAA_4X
	add_child(view)
	view.add_child((load("res://assets/models/shop_interior_l2.glb") as PackedScene).instantiate())
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_COLOR
	sky.environment.background_color = Color("6d5a52")
	sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.environment.ambient_light_color = Color.WHITE
	sky.environment.ambient_light_energy = 0.7
	view.add_child(sky)
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0, 2.4, -1)
	lamp.omni_range = 9
	view.add_child(lamp)
	var camera := Camera3D.new()
	camera.fov = 75
	camera.near = 0.05
	camera.position = Vector3(0, 1.65, 0)
	view.add_child(camera)
	var quad := MeshInstance3D.new()
	quad.mesh = QuadMesh.new()
	(quad.mesh as QuadMesh).size = HeldBundle.CARD_SIZE
	quad.position = HeldBundle.SPOT
	quad.rotation = HeldBundle.TILT
	var paint := ShaderMaterial.new()
	paint.shader = HeldBundle.CARD_SHADER
	paint.set_shader_parameter("holo", 0.0)
	quad.material_override = paint
	camera.add_child(quad)
	var cut := Rect2i(500, 630, 230, 290)
	var sheet := Image.create_empty(4 * (cut.size.x + 12), 2 * (cut.size.y + 12), false, Image.FORMAT_RGBA8)
	var x := 0
	for dir: String in rows:
		for k in 2:
			paint.set_shader_parameter("tex", rows[dir][k + 1])
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var image := view.get_texture().get_image()
			image.convert(Image.FORMAT_RGBA8)
			sheet.blit_rect(image, cut, Vector2i(x * (cut.size.x + 12), k * (cut.size.y + 12)))
		x += 1
	sheet.save_png(_out.path_join("in_mano.png"))


## La direzione scelta (A) sulle sei rarita: sopra com'era nel confronto, sotto con
## segnalibro e frase. Stampa anche quanto costano le foto alla scheda video.
func _six(base: CardSetData) -> void:
	var sheet := _paper(Vector2(6 * 540 + 28, 2 * 800))
	var tiny := _paper(Vector2(860, 250))
	var labels := ["A come nel confronto", "A con segnalibro e frase"]
	var kinds := ["A", "D"]
	for row in 2:
		_text(sheet, labels[row], Rect2(28, row * 800 + 6, 1400, 60), 44, "card", Color.WHITE, 0, HORIZONTAL_ALIGNMENT_LEFT)
		for i in 6:
			var texture := await _make(kinds[row], Card.new(base, [0, 50, 82, 104, 112, 118][i]))
			_card_at(sheet, texture, Vector2(28 + i * 540, row * 800 + 70), 512)
			_card_at(tiny, texture, Vector2(16 + i * 70 + row * 430, 16), 64)
			_card_at(tiny, texture, Vector2(16 + i * 42 + row * 430, 130), 36)
	(await _render(sheet, Vector2i(sheet.size), false)).get_image().save_png(_out.path_join("sei.png"))
	(await _render(tiny, Vector2i(tiny.size), false)).get_image().save_png(_out.path_join("sei_piccole.png"))
	# tempi: la foto di oggi (una) contro le due nuove, alle misure che userebbe il gioco
	var rid := _view.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	for creature: bool in [false, true]:
		var gpu := 0.0
		var wall := 0.0
		for i in 40:
			_view.size = Vector2i(512, 716)
			var start := Time.get_ticks_usec()
			_studio.show_recipe(CreatureRecipe.for_card(base, i * 3), false, 1.4)
			for part: MeshInstance3D in _studio.get_node("Creature").get_children():
				var part_name: String = part.get_meta("part")
				part.visible = (part_name == "stage" or part_name.begins_with("background_")) != creature
			wall += (Time.get_ticks_usec() - start) / 1000.0
			_view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			await get_tree().process_frame
			gpu += RenderingServer.viewport_get_measured_render_time_gpu(rid)
		print("TEMPI %s: montaggio %.2f ms, scheda video %.2f ms" % ["creatura" if creature else "sfondo", wall / 40, gpu / 40])
