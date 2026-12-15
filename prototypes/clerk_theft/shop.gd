class_name Shop
extends Node3D
## PROTOTIPO: negozio di livello 1, 8x8 m, 40 bustine.
## Strati di collisione: 1 = blocca la vista, 2 = bustine, 4 = blocca i movimenti.

const DOOR := Vector3(2.5, 0, 4.0)
const OUTSIDE := Vector3(2.5, 0, 5.7)
const CHUTE := Vector3(-0.2, 0, 6.6)
const CLERK := Vector3(-3.2, 0, 1.2)
const CELL := 0.25

var packs: Array[StaticBody3D] = []
var grid := AStarGrid2D.new()
var door: Node3D
var sign_lbl: Label3D
var sign_piv: Node3D
var mirrors: Array[Node3D] = []
var _solid: Array[Rect2] = []

static func mat(c: Color, rough := 0.9) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	if c.a < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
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

func _body(pos: Vector3, size: Vector3, layer: int) -> StaticBody3D:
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
	if layer & 4:
		_solid.append(Rect2(pos.x - size.x / 2, pos.z - size.z / 2, size.x, size.z))
	return s

func _wall(pos: Vector3, size: Vector3, c: Color) -> void:
	box(self, pos, size, c)
	_body(pos, size, 5)

func _ready() -> void:
	var cream := Color("e9d8b4")
	var teal := Color("3d7c7a")
	box(self, Vector3(0, -0.05, 0), Vector3(8, 0.1, 8), Color("b98a5b"))
	for i in 8:
		box(self, Vector3(-3.5 + i, 0.002, 0), Vector3(0.02, 0.005, 8), Color("9c7147"))
	box(self, Vector3(0, -0.06, 8), Vector3(30, 0.1, 8), Color("a9a9ad"))
	box(self, Vector3(0, -0.1, 16), Vector3(30, 0.1, 8), Color("55565c"))
	box(self, Vector3(0, 3.05, 0), Vector3(8.2, 0.1, 8.2), Color("f3ead6"))
	_wall(Vector3(0, 1.5, -4.1), Vector3(8.4, 3, 0.2), cream)
	_wall(Vector3(-4.1, 1.5, 0), Vector3(0.2, 3, 8.2), cream)
	_wall(Vector3(4.1, 1.5, 0), Vector3(0.2, 3, 8.2), cream)
	# facciata: vetrina a sinistra, porta a destra
	_wall(Vector3(-1.2, 0.4, 4.1), Vector3(5.8, 0.8, 0.2), teal)
	_wall(Vector3(-1.2, 2.7, 4.1), Vector3(5.8, 0.6, 0.2), teal)
	_body(Vector3(-1.2, 1.6, 4.1), Vector3(5.8, 1.6, 0.1), 4)
	box(self, Vector3(-1.2, 1.6, 4.1), Vector3(5.8, 1.6, 0.02), Color(0.7, 0.9, 1.0, 0.15))
	_wall(Vector3(1.8, 1.5, 4.1), Vector3(0.2, 3, 0.2), teal)
	_wall(Vector3(3.6, 1.5, 4.1), Vector3(0.9, 3, 0.2), teal)
	box(self, Vector3(2.5, 2.65, 4.1), Vector3(1.4, 0.7, 0.2), teal)
	var ins := Label3D.new()
	ins.text = "CARTE & CARTOCCI"
	ins.font_size = 110
	ins.pixel_size = 0.004
	ins.modulate = Color("ffd75e")
	ins.position = Vector3(-1.0, 2.72, 4.22)
	add_child(ins)
	# porta sui cardini, aperta verso l'esterno
	door = Node3D.new()
	door.position = Vector3(3.15, 0, 4.12)
	add_child(door)
	box(door, Vector3(-0.62, 1.12, 0), Vector3(1.2, 2.24, 0.03), Color(0.75, 0.92, 1.0, 0.18))
	for p in [[-0.62, 0.1, 1.24, 0.2], [-0.62, 2.2, 1.24, 0.12], [-0.05, 1.15, 0.1, 2.2], [-1.19, 1.15, 0.1, 2.2]]:
		box(door, Vector3(p[0], p[1], 0), Vector3(p[2], p[3], 0.06), Color("c0392b"))
	sign_piv = Node3D.new()
	sign_piv.position = Vector3(-0.62, 1.12, 0.06)
	door.add_child(sign_piv)
	box(sign_piv, Vector3(0, -0.15, 0), Vector3(0.6, 0.26, 0.02), Color("fff6dd"))
	sign_lbl = Label3D.new()
	sign_lbl.font_size = 64
	sign_lbl.pixel_size = 0.002
	sign_lbl.position = Vector3(0, -0.15, 0.015)
	sign_lbl.outline_size = 0
	sign_piv.add_child(sign_lbl)
	set_door(true)
	# bancone
	box(self, Vector3(-2.3, 0.5, 1.2), Vector3(0.6, 1.0, 2.2), Color("7a4a2b"))
	box(self, Vector3(-2.3, 1.02, 1.2), Vector3(0.75, 0.05, 2.35), Color("d9b27c"))
	_body(Vector3(-2.3, 0.5, 1.2), Vector3(0.7, 1.0, 2.3), 4)
	box(self, Vector3(-2.35, 1.17, 2.0), Vector3(0.36, 0.25, 0.4), Color("4a4f5c"))
	box(self, Vector3(-2.42, 1.36, 2.0), Vector3(0.06, 0.2, 0.34), Color("8fd1a5"))
	# scaffali: isola centrale a due facce, parete nord, parete est
	_rack(Vector3(1.1, 0, -0.6), 3.4, 0.0, 6, true)
	_rack(Vector3(0.8, 0, -3.72), 2.8, 0.0, 4, false)
	_rack(Vector3(3.72, 0, 1.2), 2.8, -PI / 2, 4, false)
	# specchi antitaccheggio sopra gli scaffali
	for m in [[Vector3(1.1, 2.45, -3.85), 0.0], [Vector3(3.85, 2.45, 1.0), -PI / 2], [Vector3(-3.0, 2.45, -3.85), 0.5]]:
		_mirror(m[0], m[1])
	# scivolo (nel gioco è nel tuo negozio: qui è vicino per comodità)
	box(self, CHUTE + Vector3(0, 0.45, 0), Vector3(0.8, 0.9, 0.8), Color("e67e22"))
	box(self, CHUTE + Vector3(0, 0.91, 0), Vector3(0.6, 0.02, 0.6), Color("2b1a0e"))
	_body(CHUTE + Vector3(0, 0.45, 0), Vector3(0.8, 0.9, 0.8), 4)
	var l := Label3D.new()
	l.text = "SCIVOLO"
	l.font_size = 64
	l.pixel_size = 0.004
	l.position = CHUTE + Vector3(0, 1.3, 0)
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(l)
	for x in [-9.0, 9.0]:
		_body(Vector3(x, 1.5, 8), Vector3(0.2, 3, 8), 4)
	_body(Vector3(0, 1.5, 11), Vector3(20, 3, 0.2), 4)
	_body(Vector3(-6.6, 1.5, 4.1), Vector3(5, 3, 0.2), 4)
	_body(Vector3(6.6, 1.5, 4.1), Vector3(5, 3, 0.2), 4)
	box(self, Vector3(-9, 1.8, 2), Vector3(9.6, 3.6, 4), Color("8c6f9e"))
	box(self, Vector3(9, 1.8, 2), Vector3(9.6, 3.6, 4), Color("c98a6b"))
	for p in [Vector3(-2, 2.8, 1.5), Vector3(1.5, 2.8, -2.2), Vector3(1.8, 2.8, 1.6)]:
		var o := OmniLight3D.new()
		o.position = p
		o.omni_range = 7.0
		o.light_energy = 1.1
		o.light_color = Color("fff0d2")
		add_child(o)
	_make_grid()

func _rack(pos: Vector3, length: float, yaw: float, cols: int, two: bool) -> void:
	var r := Node3D.new()
	r.position = pos
	r.rotation.y = yaw
	add_child(r)
	var wood := Color("8d5a35")
	box(r, Vector3(0, 0.97, 0), Vector3(length, 1.94, 0.06), wood)
	var depth := 0.7 if two else 0.5
	var off := 0.0 if two else 0.06
	for h in [0.12, 0.75, 1.2, 1.94]:
		box(r, Vector3(0, h, off), Vector3(length, 0.04, depth), Color("b98054"))
	for s in [-1, 1]:
		box(r, Vector3(s * length / 2, 0.97, off), Vector3(0.05, 1.94, depth), wood)
	var rotated := absf(yaw) > 0.1
	_body(pos + Vector3(0, 0.97, 0), Vector3(0.1, 1.94, length) if rotated else Vector3(length, 1.94, 0.1), 1)
	_body(pos + Vector3(0, 0.97, 0), Vector3(depth, 1.94, length) if rotated else Vector3(length, 1.94, depth), 4)
	var cols_c := [Color("e74c3c"), Color("2f80d0"), Color("f1c40f"), Color("27ae60")]
	for side in ([1, -1] if two else [1]):
		for row in 2:
			for c in cols:
				var lp := Vector3((c - (cols - 1) / 2.0) * length / cols, 0.92 + row * 0.45, side * depth * 0.42 + off)
				_pack(r.transform * lp, yaw + (PI if side < 0 else 0.0), cols_c[(c / 2 + row + packs.size() / 12) % 4])

func _pack(p: Vector3, yaw: float, c: Color) -> void:
	var b := _body(p, Vector3(0.24, 0.32, 0.12), 2)
	b.rotation.y = yaw
	var v := Node3D.new()
	v.name = "V"
	b.add_child(v)
	box(v, Vector3.ZERO, Vector3(0.2, 0.28, 0.03), c)
	box(v, Vector3(0, 0.12, 0), Vector3(0.205, 0.035, 0.034), c.lightened(0.5))
	box(v, Vector3(0, -0.12, 0), Vector3(0.205, 0.035, 0.034), c.lightened(0.5))
	var s := Label3D.new()
	s.text = "★"
	s.font_size = 64
	s.pixel_size = 0.002
	s.position.z = 0.018
	v.add_child(s)
	b.set_meta("color", c)
	b.set_meta("stand", p + Vector3(sin(yaw), 0, cos(yaw)) * 0.95 * 1.0)
	packs.append(b)

func take(p: StaticBody3D, gone: bool) -> void:
	p.visible = not gone
	p.collision_layer = 0 if gone else 2

func set_door(open: bool) -> void:
	door.rotation.y = 1.9 if open else 0.0
	sign_lbl.text = "APERTO" if open else "CHIUSO"
	sign_lbl.modulate = Color("27ae60") if open else Color("c0392b")

func _mirror(p: Vector3, yaw: float) -> void:
	var m := Node3D.new()
	m.position = p
	m.rotation = Vector3(0.45, yaw, 0)
	add_child(m)
	m.rotation_order = EULER_ORDER_YXZ
	var vp := SubViewport.new()
	vp.size = Vector2i(384, 384)
	vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	m.add_child(vp)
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
	vec3 c = texture(tex, q * 0.5 + 0.5).rgb;
	ALBEDO = r > 0.93 ? vec3(0.85, 0.2, 0.15) : c * 1.05 + 0.03 * (1.0 - r);
}"""
	sm.set_shader_parameter("tex", vp.get_texture())
	d.material_override = sm
	m.add_child(d)
	m.set_meta("vp", vp)
	mirrors.append(m)

func show_mirrors(on: bool) -> void:
	for m in mirrors:
		m.visible = on
		var vp: SubViewport = m.get_meta("vp")
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED

func _make_grid() -> void:
	grid.region = Rect2i(-16, -16, 33, 45)
	grid.cell_size = Vector2(CELL, CELL)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	for x in range(-16, 17):
		for z in range(-16, 29):
			var p := Vector2(x, z) * CELL
			for r in _solid:
				if r.grow(0.32).has_point(p):
					grid.set_point_solid(Vector2i(x, z))

func _near(p: Vector3) -> Vector2i:
	var c := Vector2i(clampi(roundi(p.x / CELL), -16, 16), clampi(roundi(p.z / CELL), -16, 28))
	if not grid.is_point_solid(c):
		return c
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
	for c in grid.get_id_path(_near(a), _near(b)):
		out.append(Vector3(c.x * CELL, 0, c.y * CELL))
	if out.size() > 1:
		out.remove_at(0)
	return out
