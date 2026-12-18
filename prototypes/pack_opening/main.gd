# PROTOTIPO USA E GETTA
# Domanda: che sensazione dà aprire una bustina al banco da lavoro?
# Tre modi di aprire (frecce sinistra/destra): A mazzetto in mano, B carte coperte sul banco, C scalata.
extends Node3D

const FLOWS := [["A", "Mazzetto in mano", preload("flow_a.gd")], ["B", "Coperte sul banco", preload("flow_b.gd")], ["C", "La scalata", preload("flow_c.gd")], ["D", "Strappo A + scalata C", preload("flow_d.gd")]]
const ART := preload("art.gd")
const CARD := preload("variant_d.gd")
const FX := preload("card3d.gdshader")
const RAYS := preload("rays.gdshader")
const LEVELS := [["nessuno", 1.0, 1], ["liv. 1: più veloce", 1.4, 1], ["liv. 2: ancora più veloce", 1.9, 1], ["liv. 3: 3 bustine insieme", 2.2, 3], ["liv. 4: 5 bustine insieme", 2.6, 5]]
const VALUE := [0.05, 0.25, 1.5, 8.0, 40.0, 250.0]
const CW := 0.2
const CH := 0.2 * 716 / 512

var variant := 3
var level := 0
var brake := 3 # rarità da cui la raffica si ferma
var force := -1
var force_holo := false
var rush := false
var need_release := false
var showing := 0
var flow: Flow
var pool := [[], [], [], [], [], []]
var snd: Snd
var cam: Camera3D
var env: Environment
var sun: DirectionalLight3D
var lamp: OmniLight3D
var glow_l: OmniLight3D
var rays: MeshInstance3D
var back_tex: Texture2D
var pack_tex: Texture2D
var strip_mesh: Mesh
var body_mesh: Mesh
var mats := []
var piles := [[], []]
var shaking := 0.0
var opened := 0
var found := 0.0
var times: Array = []
var seen := {}
var bar_label: Label
var lvl_label: Label
var stats: Label
var hint_l: Label
var banner: Label
var banner2: Label
var brake_btn: Button

func _ready() -> void:
	randomize()
	_world()
	_ui()
	snd = Snd.new()
	add_child(snd)
	banner.text = "Preparo le carte…"
	await _make_pool()
	banner.text = ""
	var args := OS.get_cmdline_user_args()
	if "--mouse" in args:
		_mouse_test()
	elif args.size() >= 2 and args[0] == "--shots":
		_auto(args[1])
	else:
		restart()

# ---------- carte ----------
func _make_pool() -> void:
	var defs := []
	var counts := [14, 9, 7, 5, 4, 2]
	for r in 6:
		for i in counts[r]:
			defs.append(CardGen.make(1, defs.size() + 1, r, 1, {full = r == 5 or (r == 4 and i == 0)}))
	for i in range(0, defs.size(), 6):
		var part := defs.slice(i, i + 6)
		var tex: Array = await _render(part.map(func(c): return CARD.new(c)))
		for j in part.size():
			pool[part[j].rarity].append({c = part[j], tex = tex[j]})
	var hero := CardGen.make(1, 41, 5, 1)
	var t: Array = await _render([ART.new(hero, "back"), ART.new(hero, "pack")])
	back_tex = t[0]
	pack_tex = t[1]
	strip_mesh = _foil(0.0, 0.13)
	body_mesh = _foil(0.13, 1.0)

func _render(nodes: Array) -> Array:
	var vps := []
	for n in nodes:
		var vp := SubViewport.new()
		vp.size = Vector2i(512, 716)
		vp.transparent_bg = true
		vp.msaa_2d = Viewport.MSAA_4X
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		vp.add_child(n)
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

func take() -> Array:
	var out := []
	for p in multi():
		for i in 5:
			var r := 0
			if i == 4:
				var q := randf()
				r = 1 if q < 0.6 else (2 if q < 0.88 else (3 if q < 0.97 else (4 if q < 0.997 else 5)))
				if force >= 0 and p == 0:
					r = force
					force = -1
			var src: Dictionary = pool[r].pick_random()
			var holo := randf() < 0.04 or (i == 4 and p == 0 and force_holo)
			if i == 4 and p == 0:
				force_holo = false
			out.append({rar = r, slot = i == 4, c = src.c, tex = src.tex, holo = holo, value = VALUE[r] * (2.0 if holo else 1.0) * (3.0 if src.c.full else 1.0)})
	return out

func make_card(d: Dictionary, up: bool) -> Node3D:
	var k := Node3D.new()
	var f := MeshInstance3D.new()
	f.name = "face"
	var q := QuadMesh.new()
	q.size = Vector2(CW, CH)
	f.mesh = q
	var mt := ShaderMaterial.new()
	mt.shader = FX
	mt.set_shader_parameter("tex", d.tex)
	mt.set_shader_parameter("back", back_tex)
	mt.set_shader_parameter("holo", float(d.holo))
	var a := Rect2(0, 0, 512, 716) if d.c.full else Rect2(32, 96, 448, 448)
	mt.set_shader_parameter("area", Vector4(a.position.x / 512, a.position.y / 716, a.end.x / 512, a.end.y / 716))
	f.material_override = mt
	mats.append(weakref(mt))
	if not up:
		f.rotation.y = PI
	k.add_child(f)
	k.set_meta("d", d)
	return k

# Busta: cuscino leggero, divisa in corpo e striscia da strappare.
func _foil(v0: float, v1: float) -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := CW * 1.1
	var h := CH * 1.12
	var nx := 12
	var ny := 14
	for side in [1.0, -1.0]:
		for i in nx:
			for j in ny:
				var q := []
				for o in [[0, 0], [1, 0], [1, 1], [0, 1]]:
					var u: float = (i + o[0]) / float(nx)
					var v: float = lerpf(v0, v1, (j + o[1]) / float(ny))
					var b: float = pow(maxf(0, (1 - pow(2 * u - 1, 4)) * (1 - pow(2 * v - 1, 6))), 0.7) * 0.011
					q.append([Vector3((u - 0.5) * w, (0.5 - v) * h, side * b), Vector2(u, v)])
				for t in ([0, 1, 2, 0, 2, 3] if side > 0 else [0, 2, 1, 0, 3, 2]):
					st.set_uv(q[t][1])
					st.add_vertex(q[t][0])
	st.generate_normals()
	return st.commit()

func make_pack() -> Node3D:
	var p := Node3D.new()
	var mt := StandardMaterial3D.new()
	mt.albedo_texture = pack_tex
	mt.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	mt.metallic = 0.25
	mt.roughness = 0.35
	mt.cull_mode = BaseMaterial3D.CULL_DISABLED
	for n in [["body", body_mesh], ["strip", strip_mesh]]:
		var mi := MeshInstance3D.new()
		mi.name = n[0]
		mi.mesh = n[1]
		mi.material_override = mt
		p.add_child(mi)
	return p

func foil_away(p: Node3D) -> void:
	for n in ["body", "strip"]:
		var f: Node3D = p.get_node(n)
		f.reparent(self)
		var tw := create_tween().set_parallel()
		var s := 1.0 if n == "strip" else -1.0
		tw.tween_property(f, "position", f.position + Vector3(0.5 * s + randf_range(-0.1, 0.1), -0.45 + 0.35 * maxf(s, 0), 0.25), 0.45 / spd()).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
		tw.tween_property(f, "rotation", f.rotation + Vector3(1.5, 0.5, -2.5 * s), 0.45 / spd())
		tw.chain().tween_callback(f.queue_free)
	p.queue_free()

# ---------- posti ----------
func multi() -> int:
	return LEVELS[level][2]

func spd() -> float:
	return LEVELS[level][1] * (2.4 if rushing() else 1.0)

# raffica = Spazio tenuto: le bustine si aprono una dopo l'altra da sole. Si sblocca con Mani liv. 2 (in D).
func rushing() -> bool:
	return rush and not need_release and (level >= 2 or variant != 3)

func hold_xf(x: float, y: float, dist: float, roll := 0.0) -> Transform3D:
	return Transform3D(cam.global_basis * Basis(Vector3.BACK, roll), cam.position + cam.global_basis * Vector3(x, y, -dist))

func table_xf(x: float, z: float, yaw := 0.0, h := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, -PI / 2), Vector3(x, 0.91 + h, z))

func crate_xf() -> Transform3D:
	return table_xf(-0.62, -0.12, 0.3, 0.16)

func hit(k: Node3D, p: Vector2) -> bool:
	var pts := PackedVector2Array()
	for o in [Vector3(-CW, -CH, 0), Vector3(CW, -CH, 0), Vector3(CW, CH, 0), Vector3(-CW, CH, 0)]:
		pts.append(cam.unproject_position(k.global_transform * (o * 0.5)))
	return Geometry2D.is_point_in_polygon(p, pts)

func to_tray(k: Node3D, delay := 0.0) -> void:
	var d: Dictionary = k.get_meta("d")
	found += d.value
	if d.rar >= 2:
		seen[d.c.num] = true
	k.reparent(self)
	var g := 1 if d.rar >= 2 else 0
	var pile: Array = piles[g]
	pile.append(k)
	if pile.size() > 25:
		pile.pop_front().queue_free()
	for i in pile.size(): # la pila si abbassa quando ne esce una dal fondo
		if pile[i] != k and pile[i].has_meta("flat"):
			pile[i].position.y = 0.915 + i * 0.0022
	var n := pile.size()
	var tw := create_tween()
	tw.tween_interval(delay + 0.001)
	tw.tween_property(k, "transform", table_xf([0.6, 0.58][g], [0.16, -0.17][g], randf_range(-0.15, 0.15), 0.005 + n * 0.0022), 0.22 / minf(spd(), 2.5)).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_callback(func(): k.set_meta("flat", true); snd.play("r0", randf_range(0.8, 1.1), -16))

func pack_done(sec: float, n: int) -> void:
	opened += n
	times.append([sec + 0.16 / spd(), n])
	if times.size() > 10:
		times.pop_front()

# ---------- rivelazione: l'enfasi cresce con la rarità ----------
func reveal_small(k: Node3D) -> void:
	var d: Dictionary = k.get_meta("d")
	if d.rar >= 1 or d.holo:
		snd.play("r2" if d.holo else "r1", 1.5 if d.holo else 1.0, -8)
		sparks(k.global_position, Color.WHITE if d.holo else CardGen.RAR_COL[1], 8, 0.35)

func reveal(k: Node3D, climbed := false) -> void:
	var d: Dictionary = k.get_meta("d")
	var r: int = d.rar
	var big := r >= brake
	if big and rushing():
		need_release = true # freno: per le carte grosse la raffica si ferma
	var s := 1.0 if r >= 3 else spd()
	var f: Node3D = k.get_node("face")
	showing += 1
	if r < 3 and not climbed: # via i raggi della carta precedente
		rays.visible = false
		dim(1.0)
	if r >= 3 and not climbed: # attesa: buio, battiti, la carta trema
		dim([0, 0, 0, 0.4, 0.22, 0.1][r])
		for b in r - 2:
			snd.play("drum", 0.9 + b * 0.12, -2)
			shake(0.003 + b * 0.002, 0.15)
			var tb := k.create_tween()
			tb.tween_property(k, "scale", Vector3.ONE * 1.06, 0.07)
			tb.tween_property(k, "scale", Vector3.ONE, 0.2)
			await tb.finished
	if r == 5: # la Leggendaria: silenzio totale prima di girarsi
		dim(0.03)
		var t5 := k.create_tween()
		t5.tween_interval(0.55)
		await t5.finished
	if k.has_node("stars"):
		k.get_node("stars").queue_free()
	if f.rotation.y > 0.1:
		snd.play("swish", 1.0, -8)
		var tw := k.create_tween()
		tw.tween_property(f, "rotation:y", 0.0, [0.2, 0.2, 0.24, 0.3, 0.36, 0.5][r] / s).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		var half := k.create_tween()
		half.tween_interval([0.1, 0.1, 0.12, 0.14, 0.16, 0.2][r] / s)
		await half.finished
	var col: Color = CardGen.RAR_COL[r]
	snd.play("r%d" % r, 1.0, [-14, -8, -6, -3, 0, 2][r])
	if d.holo:
		snd.play("r2", 1.8, -8)
	if r >= 1:
		sparks(k.global_position, col, [0, 6, 18, 45, 90, 220][r], [0, 0.35, 0.5, 0.8, 1.1, 1.5][r])
	if r >= 2:
		glow(col, [0, 0, 0.5, 0.8, 1.1, 1.5][r])
	if r >= 3:
		shake([0, 0, 0, 0.008, 0.016, 0.03][r], [0, 0, 0, 0.2, 0.35, 0.6][r])
		_rays(k, col, [0, 0, 0, 0.4, 0.5, 0.6][r])
	if r >= 2:
		var eur := ("%.2f €" % d.value).replace(".", ",")
		banner.text = d.c.name + ("  ✦ OLOGRAFICA" if d.holo else "")
		banner.add_theme_color_override("font_color", col.lightened(0.25))
		banner.add_theme_font_size_override("font_size", [0, 0, 30, 40, 50, 66][r])
		banner2.text = "%s · %s%s" % [CardGen.RARITIES[r], eur, "" if seen.has(d.c.num) else "  ·  NUOVA!"]
		banner.scale = Vector2.ONE * 1.4
		create_tween().tween_property(banner, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var te := k.create_tween()
	te.tween_interval([0.1, 0.12, 0.25, 0.7, 1.1, 2.2][r] / s)
	await te.finished
	showing -= 1

func calm() -> void:
	banner.text = ""
	banner2.text = ""
	rays.visible = false
	dim(1.0)
	glow(Color.WHITE, 0.0)

func dim(v: float) -> void:
	var tw := create_tween().set_parallel()
	tw.tween_property(env, "ambient_light_energy", 0.5 * v, 0.2)
	tw.tween_property(env, "background_energy_multiplier", v, 0.2)
	tw.tween_property(sun, "light_energy", 0.8 * v, 0.2)
	tw.tween_property(lamp, "light_energy", 1.0 * v, 0.2)

func glow(c: Color, e: float) -> void:
	glow_l.light_color = c
	create_tween().tween_property(glow_l, "light_energy", e, 0.12)

func _rays(k: Node3D, c: Color, pw: float) -> void:
	rays.visible = true
	rays.global_transform = k.global_transform.orthonormalized().translated_local(Vector3(0, 0, -0.05))
	var mt: ShaderMaterial = rays.material_override
	mt.set_shader_parameter("col", c)
	create_tween().tween_method(func(v): mt.set_shader_parameter("power", v), 0.0, pw, 0.25)

func aura() -> Node3D:
	var mi := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.42, 0.5)
	mi.mesh = q
	mi.position.z = -0.004
	var mt := ShaderMaterial.new()
	mt.shader = RAYS
	mt.set_shader_parameter("col", Color("ffe9a8"))
	mt.set_shader_parameter("power", 0.9)
	mi.material_override = mt
	return mi

func star(c: Color) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 10:
		st.add_vertex(Vector3.ZERO)
		for j in [i + 1, i]:
			var a: float = PI / 2 + PI * j / 5.0
			st.add_vertex(Vector3(cos(a), sin(a), 0) * (0.018 if j % 2 == 0 else 0.008))
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var mt := StandardMaterial3D.new()
	mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mt.cull_mode = BaseMaterial3D.CULL_DISABLED
	mt.albedo_color = c
	mi.material_override = mt
	return mi

func sparks(p: Vector3, c: Color, n: int, force_v: float) -> void:
	var e := CPUParticles3D.new()
	e.mesh = star(c).mesh
	var mt := StandardMaterial3D.new()
	mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mt.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mt.cull_mode = BaseMaterial3D.CULL_DISABLED
	mt.vertex_color_use_as_albedo = true
	e.material_override = mt
	e.color = c.lightened(0.2)
	e.amount = maxi(n, 1)
	e.one_shot = true
	e.explosiveness = 0.95
	e.lifetime = 0.5 + force_v * 0.6
	e.spread = 180
	e.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	e.emission_sphere_radius = 0.07
	e.initial_velocity_min = force_v * 0.4
	e.initial_velocity_max = force_v * 1.1
	e.gravity = Vector3(0, -0.9, 0.2)
	e.damping_min = 0.4
	e.damping_max = 0.9
	e.angle_min = -180
	e.angle_max = 180
	e.scale_amount_min = 0.3
	e.scale_amount_max = 0.9
	var cv := Curve.new()
	cv.add_point(Vector2(0, 1))
	cv.add_point(Vector2(0.6, 0.8))
	cv.add_point(Vector2(1, 0))
	e.scale_amount_curve = cv
	add_child(e)
	# dietro la carta, così la pioggia di stelle non copre il disegno
	e.global_position = p - cam.global_basis.z * (0.09 if p.y > 1.0 else 0.0)
	e.emitting = true
	e.finished.connect(e.queue_free)

func shake(a: float, _t: float) -> void:
	shaking = maxf(shaking, a)

# ---------- scena ----------
func _world() -> void:
	cam = Camera3D.new()
	cam.position = Vector3(0, 1.72, 0.56)
	cam.fov = 55
	add_child(cam)
	cam.look_at(Vector3(0, 0.9, 0.0))
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("4a4356")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("dcd6ff")
	env.ambient_light_energy = 0.5
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-60, 25, 0)
	sun.light_energy = 0.8
	sun.shadow_enabled = true
	add_child(sun)
	lamp = OmniLight3D.new()
	lamp.position = Vector3(-0.45, 1.5, -0.25)
	lamp.light_color = Color("ffd9a0")
	lamp.omni_range = 2.5
	add_child(lamp)
	glow_l = OmniLight3D.new()
	glow_l.position = Vector3(0, 1.35, 0.1)
	glow_l.omni_range = 2.5
	glow_l.light_energy = 0
	add_child(glow_l)
	_box(Vector3(6, 0.1, 5), Vector3(0, -0.05, 0), Color("6d6258"))
	_box(Vector3(1.9, 0.06, 0.95), Vector3(0, 0.87, 0.02), Color("a9764a"))
	for i in 4:
		_box(Vector3(1.9, 0.002, 0.004), Vector3(0, 0.901, -0.26 + i * 0.19), Color("8c5f3a"))
	_box(Vector3(0.62, 0.004, 0.5), Vector3(0, 0.903, 0.06), Color("3f7a6a")) # tappetino
	_box(Vector3(0.3, 0.012, 0.66), Vector3(0.6, 0.906, 0.0), Color("5b4030")) # vassoio
	# cassetta del deposito con le bustine
	_box(Vector3(0.3, 0.02, 0.4), Vector3(-0.64, 0.91, -0.1), Color("3b4a63"))
	for x in [-0.79, -0.49]:
		_box(Vector3(0.015, 0.14, 0.4), Vector3(x, 0.97, -0.1), Color("4c5f80"))
	for z in [-0.3, 0.1]:
		_box(Vector3(0.3, 0.14, 0.015), Vector3(-0.64, 0.97, z), Color("4c5f80"))
	for i in 7:
		_box(Vector3(0.21, 0.016, 0.29), Vector3(-0.64 + randf_range(-0.01, 0.01), 0.93 + i * 0.017, -0.1), [Color("e0662f"), Color("d8dde6")][i % 2])
	rays = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(1.5, 1.5)
	rays.mesh = q
	var mt := ShaderMaterial.new()
	mt.shader = RAYS
	rays.material_override = mt
	rays.visible = false
	add_child(rays)

func _box(s: Vector3, p: Vector3, c: Color) -> void:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = s
	mi.mesh = b
	mi.position = p
	var mt := StandardMaterial3D.new()
	mt.albedo_color = c
	mt.roughness = 0.9
	mi.material_override = mt
	add_child(mi)

# ---------- interfaccia del prototipo ----------
func _ui() -> void:
	var ui := Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var cl := CanvasLayer.new()
	add_child(cl)
	cl.add_child(ui)
	banner = _label(ui, 12, 40, 12)
	banner.pivot_offset = Vector2(640, 40)
	banner2 = _label(ui, 88, 24, 8)
	hint_l = _label(ui, 628, 18, 6)
	stats = Label.new()
	stats.position = Vector2(14, 10)
	stats.add_theme_font_size_override("font_size", 14)
	stats.add_theme_constant_override("outline_size", 5)
	stats.add_theme_color_override("font_outline_color", Color("14101c"))
	ui.add_child(stats)
	var pc := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("111018")
	sb.set_corner_radius_all(20)
	sb.set_content_margin_all(6)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	pc.add_theme_stylebox_override("panel", sb)
	pc.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	pc.grow_horizontal = Control.GROW_DIRECTION_BOTH
	pc.grow_vertical = Control.GROW_DIRECTION_BEGIN
	pc.offset_bottom = -8
	ui.add_child(pc)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 8)
	pc.add_child(hb)
	_btn(hb, "<", step.bind(-1))
	bar_label = Label.new()
	bar_label.custom_minimum_size.x = 190
	bar_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hb.add_child(bar_label)
	_btn(hb, ">", step.bind(1))
	_btn(hb, "Mani −", set_level.bind(-1))
	lvl_label = Label.new()
	lvl_label.custom_minimum_size.x = 210
	lvl_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hb.add_child(lvl_label)
	_btn(hb, "Mani +", set_level.bind(1))
	brake_btn = _btn(hb, "", cycle_brake)
	_btn(hb, "Audio", func(): snd.mute = not snd.mute)

func _label(p: Control, y: float, fs: int, ol: int) -> Label:
	var l := Label.new()
	l.position = Vector2(0, y)
	l.size = Vector2(1280, 80)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_constant_override("outline_size", ol)
	l.add_theme_color_override("font_outline_color", Color("14101c"))
	p.add_child(l)
	return l

func _btn(p: Node, t: String, f: Callable) -> Button:
	var b := Button.new()
	b.text = t
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(f)
	p.add_child(b)
	return b

func step(d: int) -> void:
	variant = posmod(variant + d, 4)
	restart()

func set_level(d: int) -> void:
	level = clampi(level + d, 0, 4)
	restart()

func cycle_brake() -> void:
	brake = 2 + (brake - 1) % 4 # Rara, Ultra rara, Segreta, Leggendaria

func restart() -> void:
	if flow:
		flow.queue_free()
	calm()
	times.clear()
	showing = 0
	need_release = false
	flow = FLOWS[variant][2].new()
	flow.m = self
	add_child(flow)
	flow.begin()

func _unhandled_input(e: InputEvent) -> void:
	if flow == null:
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			flow.press(e.position)
		else:
			flow.release(e.position)
	elif e is InputEventMouseMotion:
		flow.drag(e.position)
	elif e is InputEventKey and not e.echo:
		if e.keycode == KEY_SPACE:
			rush = e.pressed
			need_release = false
		elif e.pressed:
			match e.keycode:
				KEY_LEFT: step(-1)
				KEY_RIGHT: step(1)
				KEY_UP: set_level(1)
				KEY_DOWN: set_level(-1)
				KEY_F: cycle_brake()
				KEY_2, KEY_3, KEY_4, KEY_5, KEY_6: force = e.keycode - KEY_1
				KEY_7: force_holo = true

func _process(dt: float) -> void:
	var mx := clampf(get_viewport().get_mouse_position().x / 1280.0 - 0.5, -0.5, 0.5)
	mats = mats.filter(func(w): return w.get_ref() != null)
	for w in mats:
		w.get_ref().set_shader_parameter("tilt", mx)
	shaking = move_toward(shaking, 0, dt * 0.05)
	cam.h_offset = randf_range(-1, 1) * shaking
	cam.v_offset = randf_range(-1, 1) * shaking
	if rushing() and flow and showing == 0:
		flow.advance()
	bar_label.text = "%s — %s" % [FLOWS[variant][0], FLOWS[variant][1]]
	lvl_label.text = "Mani: " + LEVELS[level][0]
	brake_btn.text = "Freno (F): " + CardGen.RARITIES[brake]
	hint_l.text = flow.hint() if flow else ""
	if need_release:
		hint_l.text = "Raffica fermata: lascia e ripremi Spazio"
	var sec := 0.0
	var n := 0
	for t in times:
		sec += t[0]
		n += t[1]
	stats.text = "Bustine aperte: %d    Valore trovato: %s €\nRitmo: %s\n\nSpazio tenuto: raffica\n← → modo di aprire\n↑ ↓ Mani da prestigiatore\n2–6 prossima rarità\n7 prossima olografica" % [opened, ("%.2f" % found).replace(".", ","), ("%.1f s a bustina (media ultime %d)" % [sec / n, n]).replace(".", ",") if n else "—"]

# ---------- prova automatica: ritmo e screenshot ----------
func _shot(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)

func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _auto(dir: String) -> void:
	snd.mute = false
	for v in [3]: # scatti: una Leggendaria, una Segreta, e 5 bustine insieme
		variant = v
		for rr in [5]:
			level = 0
			force = rr
			restart()
			for i in 34:
				await _wait(0.2)
				if flow.state in ["deck", "pack", "spread"]:
					flow.advance()
				await _shot("%s/%s_r%d_%02d.png" % [dir, FLOWS[v][0], rr, i])
		level = 4
		force = 4
		restart()
		for i in 24:
			await _wait(0.2)
			if flow.state in ["deck", "pack", "spread"]:
				flow.advance()
			await _shot("%s/%s_m5_%02d.png" % [dir, FLOWS[v][0], i])
	if not "ritmo" in OS.get_cmdline_user_args(): # prova del ritmo solo su richiesta
		get_tree().quit()
		return
	for v in [3]: # ritmo: giocatore svelto ma umano (una azione ogni 0,25 s) e raffica
		for lv in 5:
			for ru in [false, true]:
				variant = v
				level = lv
				rush = ru
				opened = 0
				restart()
				var t := Time.get_ticks_msec()
				while Time.get_ticks_msec() - t < 8000:
					if ru:
						need_release = false
						await get_tree().process_frame
					else:
						if flow.state != "wait" and showing == 0:
							flow.advance()
						await _wait(0.25)
				print("RITMO %s mani %d %s: %.2f s a bustina (%d)" % [FLOWS[v][0], lv, "raffica" if ru else "a mano", 8.0 / maxi(opened, 1), opened])
	get_tree().quit()

func _mouse(p: Vector2, btn := -1) -> void:
	var e: InputEvent
	if btn < 0:
		e = InputEventMouseMotion.new()
	else:
		e = InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = btn == 1
	e.position = p
	e.global_position = p
	Input.parse_input_event(e)
	await get_tree().process_frame

func _until(st: String) -> bool:
	for i in 900:
		if flow.state == st:
			return true
		await get_tree().process_frame
	print("MOUSE ", FLOWS[variant][0], " bloccato: atteso ", st, " trovato ", flow.state)
	return false

func _click(p: Vector2) -> void:
	await _mouse(p, 1)
	await _mouse(p, 0)

func _mouse_test() -> void:
	var mid := Vector2(640, 360)
	for v in [3, 2]:
		for lv in [0, 4]:
			variant = v
			level = lv
			opened = 0
			restart()
			for n in 3:
				await _until("pack")
				match v:
					3:
						await _mouse(Vector2(450, 200), 1)
						for i in 20:
							await _mouse(Vector2(450 + i * 15, 200))
						await _mouse(Vector2(740, 200), 0)
					0:
						await _mouse(Vector2(450, 200), 1)
						for i in 20:
							await _mouse(Vector2(450 + i * 15, 200))
						await _mouse(Vector2(740, 200), 0)
						for i in 900:
							if flow.state == "shown": break
							if flow.state == "deck": await _click(mid)
							await get_tree().process_frame
					1:
						await _click(mid)
						await _until("spread")
						for i in 900: # avanti e indietro sulle carte
							if flow.state == "shown": break
							await _mouse(Vector2(640 + 420 * sin(i * 0.05), 370))
					2:
						await _mouse(mid, 1)
						await _until("climb")
						await _mouse(mid, 0)
				await _until("shown")
				await _click(mid)
			print("MOUSE ", FLOWS[v][0], " mani ", lv, ": aperte ", opened)
	get_tree().quit()
