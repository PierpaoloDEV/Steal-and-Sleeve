extends Node3D
## PROTOTIPO USA E GETTA - ticket "Che stile grafico hanno menu e HUD".
## Tre stili molto diversi (← →) sulle stesse quattro schermate (1–4): HUD di giorno, tablet,
## resoconto serale, menu principale. R rifà le animazioni, H nasconde la barra.
## A = Cartoleria (carta, nastro adesivo, scritto a mano), B = Carta da gioco (blu, oro, carte),
## C = Vetro pulito (pannelli scuri trasparenti, testo sottile, un solo colore d'accento).

const VARIANTS := [["A", "Cartoleria"], ["B", "Carta da gioco"], ["C", "Vetro pulito"]]
const SCREENS := ["HUD di giorno", "Tablet", "Resoconto serale", "Menu principale"]

# ------------------------------------------------------------ dati finti, uguali per tutti
const CLOCK := "11:40"
const DAY := 23
const MONEY0 := 3000
const POCKET0 := [Color("e0533d"), Color("3d7be0"), Color("e0533d"), Color("4caf6a"), Color("e0b23d"), Color("3d7be0"), Color("9b5de5")]
const POCKET_MAX := 10
const WARN0 := 1
const SHOPS := [true, true, false, true, true, true, false, true] # aperto?
const UPG0 := [
	["Scarpe", "Più veloce in strada", 2, 4, 2400, true],
	["Guanti calamita", "Rubano una bustina da 3 m", 1, 3, 6800, false],
	["Sbustatore", "+1 bustina ogni 4 s", 3, 5, 950, true],
	["Nastro veloce", "4 oggetti al secondo", 0, 2, 12000, false],
	["Parlantina", "−10% al bancone", 1, 3, 1500, true],
]
const EXPAND := 0.62
const VILLA := 0.004
# [testo, valore numerico o testo, è soldi?, è un record?]
const REPORT := [
	["Bustine portate a casa", 143, false, true],
	["Box", 2, false, false],
	["Veicolo", 3420, true, false],
	["Clienti", 612, true, false],
	["Cacciato da", "Edicola Rossi", false, false],
	["Set completato", "Il Condominio", false, false],
]
const TOTAL := 4032
const SLOTS := [["Città 1", 23, 182400, 0.003, "6 h 12 min"], [], []]

const YEL := Color("ffdd33")

var money := MONEY0
var pocket: Array = POCKET0.duplicate()
var warn := WARN0
var upg: Array = UPG0.duplicate(true)
var refs := {}
var slow := false
var variant := 0
var screen := 0
var layer: CanvasLayer
var root: Control
var bar: PanelContainer
var bar_label: Label
var fonts := {}
var dim: ColorRect


func _ready() -> void:
	world()
	layer = CanvasLayer.new()
	add_child(layer)
	dim = ColorRect.new()
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(dim)
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(root)
	switcher()
	build()
	if "shot" in OS.get_cmdline_user_args():
		shots()


func _input(ev: InputEvent) -> void:
	if not (ev is InputEventKey and ev.pressed and not ev.echo):
		return
	var k: int = ev.physical_keycode
	if k == KEY_LEFT:
		variant = posmod(variant - 1, 3)
	elif k == KEY_RIGHT:
		variant = posmod(variant + 1, 3)
	elif k >= KEY_1 and k <= KEY_4:
		screen = k - KEY_1
	elif k == KEY_R:
		pass
	elif k == KEY_H:
		bar.visible = not bar.visible
		return
	elif k == KEY_S:
		slow = not slow
		Engine.time_scale = 0.25 if slow else 1.0
		bar_text()
		return
	elif k == KEY_X:
		money = MONEY0
		pocket = POCKET0.duplicate()
		warn = WARN0
		upg = UPG0.duplicate(true)
	elif k == KEY_M:
		ev_money(350)
		return
	elif k == KEY_E and screen == 0:
		ev_steal()
		return
	elif k == KEY_W and screen == 0:
		ev_warn()
		return
	elif k == KEY_B and screen == 1:
		ev_buy()
		return
	else:
		return
	build()


func bar_text() -> void:
	var keys: String = ["E ruba · W richiamo · M soldi", "B compra · M soldi", "R rifà", "R rifà"][screen]
	bar_label.text = "◀  %s · %s  ▶   %d %s   |  %s · S rallenta%s · X azzera · H nasconde" % [VARIANTS[variant][0], VARIANTS[variant][1], screen + 1, SCREENS[screen], keys, " (ON)" if slow else ""]


func build(intro := true) -> void:
	for c in root.get_children():
		root.remove_child(c)
		c.queue_free()
	refs.clear()
	for u in upg:
		u[5] = money >= u[4] and u[2] < u[3]
	bar_text()
	dim.color = [Color(0, 0, 0, 0), Color(0, 0, 0, 0.35), Color(0.02, 0.03, 0.08, 0.6), Color(0, 0, 0, 0)][screen]
	call("%s_%d" % [["a", "b", "c"][variant], screen])
	if intro and screen != 2:
		enter()


# ------------------------------------------------------------ comparsa ed eventi (stile per stile)

## Tutto ciò che c'è sullo schermo entra uno dopo l'altro, nel modo dello stile.
func enter() -> void:
	var items: Array = []
	for c in root.get_children():
		if c is Control and c.size.x < 1280:
			items.append(c)
	if refs.has("scr"):
		items.append_array(refs.scr.get_children())
	var d := 0.0
	for c: Control in items:
		var p := c.position
		var r := c.rotation_degrees
		c.pivot_offset = c.size / 2
		c.modulate.a = 0
		var t := c.create_tween().set_parallel()
		match variant:
			0: # carta appoggiata: cade un po' storta e si raddrizza
				c.position = p + Vector2(0, -40)
				c.rotation_degrees = r + 8
				t.tween_property(c, "modulate:a", 1.0, 0.12).set_delay(d)
				t.tween_property(c, "position", p, 0.35).set_delay(d).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
				t.tween_property(c, "rotation_degrees", r, 0.4).set_delay(d).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
				d += 0.07
			1: # carta da gioco: salta fuori e rimbalza
				c.scale = Vector2.ONE * 0.3
				t.tween_property(c, "modulate:a", 1.0, 0.1).set_delay(d)
				t.tween_property(c, "scale", Vector2.ONE, 0.35).set_delay(d).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
				d += 0.06
			2: # vetro: dissolvenza e piccolo scivolamento
				c.position = p + Vector2(0, 10)
				t.tween_property(c, "modulate:a", 1.0, 0.35).set_delay(d)
				t.tween_property(c, "position", p, 0.35).set_delay(d).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
				d += 0.035


## Scritta che sale e sparisce vicino a un'etichetta ("+350 €").
func floater(at: Control, text: String, good: bool) -> void:
	var pos := at.get_global_rect().position + Vector2(at.size.x * 0.5, -6)
	var l: Label
	match variant:
		0:
			l = lbl(root, text, 24, Color("2f8a3c") if good else RED, ah(), pos)
			l.rotation_degrees = -6
		1:
			l = outline(lbl(root, text, 30, GOLD if good else Color("ff6b5e"), bb(), pos), NAVY, 8)
		2:
			l = lbl(root, text, 16, YEL if good else MUTED, cs(), pos)
	l.z_index = 10
	var t := l.create_tween().set_parallel()
	var rise: float = [50.0, 70.0, 26.0][variant]
	t.tween_property(l, "position:y", pos.y - rise, [1.0, 0.8, 1.2][variant]).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(l, "modulate:a", 0.0, 0.4).set_delay([0.8, 0.6, 0.9][variant])
	t.chain().tween_callback(l.queue_free)


## Il numero dei soldi va dal vecchio valore al nuovo, nel modo dello stile.
func money_fx(old: int) -> void:
	if not refs.has("money"):
		return
	var l: Label = refs.money
	var suf: String = refs.get("money_suf", " €")
	var diff := money - old
	floater(l, ("+" if diff > 0 else "−") + eur(absi(diff)) + " €", diff > 0)
	l.pivot_offset = l.size / 2
	var t := l.create_tween()
	match variant:
		0: # cancellato e riscritto: un tremolio
			l.text = eur(money) + suf
			t.tween_property(l, "rotation_degrees", 4.0, 0.05)
			t.tween_property(l, "rotation_degrees", -4.0, 0.08)
			t.tween_property(l, "rotation_degrees", 0.0, 0.08)
		1: # conta veloce con un colpo di grandezza
			t.set_parallel()
			t.tween_method(func(v: float): l.text = eur(int(v)) + suf, float(old), float(money), 0.5).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
			t.tween_property(l, "scale", Vector2.ONE * 1.35, 0.1)
			t.chain().tween_property(l, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		2: # scorre morbido
			t.tween_method(func(v: float): l.text = eur(int(v)) + suf, float(old), float(money), 0.7).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func pulse(c: Control) -> void:
	c.pivot_offset = c.size / 2
	var t := c.create_tween()
	t.tween_property(c, "scale", Vector2.ONE * 1.2, 0.08)
	t.tween_property(c, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func ev_money(n: int) -> void:
	var old := money
	money += n
	build(false)
	money_fx(old)


func ev_steal() -> void:
	if pocket.size() >= POCKET_MAX:
		return
	pocket.append(Color.from_hsv(randf(), 0.65, 0.88))
	build(false)
	var s: Control = refs.slots[pocket.size() - 1]
	var p := s.position
	var r := s.rotation_degrees
	s.pivot_offset = s.size / 2
	var t := s.create_tween().set_parallel()
	match variant:
		0: # la bustina scivola dentro la busta dall'alto
			s.position = p + Vector2(0, -90)
			s.rotation_degrees = r - 20
			t.tween_property(s, "position", p, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			t.tween_property(s, "rotation_degrees", r, 0.35)
		1: # la carta vola dal mirino alla mano
			var from: Vector2 = Vector2(640, 360) - s.get_parent().get_global_rect().position - s.size / 2
			s.position = from
			s.scale = Vector2.ONE * 0.4
			s.rotation_degrees = r + 180
			t.tween_property(s, "position", p, 0.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
			t.tween_property(s, "scale", Vector2.ONE, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			t.tween_property(s, "rotation_degrees", r, 0.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		2: # compare piano
			s.modulate.a = 0
			s.scale = Vector2.ONE * 0.5
			t.tween_property(s, "modulate:a", 1.0, 0.25)
			t.tween_property(s, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	if refs.has("pocket_lbl"):
		pulse(refs.pocket_lbl)


func ev_warn() -> void:
	if warn >= 3:
		return
	warn += 1
	build(false)
	var w: Control = refs.warn[warn - 1] if refs.warn is Array else refs.warn
	w.pivot_offset = w.size / 2
	match variant:
		0: # la croce rossa si scrive di colpo
			slam(w, 0.0, 1.6)
		1: # lo scudo trema
			w.pivot_offset = w.size / 2
			var t := w.create_tween()
			for i in 6:
				t.tween_property(w, "rotation_degrees", 14.0 if i % 2 == 0 else -14.0, 0.05)
			t.tween_property(w, "rotation_degrees", 0.0, 0.05)
			pulse(w)
		2:
			w.modulate.a = 0
			w.create_tween().tween_property(w, "modulate:a", 1.0, 0.3)


func ev_buy() -> void:
	var i := -1
	for k in upg.size():
		if upg[k][5]:
			i = k
			break
	if i < 0:
		return
	var old := money
	money -= upg[i][4]
	upg[i][2] += 1
	upg[i][4] *= 2
	build(false)
	money_fx(old)
	var row: Control = refs.rows[i]
	match variant:
		0: # timbro rosso COMPRATO sopra la riga
			var st := lbl(row, "COMPRATO", 30, RED, ah(), Vector2(300, 4))
			st.rotation_degrees = -8
			st.pivot_offset = Vector2(80, 20)
			st.z_index = 5
			slam(st, 0.0, 2.4)
			var t := st.create_tween()
			t.tween_interval(0.9)
			t.tween_property(st, "modulate:a", 0.0, 0.4)
		1: # lampo d'oro e rimbalzo
			row.modulate = Color(1.8, 1.6, 0.9)
			row.create_tween().tween_property(row, "modulate", Color.WHITE, 0.5)
			pulse(row)
		2: # una striscia gialla che sfuma
			var hl := panel(row, sb(Color(YEL, 0.22), Color(0, 0, 0, 0), 0, 6), Vector2(-12, -6), Vector2(row.size.x + 24, row.size.y + 4))
			hl.create_tween().tween_property(hl, "modulate:a", 0.0, 0.9).set_delay(0.2)


# ------------------------------------------------------------ mondo: un negozio qualunque

func world() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("c9d6e3")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("dfe4ee")
	e.ambient_light_energy = 0.8
	we.environment = e
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.5, 0)
	sun.shadow_enabled = true
	add_child(sun)
	box(Vector3(14, 0.2, 14), Vector3(0, -0.1, 0), Color("a59d8f"))
	box(Vector3(14, 4, 0.3), Vector3(0, 2, -5), Color("e8dcc4"))
	box(Vector3(0.3, 4, 14), Vector3(-5, 2, 0), Color("d9ccb2"))
	box(Vector3(0.3, 4, 14), Vector3(5, 2, 0), Color("d9ccb2"))
	for sx in [-2.6, 0.0, 2.6]:
		box(Vector3(2.2, 2.2, 0.6), Vector3(sx, 1.1, -4.4), Color("6d4c33"))
		for row in 3:
			for i in 7:
				var c := Color.from_hsv(fmod(0.13 * i + sx * 0.21 + row * 0.33, 1.0), 0.6, 0.9)
				box(Vector3(0.22, 0.32, 0.06), Vector3(sx - 0.8 + i * 0.27, 0.55 + row * 0.62, -4.05), c)
	box(Vector3(2.6, 1.0, 0.8), Vector3(2.8, 0.5, -1.0), Color("8a6a4a"))
	box(Vector3(0.7, 1.6, 0.4), Vector3(2.8, 0.8, -1.8), Color("4a6fa5")) # commesso
	var cam := Camera3D.new()
	cam.position = Vector3(-0.6, 1.65, 2.6)
	cam.rotation = Vector3(-0.08, 0.05, 0)
	cam.fov = 75
	add_child(cam)


func box(size: Vector3, pos: Vector3, col: Color) -> void:
	var mi := MeshInstance3D.new()
	var m := BoxMesh.new()
	m.size = size
	mi.mesh = m
	var mt := StandardMaterial3D.new()
	mt.albedo_color = col
	mt.roughness = 0.85
	mi.material_override = mt
	mi.position = pos
	add_child(mi)


# ------------------------------------------------------------ attrezzi

func font(names: Array, weight := 400) -> SystemFont:
	var key := "%s%d" % [names, weight]
	if not fonts.has(key):
		var f := SystemFont.new()
		f.font_names = PackedStringArray(names)
		f.font_weight = weight
		fonts[key] = f
	return fonts[key]


func lbl(p: Control, text: String, size: int, col: Color, f: Font, pos := Vector2.ZERO, w := 0.0, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.horizontal_alignment = align
	l.position = pos
	if w > 0:
		l.size.x = w
	p.add_child(l)
	return l


func outline(l: Label, col: Color, s: int) -> Label:
	l.add_theme_color_override("font_outline_color", col)
	l.add_theme_constant_override("outline_size", s)
	return l


func sb(bg: Color, border := Color(0, 0, 0, 0), bw := 0, r := 0, shadow := Color(0, 0, 0, 0), ss := 0, so := Vector2.ZERO) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(bw)
	s.set_corner_radius_all(r)
	s.shadow_color = shadow
	s.shadow_size = ss
	s.shadow_offset = so
	s.anti_aliasing = true
	return s


func panel(p: Control, style: StyleBox, pos: Vector2, size: Vector2, rot := 0.0) -> Panel:
	var n := Panel.new()
	n.add_theme_stylebox_override("panel", style)
	n.position = pos
	n.size = size
	n.pivot_offset = size / 2
	n.rotation_degrees = rot
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(n)
	return n


func drawer(p: Control, pos: Vector2, size: Vector2, fn: Callable) -> Control:
	var c := Control.new()
	c.position = pos
	c.size = size
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(fn.bind(c))
	p.add_child(c)
	return c


func eur(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "." + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out


func pct(x: float) -> String:
	return ("%.1f%%" % (x * 100)).replace(".", ",")


## Fa salire un numero da 0 a `to` dentro un'etichetta.
func count(l: Label, to: int, dur: float, delay: float, money: bool, trans := Tween.TRANS_QUAD) -> Tween:
	var t := l.create_tween()
	l.text = "0 €" if money else "0"
	t.tween_interval(delay)
	t.tween_method(func(v: float): l.text = (eur(int(v)) + " €") if money else eur(int(v)), 0.0, float(to), dur).set_trans(trans).set_ease(Tween.EASE_OUT)
	return t


func appear(c: CanvasItem, delay: float, from := Vector2(0, 12), dur := 0.25) -> void:
	c.modulate.a = 0
	var c2 := c as Control
	var end := c2.position
	c2.position += from
	var t := c.create_tween().set_parallel()
	t.tween_property(c, "modulate:a", 1.0, dur).set_delay(delay)
	t.tween_property(c, "position", end, dur).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func slam(c: Control, delay: float, from := 2.2) -> void:
	c.modulate.a = 0
	c.scale = Vector2.ONE * from
	var t := c.create_tween().set_parallel()
	t.tween_property(c, "modulate:a", 1.0, 0.12).set_delay(delay)
	t.tween_property(c, "scale", Vector2.ONE, 0.22).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Il tablet (deciso): un oggetto in mano con lo schermo. Restituisce lo schermo.
func tablet(screen_bg: StyleBox) -> Control:
	var dev := panel(root, sb(Color("202226"), Color("3a3d44"), 2, 34, Color(0, 0, 0, 0.5), 24, Vector2(0, 10)), Vector2(250, 60), Vector2(780, 600))
	var scr := panel(dev, screen_bg, Vector2(26, 26), Vector2(728, 548))
	scr.clip_contents = true
	refs.scr = scr
	return scr


func switcher() -> void:
	bar = PanelContainer.new()
	bar.add_theme_stylebox_override("panel", sb(Color(1, 0, 1, 0.85), Color.WHITE, 2, 20))
	bar_label = Label.new()
	bar_label.add_theme_color_override("font_color", Color.WHITE)
	bar_label.add_theme_font_size_override("font_size", 13)
	bar.add_child(bar_label)
	bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	bar.position = Vector2(330, 694)
	bar.custom_minimum_size = Vector2(620, 22)
	layer.add_child(bar)
	layer.move_child(bar, -1)


# ============================================================ A · CARTOLERIA
const PAPER := Color("f4ecd8")
const INK := Color("2b2a33")
const RED := Color("c8402f")
const NOTE := Color("ffe680")


func ah() -> SystemFont:
	return font(["Segoe Print", "Comic Sans MS"], 700)


func am() -> SystemFont:
	return font(["Consolas", "Courier New"], 400)


func paper(p: Control, pos: Vector2, size: Vector2, rot := 0.0, col := PAPER, tape := true) -> Panel:
	var n := panel(p, sb(col, Color(0, 0, 0, 0), 0, 1, Color(0, 0, 0, 0.35), 6, Vector2(3, 4)), pos, size, rot)
	if tape:
		var tp := panel(n, sb(Color(1, 0.97, 0.75, 0.6)), Vector2(size.x / 2 - 36, -10), Vector2(72, 22), -5)
		tp.z_index = 1
	return n


func a_0() -> void:
	# orologio e soldi: un post-it
	var note := paper(root, Vector2(24, 20), Vector2(200, 112), -3, NOTE)
	lbl(note, CLOCK, 38, INK, ah(), Vector2(18, 4))
	refs.money = lbl(note, eur(money) + " €", 24, INK, ah(), Vector2(18, 58))
	# richiami: tre caselle, quelle prese barrate
	var tag := paper(root, Vector2(1060, 24), Vector2(196, 92), 2)
	lbl(tag, "Richiami  %d su 3" % warn, 17, INK, ah(), Vector2(14, 6))
	refs.warn = drawer(tag, Vector2(18, 44), Vector2(160, 36), func(c: Control):
		for i in 3:
			var r := Rect2(i * 48, 2, 30, 30)
			c.draw_rect(r, INK, false, 2.5)
			if i < warn:
				c.draw_line(r.position + Vector2(4, 4), r.end - Vector2(4, 4), RED, 4)
				c.draw_line(Vector2(r.end.x - 4, r.position.y + 4), Vector2(r.position.x + 4, r.end.y - 4), RED, 4))
	var gl := paper(root, Vector2(1092, 128), Vector2(150, 40), -2, PAPER, false)
	lbl(gl, "Occhiali: spenti", 14, INK, ah(), Vector2(10, 6))
	# minimappa disegnata a mano su una striscia
	var strip := paper(root, Vector2(420, 18), Vector2(440, 66), 1)
	drawer(strip, Vector2(18, 10), Vector2(404, 50), func(c: Control):
		c.draw_line(Vector2(0, 40), Vector2(404, 38), INK, 2)
		for i in SHOPS.size():
			var r := Rect2(6 + i * 50, 6, 34, 26)
			c.draw_rect(r, INK, false, 2)
			if not SHOPS[i]:
				c.draw_line(r.position, r.end, RED, 3)
				c.draw_line(Vector2(r.end.x, r.position.y), Vector2(r.position.x, r.end.y), RED, 3)
		c.draw_circle(Vector2(23, 44), 5, RED))
	lbl(strip, "tu", 12, RED, ah(), Vector2(34, 40)).z_index = 2
	# mirino e suggerimento
	drawer(root, Vector2(640, 360), Vector2.ONE, func(c: Control): c.draw_circle(Vector2.ZERO, 3, INK))
	var pr := paper(root, Vector2(590, 384), Vector2(112, 44), -2, PAPER, false)
	drawer(pr, Vector2(10, 8), Vector2(28, 28), func(c: Control): c.draw_rect(Rect2(0, 0, 28, 28), INK, false, 2))
	lbl(pr, "E", 17, INK, ah(), Vector2(10, 6), 28, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(pr, "Ruba", 19, INK, ah(), Vector2(46, 4))
	# tasche: buste di carta
	refs.slots = []
	for i in POCKET_MAX:
		var env := paper(root, Vector2(330 + i * 58, 618), Vector2(50, 66), randf_range(-3, 3), Color("e9dcbc"), false)
		if i < pocket.size():
			refs.slots.append(panel(env, sb(pocket[i], INK, 2, 2), Vector2(9, 6), Vector2(32, 46)))
	refs.pocket_lbl = lbl(root, "%d/%d" % [pocket.size(), POCKET_MAX], 22, INK, ah(), Vector2(920, 634))


func a_1() -> void:
	var scr := tablet(sb(PAPER))
	drawer(scr, Vector2.ZERO, scr.size, func(c: Control):
		for y in range(110, 548, 34):
			c.draw_line(Vector2(0, y), Vector2(728, y), Color(0.45, 0.6, 0.85, 0.35), 1)
		c.draw_line(Vector2(60, 0), Vector2(60, 548), Color(0.85, 0.3, 0.3, 0.45), 1.5))
	refs.money = lbl(scr, eur(money) + " €", 30, INK, ah(), Vector2(80, 6))
	hatch_bar(scr, Vector2(80, 58), "Retrobottega 3", EXPAND)
	hatch_bar(scr, Vector2(400, 58), "Villa", VILLA)
	var st := paper(scr, Vector2(594, 10), Vector2(118, 40), 6, Color(0, 0, 0, 0), false)
	st.add_theme_stylebox_override("panel", sb(Color(0, 0, 0, 0), RED, 3, 6))
	lbl(st, "ESPANDI", 18, RED, ah(), Vector2(0, 4), 118, HORIZONTAL_ALIGNMENT_CENTER)
	refs.rows = []
	for i in upg.size():
		var u: Array = upg[i]
		var row := Control.new()
		row.position = Vector2(80, 120 + i * 84)
		row.size = Vector2(620, 70)
		scr.add_child(row)
		refs.rows.append(row)
		lbl(row, u[0], 22, INK, ah(), Vector2(0, 0))
		lbl(row, u[1], 15, Color(INK, 0.75), ah(), Vector2(0, 36))
		drawer(row, Vector2(250, 12), Vector2(160, 30), func(c: Control):
			for k in u[3]:
				var r := Rect2(k * 30, 0, 22, 22)
				if k < u[2]:
					c.draw_rect(r.grow(-2), Color(1, 0.85, 0.2, 0.8))
				c.draw_rect(r, INK, false, 2))
		var pc := Color(INK) if u[5] else Color(INK, 0.4)
		lbl(row, eur(u[4]) + " €", 22, pc, ah(), Vector2(440, 4), 180, HORIZONTAL_ALIGNMENT_RIGHT)
		if not u[5]:
			lbl(row, "al massimo" if u[2] >= u[3] else "non bastano", 13, Color(INK, 0.5), ah(), Vector2(440, 38), 180, HORIZONTAL_ALIGNMENT_RIGHT)
		else:
			drawer(row, Vector2(480, 44), Vector2(140, 6), func(c: Control): c.draw_line(Vector2(0, 2), Vector2(140, 0), RED, 2.5))


func hatch_bar(p: Control, pos: Vector2, title: String, v: float) -> void:
	lbl(p, "%s  %s" % [title, pct(v)], 15, INK, ah(), pos + Vector2(0, -6))
	drawer(p, pos + Vector2(0, 22), Vector2(280, 20), func(c: Control):
		var w := 280.0 * maxf(v, 0.01)
		for x in range(-20, int(w), 7):
			c.draw_line(Vector2(maxf(x, 0), 18), Vector2(minf(x + 14, w), 2), INK, 2)
		c.draw_rect(Rect2(0, 0, 280, 20), INK, false, 2))


func a_2() -> void:
	# scontrino che esce riga per riga
	var rc := panel(root, sb(Color("fbfaf5"), Color(0, 0, 0, 0), 0, 0, Color(0, 0, 0, 0.4), 10, Vector2(4, 6)), Vector2(430, 30), Vector2(420, 610), -1)
	drawer(rc, Vector2(0, 610), Vector2(420, 12), func(c: Control):
		var pts := PackedVector2Array()
		for i in 21:
			pts.append(Vector2(i * 20, 0))
			pts.append(Vector2(i * 20 + 10, 10))
		pts.append(Vector2(420, 0))
		c.draw_colored_polygon(pts, Color("fbfaf5")))
	var f := am()
	lbl(rc, "STEAL&SLEEVE", 26, INK, f, Vector2(0, 22), 420, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(rc, "resoconto del giorno %d" % DAY, 16, INK, f, Vector2(0, 58), 420, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(rc, "- ".repeat(19), 16, INK, f, Vector2(20, 86))
	var t := 0.3
	for i in REPORT.size():
		var r: Array = REPORT[i]
		var y := 116 + i * 48
		var row := Control.new()
		row.position = Vector2(24, y)
		row.size = Vector2(372, 40)
		rc.add_child(row)
		lbl(row, r[0], 18, INK, f, Vector2.ZERO)
		var v := lbl(row, "", 18, INK, f, Vector2(0, 20), 372, HORIZONTAL_ALIGNMENT_RIGHT)
		if r[1] is int:
			count(v, r[1], 0.4, t, r[2], Tween.TRANS_LINEAR)
		else:
			v.text = r[1]
		appear(row, t, Vector2(0, -8), 0.08)
		if r[3]:
			var rec := lbl(rc, "RECORD!", 22, RED, ah(), Vector2(250, y - 8))
			rec.rotation_degrees = -12
			rec.pivot_offset = Vector2(50, 16)
			slam(rec, t + 0.5)
		t += 0.45
	lbl(rc, "= ".repeat(19), 16, INK, f, Vector2(20, 410))
	lbl(rc, "TOTALE", 28, INK, f, Vector2(24, 440))
	var tot := lbl(rc, "", 34, INK, f, Vector2(24, 486), 372, HORIZONTAL_ALIGNMENT_RIGHT)
	count(tot, TOTAL, 1.4, t, true)
	lbl(rc, "grazie e a domani", 15, Color(INK, 0.6), f, Vector2(0, 560), 420, HORIZONTAL_ALIGNMENT_CENTER)
	var note := paper(root, Vector2(900, 120), Vector2(240, 120), 4, NOTE)
	lbl(note, "Set completato!\nIl Condominio", 20, INK, ah(), Vector2(16, 18))
	appear(note, t + 1.6, Vector2(40, 0), 0.3)
	var go := paper(root, Vector2(960, 600), Vector2(220, 50), -2, PAPER, false)
	lbl(go, "[Spazio] vai alla sera", 16, INK, ah(), Vector2(14, 10))


func a_3() -> void:
	panel(root, sb(Color("6b4a32")), Vector2.ZERO, Vector2(1280, 720))
	var nb := paper(root, Vector2(80, 60), Vector2(500, 600), -1.5)
	drawer(nb, Vector2.ZERO, nb.size, func(c: Control):
		for y in range(150, 600, 40):
			c.draw_line(Vector2(0, y), Vector2(500, y), Color(0.45, 0.6, 0.85, 0.35), 1)
		c.draw_line(Vector2(56, 0), Vector2(56, 600), Color(0.85, 0.3, 0.3, 0.45), 1.5))
	lbl(nb, "Steal&Sleeve", 50, INK, ah(), Vector2(70, 34))
	drawer(nb, Vector2(74, 112), Vector2(360, 10), func(c: Control): c.draw_line(Vector2(0, 6), Vector2(350, 2), RED, 4))
	var items := ["Continua", "Nuova partita", "Impostazioni", "Esci"]
	for i in items.size():
		lbl(nb, items[i], 28, INK, ah(), Vector2(90, 180 + i * 80))
	drawer(nb, Vector2(70, 170), Vector2(200, 70), func(c: Control):
		c.draw_set_transform(Vector2(80, 36), -0.05, Vector2(2.6, 1))
		c.draw_arc(Vector2.ZERO, 30, 0, TAU, 48, RED, 1.4)) # cerchietto rosso a mano sul selezionato
	for i in 3:
		var card := paper(root, Vector2(680, 70 + i * 200), Vector2(480, 170), [-2.0, 1.5, 3.0][i], Color("fffdf6"))
		var s: Array = SLOTS[i]
		if s.is_empty():
			lbl(card, "Partita %d — vuota" % (i + 1), 24, Color(INK, 0.5), ah(), Vector2(24, 50))
			lbl(card, "comincia qui", 16, Color(INK, 0.5), ah(), Vector2(24, 92))
		else:
			lbl(card, "Partita %d — %s, giorno %d" % [i + 1, s[0], s[1]], 22, INK, ah(), Vector2(24, 18))
			lbl(card, "%s €   ·   villa %s" % [eur(s[2]), pct(s[3])], 18, INK, ah(), Vector2(24, 66))
			lbl(card, "giocato %s" % s[4], 16, Color(INK, 0.7), ah(), Vector2(24, 108))


# ============================================================ B · CARTA DA GIOCO
const NAVY := Color("141b33")
const NAVY2 := Color("223064")
const GOLD := Color("f2c14e")
const GOLD2 := Color("a8761f")
const CREAM := Color("f5f3ee")


func bb() -> SystemFont:
	return font(["Arial Black", "Impact"], 900)


func bt() -> SystemFont:
	return font(["Trebuchet MS", "Arial"], 700)


func gcard(p: Control, pos: Vector2, size: Vector2, rot := 0.0, bg := NAVY2) -> Panel:
	return panel(p, sb(bg, GOLD, 3, 14, Color(0, 0, 0, 0.45), 8, Vector2(0, 4)), pos, size, rot)


func keycap(p: Control, pos: Vector2, k: String) -> void:
	var kc := panel(p, sb(CREAM, Color("9a958a"), 0, 6), pos, Vector2(34, 34))
	kc.get_theme_stylebox("panel").border_width_bottom = 4
	lbl(kc, k, 18, NAVY, bb(), Vector2(0, 2), 34, HORIZONTAL_ALIGNMENT_CENTER)


func b_0() -> void:
	# orologio su un nastro, soldi su una moneta d'oro
	var rib := gcard(root, Vector2(24, 20), Vector2(190, 74))
	outline(lbl(rib, CLOCK, 32, CREAM, bb(), Vector2(0, 2), 190, HORIZONTAL_ALIGNMENT_CENTER), NAVY, 6)
	lbl(rib, "GIORNO %d" % DAY, 13, GOLD, bt(), Vector2(0, 46), 190, HORIZONTAL_ALIGNMENT_CENTER)
	var coin := panel(root, sb(GOLD, GOLD2, 4, 40, Color(0, 0, 0, 0.4), 6, Vector2(0, 3)), Vector2(1000, 20), Vector2(64, 64))
	lbl(coin, "€", 34, GOLD2, bb(), Vector2(0, 4), 64, HORIZONTAL_ALIGNMENT_CENTER)
	refs.money = outline(lbl(root, eur(money), 38, GOLD, bb(), Vector2(1074, 22)), NAVY, 8)
	refs.money_suf = ""
	# richiami: scudi
	refs.warn = []
	for i in 3:
		var on := i < warn
		var sh := panel(root, sb(Color("d6453d") if on else Color(NAVY2, 0.8), GOLD, 2, 8), Vector2(30 + i * 40, 104), Vector2(32, 36))
		refs.warn.append(sh)
		lbl(sh, "!" if on else "", 20, CREAM, bb(), Vector2(0, 2), 32, HORIZONTAL_ALIGNMENT_CENTER)
	outline(lbl(root, "%d/3" % warn, 20, CREAM, bb(), Vector2(156, 108)), NAVY, 6)
	var gl := panel(root, sb(NAVY2, Color(GOLD, 0.6), 2, 20), Vector2(1080, 80), Vector2(170, 34))
	lbl(gl, "OCCHIALI  OFF", 13, CREAM, bt(), Vector2(0, 7), 170, HORIZONTAL_ALIGNMENT_CENTER)
	# minimappa: carte in fila, quelle girate sono chiuse
	for i in SHOPS.size():
		var open: bool = SHOPS[i]
		var t := gcard(root, Vector2(470 + i * 44, 20), Vector2(36, 50), 0, NAVY2 if open else Color("3a3a44"))
		lbl(t, str(i + 1) if open else "×", 18, CREAM if open else Color(CREAM, 0.6), bb(), Vector2(0, 10), 36, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(root, "▲ tu", 14, GOLD, bt(), Vector2(470, 74))
	# suggerimento: pillola d'oro
	drawer(root, Vector2(640, 360), Vector2.ONE, func(c: Control):
		c.draw_circle(Vector2.ZERO, 5, NAVY)
		c.draw_circle(Vector2.ZERO, 3, GOLD))
	var pill := panel(root, sb(GOLD, NAVY, 3, 24, Color(0, 0, 0, 0.4), 6, Vector2(0, 3)), Vector2(572, 388), Vector2(136, 46))
	keycap(pill, Vector2(8, 5), "E")
	lbl(pill, "RUBA", 22, NAVY, bb(), Vector2(50, 6))
	# tasche: una mano di carte a ventaglio
	refs.slots = []
	for i in POCKET_MAX:
		var a := lerpf(-22.0, 22.0, i / float(POCKET_MAX - 1))
		var x := 640 + (i - 4.5) * 48
		var y := 596 + absf(i - 4.5) * absf(i - 4.5) * 2.4
		var full := i < pocket.size()
		var c := panel(root, sb(pocket[i] if full else Color(NAVY, 0.55), GOLD if full else Color(GOLD, 0.4), 3, 8, Color(0, 0, 0, 0.35), 5), Vector2(x - 30, y), Vector2(60, 86), a)
		if full:
			refs.slots.append(c)
			panel(c, sb(Color(1, 1, 1, 0.25), Color(0, 0, 0, 0), 0, 30), Vector2(18, 26), Vector2(24, 24))
	refs.pocket_lbl = outline(lbl(root, "%d/%d" % [pocket.size(), POCKET_MAX], 22, GOLD, bb(), Vector2(910, 660)), NAVY, 6)


func b_1() -> void:
	var scr := tablet(sb(NAVY))
	var head := panel(scr, sb(NAVY2, Color(0, 0, 0, 0), 0, 0), Vector2.ZERO, Vector2(728, 126))
	var coin := panel(head, sb(GOLD, GOLD2, 3, 20), Vector2(20, 16), Vector2(36, 36))
	lbl(coin, "€", 20, GOLD2, bb(), Vector2(0, 2), 36, HORIZONTAL_ALIGNMENT_CENTER)
	refs.money = outline(lbl(head, eur(money), 28, GOLD, bb(), Vector2(66, 12)), NAVY, 6)
	refs.money_suf = ""
	refs.rows = []
	thick_bar(head, Vector2(20, 66), "RETROBOTTEGA 3", EXPAND)
	thick_bar(head, Vector2(380, 66), "VILLA", VILLA)
	var ex := panel(head, sb(Color("3fae5a"), Color("23733a"), 0, 12), Vector2(570, 14), Vector2(140, 40))
	ex.get_theme_stylebox("panel").border_width_bottom = 5
	lbl(ex, "ESPANDI", 18, CREAM, bb(), Vector2(0, 6), 140, HORIZONTAL_ALIGNMENT_CENTER)
	for i in upg.size():
		var u: Array = upg[i]
		var row := gcard(scr, Vector2(16, 140 + i * 80), Vector2(696, 70))
		refs.rows.append(row)
		var ic := panel(row, sb(Color.from_hsv(i * 0.18, 0.55, 0.85), GOLD, 2, 10), Vector2(10, 10), Vector2(50, 50))
		lbl(ic, u[0].left(1), 24, CREAM, bb(), Vector2(0, 6), 50, HORIZONTAL_ALIGNMENT_CENTER)
		lbl(row, u[0].to_upper(), 18, CREAM, bb(), Vector2(74, 8))
		lbl(row, u[1], 14, Color(CREAM, 0.7), bt(), Vector2(74, 38))
		for k in u[3]:
			var g := panel(row, sb(GOLD if k < u[2] else Color(0, 0, 0, 0.3), GOLD, 2, 2), Vector2(370 + k * 26, 26), Vector2(16, 16), 45)
			g.pivot_offset = Vector2(8, 8)
		var btn := panel(row, sb(Color("3fae5a") if u[5] else Color("4a4f63"), Color("23733a") if u[5] else Color("2f3342"), 0, 12), Vector2(540, 12), Vector2(144, 44))
		btn.get_theme_stylebox("panel").border_width_bottom = 5
		lbl(btn, "AL MASSIMO" if u[2] >= u[3] else eur(u[4]) + " €", 18, CREAM if u[5] else Color(CREAM, 0.5), bb(), Vector2(0, 7), 144, HORIZONTAL_ALIGNMENT_CENTER)


func thick_bar(p: Control, pos: Vector2, title: String, v: float) -> void:
	lbl(p, title, 13, Color(CREAM, 0.8), bt(), pos)
	panel(p, sb(Color(0, 0, 0, 0.4), GOLD, 2, 10), pos + Vector2(0, 22), Vector2(330, 22))
	panel(p, sb(GOLD, Color(0, 0, 0, 0), 0, 10), pos + Vector2(2, 24), Vector2(maxf(326 * v, 14), 18))
	outline(lbl(p, pct(v), 14, CREAM, bb(), pos + Vector2(0, 22), 330, HORIZONTAL_ALIGNMENT_CENTER), NAVY, 5)


func b_2() -> void:
	var rib := panel(root, sb(Color("c23b3b"), GOLD, 3, 6, Color(0, 0, 0, 0.5), 10, Vector2(0, 5)), Vector2(390, 26), Vector2(500, 70))
	outline(lbl(rib, "FINE GIORNATA %d" % DAY, 32, CREAM, bb(), Vector2(0, 8), 500, HORIZONTAL_ALIGNMENT_CENTER), Color("6b1a1a"), 8)
	slam(rib, 0.0, 1.4)
	var t := 0.4
	for i in REPORT.size():
		var r: Array = REPORT[i]
		var pos := Vector2(160 + (i % 3) * 330, 130 + int(i / 3) * 200)
		var c := gcard(root, pos, Vector2(300, 176))
		lbl(c, r[0].to_upper(), 15, Color(CREAM, 0.8), bt(), Vector2(0, 20), 300, HORIZONTAL_ALIGNMENT_CENTER)
		var v := outline(lbl(c, "", 34 if r[1] is int else 24, GOLD, bb(), Vector2(0, 64), 300, HORIZONTAL_ALIGNMENT_CENTER), NAVY, 8)
		if r[1] is int:
			count(v, r[1], 0.6, t + 0.2, r[2], Tween.TRANS_BACK)
		else:
			v.text = r[1]
		if r[3]:
			var rec := panel(c, sb(Color("d6453d"), GOLD, 2, 4), Vector2(190, 6), Vector2(130, 28), 24)
			lbl(rec, "RECORD", 15, CREAM, bb(), Vector2(0, 3), 130, HORIZONTAL_ALIGNMENT_CENTER)
		c.scale = Vector2(0, 1)
		var tw := c.create_tween()
		tw.tween_property(c, "scale:x", 1.0, 0.25).set_delay(t).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		t += 0.3
	var tot := panel(root, sb(GOLD, GOLD2, 5, 40, Color(0, 0, 0, 0.5), 12, Vector2(0, 6)), Vector2(440, 540), Vector2(400, 96))
	lbl(tot, "TOTALE", 14, GOLD2, bb(), Vector2(0, 8), 400, HORIZONTAL_ALIGNMENT_CENTER)
	var tv := outline(lbl(tot, "", 44, CREAM, bb(), Vector2(0, 28), 400, HORIZONTAL_ALIGNMENT_CENTER), GOLD2, 10)
	slam(tot, t, 0.3)
	count(tv, TOTAL, 1.2, t + 0.2, true, Tween.TRANS_EXPO)
	var pop := tot.create_tween()
	pop.tween_interval(t + 1.45)
	pop.tween_property(tot, "scale", Vector2.ONE * 1.12, 0.08)
	pop.tween_property(tot, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var go := panel(root, sb(NAVY2, GOLD, 2, 20), Vector2(1010, 650), Vector2(240, 40))
	keycap(go, Vector2(6, 3), "␣")
	lbl(go, "VAI ALLA SERA", 15, CREAM, bb(), Vector2(52, 9))


func b_3() -> void:
	panel(root, sb(NAVY), Vector2.ZERO, Vector2(1280, 720))
	drawer(root, Vector2.ZERO, Vector2(1280, 720), func(c: Control):
		for i in 40:
			c.draw_line(Vector2(i * 64 - 720, 720), Vector2(i * 64, 0), Color(1, 1, 1, 0.03), 18))
	outline(lbl(root, "STEAL&SLEEVE", 72, GOLD, bb(), Vector2(0, 40), 1280, HORIZONTAL_ALIGNMENT_CENTER), GOLD2, 14)
	lbl(root, "ruba, spacchetta, diventa ricco", 18, Color(CREAM, 0.7), bt(), Vector2(0, 140), 1280, HORIZONTAL_ALIGNMENT_CENTER)
	for i in 3:
		var s: Array = SLOTS[i]
		var lift := -18 if i == 0 else 0
		var c := panel(root, sb(NAVY2 if not s.is_empty() else Color("1a2140"), GOLD if i == 0 else Color(GOLD, 0.5), 4 if i == 0 else 3, 18, Color(GOLD, 0.35) if i == 0 else Color(0, 0, 0, 0.4), 18 if i == 0 else 8, Vector2(0, 4)), Vector2(220 + i * 300, 200 + lift), Vector2(250, 350))
		lbl(c, "PARTITA %d" % (i + 1), 16, GOLD, bb(), Vector2(0, 18), 250, HORIZONTAL_ALIGNMENT_CENTER)
		if s.is_empty():
			drawer(c, Vector2(25, 60), Vector2(200, 260), func(cc: Control):
				for k in 8:
					cc.draw_rect(Rect2(20 + (k % 2) * 80, 10 + int(k / 2) * 60, 60, 44), Color(GOLD, 0.05)))
			outline(lbl(c, "+\nNUOVA", 30, CREAM, bb(), Vector2(0, 130), 250, HORIZONTAL_ALIGNMENT_CENTER), NAVY, 8)
		else:
			outline(lbl(c, s[0].to_upper(), 30, CREAM, bb(), Vector2(0, 60), 250, HORIZONTAL_ALIGNMENT_CENTER), NAVY, 8)
			lbl(c, "GIORNO %d" % s[1], 18, Color(CREAM, 0.8), bt(), Vector2(0, 110), 250, HORIZONTAL_ALIGNMENT_CENTER)
			outline(lbl(c, eur(s[2]) + " €", 26, GOLD, bb(), Vector2(0, 160), 250, HORIZONTAL_ALIGNMENT_CENTER), NAVY, 6)
			lbl(c, "Villa " + pct(s[3]), 16, CREAM, bt(), Vector2(0, 220), 250, HORIZONTAL_ALIGNMENT_CENTER)
			lbl(c, s[4], 15, Color(CREAM, 0.6), bt(), Vector2(0, 300), 250, HORIZONTAL_ALIGNMENT_CENTER)
	for i in 3:
		var b := panel(root, sb(NAVY2, Color(GOLD, 0.7), 2, 22), Vector2(330 + i * 220, 600), Vector2(190, 44))
		lbl(b, ["GIOCA", "IMPOSTAZIONI", "ESCI"][i], 16, CREAM, bb(), Vector2(0, 10), 190, HORIZONTAL_ALIGNMENT_CENTER)


# ============================================================ C · VETRO PULITO
const GLASS := Color(0.07, 0.08, 0.1, 0.72)
const EDGE := Color(1, 1, 1, 0.14)
const WHITE := Color(1, 1, 1, 0.95)
const MUTED := Color(1, 1, 1, 0.55)


func cl() -> SystemFont:
	return font(["Segoe UI", "Arial"], 300)


func cr() -> SystemFont:
	return font(["Segoe UI", "Arial"], 400)


func cs() -> SystemFont:
	return font(["Segoe UI", "Arial"], 600)


func glass(p: Control, pos: Vector2, size: Vector2, r := 10) -> Panel:
	return panel(p, sb(GLASS, EDGE, 1, r), pos, size)


func ckey(p: Control, pos: Vector2, k: String) -> void:
	panel(p, sb(Color(0, 0, 0, 0), WHITE, 1, 4), pos, Vector2(24, 24))
	lbl(p, k, 14, WHITE, cs(), pos + Vector2(0, 1), 24, HORIZONTAL_ALIGNMENT_CENTER)


func c_0() -> void:
	var top := glass(root, Vector2(20, 16), Vector2(250, 40), 20)
	lbl(top, "%s   ·" % CLOCK, 18, WHITE, cr(), Vector2(40, 7))
	refs.money = lbl(top, "%s €" % eur(money), 18, WHITE, cr(), Vector2(120, 7))
	var w := glass(root, Vector2(1040, 16), Vector2(220, 40), 20)
	lbl(w, "Richiami", 15, MUTED, cr(), Vector2(16, 9))
	refs.warn = []
	for i in 3:
		refs.warn.append(panel(w, sb(YEL) if i < warn else sb(Color(0, 0, 0, 0), MUTED, 1, 6), Vector2(88 + i * 18, 14), Vector2(12, 12)))
		refs.warn[i].get_theme_stylebox("panel").set_corner_radius_all(6)
	lbl(w, "%d/3" % warn, 15, WHITE, cs(), Vector2(160, 9))
	lbl(root, "Occhiali spenti", 13, MUTED, cr(), Vector2(1140, 62))
	# minimappa in basso a destra
	var mm := glass(root, Vector2(1010, 640), Vector2(250, 60))
	drawer(mm, Vector2(18, 30), Vector2(214, 1), func(c: Control):
		c.draw_line(Vector2(0, 0), Vector2(214, 0), MUTED, 1)
		for i in SHOPS.size():
			var p := Vector2(8 + i * 28.5, 0)
			if SHOPS[i]:
				c.draw_circle(p, 5, WHITE)
			else:
				c.draw_line(p - Vector2(4, 4), p + Vector2(4, 4), MUTED, 1.5)
				c.draw_line(p + Vector2(-4, 4), p + Vector2(4, -4), MUTED, 1.5)
		c.draw_circle(Vector2(8, 14), 3, YEL))
	lbl(mm, "Strada", 11, MUTED, cr(), Vector2(18, 4))
	# mirino e suggerimento
	drawer(root, Vector2(640, 360), Vector2.ONE, func(c: Control): c.draw_arc(Vector2.ZERO, 3, 0, TAU, 16, WHITE, 1.5))
	glass(root, Vector2(590, 378), Vector2(100, 36), 18)
	ckey(root, Vector2(600, 384), "E")
	lbl(root, "Ruba", 17, WHITE, cr(), Vector2(632, 385))
	# tasche
	var pk := glass(root, Vector2(440, 650), Vector2(400, 44), 22)
	refs.slots = []
	for i in POCKET_MAX:
		var full := i < pocket.size()
		panel(pk, sb(Color(0, 0, 0, 0), Color(1, 1, 1, 0.35), 1, 5), Vector2(14 + i * 30, 11), Vector2(22, 22))
		if full:
			var s := panel(pk, sb(Color(1, 1, 1, 0.85), Color(0, 0, 0, 0), 0, 5), Vector2(14 + i * 30, 11), Vector2(22, 22))
			s.clip_contents = true
			panel(s, sb(pocket[i], Color(0, 0, 0, 0), 0, 2), Vector2(0, 16), Vector2(22, 6))
			refs.slots.append(s)
	refs.pocket_lbl = lbl(pk, "%d/%d" % [pocket.size(), POCKET_MAX], 15, WHITE, cs(), Vector2(326, 11))


func c_1() -> void:
	var scr := tablet(sb(Color("15171b")))
	refs.money = lbl(scr, eur(money) + " €", 34, WHITE, cl(), Vector2(28, 16))
	thin_bar(scr, Vector2(28, 76), "Retrobottega 3", EXPAND, true)
	thin_bar(scr, Vector2(380, 76), "Villa", VILLA, false)
	var ex := panel(scr, sb(YEL, Color(0, 0, 0, 0), 0, 18), Vector2(570, 22), Vector2(130, 36))
	lbl(ex, "Espandi", 16, Color("15171b"), cs(), Vector2(0, 6), 130, HORIZONTAL_ALIGNMENT_CENTER)
	drawer(scr, Vector2(0, 124), Vector2(728, 1), func(c: Control): c.draw_line(Vector2(28, 0), Vector2(700, 0), EDGE, 1))
	refs.rows = []
	for i in upg.size():
		var u: Array = upg[i]
		var row := Control.new()
		row.position = Vector2(28, 140 + i * 78)
		row.size = Vector2(672, 66)
		scr.add_child(row)
		refs.rows.append(row)
		lbl(row, u[0], 20, WHITE, cr(), Vector2(0, 0))
		lbl(row, u[1], 14, MUTED, cr(), Vector2(0, 32))
		for k in u[3]:
			panel(row, sb(YEL if k < u[2] else Color(1, 1, 1, 0.15), Color(0, 0, 0, 0), 0, 2), Vector2(312 + k * 26, 20), Vector2(20, 5))
		var maxed: bool = u[2] >= u[3]
		lbl(row, "—" if maxed else ("%s €" % eur(u[4])), 17, WHITE if u[5] else MUTED, cs(), Vector2(472, 6), 200, HORIZONTAL_ALIGNMENT_RIGHT)
		lbl(row, "Al massimo" if maxed else ("Compra" if u[5] else "Ti mancano soldi"), 12, YEL if u[5] else MUTED, cr(), Vector2(472, 34), 200, HORIZONTAL_ALIGNMENT_RIGHT)
		drawer(row, Vector2(0, 68), Vector2(672, 1), func(c: Control): c.draw_line(Vector2(0, 0), Vector2(672, 0), Color(1, 1, 1, 0.06), 1))


func thin_bar(p: Control, pos: Vector2, title: String, v: float, accent: bool) -> void:
	lbl(p, title, 13, MUTED, cr(), pos)
	lbl(p, pct(v), 13, WHITE, cs(), pos + Vector2(0, 0), 300, HORIZONTAL_ALIGNMENT_RIGHT)
	panel(p, sb(Color(1, 1, 1, 0.12), Color(0, 0, 0, 0), 0, 2), pos + Vector2(0, 24), Vector2(300, 4))
	panel(p, sb(YEL if accent else WHITE, Color(0, 0, 0, 0), 0, 2), pos + Vector2(0, 24), Vector2(maxf(300 * v, 4), 4))


func c_2() -> void:
	lbl(root, "Giorno %d" % DAY, 18, MUTED, cr(), Vector2(0, 70), 1280, HORIZONTAL_ALIGNMENT_CENTER)
	var tot := lbl(root, "", 96, WHITE, cl(), Vector2(0, 100), 1280, HORIZONTAL_ALIGNMENT_CENTER)
	count(tot, TOTAL, 2.2, 0.2, true, Tween.TRANS_CUBIC)
	lbl(root, "guadagnati oggi", 16, MUTED, cr(), Vector2(0, 236), 1280, HORIZONTAL_ALIGNMENT_CENTER)
	glass(root, Vector2(360, 290), Vector2(560, 320))
	var t := 1.0
	for i in REPORT.size():
		var r: Array = REPORT[i]
		var row := Control.new()
		row.position = Vector2(390, 300 + i * 50)
		row.size = Vector2(500, 44)
		root.add_child(row)
		drawer(row, Vector2(0, 43), Vector2(500, 1), func(c: Control): c.draw_line(Vector2.ZERO, Vector2(500, 0), EDGE, 1))
		lbl(row, r[0], 17, MUTED, cr(), Vector2(0, 8))
		var v := lbl(row, "", 17, WHITE, cs(), Vector2(0, 8), 500, HORIZONTAL_ALIGNMENT_RIGHT)
		if r[1] is int:
			v.text = (eur(r[1]) + " €") if r[2] else eur(r[1])
		else:
			v.text = r[1]
		if r[3]:
			var chip := panel(row, sb(Color(0, 0, 0, 0), YEL, 1, 10), Vector2(250, 10), Vector2(66, 22))
			lbl(chip, "Record", 12, YEL, cs(), Vector2(0, 2), 66, HORIZONTAL_ALIGNMENT_CENTER)
		appear(row, t, Vector2(0, 8), 0.35)
		t += 0.12
	ckey(root, Vector2(560, 650), "␣")
	lbl(root, "Continua con la sera", 15, MUTED, cr(), Vector2(594, 651))


func c_3() -> void:
	panel(root, sb(Color("101216")), Vector2.ZERO, Vector2(1280, 720))
	panel(root, sb(Color(1, 1, 1, 0.02)), Vector2(640, 0), Vector2(640, 720))
	lbl(root, "Steal&Sleeve", 56, WHITE, cl(), Vector2(90, 120))
	lbl(root, "ruba, spacchetta, diventa ricco", 16, MUTED, cr(), Vector2(94, 200))
	var items := ["Continua", "Nuova partita", "Impostazioni", "Esci"]
	for i in items.size():
		lbl(root, items[i], 24, WHITE if i == 0 else MUTED, cr() if i else cs(), Vector2(110, 300 + i * 56))
	panel(root, sb(YEL), Vector2(90, 306), Vector2(4, 26))
	lbl(root, "Partite", 14, MUTED, cs(), Vector2(720, 160))
	for i in 3:
		var s: Array = SLOTS[i]
		var g := glass(root, Vector2(720, 190 + i * 120), Vector2(460, 104))
		if i == 0:
			g.add_theme_stylebox_override("panel", sb(GLASS, YEL, 1, 10))
		if s.is_empty():
			lbl(g, "Partita %d — vuota" % (i + 1), 18, MUTED, cr(), Vector2(22, 38))
		else:
			lbl(g, "Partita %d · %s, giorno %d" % [i + 1, s[0], s[1]], 18, WHITE, cs(), Vector2(22, 16))
			lbl(g, "%s €   ·   Villa %s   ·   %s" % [eur(s[2]), pct(s[3]), s[4]], 15, MUTED, cr(), Vector2(22, 56))


# ------------------------------------------------------------ screenshot

func shots() -> void:
	bar.visible = false
	for v in 3:
		for s in 4:
			variant = v
			screen = s
			build()
			await get_tree().create_timer(6.5 if s == 2 else 2.5).timeout
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("res://screenshots/%s%d_%s.png" % [["a", "b", "c"][v], s + 1, ["hud", "tablet", "resoconto", "menu"][s]])
			if s < 2 and "ev" in OS.get_cmdline_user_args():
				if s == 0:
					ev_steal()
					ev_warn()
					ev_money(350)
				else:
					ev_buy()
				await get_tree().create_timer(0.15).timeout
				await RenderingServer.frame_post_draw
				get_viewport().get_texture().get_image().save_png("C:/Users/domea/AppData/Local/Temp/claude/s/157662950098/scratchpad/ev_%d%d.png" % [v, s])
				money = MONEY0
				pocket = POCKET0.duplicate()
				warn = WARN0
				upg = UPG0.duplicate(true)
	get_tree().quit()
