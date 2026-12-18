extends Node3D
## PROTOTIPO USA E GETTA - ticket "Come si scrivono le regole dello smistatore programmabile".
## Domanda: come imposta il giocatore le regole senza che sembri programmare?
## Stesso smistatore, stesse carte, stesse condizioni; cambia il modo di dare le regole (frecce).
## A = foglio di frasi, B = tre cassette con gli adesivi, C = sportelli sul macchinario, senza pannello.

const D := preload("res://data.gd")
const K := preload("res://ui_kit.gd")
const Y := 0.9
const GATE_Z := [1.65, 0.75, -0.15, -1.05]
const SPLIT_Z := -1.95
const ENDS := [Vector3(-5.5, Y, SPLIT_Z), Vector3(0, Y, -6.5), Vector3(5.5, Y, SPLIT_Z)]
const PLATE_X := 0.75
const PRE_Z := 2.75
const VARIANTS := [
	["A", "Foglio di frasi", "Guarda lo smistatore e premi [b]E[/b]. Si legge dall'alto in basso: vince la prima riga che va bene.\nTrascina il numero [b]≡[/b] per cambiare l'ordine. [b]+ e[/b] aggiunge una seconda condizione alla riga."],
	["B", "Tre cassette", "Guarda lo smistatore e premi [b]E[/b]. Trascina gli adesivi sulla cassetta che vuole quelle carte.\nSceglie prima la cassetta a sinistra ([b]◀ ▶[/b] le scambia); l'ultima prende tutto il resto."],
	["C", "Sportelli sul macchinario", "Niente pannello: la carta passa sotto gli sportelli da sinistra a destra e il primo che la vuole la colora.\nSul cartello: [b]rotella[/b] domanda, [b]clic[/b] valore, [b]F[/b] scambia, [b]X[/b] svuota. Clic sulla targhetta: cambia uscita."],
]

var variant := 0
var panel_open := false
var pa: Control
var pb: Control
var gates := [] # C: {c: [tipo, valore] o null, o: uscita}
var gate_rest := 2
var gate_nodes := []
var preset_nodes := []
var gates_root: Node3D
var hood: Node3D
var aim := "" # "q0" cartello, "o0" targhetta, "p0" pronta, "sorter"
var items := []
var album := {}
var spawn_t := 0.0
var every := 1.6
var out_n := [0, 0, 0]
var end_lbl: Array[Label3D] = []

var head: Node3D
var cam: Camera3D
var yaw := PI / 2
var pitch := -0.1
var info: RichTextLabel
var sw: Label
var prompt: Label
var cross: Label
var shooting := false


func _ready() -> void:
	randomize()
	world()
	head = Node3D.new()
	head.position = Vector3(3.2, 1.65, 0.3)
	add_child(head)
	cam = Camera3D.new()
	cam.fov = 75
	head.add_child(cam)
	ui()
	gates_preset(D.PRESETS[0])
	set_variant(0)
	if "shot" in OS.get_cmdline_user_args():
		shots()


# ------------------------------------------------------------ mondo

func mat(c: Color, glow := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.85
	if glow > 0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = glow
	return m


func box(p: Node3D, size: Vector3, pos: Vector3, c: Color, glow := 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = size
	mi.mesh = b
	mi.material_override = mat(c, glow)
	mi.position = pos
	p.add_child(mi)
	return mi


func text3(p: Node3D, t: String, pos: Vector3, size: float, c := Color.WHITE, side := true) -> Label3D:
	var l := Label3D.new()
	l.text = t
	l.font_size = 64
	l.pixel_size = size / 64.0
	l.outline_size = 0
	l.modulate = c
	l.position = pos
	if side:
		l.rotation.y = PI / 2
	p.add_child(l)
	return l


func belt(a: Vector3, b: Vector3) -> void:
	var n := Node3D.new()
	add_child(n)
	var ln := a.distance_to(b)
	n.position = (a + b) / 2
	n.rotation.y = 0.0 if absf(a.z - b.z) > 0.1 else PI / 2
	box(n, Vector3(0.8, 0.08, ln), Vector3(0, -0.06, 0), Color("3b3f46"))
	for s in [-1, 1]:
		box(n, Vector3(0.06, 0.16, ln), Vector3(s * 0.43, -0.04, 0), Color("9aa0a8"))
	for i in int(ln / 1.5) + 1:
		box(n, Vector3(0.7, 0.8, 0.08), Vector3(0, -0.5, -ln / 2 + 0.2 + i * 1.5), Color("6b7078"))


func world() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("1c1f26")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("c9cfdc")
	e.ambient_light_energy = 0.65
	e.ssao_enabled = true
	we.environment = e
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.9, 0)
	sun.shadow_enabled = true
	sun.light_energy = 0.8
	add_child(sun)
	box(self, Vector3(16, 0.2, 18), Vector3(0, -0.1, 0), Color("8b8780"))
	for w in [[Vector3(16, 4, 0.3), Vector3(0, 2, -9)], [Vector3(16, 4, 0.3), Vector3(0, 2, 9)], [Vector3(0.3, 4, 18), Vector3(-8, 2, 0)], [Vector3(0.3, 4, 18), Vector3(8, 2, 0)]]:
		box(self, w[0], w[1], Color("b9ad9a"))
	belt(Vector3(0, Y, 8), Vector3(0, Y, ENDS[1].z))
	belt(Vector3(-0.4, Y, SPLIT_Z), ENDS[0])
	belt(Vector3(0.4, Y, SPLIT_Z), ENDS[2])
	# basamento 2x3 celle
	box(self, Vector3(1.6, 0.7, 4.5), Vector3(0, 0.35, 0), Color("4d5a6b"))
	var names := ["Raccoglitore", "Alimentatore espositori", "Nastro al veicolo"]
	for i in 3:
		var p: Vector3 = ENDS[i]
		box(self, Vector3(1.4, 1.7, 1.4), Vector3(p.x, 0.85, p.z) + (p - Vector3(0, Y, SPLIT_Z)).normalized() * 0.7, D.OUT_COL[i].darkened(0.25))
		var l := text3(self, "", Vector3(p.x, 2.3, p.z), 0.26, D.OUT_COL[i].lightened(0.25), false)
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.outline_size = 14
		l.set_meta("n", "%s %s\n%s" % [D.OUT_SYM[i], D.OUT[i], names[i]])
		end_lbl.append(l)
	# A e B: cofano chiuso con lo schermo
	hood = Node3D.new()
	add_child(hood)
	box(hood, Vector3(1.6, 0.95, 3.2), Vector3(0, 1.65, 0.6), Color("5d6b7e"))
	box(hood, Vector3(0.05, 0.55, 1.4), Vector3(0.82, 1.65, 0.6), Color("17323a"), 0.4)
	text3(hood, "REGOLE  [E]", Vector3(0.86, 1.65, 0.6), 0.2, Color("8ff0dd"))
	# C: sportelli
	gates_root = Node3D.new()
	add_child(gates_root)
	for i in 5:
		var n := Node3D.new()
		n.position.z = GATE_Z[i] if i < 4 else SPLIT_Z
		gates_root.add_child(n)
		for s in [-1, 1]:
			box(n, Vector3(0.08, 1.1, 0.08), Vector3(s * 0.5, 1.5, 0), Color("c9ced6"))
		var g := {}
		g["frame"] = box(n, Vector3(0.06, 0.6, 0.84), Vector3(PLATE_X - 0.1, 2.2, 0), Color("f6efdf"))
		var q := text3(n, "", Vector3(PLATE_X - 0.06, 2.2, 0), 0.1, Color("2b2620"))
		q.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		q.width = 0.78 / q.pixel_size
		g["q"] = q
		g["plate"] = box(n, Vector3(0.08, 0.2, 0.84), Vector3(PLATE_X - 0.1, 1.78, 0), Color.WHITE)
		g["pl"] = text3(n, "", Vector3(PLATE_X - 0.05, 1.78, 0), 0.12)
		g["lamp"] = box(n, Vector3(0.12, 0.08, 0.3), Vector3(PLATE_X - 0.1, 2.56, 0), Color("55595f"))
		gate_nodes.append(g)
	# C: placche delle configurazioni pronte
	for i in D.PRESETS.size():
		var y := 2.3 - i * 0.24
		preset_nodes.append(box(gates_root, Vector3(0.06, 0.2, 0.95), Vector3(PLATE_X - 0.1, y, PRE_Z), Color("ffe68a")))
		text3(gates_root, D.PRESETS[i].name, Vector3(PLATE_X - 0.06, y, PRE_Z), 0.12, Color("2b2620"))
	text3(gates_root, "Già pronte", Vector3(PLATE_X - 0.06, 2.53, PRE_Z), 0.12, Color("f6efdf"))


# ------------------------------------------------------------ variante C

func gates_preset(p: Dictionary) -> void:
	gates.clear()
	for r in p.rules:
		gates.append({"c": r[0][0].duplicate(), "o": r[1]})
	while gates.size() < 4:
		gates.append({"c": null, "o": 0})
	gate_rest = p.rest
	draw_gates()


func draw_gates() -> void:
	for i in 5:
		var g: Dictionary = gate_nodes[i]
		var empty: bool = i < 4 and gates[i].c == null
		var o: int = gates[i].o if i < 4 else gate_rest
		g.q.text = "Tutto il resto" if i == 4 else ("(vuoto)" if empty else D.text(gates[i].c))
		g.q.modulate = Color("a3967d") if empty else Color("2b2620")
		g.plate.visible = not empty
		g.pl.text = "" if empty else "%s %s" % [D.OUT_SYM[o], D.OUT[o]]
		g.plate.material_override.albedo_color = D.OUT_COL[o]


func blink(i: int, c: Color, s: float) -> void:
	var m: StandardMaterial3D = gate_nodes[i].lamp.material_override
	m.albedo_color = c
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = 2.5
	var t := create_tween()
	t.tween_property(m, "emission_energy_multiplier", 0.0, s)
	t.parallel().tween_property(m, "albedo_color", Color("55595f"), s)


func find_aim() -> void:
	aim = ""
	var d := -cam.global_basis.z
	var p := cam.global_position
	if d.x > -0.05 or p.x < PLATE_X:
		return
	var h := p + d * ((PLATE_X - p.x) / d.x)
	if variant < 2:
		if h.y > 0.4 and h.y < 2.4 and absf(h.z) < 2.4 and p.x < 5:
			aim = "sorter"
		return
	for i in 5:
		var z: float = GATE_Z[i] if i < 4 else SPLIT_Z
		if absf(h.z - z) < 0.43:
			if h.y > 1.9 and h.y < 2.52 and i < 4:
				aim = "q%d" % i
			elif h.y > 1.66 and h.y <= 1.9:
				aim = "o%d" % i
	if absf(h.z - PRE_Z) < 0.48:
		for i in D.PRESETS.size():
			if absf(h.y - (2.3 - i * 0.24)) < 0.11:
				aim = "p%d" % i


func act_c(what: String, s: int) -> void:
	if aim == "":
		return
	var i := int(aim.substr(1))
	match aim[0]:
		"p":
			if what == "click":
				gates_preset(D.PRESETS[i])
		"o":
			if what in ["click", "wheel"]:
				if i == 4:
					gate_rest = posmod(gate_rest + s, 3)
				elif gates[i].c != null:
					gates[i].o = posmod(gates[i].o + s, 3)
		"q":
			var g: Dictionary = gates[i]
			if what == "wheel":
				var n := D.CONDS.size()
				var k := posmod((-1 if g.c == null else int(g.c[0])) + s + 1, n + 1) - 1
				g.c = null if k < 0 else [k, D.DEFVAL[k]]
			elif what == "click" and g.c != null:
				D.step_val(g.c, s)
			elif what == "swap" and i < 3:
				gates[i] = gates[i + 1]
				gates[i + 1] = g
			elif what == "clear":
				g.c = null
	draw_gates()


# ------------------------------------------------------------ carte

func spawn() -> void:
	var c := D.make_card(album)
	var n := Node3D.new()
	var tray := box(n, Vector3(0.62, 0.05, 0.62), Vector3(0, 0.03, 0), Color("6f747c"))
	var tilt := Node3D.new()
	tilt.position = Vector3(0, 0.3, 0)
	tilt.rotation.y = PI / 2
	n.add_child(tilt)
	var inner := Node3D.new()
	inner.rotation.x = -0.5
	tilt.add_child(inner)
	box(inner, Vector3(0.42, 0.56, 0.02), Vector3.ZERO, D.RAR_COL[c.rar])
	for t in [["★".repeat(c.rar + 1), 0.21, 0.06], [c.name, 0.11, 0.055], [D.euro(c.val), 0.0, 0.1], [D.tags(c).replace(" · ", "\n"), -0.15, 0.06]]:
		text3(inner, t[0], Vector3(0, t[1], 0.015), t[2], Color.WHITE, false)
	add_child(n)
	items.append({"c": c, "n": n, "tray": tray, "s": 0.0, "out": -1, "gate": 0})


func stamp(it: Dictionary, o: int, i: int) -> void:
	it.out = o
	it.tray.material_override = mat(D.OUT_COL[o], 0.6)
	match variant:
		0: pa.on_card(it.c, o, i)
		1: pb.on_card(it.c, o, i)
		2: blink(i, D.OUT_COL[o], 0.9)
	if o == 0 and not it.c.copy:
		album[it.c.key] = true # prenotata: la prossima uguale non "manca" più


func move_items(dt: float) -> void:
	spawn_t -= dt
	if spawn_t <= 0:
		spawn_t = every
		spawn()
	for it in items.duplicate():
		it.s += dt * 1.15
		var z: float = 8.0 - it.s
		if it.out < 0:
			if it.c.missing and album.has(it.c.key):
				it.c.missing = false
			if variant == 2:
				while it.gate < 4 and z <= GATE_Z[it.gate] and it.out < 0:
					var g: Dictionary = gates[it.gate]
					if g.c != null:
						if D.matches(it.c, g.c):
							stamp(it, g.o, it.gate)
						else:
							blink(it.gate, Color("ece7da"), 0.25)
					it.gate += 1
				if it.out < 0 and z <= SPLIT_Z + 0.05:
					stamp(it, gate_rest, 4)
			elif z <= 0.6:
				var r: Array = pa.decide(it.c) if variant == 0 else pb.decide(it.c)
				stamp(it, r[0], r[1])
		var pos := Vector3(0, Y, z)
		var past := SPLIT_Z - z
		if it.out >= 0 and past > 0:
			var way: Vector3 = ENDS[it.out] - Vector3(0, Y, SPLIT_Z)
			pos = Vector3(0, Y, SPLIT_Z) + way.normalized() * past
			if past > way.length() + 0.3:
				out_n[it.out] += 1
				it.n.queue_free()
				items.erase(it)
				continue
		it.n.position = pos
	for i in 3:
		end_lbl[i].text = "%s: %d" % [end_lbl[i].get_meta("n"), out_n[i]]


# ------------------------------------------------------------ interfaccia

func ui() -> void:
	var cl := CanvasLayer.new()
	add_child(cl)
	cross = K.label("+", 26, Color.WHITE)
	cross.position = Vector2(632, 341)
	cl.add_child(cross)
	prompt = K.label("", 18, Color.WHITE)
	prompt.position = Vector2(290, 410)
	prompt.size = Vector2(700, 30)
	prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	prompt.add_theme_constant_override("outline_size", 8)
	prompt.add_theme_color_override("font_outline_color", Color.BLACK)
	cl.add_child(prompt)
	pa = preload("res://panel_a.gd").new()
	pb = preload("res://panel_b.gd").new()
	pa.load_preset(D.PRESETS[0]) # prima di _ready
	pb.load_preset(D.PRESETS[0])
	cl.add_child(pa)
	cl.add_child(pb)
	var ip := K.panel(Color(0, 0, 0, 0.6), 8, 10)
	ip.position = Vector2(12, 644)
	info = RichTextLabel.new()
	info.bbcode_enabled = true
	info.fit_content = true
	info.custom_minimum_size = Vector2(850, 44)
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.add_theme_font_size_override("normal_font_size", 14)
	info.add_theme_font_size_override("bold_font_size", 14)
	ip.add_child(info)
	cl.add_child(ip)
	var sp := K.panel(Color("ffdd33"), 18, 12)
	sp.position = Vector2(905, 655)
	var h := HBoxContainer.new()
	sp.add_child(h)
	h.add_child(K.button("◀", func(): set_variant(variant - 1), Color("e0b800")))
	sw = K.label("", 16, Color.BLACK)
	sw.custom_minimum_size.x = 225
	sw.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	h.add_child(sw)
	h.add_child(K.button("▶", func(): set_variant(variant + 1), Color("e0b800")))
	cl.add_child(sp)


func set_variant(i: int) -> void:
	variant = posmod(i, 3)
	hood.visible = variant < 2
	gates_root.visible = variant == 2
	info.text = VARIANTS[variant][2]
	sw.text = "%s · %s" % [VARIANTS[variant][0], VARIANTS[variant][1]]
	open_panel(false)


func open_panel(v: bool) -> void:
	panel_open = v and variant < 2
	pa.visible = panel_open and variant == 0
	pb.visible = panel_open and variant == 1
	cross.visible = not panel_open
	if not shooting:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if panel_open else Input.MOUSE_MODE_CAPTURED


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		match e.physical_keycode:
			KEY_LEFT: set_variant(variant - 1)
			KEY_RIGHT: set_variant(variant + 1)
			KEY_UP: every = maxf(0.6, every - 0.3)
			KEY_DOWN: every += 0.3
			KEY_E:
				if panel_open:
					open_panel(false)
				elif aim == "sorter":
					open_panel(true)
			KEY_ESCAPE:
				if panel_open:
					open_panel(false)
				else:
					Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_F:
				if variant == 2:
					act_c("swap", 0)
			KEY_X:
				if variant == 2:
					act_c("clear", 0)
	if panel_open:
		return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= e.relative.x * 0.0025
		pitch = clampf(pitch - e.relative.y * 0.0025, -1.4, 1.4)
	if e is InputEventMouseButton and e.pressed:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
			if e.position.y < 630:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return
		if variant == 2:
			match e.button_index:
				MOUSE_BUTTON_LEFT: act_c("click", 1)
				MOUSE_BUTTON_RIGHT: act_c("click", -1)
				MOUSE_BUTTON_WHEEL_UP: act_c("wheel", -1)
				MOUSE_BUTTON_WHEEL_DOWN: act_c("wheel", 1)


func key(k: Key) -> int:
	return int(Input.is_physical_key_pressed(k))


func _process(dt: float) -> void:
	head.rotation.y = yaw
	cam.rotation.x = pitch
	if not panel_open and not shooting:
		var v := Vector3(key(KEY_D) - key(KEY_A), 0, key(KEY_S) - key(KEY_W))
		var np := head.position + Basis(Vector3.UP, yaw) * v.normalized() * 3.5 * dt
		np.x = clampf(np.x, -7.5, 7.5)
		np.z = clampf(np.z, -8.5, 8.5)
		if not (absf(np.x) < 1.4 and absf(np.z) < 2.6):
			head.position = np
	move_items(dt)
	find_aim()
	prompt.text = ""
	if not panel_open and aim != "":
		match aim[0]:
			"s": prompt.text = "[E] Regole"
			"q": prompt.text = "rotella: domanda   clic: valore   F: scambia col prossimo   X: svuota"
			"o": prompt.text = "clic: cambia uscita"
			"p": prompt.text = "clic: usa questa configurazione"
	if variant == 2:
		for i in 5:
			gate_nodes[i].frame.material_override.albedo_color = Color("ffe08a") if aim == "q%d" % i else Color("f6efdf")
			gate_nodes[i].plate.scale = Vector3.ONE * (1.12 if aim == "o%d" % i else 1.0)
		for i in preset_nodes.size():
			preset_nodes[i].scale = Vector3.ONE * (1.08 if aim == "p%d" % i else 1.0)


# ------------------------------------------------------------ screenshot automatici: -- shot

func shots() -> void:
	shooting = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var dir := ProjectSettings.globalize_path("res://screenshots/")
	for i in 3:
		set_variant(i)
		if i == 2:
			out_n = [0, 0, 0]
		open_panel(true)
		await get_tree().create_timer(14.0).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(dir + ["a_frasi", "b_cassette", "c_sportelli"][i] + ".png")
	get_tree().quit()
