# PROTOTIPO USA E GETTA
# Domanda: come appaiono i sei stili grafici dei set, su carta e bustina?
# Quattro gradi di stile (frecce sinistra/destra) in sei viste (1-6). Su/giù = stile da vicino o distanza dallo scaffale. Spazio = altre carte.
extends Control

const VARIANTS := [["A", "Solo illustrazione"], ["B", "Illustrazione + cornice"], ["C", "Tutta la carta"], ["D", "Carta di B, bustina di C"]]
const VIEWS := ["1 Stili", "2 Rarità", "3 Holo e Full", "4 Gli 11 set", "5 Scaffale", "6 Da vicino"]
const DIST := [1.2, 2.5, 4.0, 6.0]
const FX2D := preload("fx2d.gdshader")
const FX3D := preload("fx3d.gdshader")
const Card := preload("card.gd")
const Pack := preload("pack.gd")
var variant := 3
var view := 0
var pick := 0
var dist := 1
var salt := 1
var busy := false
var dirty := false
var mats: Array[ShaderMaterial] = []
var content: Control
var world: Node3D
var bar_label: Label
var info: Label
var cards := []
var caps := []

func _ready() -> void:
	RenderingServer.set_default_clear_color(Color("2c2a36"))
	content = Control.new()
	add_child(content)
	_build_bar()
	var args := OS.get_cmdline_user_args()
	if args.size() and args[0] == "--bench":
		await bench()
		get_tree().quit()
	elif args.size() >= 2 and args[0] == "--shots": # cartella, varianti, viste
		for v in (args[2] if args.size() > 2 else "012"):
			for w in (args[3] if args.size() > 3 else "012345"):
				variant = int(v)
				view = int(w)
				for k in ([0, 1, 2, 3, 4, 5] if view == 5 else ([1, 2] if view == 4 else [0])):
					pick = k
					if view == 4: dist = k
					await refresh()
					for i in 8: await get_tree().process_frame
					await RenderingServer.frame_post_draw
					get_viewport().get_texture().get_image().save_png("%s/%s%d_%d.png" % [args[1], VARIANTS[variant][0], view + 1, k])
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
	pc.offset_bottom = -6
	add_child(pc)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 8)
	pc.add_child(hb)
	_btn(hb, "<", step.bind(-1))
	bar_label = Label.new()
	bar_label.custom_minimum_size.x = 250
	bar_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hb.add_child(bar_label)
	_btn(hb, ">", step.bind(1))
	for i in VIEWS.size(): _btn(hb, VIEWS[i], set_view.bind(i))
	_btn(hb, "Su", updown.bind(-1))
	_btn(hb, "Giù", updown.bind(1))
	_btn(hb, "Altre (Spazio)", reroll)
	info = Label.new()
	info.position = Vector2(14, 1)
	info.add_theme_font_size_override("font_size", 13)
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

func updown(d: int) -> void:
	if view == 4: dist = clampi(dist + d, 0, DIST.size() - 1)
	elif view == 5: pick = posmod(pick + d, 6)
	else: return
	refresh()

func reroll() -> void:
	salt += 1
	refresh()

func _unhandled_key_input(e: InputEvent) -> void:
	if not e.is_pressed() or e.is_echo(): return
	match e.keycode:
		KEY_LEFT: step(-1)
		KEY_RIGHT: step(1)
		KEY_UP: updown(-1)
		KEY_DOWN: updown(1)
		KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6: set_view(e.keycode - KEY_1)
		KEY_SPACE: reroll()

# Come nel gioco: ogni carta si disegna una volta sola e diventa una texture. A gruppi di 8 per non riempire la memoria video.
func render_cards(list: Array, group := 8) -> Array:
	var out := []
	for start in range(0, list.size(), group):
		var vps := []
		for c in list.slice(start, start + group):
			var vp := _card_viewport(Pack.new(c) if c.pack else Card.new(c))
			vps.append(vp)
		for i in 3: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		for vp in vps:
			var im: Image = vp.get_texture().get_image()
			im.generate_mipmaps()
			out.append(ImageTexture.create_from_image(im))
			vp.queue_free()
	return out

func _card_viewport(node: Control) -> SubViewport:
	var vp := SubViewport.new()
	vp.size = Vector2i(512, 716)
	vp.transparent_bg = true
	vp.msaa_2d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.add_child(node)
	add_child(vp)
	return vp

func add(si: int, num: int, rar: int, flags := {}, cap := "") -> void:
	cards.append(CardGen.make(si, num, rar, salt, variant if variant < 3 else (2 if flags.get("pack", false) else 1), flags))
	caps.append(cap)

func refresh() -> void:
	if busy:
		dirty = true
		return
	busy = true
	bar_label.text = "%s — %s" % VARIANTS[variant]
	cards = []
	caps = []
	var w := view
	var g := []
	match w:
		0:
			for p in [false, true]:
				for i in 6: add(CardGen.STYLE_SET[i], 7 + i, i, {pack = p}, "" if p else CardGen.STYLES[i])
			g = [6, 204, 10]
		1:
			for row in 3:
				for i in 12: add(CardGen.STYLE_SET[row * 2 + i / 6], i % 6 * 9 + 4, i % 6)
			g = [12, 98, 6]
		2:
			for fl in [{holo = true}, {full = true}, {full = true, holo = true}]:
				for i in 6: add(CardGen.STYLE_SET[i], 21 + i, (2 if not fl.get("full", false) else (4 if i % 2 else 5)), fl)
			g = [6, 146, 24]
		3:
			for k in 3:
				for i in 11: add(i, k * 11 + 3, [0, 2, 3][k], {pack = k == 0})
			g = [11, 110, 5]
		4:
			for k in 3:
				for i in 11: add(i, k * 11 + 5, 0, {pack = true})
		5:
			var si: int = CardGen.STYLE_SET[pick]
			add(si, 12, 0, {pack = true})
			add(si, 13, 2)
			add(si, 14, 5, {full = true})
			g = [3, 400, 14]
	var t0 := Time.get_ticks_usec()
	var tex: Array = await render_cards(cards)
	var ms := (Time.get_ticks_usec() - t0) / 1000.0
	for ch in content.get_children(): ch.queue_free()
	if world:
		world.queue_free()
		world = null
	mats.clear()
	if w == 4: _world(tex)
	else: _grid(tex, g[0], g[1], g[2])
	info.text = ["Uno stile per colonna: carta e bustina", "Ogni riga: due stili, con le 6 rarità ciascuno", "Righe: Olografica, Full art, Full art olografica", "Ogni colonna è un set: bustina, Rara, Ultra rara", "Scaffale a %.1f m (su/giù cambia distanza)" % DIST[dist], "%s (su/giù cambia stile)" % CardGen.STYLES[pick]][w] + "   |   %d disegni in %.0f ms" % [cards.size(), ms]
	busy = false
	if dirty:
		dirty = false
		refresh()

func _mat(sh: Shader, c: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("holo", float(c.holo))
	m.set_shader_parameter("err", 0.0)
	var a := Rect2(0, 0, 512, 716) if c.full else Rect2(32, 96, 448, 448)
	m.set_shader_parameter("area", Vector4(a.position.x / 512, a.position.y / 716, a.end.x / 512, a.end.y / 716))
	mats.append(m)
	return m

func _grid(tex: Array, cols: int, w: float, gap: float) -> void:
	var h := w * 716 / 512
	var rows := ceili(cards.size() / float(cols))
	var top := 46.0 if caps[0] != "" else 24.0
	if rows * h + (rows - 1) * gap > 664 - top:
		w *= (664 - top - (rows - 1) * gap) / (rows * h)
		h = w * 716 / 512
	var o := Vector2((1280 - cols * w - (cols - 1) * gap) / 2, top)
	for i in cards.size():
		var t := TextureRect.new()
		t.texture = tex[i]
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		t.position = o + Vector2((i % cols) * (w + gap), (i / cols) * (h + gap))
		t.size = Vector2(w, h)
		if not cards[i].pack: t.material = _mat(FX2D, cards[i])
		content.add_child(t)
		if caps[i] != "":
			var l := Label.new()
			l.text = caps[i]
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			l.position = t.position + Vector2(0, -25)
			l.size.x = w
			content.add_child(l)

# Scaffale finto del negozio: 3 ripiani con tutti gli 11 set, altezza degli occhi 1,65 m.
func _world(tex: Array) -> void:
	world = Node3D.new()
	add_child(world)
	var cam := Camera3D.new()
	cam.position = Vector3(0, 1.65, DIST[dist])
	cam.fov = 70
	cam.rotation_degrees.x = -rad_to_deg(atan(0.4 / DIST[dist]))
	world.add_child(cam)
	cam.current = true
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("cfc6b8")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color.WHITE
	env.ambient_light_energy = 0.55
	var we := WorldEnvironment.new()
	we.environment = env
	world.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.light_energy = 0.5
	world.add_child(sun)
	_slab(Vector3(14, 0.1, 14), Vector3(0, -0.05, 2), Color("b59b7a"))
	_slab(Vector3(2.5, 2.1, 0.05), Vector3(0, 1.05, -0.22), Color("e9e2d4"))
	for y in [0.75, 1.1, 1.45, 1.8]: _slab(Vector3(2.5, 0.03, 0.3), Vector3(0, y, -0.05), Color("a0724a"))
	for row in 3: # ogni riga mette i set in un ordine diverso
		for i in 11:
			var si: int = [i, (i * 4 + 2) % 11, (i * 7 + 5) % 11][row]
			var m := MeshInstance3D.new()
			var q := QuadMesh.new()
			q.size = Vector2(0.19, 0.266)
			m.mesh = q
			var mt := StandardMaterial3D.new()
			mt.albedo_texture = tex[row * 11 + si]
			mt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			m.material_override = mt
			m.position = Vector3(-1.1 + i * 0.22, [1.6, 1.25, 0.9][row], 0.02)
			m.rotation_degrees.x = -6
			world.add_child(m)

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

func _process(_dt: float) -> void:
	var mx := clampf(get_global_mouse_position().x / 1280.0 - 0.5, -0.5, 0.5)
	for m in mats: m.set_shader_parameter("tilt", mx)

# Costo di una carta per stile, una alla volta: CPU per costruirla, GPU (foto 3D + disegno), totale a muro.
func bench() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for warm in 2:
		for full in [false, true]:
			for st in 6:
				var cpu := []
				var gpu := []
				var wall := []
				for k in 24:
					var c := CardGen.make(CardGen.STYLE_SET[st], k + 1, k % 6, 3, 1, {full = full})
					var t0 := Time.get_ticks_usec()
					var card := Card.new(c)
					var vp := _card_viewport(card)
					cpu.append((Time.get_ticks_usec() - t0) / 1000.0)
					var rids := [vp.get_viewport_rid(), card.sv.get_viewport_rid()]
					for r in rids: RenderingServer.viewport_set_measure_render_time(r, true)
					for i in 3: await get_tree().process_frame
					await RenderingServer.frame_post_draw
					vp.get_texture().get_image().generate_mipmaps()
					wall.append((Time.get_ticks_usec() - t0) / 1000.0)
					for i in 3: await get_tree().process_frame
					gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(rids[0]) + RenderingServer.viewport_get_measured_render_time_gpu(rids[1]))
					vp.queue_free()
				for a in [cpu, gpu, wall]: a.sort()
				if warm: print("%-9s %-5s  costruzione %.1f ms  GPU %.2f ms  totale %.1f ms (max %.1f)" % [CardGen.STYLES[st], "full" if full else "", cpu[12], gpu[12], wall[12], wall[23]])
