class_name Shop
extends Node3D
## PROTOTIPO: negozio di livello 3 (14x12 m, 150 bustine) o 5 (24x18 m, 800 bustine).
## Strati di collisione: 1 = blocca la vista, 4 = blocca i movimenti.

const CELL := 0.25
const COLS := [Color("e74c3c"), Color("2f80d0"), Color("f1c40f"), Color("27ae60")]

class Item extends RefCounted:
	var node: MeshInstance3D
	var home: Transform3D
	var stand: Vector3
	var st := 0 # 0 scaffale, 1 aspirata, 2 sparita, 3 vortice, 4 restituita
	var t := 0.0
	var dur := 1.0
	var from := Vector3.ZERO
	var to := Vector3.ZERO
	var spin := Vector3.ZERO
	var fake := false # cartacce e cappelli: volano ma non contano

var lv := 3
var W := 14.0
var D := 12.0
var items: Array[Item] = []
var door: Vector3
var outside: Vector3
var chute: Vector3
var post: Vector3
var crew: Array = []    # [carattere, giro]
var cams: Array = []    # [posizione, direzione]
var shutter: Node3D
var grid := AStarGrid2D.new()
var _solid: Array[Rect2] = []
var _gmin: Vector2i
var _gmax: Vector2i
static var _meshes: Array[ArrayMesh] = []

static func mat(c: Color, rough := 0.9) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	if c.a < 1.0: m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

static func box(parent: Node, pos: Vector3, size: Vector3, c: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = size
	mi.mesh = b
	mi.material_override = mat(c)
	mi.position = pos
	parent.add_child(mi)
	return mi

static func pack_mesh(i: int) -> ArrayMesh:
	if _meshes.is_empty():
		for c: Color in COLS:
			var am := ArrayMesh.new()
			for part: Array in [[[Vector3(0, 0, 0), Vector3(0.2, 0.28, 0.03)]], [[Vector3(0, 0.12, 0), Vector3(0.205, 0.035, 0.034)], [Vector3(0, -0.12, 0), Vector3(0.205, 0.035, 0.034)], [Vector3(0, 0, 0), Vector3(0.09, 0.09, 0.036)]]]:
				var s := SurfaceTool.new()
				s.begin(Mesh.PRIMITIVE_TRIANGLES)
				for q: Array in part:
					var b := BoxMesh.new()
					b.size = q[1]
					s.append_from(b, 0, Transform3D(Basis.IDENTITY, q[0]))
				s.set_material(mat(c if am.get_surface_count() == 0 else c.lightened(0.6), 0.5))
				s.commit(am)
			_meshes.append(am)
	return _meshes[i]

func _body(pos: Vector3, size: Vector3, layer: int) -> void:
	var s := StaticBody3D.new()
	s.collision_layer = layer
	s.collision_mask = 0
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = size
	cs.shape = sh
	s.add_child(cs)
	s.position = pos
	add_child(s)
	if layer & 4: _solid.append(Rect2(pos.x - size.x / 2, pos.z - size.z / 2, size.x, size.z))

func _wall(pos: Vector3, size: Vector3, c: Color) -> void:
	box(self, pos, size, c)
	_body(pos, size, 5)

func build(level: int) -> void:
	lv = level
	var racks: Array = [] # [posizione, lunghezza, yaw, due facce]
	var n := 150
	var Z := Vector3.ZERO
	var N := Vector3(0, 0, -1)
	var S := Vector3(0, 0, 1)
	if lv == 3:
		racks = [[Vector3(1.0, 0, -2.9), 7.5, 0.0, true], [Vector3(1.0, 0, 0.3), 7.5, 0.0, true], [Vector3(0.5, 0, -5.72), 11.0, 0.0, false], [Vector3(6.72, 0, 1.0), 6.0, -PI / 2, false]]
		crew = [[0, []],
			[2, [[Vector3(-3.4, 0, 1.6), Z], [Vector3(1, 0, 1.7), N], [Vector3(5.6, 0, 1.6), Vector3(1, 0, 0)], [Vector3(5.6, 0, -1.3), Z], [Vector3(1, 0, -1.3), S], [Vector3(-3.5, 0, -1.3), Z], [Vector3(-3.5, 0, -4.3), Z], [Vector3(1, 0, -4.3), N], [Vector3(5.6, 0, -4.3), Z], [Vector3(5.6, 0, 1.6), Z]]],
			[3, [[Vector3(5.5, 0, -4.4), Z], [Vector3(-3.6, 0, -4.4), Z], [Vector3(-3.6, 0, 3.4), Z], [Vector3(5.4, 0, 3.4), Z]]]]
	else:
		W = 24.0
		D = 18.0
		n = 800
		for z in [-6.0, -3.0, 0.0, 3.0]:
			racks.append([Vector3(-3.6, 0, z), 7.6, 0.0, true])
			racks.append([Vector3(6.2, 0, z), 7.6, 0.0, true])
		racks.append([Vector3(0.5, 0, -8.72), 21.0, 0.0, false])
		racks.append([Vector3(11.72, 0, 0.5), 10.0, -PI / 2, false])
		var r1: Array = []
		var r2: Array = []
		for q: Array in [[-8.3, -1.5], [-3.6, -1.5], [1.3, -1.5], [1.3, 1.5], [-3.6, 1.5], [-8.3, 1.5]]: r1.append([Vector3(q[0], 0, q[1]), Z if absf(q[0]) != 3.6 else S])
		for q: Array in [[1.3, -4.5], [6.2, -4.5], [10.7, -4.5], [10.7, 1.5], [6.2, 1.5], [1.3, 1.5]]: r2.append([Vector3(q[0], 0, q[1]), Z if q[0] != 6.2 else N])
		crew = [[1, []], [2, r1], [2, r2],
			[3, [[Vector3(1.3, 0, 5.0), Z], [Vector3(1.3, 0, -7.4), Z], [Vector3(-8.4, 0, -7.4), Z], [Vector3(-8.4, 0, 5.0), Z]]],
			[3, [[Vector3(10.7, 0, -7.4), Z], [Vector3(1.3, 0, -7.4), Z], [Vector3(1.3, 0, 5.0), Z], [Vector3(10.7, 0, 5.0), Z]]]]
		cams = [[Vector3(11.6, 2.7, -8.6), -PI / 4], [Vector3(-11.6, 2.7, -8.6), PI / 4], [Vector3(1.3, 2.7, 8.7), PI]]
	var hw := W / 2
	var hd := D / 2
	door = Vector3(hw - 2.0, 0, hd)
	outside = Vector3(door.x, 0, hd + 1.7)
	chute = Vector3(door.x - 3.0, 0, hd + 2.0)
	post = Vector3(-hw + 1.0, 0, hd - 3.6)
	var cream := Color("e9d8b4")
	var teal := Color("3d7c7a")
	box(self, Vector3(0, -0.05, 0), Vector3(W, 0.1, D), Color("b98a5b"))
	for i in int(W): box(self, Vector3(-hw + 0.5 + i, 0.002, 0), Vector3(0.02, 0.005, D), Color("9c7147"))
	box(self, Vector3(0, -0.06, hd + 4), Vector3(W + 24, 0.1, 8), Color("a9a9ad"))
	box(self, Vector3(0, -0.1, hd + 12), Vector3(W + 24, 0.1, 8), Color("55565c"))
	box(self, Vector3(0, 3.05, 0), Vector3(W + 0.2, 0.1, D + 0.2), Color("f3ead6"))
	_wall(Vector3(0, 1.5, -hd - 0.1), Vector3(W + 0.4, 3, 0.2), cream)
	_wall(Vector3(-hw - 0.1, 1.5, 0), Vector3(0.2, 3, D + 0.2), cream)
	_wall(Vector3(hw + 0.1, 1.5, 0), Vector3(0.2, 3, D + 0.2), cream)
	var win := door.x - 0.8 + hw # lunghezza vetrina, porta larga 1,6
	var wc := -hw + win / 2
	_wall(Vector3(wc, 0.4, hd + 0.1), Vector3(win, 0.8, 0.2), teal)
	_wall(Vector3(wc, 2.7, hd + 0.1), Vector3(win, 0.6, 0.2), teal)
	_body(Vector3(wc, 1.6, hd + 0.1), Vector3(win, 1.6, 0.1), 4)
	box(self, Vector3(wc, 1.6, hd + 0.1), Vector3(win, 1.6, 0.02), Color(0.7, 0.9, 1.0, 0.15))
	_wall(Vector3(hw - 0.6, 1.5, hd + 0.1), Vector3(1.2, 3, 0.2), teal)
	box(self, Vector3(door.x, 2.7, hd + 0.1), Vector3(1.6, 0.6, 0.2), teal)
	var ins := Label3D.new()
	ins.text = "CARTE & CARTOCCI"
	ins.font_size = 110
	ins.pixel_size = 0.004
	ins.modulate = Color("ffd75e")
	ins.position = Vector3(wc, 2.72, hd + 0.22)
	add_child(ins)
	shutter = Node3D.new()
	shutter.position = Vector3(door.x, 2.4, hd + 0.1)
	add_child(shutter)
	for i in 12: box(shutter, Vector3(0, -0.1 - i * 0.2, 0), Vector3(1.6, 0.18, 0.05 + 0.02 * (i % 2)), Color("8f969e"))
	set_shutter(0)
	# bancone
	var cx := post.x + 0.95
	box(self, Vector3(cx, 0.5, post.z), Vector3(0.6, 1.0, 2.2), Color("7a4a2b"))
	box(self, Vector3(cx, 1.02, post.z), Vector3(0.75, 0.05, 2.35), Color("d9b27c"))
	_body(Vector3(cx, 0.5, post.z), Vector3(0.7, 1.0, 2.3), 4)
	box(self, Vector3(cx, 1.17, post.z + 0.8), Vector3(0.36, 0.25, 0.4), Color("4a4f5c"))
	var slots: Array = []
	for r: Array in racks: _rack(r, slots)
	for i in n: _pack(slots[int(float(i) * slots.size() / n)])
	for m: Array in [[Vector3(0, 2.45, -hd + 0.15), 0.0], [Vector3(hw - 0.15, 2.45, 0.5), -PI / 2], [Vector3(-hw + 0.7, 2.45, -hd + 0.3), 0.5]]: _mirror(m[0], m[1])
	box(self, chute + Vector3(0, 0.45, 0), Vector3(0.8, 0.9, 0.8), Color("e67e22"))
	box(self, chute + Vector3(0, 0.91, 0), Vector3(0.6, 0.02, 0.6), Color("2b1a0e"))
	_body(chute + Vector3(0, 0.45, 0), Vector3(0.8, 0.9, 0.8), 4)
	var l := Label3D.new()
	l.text = "SCIVOLO"
	l.font_size = 64
	l.pixel_size = 0.004
	l.position = chute + Vector3(0, 1.3, 0)
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(l)
	for x: float in [-hw - 1.0, hw + 1.0]: _body(Vector3(x, 1.5, hd + 4), Vector3(0.2, 3, 8), 4)
	_body(Vector3(0, 1.5, hd + 7), Vector3(W + 4, 3, 0.2), 4)
	box(self, Vector3(-hw - 5.2, 1.8, hd - 2), Vector3(9.8, 3.6, 4), Color("8c6f9e"))
	box(self, Vector3(hw + 5.2, 1.8, hd - 2), Vector3(9.8, 3.6, 4), Color("c98a6b"))
	var nx := 2 if lv == 3 else 3
	for ix in nx:
		for iz in nx:
			var o := OmniLight3D.new()
			o.position = Vector3(-hw + W * (ix + 0.5) / nx, 2.8, -hd + D * (iz + 0.5) / nx)
			o.omni_range = 9.0
			o.light_energy = 1.2
			o.light_color = Color("fff0d2")
			add_child(o)
	_make_grid()

func _rack(a: Array, slots: Array) -> void:
	var pos: Vector3 = a[0]
	var length: float = a[1]
	var yaw: float = a[2]
	var two: bool = a[3]
	var r := Node3D.new()
	r.position = pos
	r.rotation.y = yaw
	add_child(r)
	var wood := Color("8d5a35")
	box(r, Vector3(0, 0.97, 0), Vector3(length, 1.94, 0.06), wood)
	var depth := 0.7 if two else 0.5
	var off := 0.0 if two else 0.06
	for h: float in [0.12, 0.35, 0.75, 1.2, 1.94]: box(r, Vector3(0, h, off), Vector3(length, 0.04, depth), Color("b98054"))
	for s: int in [-1, 1]: box(r, Vector3(s * length / 2, 0.97, off), Vector3(0.05, 1.94, depth), wood)
	var rot := absf(yaw) > 0.1
	_body(pos + Vector3(0, 0.97, 0), Vector3(0.1, 1.94, length) if rot else Vector3(length, 1.94, 0.1), 1)
	_body(pos + Vector3(0, 0.97, 0), Vector3(depth, 1.94, length) if rot else Vector3(length, 1.94, depth), 4)
	var cols := int(length / 0.3)
	for side: int in ([1, -1] if two else [1]):
		for c in cols:
			for row in 3:
				var lp := Vector3((c - (cols - 1) / 2.0) * length / cols, 0.52 + row * 0.43, side * depth * 0.4 + off)
				slots.append([r.transform * lp, yaw + (PI if side < 0 else 0.0), (c / 4 + row + int(absf(pos.z))) % 4])

func _pack(s: Array) -> void:
	var it := Item.new()
	it.node = MeshInstance3D.new()
	it.node.mesh = pack_mesh(s[2])
	it.home = Transform3D(Basis(Vector3.UP, s[1]), s[0])
	it.node.transform = it.home
	it.stand = Vector3(s[0].x, 0, s[0].z) + Vector3(sin(s[1]), 0, cos(s[1])) * 1.0
	add_child(it.node)
	items.append(it)

func set_shutter(k: float) -> void:
	shutter.scale.y = maxf(0.02, k)

func _mirror(p: Vector3, yaw: float) -> void:
	var m := Node3D.new()
	m.rotation_order = EULER_ORDER_YXZ
	m.position = p
	m.rotation = Vector3(0.45, yaw, 0)
	add_child(m)
	var vp := SubViewport.new()
	vp.size = Vector2i(320, 320)
	m.add_child(vp)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var cam := Camera3D.new()
	cam.fov = 105
	cam.cull_mask = 1
	vp.add_child(cam)
	cam.global_transform = Transform3D(Basis.from_euler(Vector3(-0.42, yaw + PI, 0)), p + Vector3(sin(yaw), 0, cos(yaw)) * 0.12)
	var d := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(0.95, 0.95)
	d.mesh = q
	d.layers = 2
	var sm := ShaderMaterial.new()
	sm.shader = Shader.new()
	sm.shader.code = """shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D tex : source_color;
void fragment(){
	vec2 p = UV * 2.0 - 1.0; float r = length(p);
	if (r > 1.0) discard;
	vec2 q = p * mix(0.6, 1.0, r * r); q.x = -q.x;
	ALBEDO = r > 0.93 ? vec3(0.85, 0.2, 0.15) : texture(tex, q * 0.5 + 0.5).rgb * 1.05;
}"""
	sm.set_shader_parameter("tex", vp.get_texture())
	d.material_override = sm
	m.add_child(d)

func _make_grid() -> void:
	_gmin = Vector2i(int(-W / 2 / CELL), int(-D / 2 / CELL))
	_gmax = Vector2i(int(W / 2 / CELL), int((D / 2 + 3) / CELL))
	grid.region = Rect2i(_gmin, _gmax - _gmin + Vector2i.ONE)
	grid.cell_size = Vector2(CELL, CELL)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	for r in _solid:
		var g := r.grow(0.32)
		for x in range(maxi(_gmin.x, floori(g.position.x / CELL)), mini(_gmax.x, ceili(g.end.x / CELL)) + 1):
			for z in range(maxi(_gmin.y, floori(g.position.y / CELL)), mini(_gmax.y, ceili(g.end.y / CELL)) + 1):
				if g.has_point(Vector2(x, z) * CELL): grid.set_point_solid(Vector2i(x, z))

func _near(p: Vector3) -> Vector2i:
	var c := Vector2i(clampi(roundi(p.x / CELL), _gmin.x, _gmax.x), clampi(roundi(p.z / CELL), _gmin.y, _gmax.y))
	if not grid.is_point_solid(c): return c
	var best := c
	var bd := INF
	for x in range(-6, 7):
		for z in range(-6, 7):
			var q := c + Vector2i(x, z)
			if grid.is_in_boundsv(q) and not grid.is_point_solid(q):
				var d := Vector2(q.x * CELL - p.x, q.y * CELL - p.z).length()
				if d < bd:
					bd = d
					best = q
	return best

func path(a: Vector3, b: Vector3) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for c in grid.get_id_path(_near(a), _near(b)): out.append(Vector3(c.x * CELL, 0, c.y * CELL))
	if out.size() > 1: out.remove_at(0)
	return out
