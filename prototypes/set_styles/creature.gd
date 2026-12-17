# PROTOTIPO USA E GETTA. Fotografa la creatura: STESSI modelli per tutti gli stili, cambiano materiali e filtro.
class_name Creature extends SubViewport

const INK := Color("241c2b")
const POST := preload("post.gdshader")
const STONE := preload("stone.gdshader")
var c: Dictionary
var root: Node3D
var style: int
var role := "body" # body, gold (accessori e corna), eye, wall (fondale)

func _init(card: Dictionary) -> void:
	c = card
	style = c.style
	own_world_3d = true
	size = Vector2i(1024, 1432) if c.full else Vector2i(896, 896)
	msaa_3d = Viewport.MSAA_4X
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var s: Dictionary = CardGen.SETS[c.set_i]
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = s.bg[0].lerp(s.bg[1], 0.3)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("cfd6ff") if style != 4 else Color("fff0d8")
	env.ambient_light_energy = 0.55
	if style == 3:
		env.glow_enabled = true
		env.glow_intensity = 0.9
		env.glow_bloom = 0.05
		env.glow_hdr_threshold = 0.6
		env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	if style == 4: # parete di museo: il colore del set, smorzato
		env.background_color = s.bg[1].darkened(0.5).lerp(Color("4a3b34"), 0.3)
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 38, 0)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	add_child(sun)
	root = Node3D.new()
	root.rotation_degrees.y = -16 if c.num % 2 else 16
	add_child(root)
	var top := _creature(s)
	# inquadratura adattata all'altezza: l'accessorio non finisce sotto il nome
	var cam := Camera3D.new()
	var lo := -0.45
	var span := maxf(top + 0.15 - lo, 4.1)
	if c.full:
		span = maxf(span, 4.6) / 0.62
		lo -= span * 0.27
	cam.position = Vector3(0, lo + span / 2, 8.2)
	cam.fov = rad_to_deg(2 * atan(span / 2 / 8.2))
	add_child(cam)
	if style in [1, 2, 3, 5]:
		var q := MeshInstance3D.new()
		var qm := QuadMesh.new()
		qm.size = Vector2(2, 2)
		q.mesh = qm
		var m := ShaderMaterial.new()
		m.shader = POST
		m.set_shader_parameter("style", style)
		m.set_shader_parameter("bg0", s.bg[0])
		m.set_shader_parameter("bg1", s.bg[1])
		q.material_override = m
		q.extra_cull_margin = 1000
		q.position = Vector3(0, 1.5, 0)
		add_child(q)

func _creature(s: Dictionary) -> float:
	role = "wall"
	_m(_cyl(1.75, 1.9, 0.3, 12), Vector3(0, -0.15, 0), s.bg[1])
	_m(_cyl(1.5, 1.5, 0.06, 12), Vector3(0, 0.02, 0), s.bg[1].lightened(0.25))
	var r := RandomNumberGenerator.new()
	r.seed = c.seed
	for i in 7:
		var a := PI + 0.15 + (PI - 0.3) * i / 6.0
		_prop(r, i, s, Vector3(cos(a) * 2.6, 0, sin(a) * 2.2 - 1.3), r.randf_range(1.6, 4.0))
	role = "body"
	var col: Color = c.col
	var bw: float = 0.95 * c.wide
	var bh: float = 1.05 * c.tall
	var y := 1.25
	var body: Mesh
	match c.body:
		0: body = _cyl(0.55, 1.0, 1.9, 9)
		1: body = _box(Vector3(1.75, 1.75, 1.4))
		2: body = _cap(0.75, 2.4)
		3: body = _cyl(1.0, 0.45, 1.9, 9)
		_: body = _sph(1.0, 9, 6)
	_m(body, Vector3(0, y, 0), col, Vector3(bw, bh, bw))
	var top: float = y + bh * [0.95, 0.875, 1.2, 0.95, 1.0][c.body]
	var fz: float = bw * [0.72, 0.7, 0.72, 0.82, 0.93][c.body]
	if c.pattern == 0:
		_m(_sph(0.5, 8, 5), Vector3(0, y - 0.45, fz - 0.28), col.lightened(0.35), Vector3(1, 0.9, 0.7))
	for sx in [-1.0, 1.0]:
		role = "body"
		_m(_sph(0.32, 7, 4), Vector3(sx * 0.42, 0.18, 0.2), col.darkened(0.25), Vector3(1, 0.65, 1.35))
		var rot: float = [35.0, 140.0, 35.0 if sx < 0 else 140.0][c.arms]
		_m(_cap(0.16, 0.95), Vector3(sx * (bw * 0.85 + 0.12), y + (0.35 if rot > 90 else -0.12), 0.1), col).rotation_degrees.z = sx * rot
		var hp := Vector3(sx * bw * 0.5, top - 0.02, 0)
		role = "gold"
		match c.horns:
			0: _m(_cyl(0.0, 0.2, 0.7, 6), hp + Vector3(sx * 0.12, 0.2, 0), Color("f4ead2")).rotation_degrees.z = -sx * 22
			1: _m(_cap(0.17, 0.95), hp + Vector3(sx * 0.05, 0.32, 0), c.col2).rotation_degrees.z = -sx * 10
			2:
				_m(_cyl(0.04, 0.04, 0.7, 5), hp + Vector3(0, 0.25, 0), INK)
				_m(_sph(0.15, 7, 5), hp + Vector3(0, 0.66, 0), c.col2)
			3: _m(_sph(0.3, 8, 5), hp + Vector3(sx * 0.15, -0.05, 0), col.darkened(0.2), Vector3(1, 1, 0.6))
	role = "eye"
	var n: int = [2, 1, 3, 2, 2][c.eyes]
	var er: float = [0.27, 0.42, 0.21, 0.19, 0.27][c.eyes]
	for i in n:
		var e := er * (0.6 if c.eyes == 4 and i == 1 else 1.0)
		var off := i - (n - 1) / 2.0
		var ep := Vector3(off * er * 2.05, y + 0.3, fz + 0.02)
		_m(_sph(e, 12, 8), ep, Color.WHITE)
		_m(_sph(e * 0.5, 10, 6), ep + Vector3(0, -0.02, e * 0.68), INK)
		if c.angry:
			_m(_box(Vector3(e * 2.3, 0.1, 0.16)), ep + Vector3(0, e * 0.85, e * 0.65), col.darkened(0.55)).rotation_degrees.z = signf(off) * 20
	var mp := Vector3(0, y - 0.28, fz + 0.06)
	match c.mouth:
		0, 2: _m(_box(Vector3(0.6, 0.09, 0.2)), mp, INK).rotation_degrees.z = 8.0 if c.mouth == 2 else 0.0
		1:
			_m(_sph(0.36, 9, 5), mp, Color("6b1f2c"), Vector3(1, 0.65, 0.3))
			for x in [-0.15, 0.15]:
				_m(_cyl(0.08, 0.0, 0.22, 4), mp + Vector3(x, 0.08, 0.13), Color.WHITE)
		3: _m(_sph(0.2, 8, 5), mp, Color("6b1f2c"), Vector3(0.8, 1, 0.5))
		4:
			for i in 4:
				_m(_box(Vector3(0.15, 0.22, 0.2)), mp + Vector3(-0.255 + i * 0.17, 0, 0), Color.WHITE)
	role = "gold"
	_acc(Vector3(0, top, 0), s)
	return top + 1.15

func _prop(r: RandomNumberGenerator, i: int, s: Dictionary, p: Vector3, h: float) -> void:
	var b: Color = s.bg[1]
	match c.set_i:
		0: # porte del pianerottolo
			_m(_box(Vector3(0.95, h, 0.5)), p + Vector3(0, h / 2 - 0.3, 0), b.darkened(0.15 + 0.1 * (i % 2)))
			_m(_box(Vector3(0.6, h * 0.7, 0.1)), p + Vector3(0, h * 0.35 - 0.3, 0.27), b.darkened(0.4))
		1: _m(_sph(0.8, 7, 5), p + Vector3(0, 0.4 + (i % 2) * 0.5, 0), Color("5d9440").darkened(0.12 * (i % 3)), Vector3(1, 1.2, 1))
		2:
			_m(_cyl(0.05, 0.07, h, 5), p + Vector3(0, h / 2, 0), Color("50585f"))
			_m(_box(Vector3(0.5, 0.12, 0.25)), p + Vector3(0.15, h, 0.1), Color("ffe9a8"))
		3: # pensili
			_m(_box(Vector3(0.95, 1.1, 0.6)), p + Vector3(0, 0.3, 0), b.lightened(0.45))
			_m(_box(Vector3(0.95, 0.9, 0.4)), p + Vector3(0, 2.8 + (i % 2) * 0.25, 0), b.darkened(0.2)).rotation_degrees.z = (i % 3 - 1) * 8
		4: # fiamme
			_m(_cyl(0.0, 0.55, h, 5), p + Vector3(0, h / 2 - 0.3, 0), Color("f2a03a") if i % 2 else Color("c93c1f"))
		5: _m(_sph(r.randf_range(0.2, 0.6), 6, 4), p + Vector3(0, h, 0), s.pal[i % 5].darkened(0.2))
		6: # coralli e bolle
			_m(_cyl(0.08, 0.2, h * 0.7, 5), p + Vector3(0, h * 0.35, 0), s.pal[i % 5].darkened(0.3))
			_m(_sph(0.18, 7, 5), p + Vector3(0.3, h, 0), s.pal[(i + 2) % 5])
		7: # colonne
			_m(_cyl(0.3, 0.34, h, 8), p + Vector3(0, h / 2 - 0.3, 0), Color("f4f0e6"))
			_m(_box(Vector3(0.85, 0.2, 0.7)), p + Vector3(0, h - 0.25, 0), Color("f4f0e6"))
		8: # quadri venduti
			_m(_box(Vector3(0.95, 4.4, 0.2)), p + Vector3(0, 1.9, -0.1), b.lightened(0.08 * (i % 2)))
			_m(_box(Vector3(0.6, 0.8, 0.08)), p + Vector3(0, 2.6, 0.1), b.lightened(0.3))
		9: # pila di libri
			for k in int(h):
				_m(_box(Vector3(0.85, 0.3, 0.6)), p + Vector3(0.06 * (k % 2), k * 0.32, 0), s.pal[(i + k) % 5]).rotation_degrees.y = k * 17
		10: # tubi e sbuffi
			_m(_cyl(0.28, 0.28, h, 7), p + Vector3(0, h / 2 - 0.3, 0), s.pal[i % 5])
			_m(_sph(0.4, 7, 5), p + Vector3(0, h + 0.15, 0), Color("c9d0d8"))

func _acc(t: Vector3, s: Dictionary) -> void:
	var g := Color("50585f")
	match c.set_i * 2 + c.acc:
		0:
			_m(_cyl(0.04, 0.04, 1.1, 5), t + Vector3(0, 0.5, 0), g)
			for i in 3: _m(_box(Vector3(0.9 - i * 0.2, 0.06, 0.06)), t + Vector3(0, 0.95 - i * 0.22, 0), g)
		1:
			_m(_cyl(0.4, 0.28, 0.45, 8), t + Vector3(0, 0.2, 0), Color("b5532f"))
			for i in 5: _m(_sph(0.2, 6, 4), t + Vector3(0.3 * cos(i * 1.26), 0.6 + 0.1 * (i % 2), 0.3 * sin(i * 1.26)), Color("e0433f") if i % 2 else Color("4f9a3c"))
		2:
			for i in 5: _m(_cyl(0.0, 0.17, 0.95, 4), t + Vector3(0.22 * (i - 2), 0.38 - 0.05 * absf(i - 2), 0), Color("4f9a3c").lightened(0.08 * (i % 2))).rotation_degrees.z = -(i - 2) * 22
		3:
			_m(_cyl(0.62, 0.3, 0.14, 5), t + Vector3(0, 0.03, 0), Color("4f9a3c"))
			_m(_cyl(0.07, 0.1, 0.45, 5), t + Vector3(0, 0.28, 0), Color("3c7a2e"))
		4:
			_m(_box(Vector3(0.95, 0.1, 0.95)), t + Vector3(0, 0.03, 0), Color("ef7a2a"))
			_m(_cyl(0.25, 0.37, 0.35, 9), t + Vector3(0, 0.25, 0), Color("ef7a2a"))
			_m(_cyl(0.17, 0.25, 0.25, 9), t + Vector3(0, 0.55, 0), Color.WHITE)
			_m(_cyl(0.07, 0.17, 0.3, 9), t + Vector3(0, 0.82, 0), Color("ef7a2a"))
		5:
			_m(_box(Vector3(0.36, 1.05, 0.3)), t + Vector3(0, 0.5, 0), g)
			for i in 3: _m(_sph(0.13, 8, 5), t + Vector3(0, 0.2 + i * 0.3, 0.14), [Color("4fc06a"), Color("f2c93a"), Color("e0433f")][i])
		6:
			_m(_box(Vector3(0.95, 0.55, 0.5)), t + Vector3(0, 0.25, 0), Color("d3d9de"))
			for x in [-0.2, 0.2]: _m(_box(Vector3(0.28, 0.45, 0.1)), t + Vector3(x, 0.65, 0), Color("d99a4a"))
		7:
			_m(_cyl(0.05, 0.2, 0.4, 6), t + Vector3(0, 0.15, 0), g)
			for i in 4: _m(_box(Vector3(0.18, 0.5, 0.06)), t + Vector3(0.26 * sin(i * PI / 2), 0.6 + 0.26 * cos(i * PI / 2), 0.05), Color("79b6d6")).rotation_degrees.z = -i * 90
			_torus(t + Vector3(0, 0.6, 0.05), 0.5, 0.56, Color("d3d9de"), Vector3(90, 0, 0))
		8:
			for i in 5: _m(_box(Vector3(0.85, 0.14, 0.6)), t + Vector3(0.06 * (i % 2), 0.08 + i * 0.17, 0), Color("efe7cf") if i % 2 else Color("c99b3f")).rotation_degrees.y = i * 13
		9:
			_m(_cyl(0.22, 0.26, 0.6, 8), t + Vector3(0, 0.3, 0), Color("efe7cf"))
			_m(_cyl(0.0, 0.12, 0.4, 5), t + Vector3(0, 0.82, 0), Color("ffb13a"))
		10:
			_m(_sph(0.34, 9, 6), t + Vector3(0, 0.5, 0), Color("f0c23e"))
			_torus(t + Vector3(0, 0.5, 0), 0.45, 0.6, Color("e06fa8"), Vector3(18, 0, 18))
		11:
			_m(_cyl(0.22, 0.26, 0.6, 8), t + Vector3(0, 0.4, 0), Color("c99a62"))
			_m(_cyl(0.0, 0.22, 0.35, 8), t + Vector3(0, 0.87, 0), Color("e0433f"))
			for x in [-0.3, 0.3]: _m(_box(Vector3(0.22, 0.3, 0.06)), t + Vector3(x, 0.2, 0), Color("e0433f"))
		12:
			_m(_sph(0.48, 10, 7), t + Vector3(0, 0.5, 0), Color("d8e4f2"))
			for i in 4: _m(_box(Vector3(0.14, 0.14, 0.14)), t + Vector3(0.42 * cos(i * 1.6 + 0.6), 0.5 + 0.25 * (i % 2), 0.42 * absf(sin(i * 1.6 + 0.6))), s.pal[i])
		13:
			_m(_sph(0.5, 9, 6), t + Vector3(0, 0.55, 0), Color("e84fc0"), Vector3(1, 0.7, 1))
			for i in 5: _m(_cap(0.06, 0.6), t + Vector3(0.18 * (i - 2), 0.2, 0.15), Color("f5a0dd"))
		14:
			_torus(t + Vector3(0, 0.1, 0), 0.5, 0.62, Color("d9b24a"), Vector3(12, 0, 0))
			for i in 9: _m(_cyl(0.0, 0.12, 0.36, 4), t + Vector3(0.58 * cos(i * 0.7), 0.28, 0.58 * sin(i * 0.7)), Color("7da05a"))
		15:
			_m(_box(Vector3(1.0, 0.12, 0.7)), t + Vector3(0, 0.05, 0), Color("f4f0e6"))
			for x in [-0.36, -0.12, 0.12, 0.36]: _m(_cyl(0.07, 0.08, 0.5, 6), t + Vector3(x, 0.35, 0.2), Color("f4f0e6"))
			_m(_cyl(0.0, 0.75, 0.4, 4), t + Vector3(0, 0.8, 0), Color("d9b24a")).rotation_degrees.y = 45
		16:
			_m(_cyl(0.5, 0.42, 0.3, 8), t + Vector3(0, 0.12, 0), Color("d9b24a"))
			for i in 6: _m(_cyl(0.0, 0.13, 0.4, 4), t + Vector3(0.45 * cos(i * 1.05), 0.42, 0.45 * sin(i * 1.05)), Color("d9b24a"))
			_m(_box(Vector3(0.35, 0.1, 0.06)), t + Vector3(0.1, 0.15, 0.47), Color("f0c9a8")).rotation_degrees.z = 35
		17:
			_m(_cyl(0.75, 0.75, 0.08, 10), t + Vector3(0, 0.03, 0), Color("2c2733"))
			_m(_cyl(0.45, 0.42, 0.8, 10), t + Vector3(0, 0.45, 0), Color("2c2733"))
			_m(_cyl(0.46, 0.46, 0.14, 10), t + Vector3(0, 0.15, 0), Color("9a3d3d"))
		18:
			for x in [-1.0, 1.0]: _m(_box(Vector3(0.6, 0.04, 1.1)), t + Vector3(x * 0.28, 0.4, 0), Color("fbfaf2")).rotation_degrees.z = x * 22
			_m(_box(Vector3(0.05, 0.35, 1.0)), t + Vector3(0, 0.2, 0), Color("dfe5ea"))
		19:
			_m(_cyl(0.16, 0.16, 0.8, 6), t + Vector3(0, 0.4, 0), Color("f2c93a")).rotation_degrees.z = 12
			_m(_cyl(0.0, 0.16, 0.3, 6), t + Vector3(-0.12, 0.93, 0), Color("e9cfa5")).rotation_degrees.z = 12
		20:
			_m(_cyl(0.45, 0.45, 0.2, 10), t + Vector3(0, 0.5, 0), Color("d8b04a")).rotation_degrees.x = 90
			for i in 8: _m(_box(Vector3(0.18, 0.18, 0.18)), t + Vector3(0.52 * cos(i * PI / 4), 0.5 + 0.52 * sin(i * PI / 4), 0), Color("d8b04a")).rotation_degrees.z = i * 45
			_m(_cyl(0.15, 0.15, 0.24, 8), t + Vector3(0, 0.5, 0), INK).rotation_degrees.x = 90
		21:
			_m(_cyl(0.16, 0.16, 0.25, 8), t + Vector3(0, 0.15, 0), g)
			_m(_sph(0.36, 9, 6), t + Vector3(0, 0.58, 0), Color("e8eef2"))

func _torus(p: Vector3, a: float, b: float, col: Color, rot: Vector3) -> void:
	var tor := TorusMesh.new()
	tor.inner_radius = a
	tor.outer_radius = b
	tor.rings = 14
	tor.ring_segments = 4
	_m(tor, p, col).rotation_degrees = rot

func _m(mesh: Mesh, p: Vector3, col: Color, sc := Vector3.ONE) -> MeshInstance3D:
	var st := SurfaceTool.new() # normali piatte = look low-poly
	st.create_from(mesh, 0)
	st.deindex()
	var arr := st.commit_to_arrays()
	var st2 := SurfaceTool.new()
	st2.begin(Mesh.PRIMITIVE_TRIANGLES)
	st2.set_smooth_group(-1)
	for v in arr[Mesh.ARRAY_VERTEX]:
		st2.add_vertex(v)
	st2.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st2.commit()
	mi.position = p
	mi.scale = sc
	if style == 4 and not (role == "eye" and col.get_luminance() < 0.5):
		var sm := ShaderMaterial.new()
		sm.shader = STONE
		sm.set_shader_parameter("kind", 1.0 if role == "gold" else 0.0)
		var tint := Color("f3ede2")
		if role == "body": tint = tint.lerp(col, 0.45)
		if role == "wall": tint = Color("b8aa98").lerp(col, 0.5).darkened(0.25)
		sm.set_shader_parameter("tint", tint)
		mi.material_override = sm
	else:
		var mat := StandardMaterial3D.new()
		mat.albedo_color = col
		mat.roughness = 0.9
		mi.material_override = mat
	root.add_child(mi)
	return mi

func _sph(r: float, seg: int, rings: int) -> Mesh:
	var m := SphereMesh.new()
	m.radius = r
	m.height = r * 2
	m.radial_segments = seg
	m.rings = rings
	return m

func _cyl(t: float, b: float, h: float, seg: int) -> Mesh:
	var m := CylinderMesh.new()
	m.top_radius = t
	m.bottom_radius = b
	m.height = h
	m.radial_segments = seg
	m.rings = 1
	return m

func _box(v: Vector3) -> Mesh:
	var m := BoxMesh.new()
	m.size = v
	return m

func _cap(r: float, h: float) -> Mesh:
	var m := CapsuleMesh.new()
	m.radius = r
	m.height = h
	m.radial_segments = 8
	m.rings = 2
	return m
