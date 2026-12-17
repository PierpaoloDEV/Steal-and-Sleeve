extends Node3D
## PROTOTIPO USA E GETTA - ticket "Come appare il menu dei Pezzi da montare".
## Domanda: con che tasto si apre, come si sceglie un pezzo, come si vedono quantità, pezzi
## bloccati e Catalogo online, e come convive con gli altri comandi del retrobottega.
## Stesso retrobottega (livello 3, 10×8 celle) e stesso modo di piazzare; cambia solo il menu (← →).
## A = ruota tenendo premuto Tab, B = barra rapida 1–8 + zaino con Tab, C = tablet in mano con Tab.

const D := preload("res://data.gd")
const CELL := 1.5
const GW := 10
const GH := 8
const REACH := 7.0
const VARIANTS := [
	["A", "Ruota", "Tieni premuto [b]Tab[/b]: il mouse sceglie la categoria e poi il pezzo; lascia Tab e ce l'hai in mano. Un tocco veloce di Tab riprende l'ultimo pezzo.\nCon la ruota aperta, [b]clic[/b] compra un pezzo (Catalogo online). Il gioco non si ferma e puoi camminare."],
	["B", "Barra rapida + zaino", "La barra in basso è sempre lì: [b]1–8[/b] o la [b]rotella[/b] prendono il pezzo. [b]Tab[/b] apre lo zaino con tutto, diviso per categoria.\nNello zaino: [b]clic[/b] prende in mano, passa sopra un pezzo e premi [b]1–8[/b] per metterlo nella barra, [b]+1[/b] compra (Catalogo online)."],
	["C", "Tablet in mano", "[b]Tab[/b] tira fuori il tablet: lista per livello del retrobottega, il mondo resta visibile e puoi camminare.\n[b]Clic[/b] su una riga: in mano e il tablet si abbassa. Scheda [b]Ferramenta[/b]: compri da qui (Catalogo online)."],
]

var pieces: Array = []
var level := 3
var money := 3200
var online := true
var variant := 0
var hand := -1
var last := -1
var rot := 0
var occ := {} # Vector2i -> record {i, cells, node}
var aim_ok := false
var aim_cell := Vector2i(-1, -1)
var painting := false
var paint_prev := Vector2i(-1, -1)

var head: Node3D
var cam: Camera3D
var yaw := PI * 0.25
var pitch := -0.3
var preview: Node3D
var preview_key := ""
var grid_mat: ShaderMaterial
var grid_mesh: MeshInstance3D

# interfaccia
var cl: CanvasLayer
var info: RichTextLabel
var info_box: Control
var sw: Label
var hand_lbl: Label
var money_lbl: Label
var toast: Label
var wheel # wheel.gd
var wheel_on := false
var tab_t := 0.0
var slots := [0, 1, 4, 6, 12, 9, 3, -1]
var slot_sel := -1
var hotbar: HBoxContainer
var inv: Control
var inv_cat := -1
var inv_hover := -1
var inv_grid: GridContainer
var inv_head: Label
var cat_btns := []
var tablet: Control
var tab_shop := false
var tab_list: VBoxContainer
var tab_head: Label
var tab_btns := []
var menu_open := false
var shooting := false


func _ready() -> void:
	pieces = D.make()
	world()
	head = Node3D.new()
	head.position = Vector3(12.5, 1.65, 10.5)
	add_child(head)
	cam = Camera3D.new()
	cam.fov = 75
	head.add_child(cam)
	ui()
	set_variant(0)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if "shot" in OS.get_cmdline_user_args():
		shots()


# ------------------------------------------------------------ mondo

func mat(c: Color, glow := 0.0) -> StandardMaterial3D:
	var mm := StandardMaterial3D.new()
	mm.albedo_color = c
	mm.roughness = 0.85
	if c.a < 1.0:
		mm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if glow > 0:
		mm.emission_enabled = true
		mm.emission = c
		mm.emission_energy_multiplier = glow
	return mm


func box(p: Node3D, s: Vector3, pos: Vector3, c: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = s
	mi.mesh = b
	mi.material_override = mat(c)
	mi.position = pos
	p.add_child(mi)
	return mi


func label3(p: Node3D, t: String, pos: Vector3, s: float) -> Label3D:
	var l := Label3D.new()
	l.text = t
	l.font_size = 64
	l.pixel_size = s / 64.0
	l.outline_size = 12
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.position = pos
	p.add_child(l)
	return l


func world() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("1c1f26")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("c9cfdc")
	e.ambient_light_energy = 0.7
	we.environment = e
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.6, 0)
	sun.shadow_enabled = true
	sun.light_energy = 0.7
	add_child(sun)
	var w := GW * CELL
	var h := GH * CELL
	box(self, Vector3(w, 0.2, h), Vector3(w / 2, -0.1, h / 2), Color("8b8780"))
	for s in [[Vector3(w, 4, 0.3), Vector3(w / 2, 2, -0.15)], [Vector3(w, 4, 0.3), Vector3(w / 2, 2, h + 0.15)], [Vector3(0.3, 4, h), Vector3(-0.15, 2, h / 2)], [Vector3(0.3, 4, h), Vector3(w + 0.15, 2, h / 2)]]:
		box(self, s[0], s[1], Color("b9ad9a"))
	# elementi fissi
	fixed("Banco da lavoro", [Vector2i(0, 0), Vector2i(1, 0)], Color("7a5a3a"), 0.9)
	fixed("Deposito", [Vector2i(3, 0), Vector2i(4, 0)], Color("6b6f78"), 2.0)
	fixed("Scivolo", [Vector2i(6, 0)], Color("9c8a5a"), 1.2)
	fixed("Porta del garage", [Vector2i(9, 4)], Color("50555c"), 3.0)
	# griglia per terra intorno al mirino
	var sh := Shader.new()
	sh.code = """shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform vec3 aim;
uniform float cell = 1.5;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 g = abs(fract(wp.xz / cell) - 0.5);
	float line = step(0.465, max(g.x, g.y));
	float fade = 1.0 - smoothstep(2.0, 4.5, distance(wp.xz, aim.xz));
	ALBEDO = vec3(1.0);
	ALPHA = line * fade * 0.55;
}"""
	grid_mat = ShaderMaterial.new()
	grid_mat.shader = sh
	grid_mesh = MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(w, h)
	grid_mesh.mesh = pm
	grid_mesh.material_override = grid_mat
	grid_mesh.position = Vector3(w / 2, 0.012, h / 2)
	add_child(grid_mesh)
	preview = Node3D.new()
	add_child(preview)


func fixed(n: String, cells: Array, c: Color, ht: float) -> void:
	var node := Node3D.new()
	add_child(node)
	var mn := Vector2(cells[0]) * CELL
	var mx := (Vector2(cells[-1]) + Vector2.ONE) * CELL
	box(node, Vector3(mx.x - mn.x - 0.1, ht, mx.y - mn.y - 0.1), Vector3((mn.x + mx.x) / 2, ht / 2, (mn.y + mx.y) / 2), c)
	label3(node, n, Vector3((mn.x + mx.x) / 2, ht + 0.3, (mn.y + mx.y) / 2), 0.22)
	var rec := {"i": -1, "cells": cells, "node": node}
	for cc in cells:
		occ[cc] = rec


func footprint(i: int, r: int, at: Vector2i) -> Array:
	var p: Dictionary = pieces[i]
	var w: int = p.w
	var d: int = p.d
	if r % 2 == 1:
		var t := w
		w = d
		d = t
	var o := at - Vector2i((w - 1) / 2, (d - 1) / 2)
	var out := []
	for x in w:
		for z in d:
			out.append(o + Vector2i(x, z))
	return out


func fits(cells: Array) -> bool:
	var me := Vector2i(floori(head.position.x / CELL), floori(head.position.z / CELL))
	for c in cells:
		if c.x < 0 or c.y < 0 or c.x >= GW or c.y >= GH or occ.has(c):
			return false
		if c == me and not D.is_belt(pieces[hand]):
			return false
	return true


func piece_node(i: int, r: int, cells: Array, ghost := 0) -> Node3D:
	var p: Dictionary = pieces[i]
	var n := Node3D.new()
	var mn := Vector2(cells[0]) * CELL
	var mx := (Vector2(cells[-1]) + Vector2.ONE) * CELL
	var ctr := Vector3((mn.x + mx.x) / 2, 0, (mn.y + mx.y) / 2)
	var belt := D.is_belt(p)
	var ht := 0.35 if belt else 1.1
	var col: Color = D.CAT_COL[p.cat]
	if ghost == 1:
		col = Color(0.3, 1, 0.4, 0.45)
	elif ghost == 2:
		col = Color(1, 0.25, 0.25, 0.45)
	box(n, Vector3(mx.x - mn.x - 0.12, ht, mx.y - mn.y - 0.12), ctr + Vector3(0, ht / 2, 0), col)
	# freccia del verso (davanti esce)
	var dir := Vector3(0, 0, -1).rotated(Vector3.UP, -r * PI / 2)
	var tip := box(n, Vector3(0.3, 0.06, 0.3), ctr + Vector3(0, ht + 0.03, 0) + dir * 0.35, Color("ffb13b") if ghost == 0 else col)
	tip.rotation.y = PI / 4
	if ghost == 0 and not belt:
		label3(n, p.n, ctr + Vector3(0, ht + 0.35, 0), 0.18)
	return n


func place(at: Vector2i) -> bool:
	if hand < 0 or pieces[hand].own <= 0:
		return false
	var cells := footprint(hand, rot, at)
	if not fits(cells):
		return false
	var n := piece_node(hand, rot, cells)
	add_child(n)
	var rec := {"i": hand, "cells": cells, "node": n}
	for c in cells:
		occ[c] = rec
	pieces[hand].own -= 1
	if pieces[hand].own <= 0:
		say("Finiti: %s. Mani vuote." % pieces[hand].n)
		hand = -1
	refresh()
	return true


func unplace(at: Vector2i) -> void:
	if not occ.has(at):
		return
	var rec: Dictionary = occ[at]
	if rec.i < 0:
		return
	for c in rec.cells:
		occ.erase(c)
	rec.node.queue_free()
	pieces[rec.i].own += 1
	say("%s rimesso nei Pezzi da montare" % pieces[rec.i].n)
	refresh()


func take(i: int) -> void:
	if i < 0:
		return
	var p: Dictionary = pieces[i]
	if p.lv > level:
		say("%s: si sblocca col retrobottega livello %d" % [p.n, p.lv])
		return
	if p.own <= 0:
		say("Non hai %s: %s" % [p.n, "compralo da qui" if online else "vai alla Ferramenta"])
		return
	hand = i
	last = i
	refresh.call_deferred()


func buy(i: int) -> void:
	if i < 0:
		return
	var p: Dictionary = pieces[i]
	if not online:
		say("Senza Catalogo online si compra solo alla Ferramenta, dall'altra parte della strada")
	elif p.lv > level:
		say("%s: si sblocca col retrobottega livello %d" % [p.n, p.lv])
	elif money < p.price:
		say("Non bastano i soldi per %s (%s)" % [p.n, D.euro(p.price)])
	else:
		money -= p.price
		p.own += 1
		say("Comprato: %s, −%s" % [p.n, D.euro(p.price)])
	refresh.call_deferred()


func status(i: int) -> String:
	var p: Dictionary = pieces[i]
	if p.lv > level:
		return "dal livello %d" % p.lv
	if p.own > 0:
		return "×%d" % p.own
	return "0 · %s" % D.euro(p.price) if online else "0"


func action_hint(i: int) -> String:
	var p: Dictionary = pieces[i]
	if p.lv > level:
		return "Bloccato: serve il retrobottega livello %d (%s)" % [p.lv, D.LEVEL_NAMES[p.lv]]
	var s := "Lascia Tab: in mano" if p.own > 0 else "Non ne hai"
	if online:
		s += "   ·   Clic: compra 1 (%s)" % D.euro(p.price)
	return s


# ------------------------------------------------------------ ciclo

func _process(dt: float) -> void:
	var mv := Vector3.ZERO
	if not (menu_open and variant == 1):
		if Input.is_physical_key_pressed(KEY_W): mv.z -= 1
		if Input.is_physical_key_pressed(KEY_S): mv.z += 1
		if Input.is_physical_key_pressed(KEY_A): mv.x -= 1
		if Input.is_physical_key_pressed(KEY_D): mv.x += 1
	if mv != Vector3.ZERO:
		head.position += mv.normalized().rotated(Vector3.UP, yaw) * 4.0 * dt
		head.position.x = clampf(head.position.x, 0.4, GW * CELL - 0.4)
		head.position.z = clampf(head.position.z, 0.4, GH * CELL - 0.4)
	head.rotation = Vector3(0, yaw, 0)
	cam.rotation = Vector3(pitch, 0, 0)
	if wheel_on:
		tab_t += dt
	find_aim()
	if painting and hand >= 0 and D.is_belt(pieces[hand]) and aim_ok and aim_cell != paint_prev:
		if paint_prev.x >= 0:
			var d := aim_cell - paint_prev
			if absi(d.x) + absi(d.y) == 1:
				rot = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)].find(d)
		place(aim_cell)
		paint_prev = aim_cell
	update_preview()


func find_aim() -> void:
	aim_ok = false
	var d := -cam.global_basis.z
	var p := cam.global_position
	if d.y > -0.02:
		return
	var t := -p.y / d.y
	var hit := p + d * t
	if Vector2(hit.x - p.x, hit.z - p.z).length() > REACH:
		return
	aim_cell = Vector2i(floori(hit.x / CELL), floori(hit.z / CELL))
	aim_ok = aim_cell.x >= 0 and aim_cell.y >= 0 and aim_cell.x < GW and aim_cell.y < GH
	grid_mat.set_shader_parameter("aim", hit)


func update_preview() -> void:
	grid_mesh.visible = hand >= 0 and aim_ok
	var key := ""
	if hand >= 0 and aim_ok:
		var cells := footprint(hand, rot, aim_cell)
		key = "%d/%d/%s/%s" % [hand, rot, aim_cell, fits(cells)]
		if key != preview_key:
			for c in preview.get_children():
				c.queue_free()
			preview.add_child(piece_node(hand, rot, cells, 1 if fits(cells) else 2))
	elif key != preview_key:
		for c in preview.get_children():
			c.queue_free()
	preview_key = key


# ------------------------------------------------------------ comandi

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventMouseMotion:
		if wheel_on:
			wheel.move(ev.relative)
		elif Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			yaw -= ev.relative.x * 0.003
			pitch = clampf(pitch - ev.relative.y * 0.003, -1.45, 1.2)
	elif ev is InputEventMouseButton and ev.pressed:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and not menu_open:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif wheel_on:
			if ev.button_index == MOUSE_BUTTON_LEFT:
				buy(wheel.hover)
				wheel.queue_redraw()
		elif menu_open:
			pass
		elif ev.button_index == MOUSE_BUTTON_LEFT:
			if hand >= 0 and aim_ok:
				place(aim_cell)
				painting = hand >= 0 and D.is_belt(pieces[hand])
				paint_prev = aim_cell
		elif ev.button_index == MOUSE_BUTTON_RIGHT and aim_ok:
			unplace(aim_cell)
		elif variant == 1 and ev.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			cycle_slot(-1 if ev.button_index == MOUSE_BUTTON_WHEEL_UP else 1)
	elif ev is InputEventMouseButton and not ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
		painting = false
	elif ev is InputEventKey:
		key(ev)


func _input(ev: InputEvent) -> void:
	# i tasti arrivano anche con lo zaino o il tablet aperti (i bottoni non li mangiano)
	if ev is InputEventKey and menu_open:
		key(ev)
		get_viewport().set_input_as_handled()


func key(ev: InputEventKey) -> void:
	if ev.echo:
		return
	var k := ev.physical_keycode
	if k == KEY_TAB:
		tab_key(ev.pressed)
		return
	if not ev.pressed:
		return
	match k:
		KEY_LEFT: set_variant(variant - 1)
		KEY_RIGHT: set_variant(variant + 1)
		KEY_R:
			rot = (rot + 1) % 4
		KEY_Q:
			if hand >= 0:
				say("%s rimesso via" % pieces[hand].n)
			hand = -1
			refresh()
		KEY_O:
			online = not online
			say("Catalogo online: %s" % ("comprato" if online else "non ancora comprato"))
			refresh()
		KEY_BRACKETLEFT, KEY_PAGEDOWN:
			level = maxi(2, level - 1)
			say("Retrobottega livello %d (%s)" % [level, D.LEVEL_NAMES[level]])
			refresh()
		KEY_BRACKETRIGHT, KEY_PAGEUP:
			level = mini(6, level + 1)
			say("Retrobottega livello %d (%s)" % [level, D.LEVEL_NAMES[level]])
			refresh()
		KEY_H:
			info_box.visible = not info_box.visible
		KEY_ESCAPE:
			if menu_open:
				close_menu()
			else:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_:
			if k >= KEY_1 and k <= KEY_8 and variant == 1:
				var s := k - KEY_1
				if menu_open and inv_hover >= 0:
					slots[s] = inv_hover
					say("%s nella casella %d" % [pieces[inv_hover].n, s + 1])
					refresh()
				elif not menu_open:
					pick_slot(s)


func tab_key(down: bool) -> void:
	match variant:
		0:
			if down and not wheel_on:
				wheel_on = true
				tab_t = 0.0
				wheel.ptr = Vector2.ZERO
				wheel.hover = -1
				if hand >= 0:
					wheel.cat = pieces[hand].cat
				wheel.visible = true
				wheel.queue_redraw()
			elif not down and wheel_on:
				wheel_on = false
				wheel.visible = false
				if wheel.hover >= 0:
					take(wheel.hover)
				elif tab_t < 0.2 and last >= 0:
					take(last)
		1:
			if down:
				if menu_open: close_menu()
				else: open_menu()
		2:
			if down:
				if menu_open: close_menu()
				else: open_menu()


func pick_slot(s: int) -> void:
	slot_sel = s
	if slots[s] < 0:
		hand = -1
		refresh()
	elif hand == slots[s]:
		hand = -1
		refresh()
	else:
		take(slots[s])


func cycle_slot(d: int) -> void:
	var s := slot_sel
	for _n in 8:
		s = posmod(s + d, 8)
		if slots[s] >= 0:
			break
	pick_slot(s)


func open_menu() -> void:
	menu_open = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	painting = false
	if variant == 1:
		inv.visible = true
	elif variant == 2:
		tablet.visible = true
		tablet.position.y = 90
		if not shooting:
			tablet.position.y = 720
			create_tween().tween_property(tablet, "position:y", 90.0, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	refresh()


func close_menu() -> void:
	menu_open = false
	inv_hover = -1
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if variant == 1:
		inv.visible = false
	elif variant == 2:
		var t := create_tween()
		t.tween_property(tablet, "position:y", 720.0, 0.16)
		t.tween_callback(func(): tablet.visible = menu_open)


func set_variant(v: int) -> void:
	if menu_open:
		close_menu()
	wheel_on = false
	variant = posmod(v, VARIANTS.size())
	var V: Array = VARIANTS[variant]
	sw.text = "%s · %s" % [V[0], V[1]]
	info.text = "[b]%s · %s[/b]\n%s\n[color=#aaa]WASD muoviti · clic piazza (tieni premuto coi nastri) · clic destro smonta · R ruota · Q rimetti via · O Catalogo online sì/no · [ ] livello retrobottega · ← → variante · H aiuto · Esc mouse[/color]" % [V[0], V[1], V[2]]
	wheel.visible = false
	inv.visible = false
	tablet.visible = false
	hotbar.visible = variant == 1
	refresh()


# ------------------------------------------------------------ interfaccia

func sb(c: Color, r := 8, mg := 10, border := Color.TRANSPARENT, bw := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(r)
	s.set_content_margin_all(mg)
	s.border_color = border
	s.set_border_width_all(bw)
	return s


func panel(c: Color, r := 8, mg := 10, border := Color.TRANSPARENT, bw := 0) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", sb(c, r, mg, border, bw))
	return p


func lbl(t: String, s := 16, c := Color.WHITE) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", s)
	l.add_theme_color_override("font_color", c)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func btn(t: String, f: Callable, c: Color, fc := Color.WHITE, s := 14) -> Button:
	var b := Button.new()
	b.text = t
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", s)
	for st in ["normal", "pressed", "hover", "disabled", "hover_pressed"]:
		b.add_theme_stylebox_override(st, sb(c.lightened(0.18) if st == "hover" else c, 7, 8))
	for st in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_disabled_color"]:
		b.add_theme_color_override(st, fc)
	b.pressed.connect(f)
	return b


func outline(l: Label) -> Label:
	l.add_theme_constant_override("outline_size", 8)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	return l


func ui() -> void:
	cl = CanvasLayer.new()
	add_child(cl)
	var cross := lbl("+", 26)
	cross.position = Vector2(632, 341)
	cl.add_child(cross)
	hand_lbl = outline(lbl("", 18))
	hand_lbl.position = Vector2(290, 395)
	hand_lbl.size = Vector2(700, 30)
	hand_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cl.add_child(hand_lbl)
	toast = outline(lbl("", 16, Color("ffdd33")))
	toast.position = Vector2(240, 430)
	toast.size = Vector2(800, 30)
	toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cl.add_child(toast)
	money_lbl = outline(lbl("", 18))
	money_lbl.position = Vector2(1000, 62)
	money_lbl.size = Vector2(266, 30)
	money_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	cl.add_child(money_lbl)
	# aiuto
	var ip := panel(Color(0, 0, 0, 0.6), 8, 10)
	ip.position = Vector2(12, 12)
	ip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info = RichTextLabel.new()
	info.bbcode_enabled = true
	info.fit_content = true
	info.custom_minimum_size = Vector2(760, 0)
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for f in ["normal_font_size", "bold_font_size"]:
		info.add_theme_font_size_override(f, 13)
	ip.add_child(info)
	cl.add_child(ip)
	info_box = ip
	# selettore di variante
	var sp := panel(Color("ffdd33"), 18, 10)
	sp.position = Vector2(960, 12)
	var hb := HBoxContainer.new()
	sp.add_child(hb)
	hb.add_child(btn("◀", func(): set_variant(variant - 1), Color("e0b800"), Color.BLACK))
	sw = lbl("", 15, Color.BLACK)
	sw.custom_minimum_size = Vector2(200, 0)
	sw.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hb.add_child(sw)
	hb.add_child(btn("▶", func(): set_variant(variant + 1), Color("e0b800"), Color.BLACK))
	cl.add_child(sp)
	# A
	wheel = preload("res://wheel.gd").new()
	wheel.m = self
	cl.add_child(wheel)
	# B
	hotbar = HBoxContainer.new()
	hotbar.position = Vector2(203, 640)
	hotbar.add_theme_constant_override("separation", 6)
	hotbar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cl.add_child(hotbar)
	build_inv()
	# C
	build_tablet()


func build_inv() -> void:
	inv = panel(Color(0.08, 0.09, 0.11, 0.93), 14, 16, Color("ffffff22"), 2)
	inv.position = Vector2(170, 96)
	inv.custom_minimum_size = Vector2(940, 520)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	inv.add_child(h)
	var side := VBoxContainer.new()
	side.custom_minimum_size = Vector2(150, 0)
	h.add_child(side)
	for c in range(-1, D.CATS.size()):
		var col: Color = Color("50555c") if c < 0 else D.CAT_COL[c]
		var b := btn("Tutti" if c < 0 else D.CATS[c], set_inv_cat.bind(c), col, Color.WHITE, 15)
		cat_btns.append(b)
		side.add_child(b)
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(v)
	inv_head = lbl("", 18)
	v.add_child(inv_head)
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(sc)
	inv_grid = GridContainer.new()
	inv_grid.columns = 4
	inv_grid.add_theme_constant_override("h_separation", 8)
	inv_grid.add_theme_constant_override("v_separation", 8)
	sc.add_child(inv_grid)
	v.add_child(lbl("Clic: in mano  ·  passa sopra e premi 1–8: nella barra  ·  Tab o Esc: chiudi", 13, Color("aaaaaa")))
	cl.add_child(inv)


func build_tablet() -> void:
	tablet = panel(Color("202226"), 26, 14, Color("0c0d0f"), 4)
	tablet.position = Vector2(780, 90)
	tablet.custom_minimum_size = Vector2(470, 610)
	var scr := panel(Color("eef0ea"), 10, 12)
	tablet.add_child(scr)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	scr.add_child(v)
	tab_head = lbl("", 17, Color("1d1f22"))
	v.add_child(tab_head)
	var tabs := HBoxContainer.new()
	v.add_child(tabs)
	for s in [false, true]:
		var b := btn("Ferramenta" if s else "I miei pezzi", set_tab_shop.bind(s), Color("c9cdc4"), Color("1d1f22"), 15)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tab_btns.append(b)
		tabs.add_child(b)
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(sc)
	tab_list = VBoxContainer.new()
	tab_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tab_list.add_theme_constant_override("separation", 4)
	sc.add_child(tab_list)
	cl.add_child(tablet)


func refresh() -> void:
	money_lbl.text = "Soldi: %s" % D.euro(money)
	if hand >= 0:
		var p: Dictionary = pieces[hand]
		hand_lbl.text = "In mano: %s  (%d×%d)  ×%d" % [p.n, p.w, p.d, p.own]
	else:
		hand_lbl.text = ""
	if variant == 1:
		draw_hotbar()
		if inv.visible:
			draw_inv()
	if variant == 2 and tablet.visible:
		draw_tablet()
	if wheel.visible:
		wheel.queue_redraw()


func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()


func draw_hotbar() -> void:
	clear(hotbar)
	for s in 8:
		var i: int = slots[s]
		var on := i >= 0 and i == hand
		var col: Color = Color(0, 0, 0, 0.55) if i < 0 else (D.CAT_COL[pieces[i].cat] as Color).darkened(0.2)
		var p := panel(col, 8, 6, Color("ffdd33") if on else Color("ffffff30"), 3 if on else 1)
		p.custom_minimum_size = Vector2(104, 64)
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", -2)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		p.add_child(v)
		v.add_child(lbl(str(s + 1), 11, Color("ffffffaa")))
		if i >= 0:
			var nl := lbl(pieces[i].n, 11)
			nl.clip_text = true
			nl.custom_minimum_size = Vector2(92, 0)
			v.add_child(nl)
			v.add_child(lbl(status(i), 15, Color.WHITE if pieces[i].own > 0 else Color("ffffff70")))
		hotbar.add_child(p)


func draw_inv() -> void:
	inv_head.text = "Pezzi da montare   ·   %s   ·   Catalogo online: %s" % [D.euro(money), "sì (+1 compra)" if online else "no, si compra alla Ferramenta"]
	for k in cat_btns.size():
		cat_btns[k].modulate = Color.WHITE if k - 1 == inv_cat else Color(1, 1, 1, 0.55)
	clear(inv_grid)
	for i in pieces.size():
		var p: Dictionary = pieces[i]
		if inv_cat >= 0 and p.cat != inv_cat:
			continue
		var locked: bool = p.lv > level
		var col: Color = Color("33363b") if locked else (D.CAT_COL[p.cat] as Color).darkened(0.05 if p.own > 0 else 0.45)
		var t := panel(col, 9, 8, Color("ffdd33") if i == hand else Color.TRANSPARENT, 3 if i == hand else 0)
		t.custom_minimum_size = Vector2(176, 96)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 2)
		t.add_child(v)
		var fc := Color(1, 1, 1, 0.45) if locked else Color.WHITE
		var name_l := lbl(p.n, 13, fc)
		name_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		name_l.custom_minimum_size = Vector2(160, 0)
		v.add_child(name_l)
		var row := HBoxContainer.new()
		v.add_child(row)
		row.add_child(lbl("%d×%d" % [p.w, p.d], 12, Color(1, 1, 1, 0.6)))
		var sp := Control.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(sp)
		row.add_child(lbl("bloccato · liv. %d" % p.lv if locked else "×%d" % p.own, 13 if locked else 20, fc))
		var slot := slots.find(i)
		if slot >= 0:
			v.add_child(lbl("nella barra: %d" % (slot + 1), 11, Color("ffdd33")))
		if online and not locked:
			var b := btn("+1  ·  %s" % D.euro(p.price), func(): buy(i), Color(0, 0, 0, 0.35), Color.WHITE, 12)
			v.add_child(b)
		t.mouse_filter = Control.MOUSE_FILTER_STOP
		t.mouse_entered.connect(set_hover.bind(i))
		t.mouse_exited.connect(unset_hover.bind(i))
		t.gui_input.connect(row_click.bind(i))
		inv_grid.add_child(t)


func draw_tablet() -> void:
	tab_head.text = "Pezzi da montare        %s" % D.euro(money)
	tab_btns[0].modulate = Color.WHITE if not tab_shop else Color(1, 1, 1, 0.55)
	tab_btns[1].modulate = Color.WHITE if tab_shop else Color(1, 1, 1, 0.55)
	tab_btns[1].text = "Ferramenta" if online else "Ferramenta (serve Catalogo online)"
	tab_btns[1].disabled = not online
	if not online:
		tab_shop = false
	clear(tab_list)
	for lv in range(2, 7):
		var locked: bool = lv > level
		var hd := "Livello %d · %s" % [lv, D.LEVEL_NAMES[lv]] + ("   —   bloccato" if locked else "")
		var hp := panel(Color("3a3d42") if locked else Color("1d1f22"), 5, 6)
		hp.add_child(lbl(hd, 13, Color("ffffffaa") if locked else Color.WHITE))
		tab_list.add_child(hp)
		for i in pieces.size():
			var p: Dictionary = pieces[i]
			if p.lv != lv:
				continue
			var r := panel(Color("ffdd33") if i == hand else Color("ffffff"), 6, 6)
			r.mouse_filter = Control.MOUSE_FILTER_STOP
			var h := HBoxContainer.new()
			h.add_theme_constant_override("separation", 10)
			r.add_child(h)
			var sw2 := ColorRect.new()
			sw2.color = Color("b0b3b8") if locked else D.CAT_COL[p.cat]
			sw2.custom_minimum_size = Vector2(26, 26)
			sw2.mouse_filter = Control.MOUSE_FILTER_IGNORE
			h.add_child(sw2)
			var dim: bool = locked or (not tab_shop and p.own == 0)
			var fc := Color("9a9d98") if dim else Color("1d1f22")
			var nl := lbl(p.n, 14, fc)
			nl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			h.add_child(nl)
			h.add_child(lbl("%d×%d" % [p.w, p.d], 12, Color("8a8d88")))
			if tab_shop:
				h.add_child(lbl("hai %d" % p.own, 12, Color("6a6d68")))
				if not locked:
					h.add_child(btn("Compra %s" % D.euro(p.price), func(): buy(i), Color("2f7d4f"), Color.WHITE, 12))
				else:
					h.add_child(lbl(D.euro(p.price), 13, fc))
			else:
				var q := lbl("×%d" % p.own if not locked else "—", 18, fc)
				q.custom_minimum_size = Vector2(44, 0)
				q.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
				h.add_child(q)
				r.gui_input.connect(row_click.bind(i))
			tab_list.add_child(r)


func set_inv_cat(c: int) -> void:
	inv_cat = c
	refresh()


func set_tab_shop(v: bool) -> void:
	tab_shop = v
	refresh.call_deferred()


func set_hover(i: int) -> void:
	inv_hover = i


func unset_hover(i: int) -> void:
	if inv_hover == i:
		inv_hover = -1


func row_click(e: InputEvent, i: int) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		take(i)
		if hand == i:
			close_menu()


func say(t: String) -> void:
	toast.text = t
	toast.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(1.6)
	tw.tween_property(toast, "modulate:a", 0.0, 0.5)


# ------------------------------------------------------------ screenshot automatici

func shots() -> void:
	shooting = true
	await get_tree().process_frame
	# qualche pezzo già piazzato, per contesto
	hand = 6
	rot = 0
	place(Vector2i(4, 4))
	hand = 0
	for x in range(5, 9):
		rot = 1
		place(Vector2i(x, 4))
	hand = -1
	refresh()
	for v in 3:
		set_variant(v)
		match v:
			0:
				tab_key(true)
				wheel.cat = 3
				wheel.move(Vector2.from_angle(wheel.ang(3)) * 300)
			_:
				open_menu()
		for _f in 12:
			await get_tree().process_frame
		var img := get_viewport().get_texture().get_image()
		img.save_png("res://screenshots/%s.png" % ["a_ruota", "b_barra_zaino", "c_tablet"][v])
		if v == 0:
			tab_key(false)
		else:
			close_menu()
	# B con un pezzo in mano e la barra
	set_variant(1)
	pick_slot(3)
	for _f in 12:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://screenshots/b_in_mano.png")
	get_tree().quit()
