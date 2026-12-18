# PROTOTIPO USA E GETTA
# Domanda: come appare una carta e come si genera la sua illustrazione?
# Quattro varianti (frecce sinistra/destra) in quattro viste (1-4). Spazio = altre carte, S = cambia set, L = etichette.
extends Control

const VARIANTS := [["A", "Figurina 2D", preload("variant_a.gd")], ["B", "Modellino 3D", preload("variant_b.gd")], ["C", "Mostriciattolo a pixel", preload("variant_c.gd")], ["D", "Layout C + creature B", preload("variant_d.gd")]]
const VIEWS := ["1 Rarità", "2 Varianti", "3 Muro", "4 Nel gioco"]
const FX2D := preload("fx2d.gdshader")
const FX3D := preload("fx3d.gdshader")
var variant := 3
var view := 0
var set_i := 1
var salt := 1
var labels := true
var busy := false
var dirty := false
var mats: Array[ShaderMaterial] = []
var belt: Array[MeshInstance3D] = []
var content: Control
var world: Node3D
var hand: MeshInstance3D
var bar_label: Label
var info: Label

func _ready() -> void:
	RenderingServer.set_default_clear_color(Color("2c2a36"))
	content = Control.new()
	content.set_anchors_preset(PRESET_FULL_RECT)
	add_child(content)
	_build_bar()
	var args := OS.get_cmdline_user_args()
	if args.size() >= 2 and args[0] == "--shots":
		for v in ([3] if args.size() > 2 else [0, 1, 2, 3]):
			for w in 4:
				variant = v
				view = w
				set_i = [1, 0, 3, 2][w]
				await refresh()
				for i in 20:
					await get_tree().process_frame
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png("%s/%s%d.png" % [args[1], VARIANTS[v][0], w + 1])
				print(VARIANTS[v][0], w + 1, " ", info.text)
		get_tree().quit()
	else:
		refresh()

func _build_bar() -> void:
	var pc := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("111018")
	sb.set_corner_radius_all(20)
	sb.set_content_margin_all(6)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	pc.add_theme_stylebox_override("panel", sb)
	pc.set_anchors_preset(PRESET_CENTER_BOTTOM)
	pc.grow_horizontal = GROW_DIRECTION_BOTH
	pc.grow_vertical = GROW_DIRECTION_BEGIN
	pc.offset_bottom = -8
	add_child(pc)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 8)
	pc.add_child(hb)
	_btn(hb, "<", step.bind(-1))
	bar_label = Label.new()
	bar_label.custom_minimum_size.x = 240
	bar_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hb.add_child(bar_label)
	_btn(hb, ">", step.bind(1))
	for i in 4:
		_btn(hb, VIEWS[i], set_view.bind(i))
	_btn(hb, "Set (S)", next_set)
	_btn(hb, "Altre carte (Spazio)", reroll)
	info = Label.new()
	info.position = Vector2(14, 4)
	info.add_theme_font_size_override("font_size", 14)
	add_child(info)

func _btn(p: Node, t: String, f: Callable) -> void:
	var b := Button.new()
	b.text = t
	b.focus_mode = FOCUS_NONE
	b.pressed.connect(f)
	p.add_child(b)

func step(d: int) -> void:
	variant = posmod(variant + d, 4)
	refresh()

func set_view(i: int) -> void:
	view = i
	refresh()

func next_set() -> void:
	set_i = (set_i + 1) % 4
	refresh()

func reroll() -> void:
	salt += 1
	refresh()

func _unhandled_key_input(e: InputEvent) -> void:
	if not e.is_pressed() or e.is_echo():
		return
	match e.keycode:
		KEY_LEFT: step(-1)
		KEY_RIGHT: step(1)
		KEY_1, KEY_2, KEY_3, KEY_4: set_view(e.keycode - KEY_1)
		KEY_SPACE: reroll()
		KEY_S: next_set()
		KEY_L:
			labels = not labels
			refresh()

# Come nel gioco: la carta si disegna una volta sola in un SubViewport e diventa una texture.
func render_cards(cards: Array, cls: GDScript) -> Array:
	var vps := []
	for c in cards:
		var vp := SubViewport.new()
		vp.size = Vector2i(512, 716)
		vp.transparent_bg = true
		vp.msaa_2d = Viewport.MSAA_4X
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		vp.add_child(cls.new(c))
		add_child(vp)
		vps.append(vp)
	for i in 3:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var out := []
	for vp in vps:
		var im: Image = vp.get_texture().get_image()
		im.generate_mipmaps()
		out.append(ImageTexture.create_from_image(im))
		vp.queue_free()
	return out

func refresh() -> void:
	if busy:
		dirty = true
		return
	busy = true
	var v: Array = VARIANTS[variant]
	var cur_view := view
	bar_label.text = "%s — %s" % [v[0], v[1]]
	var cards := []
	var caps := []
	var r := RandomNumberGenerator.new()
	r.seed = salt * 77 + set_i
	match cur_view:
		0:
			for i in 6:
				cards.append(CardGen.make(set_i, i * 9 + 4, i, salt))
				caps.append(CardGen.RARITIES[i])
		1:
			var fl := [{}, {holo = true}, {full = true}, {err = true}, {holo = true, full = true}]
			caps = ["Normale", "Olografica ×2", "Full art ×3", "Errore di stampa ×5", "Olografica + Full art ×6"]
			if v[0] == "D":
				fl = [{}, {holo = true}, {full = true, rar = 4}, {full = true, rar = 5}, {full = true, holo = true, rar = 5}, {misprint = "name"}, {misprint = "stats"}, {misprint = "art"}]
				caps = ["Normale", "Olografica ×2", "Full art Segreta ×3", "Full art Leggendaria ×3", "Full art + Olografica ×6", "Errore: nome", "Errore: numeri", "Errore: illustrazione"]
			for i in fl.size():
				cards.append(CardGen.make(set_i, 33, fl[i].get("rar", 3), salt, fl[i]))
		_:
			for i in 24:
				var q := r.randf()
				var rar := 0 if q < 0.45 else (1 if q < 0.68 else (2 if q < 0.83 else (3 if q < 0.92 else (4 if q < 0.97 else 5))))
				if i == 10: rar = 5
				if i == 17: rar = 4
				cards.append(CardGen.make(set_i if cur_view == 2 else r.randi() % 4, i + 1, rar, salt, {holo = r.randf() < 0.08, full = rar == 5 or i == 17}))
	var t0 := Time.get_ticks_usec()
	var tex: Array = await render_cards(cards, v[2])
	var ms := (Time.get_ticks_usec() - t0) / 1000.0
	for ch in content.get_children():
		ch.queue_free()
	if world:
		world.queue_free()
		world = null
	mats.clear()
	belt.clear()
	hand = null
	match cur_view:
		0: _grid(cards, tex, caps, 6, 198)
		1: _grid(cards, tex, caps, 4 if cards.size() == 8 else 5, 194 if cards.size() == 8 else 238)
		2: _grid(cards, tex, [], 8, 144)
		3: _world(cards, tex)
	info.text = "%s   |   %d carte generate in %.0f ms" % ["set misti" if cur_view == 3 else CardGen.SETS[set_i].name, cards.size(), ms]
	busy = false
	if dirty:
		dirty = false
		refresh()

func _mat(sh: Shader, c: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("holo", float(c.holo))
	m.set_shader_parameter("err", float(c.err))
	if VARIANTS[variant][0] == "D": # riflessi solo sull illustrazione: la rarità resta leggibile
		var a := Rect2(0, 0, 512, 716) if c.full else Rect2(32, 96, 448, 448)
		m.set_shader_parameter("area", Vector4(a.position.x / 512, a.position.y / 716, a.end.x / 512, a.end.y / 716))
	mats.append(m)
	return m

func _grid(cards: Array, tex: Array, caps: Array, cols: int, w: float) -> void:
	var h := w * 716 / 512
	var gap := 10.0
	var vgap := 36.0 if caps.size() > cols else gap
	var rows := ceili(cards.size() / float(cols))
	var o := Vector2((1280 - cols * w - (cols - 1) * gap) / 2, maxf(28, (668 - rows * h - (rows - 1) * vgap) / 2 - 8))
	for i in cards.size():
		var t := TextureRect.new()
		t.texture = tex[i]
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		t.position = o + Vector2((i % cols) * (w + gap), (i / cols) * (h + vgap))
		t.size = Vector2(w, h)
		t.material = _mat(FX2D, cards[i])
		content.add_child(t)
		if labels and i < caps.size():
			var l := Label.new()
			l.text = caps[i]
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			l.position = t.position + Vector2(0, h + 4)
			l.size.x = w
			content.add_child(l)

# Retrobottega finto: nastro a 2 metri, scaffale a 4,5 metri, una carta in mano.
func _world(cards: Array, tex: Array) -> void:
	world = Node3D.new()
	add_child(world)
	var cam := Camera3D.new()
	cam.position = Vector3(0, 1.65, 0)
	cam.rotation_degrees.x = -13
	cam.fov = 70
	world.add_child(cam)
	cam.current = true
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("6b6478")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = 0.5
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	world.add_child(sun)
	_slab(Vector3(12, 0.1, 12), Vector3(0, -0.05, -4), Color("8a7a6a"))
	_slab(Vector3(8, 0.12, 0.6), Vector3(0, 0.6, -2.1), Color("3a3a42"))
	_slab(Vector3(8, 0.06, 0.05), Vector3(0, 0.68, -1.8), Color("e8b63a"))
	for y in [0.9, 1.5, 2.1]:
		_slab(Vector3(5, 0.05, 0.4), Vector3(0, y, -4.6), Color("a0724a"))
	for i in 8:
		var m := _card(cards[i], tex[i], 0.3)
		m.position = Vector3(-3.2 + i * 0.8, 0.8, -2.1)
		m.rotation_degrees.x = -50
		world.add_child(m)
		belt.append(m)
	for i in 15:
		var m := _card(cards[i + 9], tex[i + 9], 0.36)
		m.position = Vector3(-1.6 + (i % 5) * 0.8, [0.9, 1.5, 2.1][i / 5] + 0.28, -4.5)
		world.add_child(m)
	hand = _card(cards[8], tex[8], 0.2)
	cam.add_child(hand)
	hand.position = Vector3(0.36, -0.11, -0.55)

func _slab(s: Vector3, p: Vector3, col: Color) -> void:
	var m := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = s
	m.mesh = b
	m.position = p
	var mt := StandardMaterial3D.new()
	mt.albedo_color = col
	m.material_override = mt
	world.add_child(m)

func _card(c: Dictionary, t: Texture2D, w: float) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(w, w * 716 / 512)
	m.mesh = q
	var mt := _mat(FX3D, c)
	mt.set_shader_parameter("tex", t)
	m.material_override = mt
	return m

func _process(dt: float) -> void:
	var mx := clampf(get_global_mouse_position().x / 1280.0 - 0.5, -0.5, 0.5)
	for m in mats:
		m.set_shader_parameter("tilt", mx)
	for b in belt:
		b.position.x += dt * 0.35
		if b.position.x > 3.2:
			b.position.x -= 6.4
	if hand:
		hand.rotation_degrees = Vector3(0, -mx * 50 - 8, -4)
