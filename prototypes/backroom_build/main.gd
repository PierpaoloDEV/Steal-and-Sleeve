extends Node3D
## PROTOTIPO USA E GETTA - ticket "Come si costruisce nel retrobottega".
## Domanda: come si piazzano, ruotano e collegano macchinari e nastri nel retrobottega?
## Stesso retrobottega (livello 3, 10x8 celle) e stessi pezzi per tutti; cambia solo il modo di costruire (frecce).
## Il tasto B cambia come si vedono i colli di bottiglia. Velocità e quantità NON sono bilanciate.

const S := 1.5
const W := 10
const H := 8
const DIRV := [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]
const GAP := 0.5
const BELT_SPEED := 1.5
const BAIA_T := 1.2
const DESK_T := 15.0
const CASS_CAP := 25
const RAR_COL := [Color("cfcfcf"), Color("62c462"), Color("3d7be0"), Color("a64de0"), Color("e8b830"), Color("ff3d6e")]
const RAR_W := [62.0, 25.0, 8.0, 3.5, 1.2, 0.3]
const ORDER := ["nastro", "baia", "scrivania", "cassetta", "splitter"]
const KINDS := {
	"nastro": {"name": "Nastro", "len": 1, "wid": 1},
	"baia": {"name": "Baia di carico", "len": 2, "wid": 1},
	"scrivania": {"name": "Scrivania sbustatore", "len": 2, "wid": 2},
	"cassetta": {"name": "Cassetta carte", "len": 1, "wid": 1},
	"splitter": {"name": "Splitter / Unione", "len": 1, "wid": 1},
	"banco": {"name": "Banco da lavoro", "len": 1, "wid": 2, "fixed": true},
	"deposito": {"name": "Deposito", "len": 1, "wid": 2, "fixed": true},
	"scivolo": {"name": "Scivolo", "len": 1, "wid": 1, "fixed": true},
	"garage": {"name": "Porta del garage", "len": 1, "wid": 1, "fixed": true},
	"pezzi": {"name": "Pezzi da montare", "len": 1, "wid": 2, "fixed": true},
}
const VARIANTS := [
	["A", "Pianta dall'alto", "[b]Tab[/b] entra ed esce dalla costruzione: la camera sale sopra la stanza e la griglia è sempre visibile.\nI Pezzi da montare sono la barra in basso: [b]1-5[/b] o clic per sceglierne uno.\n[b]R[/b] ruota, [b]clic[/b] piazza, [b]trascina[/b] col nastro per stenderlo a L, [b]clic destro[/b] smonta (torna nella barra).\n[b]WASD[/b] sposta la vista, [b]rotella[/b] zoom."],
	["B", "In prima persona", "Si costruisce senza lasciare la prima persona: la griglia compare per terra intorno a dove guardi.\nVai al bancale [b]Pezzi da montare[/b], guardalo e premi [b]1-5[/b] per prendere un pezzo (i nastri 10 alla volta).\n[b]Clic[/b] piazza dove guardi; [b]tieni premuto[/b] e cammina o guardati intorno per stendere i nastri.\n[b]R[/b] ruota, [b]clic destro[/b] smonta e te lo rimette in mano, [b]Q[/b] rimette tutto sul bancale."],
	["C", "Plastico", "[b]Tab[/b]: la camera vola su un plastico in prospettiva; la griglia si vede solo intorno al cursore.\nI Pezzi da montare sono il pannello a destra (o [b]1-5[/b]). [b]R[/b] ruota, [b]clic[/b] piazza.\n[b]Nastri:[/b] clic sulla partenza (anche su una macchina), poi clic sull'arrivo: il percorso lo trova il gioco.\n[b]Q/E[/b] gira la vista, [b]rotella[/b] zoom, [b]WASD[/b] sposta, [b]clic destro[/b] annulla o smonta."],
]
const BMODES := ["Solo a vista", "Icone sulle macchine", "Mappa del flusso"]


class Piece:
	var kind := ""
	var origin := Vector2i.ZERO
	var dir := 0
	var cells: Array[Vector2i] = []
	var fixed := false
	var node: Node3D
	var base_mat: StandardMaterial3D
	var label: Label3D
	var worker: MeshInstance3D
	var stack: MeshInstance3D
	var items: Array = []
	var buf: Array = []
	var outq: Array = []
	var cur = null
	var work := -1.0
	var timer := 0.0
	var rr := 0
	var count := 0
	var status := ""
	var busy := 0.0


var grid := {}
var pieces: Array[Piece] = []
var pezzi := {"nastro": 24, "baia": 1, "scrivania": 1, "cassetta": 2, "splitter": 2}
var deposit := 500
var album := 0
var desk_mul := 5.0
var bmode := 0
var variant := 0
var building := false
var sel := "nastro"
var rot := 0
var cur = null # cella sotto il cursore / mirino
var t := 0.0

var drag_start = null # A
var hand_kind := "" # B
var hand_n := 0
var b_drag := false
var b_last = null
var route_start = null # C
var c_yaw := 0
var c_zoom := 1.0
var c_center := Vector3(W * S / 2, 0, H * S / 2)
var a_zoom := 1.0
var a_center := Vector3(W * S / 2, 0, H * S / 2)

var player: CharacterBody3D
var head: Node3D
var fp_cam: Camera3D
var build_cam: Camera3D
var grid_mat: ShaderMaterial
var walls: Array[Node3D] = []
var pallet_label: Label3D
var pack_mesh: BoxMesh
var card_mesh: BoxMesh
var pack_mat: StandardMaterial3D
var rar_mats: Array[StandardMaterial3D] = []
var ghost_ok: StandardMaterial3D
var ghost_bad: StandardMaterial3D
var gpool := {}
var gused := {}

var info: RichTextLabel
var status_lbl: Label
var hotbar: HBoxContainer
var side_panel: PanelContainer
var side_box: VBoxContainer
var hand_lbl: Label
var prompt_lbl: Label
var cross: Label
var switch_lbl: Label
var toast: Label
var toast_t := 0.0


func _ready() -> void:
	randomize()
	setup_world()
	setup_player()
	setup_ui()
	pack_mesh = BoxMesh.new()
	pack_mesh.size = Vector3(0.36, 0.1, 0.5)
	card_mesh = BoxMesh.new()
	card_mesh.size = Vector3(0.28, 0.02, 0.38)
	pack_mat = mat(Color("e0562b"))
	for c in RAR_COL:
		rar_mats.append(mat(c))
	ghost_ok = mat(Color(0.3, 1.0, 0.45, 0.45), true)
	ghost_bad = mat(Color(1.0, 0.25, 0.25, 0.45), true)
	# elementi fissi
	place("banco", Vector2i(0, 0), 3)
	place("deposito", Vector2i(3, 0), 3)
	place("scivolo", Vector2i(6, 0), 3)
	place("garage", Vector2i(9, 3), 0)
	place("pezzi", Vector2i(9, 7), 1)
	# una piccola linea già montata, così il flusso si vede subito
	place("baia", Vector2i(0, 3), 0)
	place("nastro", Vector2i(2, 3), 0)
	place("nastro", Vector2i(3, 3), 0)
	place("scrivania", Vector2i(4, 3), 0)
	place("nastro", Vector2i(6, 4), 0)
	place("nastro", Vector2i(7, 4), 1)
	place("nastro", Vector2i(7, 5), 1)
	place("cassetta", Vector2i(7, 6), 0)
	place("scrivania", Vector2i(2, 5), 0) # scrivania non collegata: resta senza bustine
	update_pallet()
	set_variant(0)
	if "shot" in OS.get_cmdline_user_args():
		shots()


# ---------------------------------------------------------------- mondo

func mat(c: Color, unshaded := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.85
	if c.a < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if unshaded:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m


func box(parent: Node3D, size: Vector3, pos: Vector3, c: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat(c)
	mi.position = pos
	parent.add_child(mi)
	return mi


func arrow(parent: Node3D, y: float, z: float, s: float, c: Color) -> void:
	var mi := MeshInstance3D.new()
	var pm := PrismMesh.new()
	pm.size = Vector3(s, s, 0.03)
	mi.mesh = pm
	mi.material_override = mat(c)
	mi.rotation.x = -PI / 2
	mi.position = Vector3(0, y, z)
	parent.add_child(mi)


func static_box(parent: Node3D, size: Vector3, pos: Vector3, layer: int) -> void:
	var sb := StaticBody3D.new()
	sb.collision_layer = layer
	sb.collision_mask = 0
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = size
	cs.shape = bs
	sb.add_child(cs)
	sb.position = pos
	parent.add_child(sb)


func setup_world() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("1c1f26")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("c9cfdc")
	e.ambient_light_energy = 0.6
	e.ssao_enabled = true
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-1.0, 0.6, 0)
	sun.shadow_enabled = true
	sun.light_energy = 0.9
	add_child(sun)
	var room := Node3D.new()
	add_child(room)
	var ctr := Vector3(W * S / 2, 0, H * S / 2)
	box(room, Vector3(W * S, 0.2, H * S), ctr + Vector3(0, -0.1, 0), Color("8b8780"))
	static_box(room, Vector3(W * S, 0.2, H * S), ctr + Vector3(0, -0.1, 0), 1)
	# pavimento esterno, così la stanza non galleggia
	box(room, Vector3(W * S + 30, 0.1, H * S + 30), ctr + Vector3(0, -0.3, 0), Color("2a2d33"))
	for wd in [[Vector3(W * S + 0.6, 3, 0.3), Vector3(ctr.x, 1.5, -0.15)],
			[Vector3(W * S + 0.6, 3, 0.3), Vector3(ctr.x, 1.5, H * S + 0.15)],
			[Vector3(0.3, 3, H * S), Vector3(-0.15, 1.5, ctr.z)],
			[Vector3(0.3, 3, H * S), Vector3(W * S + 0.15, 1.5, ctr.z)]]:
		var wn := Node3D.new()
		wn.position = Vector3(wd[1].x, 0, wd[1].z)
		room.add_child(wn)
		var m := box(wn, wd[0], Vector3(0, 1.5, 0), Color("b9ad9a"))
		m.name = "mesh"
		static_box(room, wd[0], wd[1], 2)
		walls.append(wn)
	# griglia
	var gp := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(W * S, H * S)
	gp.mesh = pm
	gp.position = ctr + Vector3(0, 0.012, 0)
	grid_mat = ShaderMaterial.new()
	grid_mat.shader = load("res://grid.gdshader")
	gp.material_override = grid_mat
	gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(gp)


func setup_player() -> void:
	player = CharacterBody3D.new()
	player.collision_layer = 4
	player.collision_mask = 3
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.3
	cap.height = 1.7
	cs.shape = cap
	cs.position.y = 0.85
	player.add_child(cs)
	head = Node3D.new()
	head.position.y = 1.6
	player.add_child(head)
	fp_cam = Camera3D.new()
	fp_cam.fov = 75
	head.add_child(fp_cam)
	add_child(player)
	player.position = Vector3(5.5 * S, 0, 6.6 * S)
	build_cam = Camera3D.new()
	build_cam.fov = 45
	add_child(build_cam)


# ---------------------------------------------------------------- pezzi

func footprint(kind: String, origin: Vector2i, dir: int) -> Array[Vector2i]:
	var k: Dictionary = KINDS[kind]
	var res: Array[Vector2i] = []
	var f: Vector2i = DIRV[dir]
	var side: Vector2i = DIRV[(dir + 1) % 4]
	for i in k["len"]:
		for j in k["wid"]:
			res.append(origin + f * i + side * j)
	return res


func cell_center(c: Vector2i) -> Vector3:
	return Vector3((c.x + 0.5) * S, 0.0, (c.y + 0.5) * S)


func cells_center(cells: Array[Vector2i]) -> Vector3:
	var v := Vector3.ZERO
	for c in cells:
		v += cell_center(c)
	return v / cells.size()


func yaw(dir: int) -> float:
	var d: Vector2i = DIRV[dir]
	return atan2(-d.x, -d.y)


func in_room(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < W and c.y < H


func can_place(kind: String, origin: Vector2i, dir: int) -> bool:
	for c in footprint(kind, origin, dir):
		if not in_room(c) or grid.has(c):
			return false
	return true


func dir_of(v: Vector2i) -> int:
	return DIRV.find(v)


func make_visual(kind: String, p: Piece = null) -> Node3D:
	var n := Node3D.new()
	var k: Dictionary = KINDS[kind]
	var L: float = k["len"] * S
	var Wd: float = k["wid"] * S
	var hgt := 1.0
	match kind:
		"nastro":
			var b := box(n, Vector3(S * 0.78, 0.12, S * 0.99), Vector3(0, 0.06, 0), Color("3b3f46"))
			box(n, Vector3(0.08, 0.2, S * 0.99), Vector3(-S * 0.42, 0.1, 0), Color("9aa0a8"))
			box(n, Vector3(0.08, 0.2, S * 0.99), Vector3(S * 0.42, 0.1, 0), Color("9aa0a8"))
			arrow(n, 0.125, 0.0, 0.45, Color("f0c040"))
			if p:
				p.base_mat = b.material_override as StandardMaterial3D
			hgt = 0.2
		"baia":
			box(n, Vector3(Wd * 0.9, 1.0, L * 0.92), Vector3(0, 0.5, 0), Color("d98c2b"))
			box(n, Vector3(Wd * 0.6, 0.45, 0.06), Vector3(0, 0.3, -L * 0.46), Color("201a14"))
			arrow(n, 1.02, -L * 0.2, 0.6, Color("fff1c8"))
			hgt = 1.0
		"scrivania":
			box(n, Vector3(Wd * 0.88, 0.72, L * 0.45), Vector3(0, 0.36, -L * 0.15), Color("5e4630"))
			box(n, Vector3(Wd * 0.94, 0.08, L * 0.5), Vector3(0, 0.76, -L * 0.15), Color("a07850"))
			var w := MeshInstance3D.new()
			var cm := CapsuleMesh.new()
			cm.radius = 0.25
			cm.height = 1.2
			w.mesh = cm
			w.material_override = mat(Color("4f7fbf"))
			w.position = Vector3(0, 0.7, L * 0.28)
			n.add_child(w)
			if p:
				p.worker = w
			hgt = 1.4
		"cassetta":
			box(n, Vector3(S * 0.8, 0.06, S * 0.8), Vector3(0, 0.03, 0), Color("2f5aa8"))
			for sx in [-1, 1]:
				box(n, Vector3(0.06, 0.5, S * 0.8), Vector3(sx * S * 0.37, 0.25, 0), Color("4a7bd0"))
				box(n, Vector3(S * 0.8, 0.5, 0.06), Vector3(0, 0.25, sx * S * 0.37), Color("4a7bd0"))
			var st := box(n, Vector3(S * 0.6, 0.44, S * 0.6), Vector3(0, 0.06, 0), Color("e8e4d8"))
			st.scale.y = 0.01
			if p:
				p.stack = st
			hgt = 0.5
		"splitter":
			box(n, Vector3(S * 0.8, 0.45, S * 0.8), Vector3(0, 0.225, 0), Color("7a4ad0"))
			arrow(n, 0.46, 0.0, 0.4, Color("e8dcff"))
			hgt = 0.45
		_:
			hgt = {"banco": 0.9, "deposito": 1.6, "scivolo": 1.2, "garage": 2.6, "pezzi": 0.15}[kind]
			var col: Color = {"banco": Color("8a6a4a"), "deposito": Color("6b6f78"), "scivolo": Color("707a5c"), "garage": Color("50555e"), "pezzi": Color("a98c5a")}[kind]
			box(n, Vector3(Wd * 0.94, hgt, L * 0.94), Vector3(0, hgt / 2, 0), col)
			var lb := Label3D.new()
			lb.text = k["name"]
			lb.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			lb.font_size = 48
			lb.pixel_size = 0.006
			lb.outline_size = 10
			lb.position.y = hgt + 0.35
			n.add_child(lb)
			if kind == "pezzi":
				pallet_label = lb
				lb.position.y = 1.4
				lb.font_size = 40
	if p and kind != "nastro":
		static_box(n, Vector3(Wd * 0.9, maxf(hgt, 0.4), L * 0.9), Vector3(0, maxf(hgt, 0.4) / 2, 0), 1)
		if not KINDS[kind].has("fixed"):
			var lb := Label3D.new()
			lb.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			lb.no_depth_test = true
			lb.font_size = 64
			lb.pixel_size = 0.006
			lb.outline_size = 14
			lb.position.y = hgt + 0.7
			n.add_child(lb)
			p.label = lb
	return n


func place(kind: String, origin: Vector2i, dir: int) -> Piece:
	var p := Piece.new()
	p.kind = kind
	p.origin = origin
	p.dir = dir
	p.cells = footprint(kind, origin, dir)
	p.fixed = KINDS[kind].has("fixed")
	p.node = make_visual(kind, p)
	p.node.position = cells_center(p.cells)
	p.node.rotation.y = yaw(dir)
	add_child(p.node)
	for c in p.cells:
		grid[c] = p
	pieces.append(p)
	return p


func set_dir(p: Piece, d: int) -> void:
	p.dir = d
	p.node.rotation.y = yaw(d)


func remove(p: Piece) -> int:
	var cards := 0
	for e in p.items:
		e["it"]["node"].queue_free()
	for it in p.buf + p.outq:
		it["node"].queue_free()
	if p.cur != null:
		p.cur["node"].queue_free()
	if p.kind == "cassetta":
		album += p.count
	for c in p.cells:
		grid.erase(c)
	pieces.erase(p)
	p.node.queue_free()
	return cards


func update_pallet() -> void:
	var s := "PEZZI DA MONTARE"
	for i in ORDER.size():
		var k: String = ORDER[i]
		s += "\n%d  %s ×%d" % [i + 1, KINDS[k]["name"], pezzi[k]]
	if pallet_label:
		pallet_label.text = s if variant == 1 else "Pezzi da montare"


# ---------------------------------------------------------------- simulazione

func new_item(card: bool) -> Dictionary:
	var mi := MeshInstance3D.new()
	var rar := 0
	if card:
		var r := randf() * 100.0
		while rar < RAR_W.size() - 1 and r > RAR_W[rar]:
			r -= RAR_W[rar]
			rar += 1
		mi.mesh = card_mesh
		mi.material_override = rar_mats[rar]
	else:
		mi.mesh = pack_mesh
		mi.material_override = pack_mat
	add_child(mi)
	return {"card": card, "rar": rar, "node": mi}


func belt_accept(b: Piece, it: Dictionary, from_dir: int) -> bool:
	var entry := 0.0 if from_dir == b.dir else 0.5
	if b.items.is_empty() or b.items.back()["p"] >= entry + GAP:
		b.items.append({"it": it, "p": entry})
		return true
	return false


func push_into(tgt: Piece, it: Dictionary, from_dir: int) -> bool:
	if tgt.kind == "nastro":
		if tgt.dir == (from_dir + 2) % 4:
			return false
		return belt_accept(tgt, it, from_dir)
	match tgt.kind:
		"scrivania":
			if not it["card"] and tgt.buf.size() < 3:
				tgt.buf.append(it)
				return true
		"cassetta":
			if it["card"] and tgt.count < CASS_CAP:
				tgt.count += 1
				it["node"].queue_free()
				return true
		"splitter":
			if tgt.outq.is_empty():
				tgt.outq.append(it)
				it["node"].visible = false
				return true
	return false


## Uscite di una macchina: i nastri accanto che non puntano dentro la macchina.
func outputs(m: Piece) -> Array:
	var res := []
	for c in m.cells:
		for d in 4:
			var n: Vector2i = c + DIRV[d]
			if n in m.cells:
				continue
			var b: Piece = grid.get(n)
			if b and b.kind == "nastro" and not ((n + DIRV[b.dir]) in m.cells):
				res.append([b, d])
	return res


func push_out(m: Piece) -> bool:
	if m.outq.is_empty():
		return true
	var outs := outputs(m)
	for i in outs.size():
		var o: Array = outs[(m.rr + i) % outs.size()]
		if belt_accept(o[0], m.outq[0], o[1]):
			m.outq[0]["node"].visible = true
			m.outq.pop_front()
			m.rr = (m.rr + i + 1) % maxi(outs.size(), 1)
			return true
	return false


func sim(dt: float) -> void:
	for p in pieces:
		match p.kind:
			"nastro":
				var v := BELT_SPEED * dt
				for i in p.items.size():
					var e: Dictionary = p.items[i]
					var cap: float = 1.0 if i == 0 else p.items[i - 1]["p"] - GAP
					e["p"] = maxf(e["p"], minf(e["p"] + v, cap))
				p.status = "empty" if p.items.is_empty() else "moving"
				if not p.items.is_empty() and p.items[0]["p"] >= 1.0:
					var tgt: Piece = grid.get(p.cells[0] + DIRV[p.dir])
					if tgt and push_into(tgt, p.items[0]["it"], p.dir):
						p.items.pop_front()
					else:
						p.status = "blocked"
			"baia":
				p.timer -= dt
				if p.outq.is_empty() and p.timer <= 0.0 and deposit > 0:
					var it := new_item(false)
					it["node"].visible = false
					p.outq.append(it)
					deposit -= 1
					p.timer = BAIA_T
				push_out(p)
				p.status = "blocked" if not p.outq.is_empty() and p.timer <= -0.3 else "ok"
				p.busy = lerpf(p.busy, 0.0 if p.status == "blocked" else 1.0, dt)
			"scrivania":
				if p.work >= 0.0:
					p.work -= dt * desk_mul
					if p.work < 0.0:
						p.cur["node"].queue_free()
						p.cur = null
						for i in 5:
							var c := new_item(true)
							c["node"].visible = false
							p.outq.append(c)
				if p.work < 0.0 and p.outq.is_empty() and not p.buf.is_empty():
					p.cur = p.buf.pop_front()
					p.work = DESK_T
				push_out(p)
				if p.work >= 0.0:
					p.status = "working"
				elif not p.outq.is_empty():
					p.status = "blocked"
				else:
					p.status = "starved"
				p.busy = lerpf(p.busy, 1.0 if p.status == "working" else 0.0, dt * 0.7)
			"splitter":
				var ok := push_out(p)
				p.status = "blocked" if not ok else "ok"
				p.busy = lerpf(p.busy, 0.0 if p.status == "blocked" else 1.0, dt)
			"cassetta":
				p.status = "full" if p.count >= CASS_CAP else "ok"
				p.busy = float(p.count) / CASS_CAP


func draw_sim() -> void:
	for p in pieces:
		match p.kind:
			"nastro":
				var f := Vector3(DIRV[p.dir].x, 0, DIRV[p.dir].y)
				for e in p.items:
					var n: MeshInstance3D = e["it"]["node"]
					n.position = cell_center(p.cells[0]) + f * (e["p"] - 0.5) * S + Vector3(0, 0.19, 0)
					n.rotation = Vector3(0, yaw(p.dir), 0)
				var c := Color("3b3f46")
				if bmode == 1 and p.status == "blocked":
					c = Color("8a3a34")
				elif bmode == 2:
					c = {"moving": Color("2f8a3a"), "blocked": Color("c02a2a"), "empty": Color("26282c")}[p.status]
				p.base_mat.albedo_color = c
			"scrivania":
				var base := p.node.global_transform
				for i in p.buf.size():
					p.buf[i]["node"].global_position = base * Vector3(0.9, 0.85 + i * 0.11, -0.4)
					p.buf[i]["node"].rotation.y = p.node.rotation.y
				if p.cur != null:
					var k := clampf(p.work / DESK_T, 0.0, 1.0)
					p.cur["node"].global_position = base * Vector3(0, 0.88, 0.0)
					p.cur["node"].scale = Vector3(1, 1, 0.4 + 0.6 * k)
					p.cur["node"].rotation.y = p.node.rotation.y + sin(t * 18) * 0.15
				# lo sbustatore: lavora, si guarda intorno se è bloccato, dorme se non ha bustine
				var w := p.worker
				match p.status:
					"working":
						w.position.y = 0.7 + absf(sin(t * 10)) * 0.06
						w.rotation = Vector3.ZERO
					"blocked":
						w.position.y = 0.75
						w.rotation = Vector3(0, sin(t * 3) * 0.7, 0)
					_:
						w.position.y = 0.62
						w.rotation = Vector3(0, 0, 0.55)
			"cassetta":
				var r := float(p.count) / CASS_CAP
				p.stack.scale.y = maxf(r, 0.01)
				p.stack.position.y = 0.06 + 0.22 * r
		if p.label:
			var txt := ""
			var col := Color.WHITE
			if bmode == 1:
				match p.status:
					"blocked":
						txt = "!  uscita bloccata"
						col = Color("ff5a4a")
					"starved":
						txt = "zzz  senza bustine"
						col = Color("9fb4d8")
					"full":
						txt = "PIENA"
						col = Color("ffb030")
			elif bmode == 2:
				if p.kind == "cassetta":
					txt = "%d/%d" % [p.count, CASS_CAP]
					col = Color("6fe07a").lerp(Color("ff4a3a"), p.busy)
				else:
					txt = "%d%%" % roundi(p.busy * 100)
					col = Color("ff4a3a").lerp(Color("6fe07a"), p.busy)
			p.label.text = txt
			p.label.modulate = col


# ---------------------------------------------------------------- fantasmi (anteprima)

func ghost_begin() -> void:
	gused.clear()


func ghost(kind: String, origin: Vector2i, dir: int, ok: bool) -> void:
	if not gpool.has(kind):
		gpool[kind] = []
	var arr: Array = gpool[kind]
	var i: int = gused.get(kind, 0)
	if i >= arr.size():
		var g := make_visual(kind)
		add_child(g)
		arr.append(g)
	var g: Node3D = arr[i]
	gused[kind] = i + 1
	g.visible = true
	g.position = cells_center(footprint(kind, origin, dir)) + Vector3(0, 0.03, 0)
	g.rotation.y = yaw(dir)
	for ch in g.find_children("*", "MeshInstance3D", true, false):
		(ch as MeshInstance3D).material_override = ghost_ok if ok else ghost_bad


func ghost_end() -> void:
	for kind in gpool:
		var arr: Array = gpool[kind]
		for i in range(gused.get(kind, 0), arr.size()):
			arr[i].visible = false


# ---------------------------------------------------------------- percorsi dei nastri

func with_dirs(cells: Array[Vector2i], last_dir: int) -> Array:
	var out := []
	for i in cells.size():
		var d := last_dir
		if i + 1 < cells.size():
			d = dir_of(cells[i + 1] - cells[i])
		elif i > 0:
			d = dir_of(cells[i] - cells[i - 1])
		out.append([cells[i], d])
	return out


func lpath(a: Vector2i, b: Vector2i) -> Array:
	var cells: Array[Vector2i] = [a]
	var d := b - a
	var c := a
	var horiz_first := absi(d.x) >= absi(d.y)
	for leg in 2:
		var horiz := horiz_first if leg == 0 else not horiz_first
		if horiz:
			while c.x != b.x:
				c.x += signi(d.x)
				cells.append(c)
		else:
			while c.y != b.y:
				c.y += signi(d.y)
				cells.append(c)
	return with_dirs(cells, rot)


func best_side(m: Piece, target: Vector2i):
	var best = null
	var bd := 1 << 30
	for c in m.cells:
		for d in DIRV:
			var n: Vector2i = c + d
			if in_room(n) and not grid.has(n):
				var dist := absi(n.x - target.x) + absi(n.y - target.y)
				if dist < bd:
					bd = dist
					best = n
	return best


func route(a: Vector2i, b: Vector2i) -> Array:
	var src: Piece = grid.get(a)
	var dst: Piece = grid.get(b)
	var start = a
	if src and src.kind != "nastro":
		start = best_side(src, b)
	elif src:
		return []
	if dst == src:
		dst = null
	var goal = b
	if dst and dst.kind != "nastro":
		goal = best_side(dst, start if start != null else b)
	elif dst:
		return []
	if start == null or goal == null:
		return []
	var prev := {start: start}
	var q: Array[Vector2i] = [start]
	while not q.is_empty():
		var c: Vector2i = q.pop_front()
		if c == goal:
			break
		for d in DIRV:
			var n: Vector2i = c + d
			if in_room(n) and not grid.has(n) and not prev.has(n):
				prev[n] = c
				q.append(n)
	if not prev.has(goal):
		return []
	var cells: Array[Vector2i] = []
	var c: Vector2i = goal
	while c != start:
		cells.push_front(c)
		c = prev[c]
	cells.push_front(start)
	var out := with_dirs(cells, rot)
	if dst:
		for d in 4:
			if (goal + DIRV[d]) in dst.cells:
				out.back()[1] = d
				break
	return out


func place_belts(path: Array, from_hand := false) -> void:
	for e in path:
		var c: Vector2i = e[0]
		var p: Piece = grid.get(c)
		if p and p.kind == "nastro":
			set_dir(p, e[1])
			continue
		if not in_room(c) or p:
			continue
		if from_hand:
			if hand_n <= 0:
				say("Nastri finiti: prendine altri dal bancale")
				break
			hand_n -= 1
		else:
			if pezzi["nastro"] <= 0:
				say("Nastri finiti nei Pezzi da montare")
				break
			pezzi["nastro"] -= 1
		place("nastro", c, e[1])
	if from_hand and hand_n <= 0:
		hand_kind = ""
	update_pallet()


# ---------------------------------------------------------------- input

func set_variant(v: int) -> void:
	if route_start != null or drag_start != null:
		route_start = null
		drag_start = null
	return_hand()
	variant = (v + 3) % 3
	set_building(false)
	switch_lbl.text = "%s  ·  %s" % [VARIANTS[variant][0], VARIANTS[variant][1]]
	update_pallet()


func set_building(on: bool) -> void:
	building = on and variant != 1
	drag_start = null
	route_start = null
	if building:
		build_cam.global_transform = fp_cam.global_transform
		build_cam.current = true
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		if variant == 0:
			a_center = Vector3(W * S / 2, 0, H * S / 2)
		else:
			c_center = Vector3(W * S / 2, 0, H * S / 2)
	else:
		fp_cam.current = true
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func return_hand() -> void:
	if hand_kind != "":
		pezzi[hand_kind] += hand_n
		hand_kind = ""
		hand_n = 0
		update_pallet()


func looking_at_pallet() -> bool:
	if cur == null:
		return false
	var p: Piece = grid.get(cur)
	return p != null and p.kind == "pezzi"


func select(k: String) -> void:
	if variant == 1:
		if not looking_at_pallet():
			say("Per prendere un pezzo guarda il bancale Pezzi da montare")
			return
		if hand_kind != "" and hand_kind != k:
			return_hand()
		var n: int = mini(pezzi[k], 10 if k == "nastro" else 1)
		if n <= 0:
			say("Sul bancale non c'è più: " + KINDS[k]["name"])
			return
		pezzi[k] -= n
		hand_kind = k
		hand_n += n
		update_pallet()
	else:
		sel = k


func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.rotate_y(-ev.relative.x * 0.0025)
		head.rotation.x = clampf(head.rotation.x - ev.relative.y * 0.0025, -1.45, 1.45)
		return
	if ev is InputEventKey and ev.pressed and not ev.echo:
		match ev.physical_keycode:
			KEY_LEFT:
				set_variant(variant - 1)
			KEY_RIGHT:
				set_variant(variant + 1)
			KEY_TAB:
				set_building(not building)
			KEY_H:
				info.get_parent().visible = not info.get_parent().visible
			KEY_B:
				bmode = (bmode + 1) % 3
			KEY_R:
				rot = (rot + 1) % 4
			KEY_V:
				for p in pieces:
					if p.kind == "cassetta":
						album += p.count
						p.count = 0
				say("Cassette svuotate nell'album")
			KEY_EQUAL, KEY_KP_ADD:
				desk_mul = {1.0: 2.0, 2.0: 5.0, 5.0: 10.0, 10.0: 10.0}[desk_mul]
			KEY_MINUS, KEY_KP_SUBTRACT:
				desk_mul = {1.0: 1.0, 2.0: 1.0, 5.0: 2.0, 10.0: 5.0}[desk_mul]
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_Q:
				if variant == 1:
					return_hand()
				elif building and variant == 2:
					c_yaw = (c_yaw + 3) % 4
			KEY_E:
				if building and variant == 2:
					c_yaw = (c_yaw + 1) % 4
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5:
				select(ORDER[ev.physical_keycode - KEY_1])
		return
	if ev is InputEventMouseButton:
		if ev.pressed and ev.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var z := 0.9 if ev.button_index == MOUSE_BUTTON_WHEEL_UP else 1.1
			if variant == 0:
				a_zoom = clampf(a_zoom * z, 0.4, 1.6)
			elif variant == 2:
				c_zoom = clampf(c_zoom * z, 0.4, 1.6)
			return
		if not building and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and ev.pressed:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return
		if ev.button_index == MOUSE_BUTTON_LEFT:
			click(ev.pressed)
		elif ev.button_index == MOUSE_BUTTON_RIGHT and ev.pressed:
			rclick()


func click(pressed: bool) -> void:
	if variant == 0 and building:
		if pressed:
			if cur == null:
				return
			if sel == "nastro":
				drag_start = cur
			elif can_place(sel, cur, rot) and pezzi[sel] > 0:
				pezzi[sel] -= 1
				place(sel, cur, rot)
				update_pallet()
		elif drag_start != null:
			if cur != null:
				place_belts(lpath(drag_start, cur))
			drag_start = null
	elif variant == 1:
		if not pressed:
			b_drag = false
			return
		if cur == null or hand_kind == "":
			return
		if hand_kind == "nastro":
			b_drag = true
			b_last = cur
			place_belts([[cur, rot]], true)
		elif can_place(hand_kind, cur, rot):
			place(hand_kind, cur, rot)
			hand_n -= 1
			if hand_n <= 0:
				hand_kind = ""
	elif variant == 2 and building and pressed:
		if cur == null:
			return
		if sel == "nastro":
			if route_start == null:
				route_start = cur
			else:
				var path := route(route_start, cur)
				if path.is_empty():
					if route_start == cur and not grid.has(cur):
						place_belts([[cur, rot]])
						route_start = null
					else:
						say("Non trovo un percorso libero")
				else:
					place_belts(path)
					route_start = null
		elif can_place(sel, cur, rot) and pezzi[sel] > 0:
			pezzi[sel] -= 1
			place(sel, cur, rot)
			update_pallet()


func rclick() -> void:
	if variant == 2 and route_start != null:
		route_start = null
		return
	if variant == 0 and drag_start != null:
		drag_start = null
		return
	if cur == null or (variant != 1 and not building):
		return
	var p: Piece = grid.get(cur)
	if p == null or p.fixed:
		return
	if variant == 1:
		if hand_kind != "" and hand_kind != p.kind:
			say("Hai le mani piene: Q per posare sul bancale")
			return
		hand_kind = p.kind
		hand_n += 1
		remove(p)
	else:
		pezzi[p.kind] += 1
		remove(p)
		update_pallet()


# ---------------------------------------------------------------- ciclo

func _physics_process(dt: float) -> void:
	var v := Vector3.ZERO
	if not building:
		var f := -player.global_transform.basis.z
		var r := player.global_transform.basis.x
		if Input.is_physical_key_pressed(KEY_W): v += f
		if Input.is_physical_key_pressed(KEY_S): v -= f
		if Input.is_physical_key_pressed(KEY_D): v += r
		if Input.is_physical_key_pressed(KEY_A): v -= r
	v = v.normalized() * 4.0
	player.velocity.x = v.x
	player.velocity.z = v.z
	player.velocity.y = 0.0 if player.is_on_floor() else player.velocity.y - 9.8 * dt
	player.move_and_slide()


func ray_cell(from: Vector3, dir: Vector3, maxd: float):
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * maxd)
	q.collision_mask = 1
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	if r.is_empty():
		return null
	var p: Vector3 = r.position - r.normal * 0.05
	var c := Vector2i(floori(p.x / S), floori(p.z / S))
	return c if in_room(c) else null


func pan_input() -> Vector2:
	var v := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W): v.y -= 1
	if Input.is_physical_key_pressed(KEY_S): v.y += 1
	if Input.is_physical_key_pressed(KEY_A): v.x -= 1
	if Input.is_physical_key_pressed(KEY_D): v.x += 1
	return v


func _process(dt: float) -> void:
	t += dt
	sim(dt)
	draw_sim()
	# camera
	if building and variant == 0:
		var pv := pan_input() * dt * 10.0
		a_center += Vector3(pv.x, 0, pv.y)
		var tgt := Transform3D(Basis(), a_center + Vector3(0, 34 * a_zoom, 0.01)).looking_at(a_center, Vector3.FORWARD)
		build_cam.fov = 22
		build_cam.global_transform = build_cam.global_transform.interpolate_with(tgt, minf(1.0, dt * 7))
	elif building and variant == 2:
		var off := Vector3(0, 12, 11).rotated(Vector3.UP, c_yaw * PI / 2) * c_zoom
		var fwd := Vector3(-off.x, 0, -off.z).normalized()
		var right := fwd.cross(Vector3.UP)
		var pv := pan_input() * dt * 10.0
		c_center += right * pv.x - fwd * pv.y
		var tgt := Transform3D(Basis(), c_center + off).looking_at(c_center, Vector3.UP)
		build_cam.fov = 45
		build_cam.global_transform = build_cam.global_transform.interpolate_with(tgt, minf(1.0, dt * 6))
	# muri tagliati in costruzione, per vedere dentro
	for w in walls:
		var target := 0.08 if building else 1.0
		w.scale.y = lerpf(w.scale.y, target, minf(1.0, dt * 8))
	# cella sotto il cursore
	if building:
		var mp := get_viewport().get_mouse_position()
		cur = ray_cell(build_cam.project_ray_origin(mp), build_cam.project_ray_normal(mp), 200.0)
	else:
		cur = ray_cell(fp_cam.global_position, -fp_cam.global_transform.basis.z, 7.0)
	# B: stendere i nastri tenendo premuto
	if variant == 1 and b_drag and cur != null and b_last != null and cur != b_last and hand_kind == "nastro":
		var path := lpath(b_last, cur)
		var lp: Piece = grid.get(b_last)
		if lp and lp.kind == "nastro" and path.size() > 1:
			set_dir(lp, path[0][1])
		path.pop_front()
		place_belts(path, true)
		b_last = cur
	draw_ghosts()
	draw_ui(dt)


func draw_ghosts() -> void:
	ghost_begin()
	var ga := 0.0
	var gc := Vector3.ZERO
	var gr := 10000.0
	if cur != null:
		gc = cell_center(cur)
	if variant == 0 and building:
		ga = 0.45
		if cur != null:
			if sel == "nastro" and drag_start != null:
				for e in lpath(drag_start, cur):
					var p: Piece = grid.get(e[0])
					if p == null or p.kind == "nastro":
						ghost("nastro", e[0], e[1], p == null)
			else:
				ghost(sel, cur, rot, can_place(sel, cur, rot) and pezzi[sel] > 0)
	elif variant == 1:
		if hand_kind != "":
			ga = 0.55
			gr = 4.5
			if cur != null and not b_drag:
				ghost(hand_kind, cur, rot, can_place(hand_kind, cur, rot))
	elif variant == 2 and building:
		ga = 0.6
		gr = 4.0
		if cur != null:
			if sel == "nastro" and route_start != null:
				var path := route(route_start, cur)
				if path.is_empty():
					ghost("nastro", cur, rot, false)
				for e in path:
					ghost("nastro", e[0], e[1], true)
			else:
				ghost(sel, cur, rot, can_place(sel, cur, rot) and pezzi[sel] > 0)
	ghost_end()
	grid_mat.set_shader_parameter("alpha", ga)
	grid_mat.set_shader_parameter("center", gc)
	grid_mat.set_shader_parameter("radius", gr)


# ---------------------------------------------------------------- interfaccia

func panel(parent: Node, pos: Vector2) -> PanelContainer:
	var pc := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.06, 0.08, 0.78)
	sb.set_corner_radius_all(8)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	pc.add_theme_stylebox_override("panel", sb)
	pc.position = pos
	parent.add_child(pc)
	return pc


func btn(parent: Node, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(cb)
	parent.add_child(b)
	return b


func setup_ui() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)
	var p1 := panel(ui, Vector2(10, 10))
	info = RichTextLabel.new()
	info.bbcode_enabled = true
	info.fit_content = true
	info.custom_minimum_size = Vector2(620, 0)
	info.add_theme_font_size_override("normal_font_size", 14)
	info.add_theme_font_size_override("bold_font_size", 14)
	p1.add_child(info)
	var p2 := panel(ui, Vector2(930, 10))
	status_lbl = Label.new()
	status_lbl.add_theme_font_size_override("font_size", 14)
	p2.add_child(status_lbl)
	# A: barra dei Pezzi da montare
	hotbar = HBoxContainer.new()
	hotbar.position = Vector2(300, 600)
	hotbar.add_theme_constant_override("separation", 6)
	ui.add_child(hotbar)
	for k in ORDER:
		var b := btn(hotbar, "", select.bind(k))
		b.custom_minimum_size = Vector2(130, 54)
		b.toggle_mode = true
		b.set_meta("kind", k)
	# C: pannello laterale
	side_panel = panel(ui, Vector2(1040, 180))
	side_box = VBoxContainer.new()
	side_panel.add_child(side_box)
	var hl := Label.new()
	hl.text = "PEZZI DA MONTARE"
	side_box.add_child(hl)
	for k in ORDER:
		var b := btn(side_box, "", select.bind(k))
		b.custom_minimum_size = Vector2(210, 34)
		b.toggle_mode = true
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.set_meta("kind", k)
	var cat := btn(side_box, "Catalogo online  (potenziamento)", func(): say("Prototipo: il catalogo online non c'è"))
	cat.disabled = true
	# B: mani e mirino
	hand_lbl = Label.new()
	hand_lbl.position = Vector2(440, 610)
	hand_lbl.size = Vector2(400, 30)
	hand_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hand_lbl.add_theme_font_size_override("font_size", 18)
	hand_lbl.add_theme_constant_override("outline_size", 6)
	ui.add_child(hand_lbl)
	prompt_lbl = Label.new()
	prompt_lbl.position = Vector2(390, 380)
	prompt_lbl.size = Vector2(500, 30)
	prompt_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt_lbl.add_theme_constant_override("outline_size", 6)
	ui.add_child(prompt_lbl)
	cross = Label.new()
	cross.text = "+"
	cross.position = Vector2(633, 345)
	cross.add_theme_font_size_override("font_size", 22)
	ui.add_child(cross)
	toast = Label.new()
	toast.position = Vector2(390, 300)
	toast.size = Vector2(500, 30)
	toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast.add_theme_font_size_override("font_size", 20)
	toast.add_theme_color_override("font_color", Color("ffd27a"))
	toast.add_theme_constant_override("outline_size", 8)
	ui.add_child(toast)
	# barra per cambiare variante
	var sw := panel(ui, Vector2(470, 668))
	var hb := HBoxContainer.new()
	sw.add_child(hb)
	btn(hb, "  ◀  ", func(): set_variant(variant - 1))
	switch_lbl = Label.new()
	switch_lbl.custom_minimum_size = Vector2(220, 0)
	switch_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hb.add_child(switch_lbl)
	btn(hb, "  ▶  ", func(): set_variant(variant + 1))


func say(s: String) -> void:
	toast.text = s
	toast_t = 2.0


func draw_ui(dt: float) -> void:
	var vtxt: String = VARIANTS[variant][2]
	var head_txt := "[b]%s · %s[/b]   %s\n" % [VARIANTS[variant][0], VARIANTS[variant][1], "[color=#8fe39a](costruzione)[/color]" if building else ""]
	info.text = head_txt + vtxt + "\n[color=#9aa3b2]← → modo · B colli di bottiglia · H nasconde l'aiuto · R ruota · V svuota cassette · +/- velocità sbustatori · Esc mouse[/color]"
	status_lbl.text = "Colli di bottiglia [B]: %s\nSbustatori ×%d (solo per il prototipo)\nDeposito: %d bustine\nAlbum: %d carte\nRotazione: %s" % [BMODES[bmode], desk_mul, deposit, album, ["→", "↓", "←", "↑"][rot]]
	hotbar.visible = variant == 0 and building
	side_panel.visible = variant == 2 and building
	for box_ in [hotbar, side_box]:
		for b in box_.get_children():
			if b is Button and b.has_meta("kind"):
				var k: String = b.get_meta("kind")
				var i := ORDER.find(k) + 1
				b.text = ("%d  %s\n×%d" if box_ == hotbar else "%d  %s  ×%d") % [i, KINDS[k]["name"], pezzi[k]]
				b.button_pressed = sel == k
	cross.visible = not building
	hand_lbl.visible = variant == 1
	hand_lbl.text = "In mano: %s ×%d   (R ruota, Q posa)" % [KINDS[hand_kind]["name"], hand_n] if hand_kind != "" else "Mani vuote"
	prompt_lbl.text = ""
	if variant == 1 and looking_at_pallet():
		prompt_lbl.text = "1-5 prendi un pezzo dal bancale"
	elif not building and variant != 1 and cur != null:
		prompt_lbl.text = "Tab per costruire"
	toast_t -= dt
	toast.visible = toast_t > 0


# ---------------------------------------------------------------- screenshot automatici (godot ... -- shot)

func shots() -> void:
	await get_tree().create_timer(5.0).timeout
	var dir := "res://screenshots/"
	set_variant(0)
	set_building(true)
	bmode = 0
	await get_tree().create_timer(1.2).timeout
	sel = "scrivania"
	get_viewport().warp_mouse(Vector2(820, 300))
	await get_tree().create_timer(0.3).timeout
	get_viewport().get_texture().get_image().save_png(dir + "a_pianta.png")
	set_variant(1)
	player.position = Vector3(5.0 * S, 0, 7.4 * S)
	player.rotation.y = 0.35
	head.rotation.x = -0.55
	hand_kind = "nastro"
	hand_n = 6
	pezzi["nastro"] -= 6
	bmode = 1
	await get_tree().create_timer(1.0).timeout
	get_viewport().get_texture().get_image().save_png(dir + "b_prima_persona.png")
	return_hand()
	set_variant(2)
	set_building(true)
	bmode = 2
	sel = "nastro"
	route_start = Vector2i(5, 4)
	get_viewport().warp_mouse(Vector2(330, 330))
	await get_tree().create_timer(1.5).timeout
	get_viewport().get_texture().get_image().save_png(dir + "c_plastico.png")
	get_tree().quit()
