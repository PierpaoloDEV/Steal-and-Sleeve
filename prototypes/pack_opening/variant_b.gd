# PROTOTIPO USA E GETTA. B - Modellino 3D: parti low-poly (qui primitive, nel gioco .glb da Blender) fotografate
# con un SubViewport; layout "diorama" a tutta carta. Rarità = forma e ricchezza della cornice.
extends CardBase

var sv: SubViewport

func _init(card: Dictionary = {}) -> void:
	super(card)
	_build()

func _draw() -> void:
	var s: Dictionary = CardGen.SETS[c.set_i]
	var rc: Color = CardGen.RAR_COL[c.rarity]
	var hf := font("Bahnschrift", 700)
	rrect(Rect2(0, 0, W, H), Color.WHITE, 30)
	var m := 0.0 if c.full else 14.0
	draw_texture_rect(sv.get_texture(), Rect2(m, m, W - 2 * m, H - 2 * m), false)
	if c.full: # niente cornice ricca, resta un filo del colore della rarità
		rrect(Rect2(0, 0, W, H), Color.TRANSPARENT, 30, rc, 12)
	else:
		_frame(rc)
	# targhetta del modellino
	var y := 566.0
	var pts := PackedVector2Array([Vector2(40, y), Vector2(W - 40, y), Vector2(W - 64, y + 104), Vector2(64, y + 104)])
	draw_colored_polygon(pts, Color("2a2530"))
	draw_polyline(PackedVector2Array([pts[0], pts[1], pts[2], pts[3], pts[0]]), rc, 7, true)
	text(hf, c.name.to_upper(), Vector2(96, y + 50), W - 192, 44, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER)
	text(hf, c.title, Vector2(96, y + 84), W - 192, 24, rc.lightened(0.4), HORIZONTAL_ALIGNMENT_CENTER)
	type_icon(Vector2(68, 68), 32)
	text(hf, "%s %03d" % [s.code, c.num], Vector2(W - 200, 72), 150, 22, Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT, 8)
	_badge(Vector2(62, y - 4), str(c.atk), Color("e0663a"))
	_badge(Vector2(W - 62, y - 4), str(c.hp), Color("3fa35b"))

func _badge(p: Vector2, t: String, col: Color) -> void:
	draw_circle(p, 38, Color("2a2530"), true, -1, true)
	draw_circle(p, 32, col, true, -1, true)
	text(font("Bahnschrift", 700), t, p + Vector2(-28, 12), 56, 34, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 6)

func _frame(rc: Color) -> void:
	var r: int = c.rarity
	var th: float = [14, 16, 20, 24, 28, 32][r]
	var layers := 3 if r >= 3 else 1 # cornici annidate dalle Ultra rare in su
	for i in layers:
		var sb := StyleBoxFlat.new()
		sb.draw_center = false
		sb.border_color = [rc, rc.lightened(0.5), rc.darkened(0.35)][i]
		sb.set_border_width_all(int(th - i * 8))
		sb.set_corner_radius_all(30)
		draw_style_box(sb, Rect2(0, 0, W, H))
	if r >= 2: # angoli
		var a := 60.0 + r * 12
		for q in [[Vector2.ZERO, 1, 1], [Vector2(W, 0), -1, 1], [Vector2(0, H), 1, -1], [Vector2(W, H), -1, -1]]:
			var o: Vector2 = q[0]
			draw_colored_polygon(PackedVector2Array([o + Vector2(q[1] * 12, q[2] * 12), o + Vector2(a * q[1], 12 * q[2]), o + Vector2(12 * q[1], a * q[2])]), rc.darkened(0.2))
	if r >= 4: # punte laterali
		for i in 5:
			for sx in [0.0, W]:
				var yy := 190.0 + i * 70
				var d := 1.0 if sx == 0.0 else -1.0
				draw_colored_polygon(PackedVector2Array([Vector2(sx + d * 20, yy - 24), Vector2(sx + d * 50, yy), Vector2(sx + d * 20, yy + 24)]), rc)
	if r == 5: # corona in alto
		draw_colored_polygon(PackedVector2Array([Vector2(176, 8), Vector2(176, 84), Vector2(216, 50), Vector2(256, 100), Vector2(296, 50), Vector2(336, 84), Vector2(336, 8)]), rc)
		draw_circle(Vector2(256, 46), 15, Color("e0433f"), true, -1, true)

# ---- scena 3D ----
func _build() -> void:
	sv = SubViewport.new()
	sv.own_world_3d = true
	sv.size = Vector2i(int(W), int(H))
	sv.msaa_3d = Viewport.MSAA_4X
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(sv)
	var s: Dictionary = CardGen.SETS[c.set_i]
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = s.bg[0].lerp(s.bg[1], 0.3)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("cfd6ff")
	env.ambient_light_energy = 0.55
	var we := WorldEnvironment.new()
	we.environment = env
	sv.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 38, 0)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	sv.add_child(sun)
	var cam := Camera3D.new()
	cam.fov = 36
	cam.position = Vector3(0, 1.9, 8.2)
	cam.rotation_degrees.x = -5
	sv.add_child(cam)
	var root := Node3D.new()
	root.rotation_degrees.y = -16 if c.num % 2 else 16
	sv.add_child(root)
	# diorama: pedana e fondale
	_m(root, _cyl(1.75, 1.9, 0.3, 12), Vector3(0, -0.15, 0), s.bg[1])
	_m(root, _cyl(1.5, 1.5, 0.06, 12), Vector3(0, 0.02, 0), s.bg[1].lightened(0.25))
	var r := RandomNumberGenerator.new()
	r.seed = c.seed
	for i in 7:
		_prop(root, r, i, s)
	# corpo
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
	_m(root, body, Vector3(0, y, 0), col, Vector3(bw, bh, bw))
	var top: float = y + bh * [0.95, 0.875, 1.2, 0.95, 1.0][c.body]
	var fz: float = bw * [0.72, 0.7, 0.72, 0.82, 0.93][c.body]
	if c.pattern == 0:
		_m(root, _sph(0.5, 8, 5), Vector3(0, y - 0.45, fz - 0.28), col.lightened(0.35), Vector3(1, 0.9, 0.7))
	for sx in [-1.0, 1.0]:
		_m(root, _sph(0.32, 7, 4), Vector3(sx * 0.42, 0.18, 0.2), col.darkened(0.25), Vector3(1, 0.65, 1.35))
		var rot: float = [35.0, 140.0, 35.0 if sx < 0 else 140.0][c.arms]
		var arm := _m(root, _cap(0.16, 0.95), Vector3(sx * (bw * 0.85 + 0.12), y + (0.35 if rot > 90 else -0.12), 0.1), col)
		arm.rotation_degrees.z = sx * rot
		var hp := Vector3(sx * bw * 0.5, top - 0.02, 0)
		match c.horns:
			0: _m(root, _cyl(0.0, 0.2, 0.7, 6), hp + Vector3(sx * 0.12, 0.2, 0), Color("f4ead2")).rotation_degrees.z = -sx * 22
			1: _m(root, _cap(0.17, 0.95), hp + Vector3(sx * 0.05, 0.32, 0), c.col2).rotation_degrees.z = -sx * 10
			2:
				_m(root, _cyl(0.04, 0.04, 0.7, 5), hp + Vector3(0, 0.25, 0), INK)
				_m(root, _sph(0.15, 7, 5), hp + Vector3(0, 0.66, 0), c.col2)
			3: _m(root, _sph(0.3, 8, 5), hp + Vector3(sx * 0.15, -0.05, 0), col.darkened(0.2), Vector3(1, 1, 0.6))
	# occhi
	var n: int = [2, 1, 3, 2, 2][c.eyes]
	var er: float = [0.27, 0.42, 0.21, 0.19, 0.27][c.eyes]
	for i in n:
		var e := er * (0.6 if c.eyes == 4 and i == 1 else 1.0)
		var off := i - (n - 1) / 2.0
		var ep := Vector3(off * er * 2.05, y + 0.3, fz + 0.02)
		_m(root, _sph(e, 12, 8), ep, Color.WHITE)
		_m(root, _sph(e * 0.5, 10, 6), ep + Vector3(0, -0.02, e * 0.68), INK)
		if c.angry:
			_m(root, _box(Vector3(e * 2.3, 0.1, 0.16)), ep + Vector3(0, e * 0.85, e * 0.65), col.darkened(0.55)).rotation_degrees.z = signf(off) * 20
	# bocca
	var mp := Vector3(0, y - 0.28, fz + 0.06)
	match c.mouth:
		0, 2: _m(root, _box(Vector3(0.6, 0.09, 0.2)), mp, INK).rotation_degrees.z = 8.0 if c.mouth == 2 else 0.0
		1:
			_m(root, _sph(0.36, 9, 5), mp, Color("6b1f2c"), Vector3(1, 0.65, 0.3))
			for x in [-0.15, 0.15]:
				_m(root, _cyl(0.08, 0.0, 0.22, 4), mp + Vector3(x, 0.08, 0.13), Color.WHITE)
		3: _m(root, _sph(0.2, 8, 5), mp, Color("6b1f2c"), Vector3(0.8, 1, 0.5))
		4:
			for i in 4:
				_m(root, _box(Vector3(0.15, 0.22, 0.2)), mp + Vector3(-0.255 + i * 0.17, 0, 0), Color.WHITE)
	_acc(root, Vector3(0, top, 0))

func _prop(root: Node3D, r: RandomNumberGenerator, i: int, s: Dictionary) -> void:
	var a := PI + 0.15 + (PI - 0.3) * i / 6.0
	var p := Vector3(cos(a) * 2.5, 0, sin(a) * 2.5 - 0.6)
	var h := r.randf_range(1.6, 4.0)
	match c.set_i:
		0: # palazzi con finestre
			_m(root, _box(Vector3(0.95, h, 0.7)), p + Vector3(0, h / 2 - 0.3, 0), s.bg[1].darkened(0.15 + 0.1 * (i % 2)))
			for k in int(h / 0.55):
				for x in [-0.22, 0.22]:
					_m(root, _box(Vector3(0.2, 0.25, 0.05)), p + Vector3(x, k * 0.55 + 0.1, 0.37), Color("ffe9a8") if r.randf() < 0.5 else Color("5a4a50"))
		1: # cespugli
			_m(root, _sph(0.8, 7, 5), p + Vector3(0, 0.4 + (i % 2) * 0.5, 0), Color("5d9440").darkened(0.12 * (i % 3)), Vector3(1, 1.2, 1))
		2: # lampioni
			_m(root, _cyl(0.05, 0.07, h, 5), p + Vector3(0, h / 2, 0), Color("50585f"))
			_m(root, _box(Vector3(0.5, 0.12, 0.25)), p + Vector3(0.15, h, 0.1), Color("ffe9a8"))
		3: # asteroidi
			_m(root, _sph(r.randf_range(0.2, 0.6), 6, 4), p + Vector3(0, h, 0), s.pal[i % 5].darkened(0.2))

func _acc(root: Node3D, t: Vector3) -> void:
	match c.set_i * 2 + c.acc:
		0: _m(root, _cyl(0.0, 0.95, 0.65, 4), t + Vector3(0, 0.25, 0), Color("a8402f")).rotation_degrees.y = 45
		1:
			_m(root, _cyl(0.04, 0.04, 1.1, 5), t + Vector3(0, 0.5, 0), Color("50585f"))
			for i in 3:
				_m(root, _box(Vector3(0.9 - i * 0.2, 0.06, 0.06)), t + Vector3(0, 0.95 - i * 0.22, 0), Color("50585f"))
		2:
			for i in 5:
				var l := _m(root, _cyl(0.0, 0.17, 0.95, 4), t + Vector3(0.22 * (i - 2), 0.38 - 0.05 * absf(i - 2), 0), Color("4f9a3c").lightened(0.08 * (i % 2)))
				l.rotation_degrees.z = -(i - 2) * 22
		3:
			_m(root, _cyl(0.62, 0.3, 0.14, 5), t + Vector3(0, 0.03, 0), Color("4f9a3c"))
			_m(root, _cyl(0.07, 0.1, 0.45, 5), t + Vector3(0, 0.28, 0), Color("3c7a2e"))
		4:
			_m(root, _box(Vector3(0.95, 0.1, 0.95)), t + Vector3(0, 0.03, 0), Color("ef7a2a"))
			_m(root, _cyl(0.25, 0.37, 0.35, 9), t + Vector3(0, 0.25, 0), Color("ef7a2a"))
			_m(root, _cyl(0.17, 0.25, 0.25, 9), t + Vector3(0, 0.55, 0), Color.WHITE)
			_m(root, _cyl(0.07, 0.17, 0.3, 9), t + Vector3(0, 0.82, 0), Color("ef7a2a"))
		5:
			_m(root, _cyl(0.42, 0.45, 0.16, 9), t + Vector3(0, 0.05, 0), Color("50585f"))
			_m(root, _sph(0.33, 9, 6), t + Vector3(0, 0.25, 0), Color("4aa3f0"), Vector3(1, 1.2, 1))
		6:
			_m(root, _sph(0.72, 9, 6), t + Vector3(0, -0.02, 0), Color("c9d2dc"), Vector3(1, 0.65, 1))
			_m(root, _cyl(0.9, 0.9, 0.06, 10), t + Vector3(0, -0.02, 0), Color("aab4c0"))
		7:
			_m(root, _sph(0.34, 9, 6), t + Vector3(0, 0.5, 0), Color("f0c23e"))
			var tor := TorusMesh.new()
			tor.inner_radius = 0.45
			tor.outer_radius = 0.6
			tor.rings = 12
			tor.ring_segments = 4
			_m(root, tor, t + Vector3(0, 0.5, 0), Color("e06fa8")).rotation_degrees = Vector3(18, 0, 18)

func _m(root: Node3D, mesh: Mesh, p: Vector3, col: Color, sc := Vector3.ONE) -> MeshInstance3D:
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
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.roughness = 0.9
	mi.material_override = mat
	mi.position = p
	mi.scale = sc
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
