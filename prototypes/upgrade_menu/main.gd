extends Node3D
## PROTOTIPO USA E GETTA - ticket "Come appaiono il menu dei potenziamenti e il catalogo della Ferramenta".
## Tre menu molto diversi sugli stessi dati e le stesse regole (← →). F passa dai potenziamenti alla Ferramenta.
## A = schede a tutto schermo, B = parete a colonne (un livello del retrobottega per colonna), C = tablet, lista per prezzo.

const D := preload("res://data.gd")
const VARIANTS := [["A", "Schede"], ["B", "Parete a colonne"], ["C", "Tablet, per prezzo"]]
const INK := Color("1d1f22")
const YEL := Color("ffdd33")
const GREEN := Color("2f7d4f")

var ups: Array = []
var by := {}
var got := {} # id -> passi comprati
var fresh := {} # id -> true: novità non ancora viste
var mown := [] # macchinari posseduti
var shops := [1, 1]
var level := 1
var money := 60
var variant := 0
var shop_mode := false # false potenziamenti, true Ferramenta
var open := true
var tab := 0
var filt := -1
var show_done := false
var show_shops := false
var day := false # di giorno il tablet si consulta soltanto
var col_open := {} # B: colonne riaperte a mano

var sw: Label
var help_box: Control
var toast: Label
var rootA: Control
var rootB: Control
var rootC: Control
var headA: VBoxContainer
var tabsA: HBoxContainer
var bodyA: VBoxContainer
var headB: VBoxContainer
var bodyB: HBoxContainer
var scB: ScrollContainer
var headC: VBoxContainer
var bodyC: VBoxContainer


func _ready() -> void:
	ups = D.make()
	for u in ups:
		by[u.id] = u
	world()
	ui()
	jump(3)
	set_variant(0)
	if "shot" in OS.get_cmdline_user_args():
		shots()


# ------------------------------------------------------------ regole (uguali per tutte)

func n_of(u: Dictionary) -> int:
	return got.get(u.id, 0)


func is_shops(u: Dictionary) -> bool:
	return u.id == "shops"


func is_cons(u: Dictionary) -> bool:
	return u.id in D.CONSUMABLE


## "buy" comprabile, "cap" per ora al massimo, "done" finito per sempre, "next" arriva col prossimo
## retrobottega, "hidden" non si vede, "req" manca l'oggetto da potenziare
func state(u: Dictionary) -> String:
	if is_shops(u):
		if level < 2:
			return "next"
		if shops.any(func(s): return s < level):
			return "buy"
		return "done" if level == 6 and shops.size() == 20 else "cap"
	var n := 0 if is_cons(u) else n_of(u)
	if n >= u.steps.size():
		return "done"
	var lv: int = u.steps[n][0]
	if lv <= level:
		return "req" if u.req != "" and got.get(u.req, 0) == 0 else "buy"
	if n > 0:
		return "cap"
	return "next" if lv == level + 1 else "hidden"


func price(u: Dictionary) -> int:
	if is_shops(u):
		var best := 1 << 60
		for i in shops.size():
			if shops[i] < level:
				best = mini(best, up_price(i))
		return best
	if is_cons(u):
		return u.steps[0][1]
	return u.steps[mini(n_of(u), u.steps.size() - 1)][1]


func up_price(i: int) -> int:
	var t: int = shops[i] + 1
	return D.shop_price(t, shops.filter(func(s): return s >= t).size())


func gives(u: Dictionary) -> String:
	if is_shops(u):
		return "scegli quale"
	if is_cons(u):
		return "ne hai %d" % n_of(u)
	return u.steps[mini(n_of(u), u.steps.size() - 1)][2]


func full(u: Dictionary) -> String:
	if u.req == "" or u.id == "vel":
		return u.n
	var o: String = {"asp": "Aspiratore", "gra": "Granata", "ladro": "Banda"}[u.req]
	return "%s: %s" % [o, u.n.to_lower()]


func next_gain(u: Dictionary) -> Array:
	if is_shops(u) or is_cons(u):
		return []
	return u.steps.filter(func(s): return s[0] == level + 1)


## mai vista prima: non un livello in più di una cosa già in lista
func first_seen(u: Dictionary) -> bool:
	return level == 2 if is_shops(u) else u.steps[0][0] == level


func right_text(u: Dictionary) -> String:
	match state(u):
		"done": return "Al massimo"
		"cap": return "Continua col retrobottega %d" % (level + 1) if is_shops(u) or next_gain(u).size() else "Al massimo per ora"
		"req": return "Prima serve: %s" % by[u.req].n
	return gives(u)


func pay(p: int, what: String) -> bool:
	if day:
		say("Di giorno si guarda soltanto: compri stasera")
		return false
	if money < p:
		say("Ti mancano %s" % D.euro(p - money))
		return false
	money -= p
	say("%s  −%s" % [what, D.euro(p)])
	refresh.call_deferred()
	return true


func buy(u: Dictionary) -> void:
	if is_shops(u):
		show_shops = not show_shops
		refresh.call_deferred()
	elif state(u) == "buy" and pay(price(u), full(u)):
		got[u.id] = n_of(u) + 1
		fresh.erase(u.id)
		if u.id == "nuovo":
			shops.append(1)


func buy_shop(i: int) -> void:
	if shops[i] < level and pay(up_price(i), "Negozio %d al livello %d" % [i + 1, shops[i] + 1]):
		shops[i] += 1
		fresh.erase("shops")


func buy_mach(i: int, q: int) -> void:
	if pay(D.MACH[i][4] * q, "%d× %s" % [q, D.MACH[i][0]]):
		mown[i] += q
		fresh.erase("m%d" % i)


func expand() -> void:
	if level < 6 and pay(D.EXPAND[level + 1], "Retrobottega allargato: %s!" % D.LEVELS[level + 1]):
		level += 1
		mark_new()


func mark_new() -> void:
	fresh.clear()
	for u in ups:
		if state(u) == "buy" and (is_shops(u) or u.steps.any(func(s): return s[0] == level)):
			fresh[u.id] = true
	for i in D.MACH.size():
		if D.MACH[i][3] == level:
			fresh["m%d" % i] = true
	col_open.clear()
	center_b.call_deferred()


## salta al momento in cui hai appena comprato il retrobottega l, con i gruppi prima quasi finiti
func jump(l: int) -> void:
	level = l
	got.clear()
	show_shops = false
	show_done = false
	for u in ups:
		if not is_cons(u) and not is_shops(u):
			got[u.id] = u.steps.filter(func(s): return s[0] < l).size()
	for id in ["radar", "silenziose", "hacker", "dup_q", "contatti"]: # qualcosa lasciato indietro
		if got.get(id, 0) > 0:
			got[id] -= 1
	shops = []
	for i in D.SHOPS_MAX[maxi(1, l - 1)]:
		shops.append(maxi(1, l - 1 - (1 if i > 3 else 0)))
	mown = []
	for m in D.MACH:
		mown.append(0 if m[3] >= l else (20 if m[1] == 0 else 1))
	money = [0, 60, 140, 900, 9000, 70000, 2600000][l]
	mark_new()
	refresh()


func buy_all() -> void:
	for pass_n in 2: # due giri: prima gli oggetti, poi ciò che li potenzia
		for u in ups:
			if is_shops(u) or is_cons(u):
				continue
			while state(u) == "buy":
				got[u.id] = n_of(u) + 1
				if u.id == "nuovo":
					shops.append(1)
	for i in shops.size():
		shops[i] = level
	fresh.clear()
	say("Tutto comprato fino al livello %d" % level)
	refresh()


# ------------------------------------------------------------ mondo e comandi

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
	add_child(sun)
	for b in [[Vector3(16, 0.2, 14), Vector3(0, -0.1, 0), "8b8780"], [Vector3(16, 4, 0.3), Vector3(0, 2, -5), "b9ad9a"], [Vector3(0.3, 4, 14), Vector3(-6, 2, 0), "b0a48f"],
		[Vector3(3, 0.9, 1.4), Vector3(-3.6, 0.45, -3.9), "7a5a3a"], [Vector3(2.8, 2, 1.3), Vector3(0.2, 1, -4), "6b6f78"], [Vector3(1.4, 1.2, 1.4), Vector3(3, 0.6, -4), "9c8a5a"],
		[Vector3(2.8, 1.1, 2.8), Vector3(-2.6, 0.55, -0.6), "b86f2e"], [Vector3(6, 0.35, 1.3), Vector3(2, 0.17, -0.9), "5f6670"], [Vector3(1.6, 1.1, 2), Vector3(5.6, 0.55, -0.9), "8152ad"]]:
		var mi := MeshInstance3D.new()
		var m := BoxMesh.new()
		m.size = b[0]
		mi.mesh = m
		var mt := StandardMaterial3D.new()
		mt.albedo_color = Color(b[2])
		mt.roughness = 0.85
		mi.material_override = mt
		mi.position = b[1]
		add_child(mi)
	var cam := Camera3D.new()
	cam.position = Vector3(1.4, 2.2, 5)
	cam.rotation = Vector3(-0.28, 0, 0)
	cam.fov = 75
	add_child(cam)


func _input(ev: InputEvent) -> void:
	if not (ev is InputEventKey and ev.pressed and not ev.echo):
		return
	var k: int = ev.physical_keycode
	match k:
		KEY_LEFT: set_variant(variant - 1)
		KEY_RIGHT: set_variant(variant + 1)
		KEY_F:
			shop_mode = not shop_mode
			refresh()
			center_b()
		KEY_TAB, KEY_ESCAPE:
			open = not open
			if not open and variant == 2:
				fresh.clear()
			refresh()
		KEY_G:
			money = maxi(money * 2, D.EXPAND[mini(level + 1, 6)])
			refresh()
		KEY_T: buy_all()
		KEY_N:
			day = not day
			refresh()
		KEY_H: help_box.visible = not help_box.visible
		_:
			if k >= KEY_1 and k <= KEY_6:
				jump(k - KEY_0)
	get_viewport().set_input_as_handled()


func set_variant(v: int) -> void:
	variant = posmod(v, 3)
	open = true
	sw.text = "%s · %s" % VARIANTS[variant]
	refresh()
	center_b.call_deferred()


# ------------------------------------------------------------ pezzi d'interfaccia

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
	p.mouse_filter = Control.MOUSE_FILTER_PASS
	return p


func lbl(t: String, s := 14, c := Color.WHITE, grow := false, wrap := false) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", s)
	l.add_theme_color_override("font_color", c)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if grow:
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	elif grow:
		l.clip_text = true
		l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	return l


func btn(t: String, f: Callable, c: Color, fc := Color.WHITE, s := 13) -> Button:
	var b := Button.new()
	b.text = t
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.add_theme_font_size_override("font_size", s)
	for st in ["normal", "pressed", "hover", "disabled", "hover_pressed"]:
		var x := sb(c.lightened(0.18) if st == "hover" else c, 6, 5)
		x.content_margin_left = 10
		x.content_margin_right = 10
		b.add_theme_stylebox_override(st, x)
	for st in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_disabled_color"]:
		b.add_theme_color_override(st, fc)
	b.pressed.connect(f)
	return b


func hb(sep := 8) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", sep)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return h


func vb(sep := 6) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return v


func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()


func tag(t := "NUOVO") -> PanelContainer:
	var p := panel(YEL, 5, 3)
	p.add_child(lbl(t, 10, Color.BLACK))
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return p


func strip(c: Color, w: int, h: int) -> ColorRect:
	var r := ColorRect.new()
	r.color = c
	r.custom_minimum_size = Vector2(w, h)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return r


func bar(v: float, c: Color, h := 12) -> Control:
	var b := ProgressBar.new()
	b.show_percentage = false
	b.max_value = 1.0
	b.step = 0.0001
	b.value = clampf(v, 0, 1)
	b.custom_minimum_size = Vector2(0, h)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.add_theme_font_size_override("font_size", 1)
	b.add_theme_stylebox_override("background", sb(Color(0.5, 0.5, 0.5, 0.35), h / 2, 0))
	b.add_theme_stylebox_override("fill", sb(c, h / 2, 0))
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return b


func pbtn(p: int, f: Callable, s := 13, pre := "") -> Button:
	var ok := money >= p
	if day:
		return btn(pre + D.euro(p), f, Color(0.5, 0.5, 0.5, 0.18), INK if variant == 2 else Color.WHITE, s)
	return btn(pre + D.euro(p), f, GREEN if ok else Color("6d7178"), Color.WHITE if ok else Color("ffffffa0"), s)


## i pallini dei livelli: gialli comprati, grigi comprabili, spenti col prossimo retrobottega. Niente oltre.
func pips(u: Dictionary, dark: bool) -> Control:
	var vis: int = u.steps.filter(func(s): return s[0] <= level + 1).size()
	var n := n_of(u)
	if vis > 8:
		return lbl("%d di %d" % [n, u.steps.filter(func(s): return s[0] <= level).size()], 12, Color("ffffffb0") if dark else Color("5a5d58"))
	var h := hb(3)
	for i in vis:
		var c := YEL.darkened(0.0 if dark else 0.15)
		if i >= n:
			c = Color(0.5, 0.5, 0.5, 0.75 if u.steps[i][0] <= level else 0.25)
		h.add_child(strip(c, 14, 8))
	return h


## passandoci sopra il mouse la novità è vista
func see(c: Control, id: String, t: Control) -> void:
	c.mouse_entered.connect(func():
		fresh.erase(id)
		if is_instance_valid(t):
			t.modulate.a = 0.35)


## le due barre sempre in cima
func goals(into: VBoxContainer, dark: bool, narrow := false) -> void:
	clear(into)
	var fc := Color.WHITE if dark else INK
	var h := hb(14)
	into.add_child(h)
	h.add_child(lbl("Ferramenta Industriale" if shop_mode else "Potenziamenti", 18 if narrow else 22, fc, true))
	h.add_child(lbl(D.euro(money), 18 if narrow else 22, YEL if dark else GREEN))
	var row: BoxContainer = VBoxContainer.new() if narrow else HBoxContainer.new()
	row.add_theme_constant_override("separation", 6 if narrow else 24)
	into.add_child(row)
	var g := hb(10)
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(g)
	if level < 6:
		var p: int = D.EXPAND[level + 1]
		g.add_child(lbl("Retrobottega %d" % (level + 1) if narrow else "Retrobottega %d · %s" % [level + 1, D.LEVELS[level + 1]], 14, fc))
		g.add_child(bar(float(money) / p, YEL.darkened(0.1), 14))
		g.add_child(pbtn(p, expand, 14, "Espandi  "))
	else:
		g.add_child(lbl("Retrobottega 6 · Capannone", 14, fc))
	var vv := hb(10)
	vv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(vv)
	vv.add_child(lbl("Villa", 14, fc))
	vv.add_child(bar(float(money) / D.VILLA, Color("e0719a"), 8 if narrow else 14))
	vv.add_child(lbl("%s%% di 60 M €" % ("%.1f" % (100.0 * money / D.VILLA)).replace(".", ","), 13, fc))


## la strada: un bottone per negozio
func shop_tiles(dark: bool, w := 112) -> HFlowContainer:
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", 6)
	f.add_theme_constant_override("v_separation", 6)
	f.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for i in shops.size():
		var can: bool = shops[i] < level
		var ok: bool = can and money >= up_price(i)
		var t := "N. %d · liv. %d\n%s" % [i + 1, shops[i], "→ %d  %s" % [shops[i] + 1, D.euro(up_price(i))] if can else "al massimo"]
		var c := GREEN if ok else Color("6d7178")
		var fc := Color.WHITE
		if not can:
			c = Color("33363b") if dark else Color("c9cdc4")
			fc = Color("ffffff80") if dark else Color("7a7d78")
		var b := btn(t, buy_shop.bind(i), c, fc, 12)
		b.custom_minimum_size = Vector2(w, 44)
		f.add_child(b)
	return f


func mach_btns(b: Control, i: int, s: int) -> void:
	var m: Array = D.MACH[i]
	if m[1] == 0:
		b.add_child(pbtn(m[4] * 10, buy_mach.bind(i, 10), s, "×10  "))
	b.add_child(pbtn(m[4], buy_mach.bind(i, 1), s, "×1  " if m[1] == 0 else ""))


func scroll(into: Control, horiz := false) -> ScrollContainer:
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if horiz:
		sc.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	else:
		sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	into.add_child(sc)
	return sc


func ui() -> void:
	var cl := CanvasLayer.new()
	add_child(cl)
	# A: tutto schermo
	rootA = panel(Color(0.09, 0.10, 0.13, 0.96), 0, 22)
	rootA.size = Vector2(1280, 660)
	cl.add_child(rootA)
	var va := vb(12)
	rootA.add_child(va)
	headA = vb(8)
	va.add_child(headA)
	tabsA = hb(6)
	va.add_child(tabsA)
	bodyA = vb(12)
	scroll(va).add_child(bodyA)
	# B: parete a colonne
	rootB = panel(Color("3b2f25"), 0, 18)
	rootB.size = Vector2(1280, 660)
	cl.add_child(rootB)
	var v2 := vb(12)
	rootB.add_child(v2)
	headB = vb(8)
	v2.add_child(headB)
	scB = scroll(v2, true)
	bodyB = hb(10)
	bodyB.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scB.add_child(bodyB)
	# C: tablet
	rootC = panel(Color("202226"), 26, 14, Color("0c0d0f"), 4)
	rootC.position = Vector2(740, 12)
	rootC.size = Vector2(520, 648)
	cl.add_child(rootC)
	var scr := panel(Color("eef0ea"), 10, 12)
	rootC.add_child(scr)
	var vc := vb(8)
	scr.add_child(vc)
	headC = vb(6)
	vc.add_child(headC)
	bodyC = vb(4)
	scroll(vc).add_child(bodyC)
	# fuori dal design: selettore, aiuto, messaggi
	toast = lbl("", 17, YEL)
	toast.add_theme_constant_override("outline_size", 8)
	toast.add_theme_color_override("font_outline_color", Color.BLACK)
	toast.position = Vector2(880, 680)
	cl.add_child(toast)
	var sp := panel(YEL, 18, 6)
	sp.position = Vector2(12, 672)
	var h := hb()
	sp.add_child(h)
	h.add_child(btn("◀", func(): set_variant(variant - 1), Color("e0b800"), Color.BLACK))
	sw = lbl("", 15, Color.BLACK)
	sw.custom_minimum_size = Vector2(180, 0)
	sw.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	h.add_child(sw)
	h.add_child(btn("▶", func(): set_variant(variant + 1), Color("e0b800"), Color.BLACK))
	cl.add_child(sp)
	help_box = lbl("← → variante  ·  F potenziamenti / Ferramenta  ·  Tab apri e chiudi\nProva: 1–6 salta al retrobottega  ·  G più soldi  ·  T compra tutto  ·  N giorno/sera  ·  H nasconde", 12, Color("dddddd"))
	help_box.position = Vector2(320, 676)
	cl.add_child(help_box)


func refresh() -> void:
	rootA.visible = open and variant == 0
	rootB.visible = open and variant == 1
	rootC.visible = open and variant == 2
	if open:
		[draw_a, draw_b, draw_c][variant].call()


# ------------------------------------------------------------ A · schede a tutto schermo

func grid3() -> GridContainer:
	var g := GridContainer.new()
	g.columns = 3
	g.add_theme_constant_override("h_separation", 10)
	g.add_theme_constant_override("v_separation", 10)
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return g


func draw_a() -> void:
	goals(headA, true)
	clear(tabsA)
	clear(bodyA)
	tabsA.visible = not shop_mode
	if shop_mode:
		for c in D.MCATS.size():
			bodyA.add_child(lbl(D.MCATS[c], 15, Color("ffffffb0")))
			var mg := grid3()
			bodyA.add_child(mg)
			for i in D.MACH.size():
				if D.MACH[i][1] == c and D.MACH[i][3] <= level + 1:
					mg.add_child(mach_card(i))
		return
	for t in D.TABS.size():
		var c: int = ups.filter(func(u): return u.tab == t and fresh.has(u.id)).size()
		var b := btn(D.TABS[t] + ("  · %d nuovi" % c if c else ""), func():
			tab = t
			show_done = false
			refresh.call_deferred(), D.COL[t] if t == tab else Color("2a2e36"), YEL if c else Color.WHITE, 15)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tabsA.add_child(b)
	if tab == 2 and level >= 2:
		var p := panel(Color("2f343d"), 10, 12)
		var v := vb(8)
		p.add_child(v)
		v.add_child(lbl("La tua strada: scegli quale negozio potenziare (al massimo livello %d)" % level, 14))
		v.add_child(shop_tiles(true, 136))
		bodyA.add_child(p)
	var g := grid3()
	bodyA.add_child(g)
	var done := []
	var next := []
	for u in ups:
		if u.tab != tab or is_shops(u):
			continue
		var st := state(u)
		if st == "next":
			next.append(full(u))
		elif next_gain(u).size():
			next.append("%s (%s)" % [full(u), next_gain(u)[0][2]])
		if u.req != "" and u.id != "vel":
			continue # sta dentro la scheda del suo oggetto
		var kids: Array = ups.filter(func(k): return k.req == u.id and k.id != "vel")
		if st in ["done", "cap"] and not kids.any(func(k): return state(k) == "buy"):
			done.append([u, kids])
		elif not st in ["hidden", "next"]:
			g.add_child(up_card(u, kids))
	if level < 6 and next.size():
		var p := panel(Color("1a1c21"), 10, 12, Color("ffffff30"), 1)
		var v := vb(4)
		p.add_child(v)
		v.add_child(lbl("Bloccato: arriva col retrobottega %d · %s" % [level + 1, D.LEVELS[level + 1]], 14, YEL))
		v.add_child(lbl("   ·   ".join(next), 13, Color("ffffff90"), true, true))
		bodyA.add_child(p)
	if done.size():
		var h := hb(10)
		bodyA.add_child(h)
		h.add_child(btn(("▼" if show_done else "▶") + "  Al massimo (%d)" % done.size(), func():
			show_done = not show_done
			refresh.call_deferred(), Color("2a2e36"), Color("ffffffb0"), 14))
		if show_done:
			var gg := grid3()
			bodyA.add_child(gg)
			for d in done:
				gg.add_child(up_card(d[0], d[1]))


func up_card(u: Dictionary, kids: Array) -> Control:
	var s := state(u)
	var off: bool = s in ["done", "cap"] and not kids.any(func(k): return state(k) == "buy")
	var p := panel(Color("23262d") if off else Color("2f343d"), 10, 12, Color.TRANSPARENT if off else D.COL[u.tab], 2)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.custom_minimum_size = Vector2(390, 0)
	var v := vb(5)
	p.add_child(v)
	var h := hb()
	v.add_child(h)
	h.add_child(lbl(u.n, 16, Color("ffffff90") if off else Color.WHITE, true))
	if fresh.has(u.id):
		var t := tag()
		h.add_child(t)
		see(p, u.id, t)
	if not is_cons(u) and u.steps.size() > 1:
		h.add_child(pips(u, true))
	v.add_child(lbl(u.eff, 12, Color("ffffffa0"), true))
	if s != "done" or kids.is_empty():
		var b := hb()
		v.add_child(b)
		b.add_child(lbl(right_text(u), 14, Color.WHITE if s == "buy" else Color("ffffff90"), true))
		if s == "buy":
			b.add_child(pbtn(price(u), buy.bind(u)))
	if n_of(u) > 0:
		for k in kids:
			var ks := state(k)
			if ks in ["hidden", "next"]:
				continue
			var kh := hb()
			v.add_child(kh)
			kh.add_child(lbl(k.n, 13, Color("ffffffd0"), true))
			if fresh.has(k.id):
				var kt := tag()
				kh.add_child(kt)
				see(p, k.id, kt)
			kh.add_child(lbl(gives(k) if ks == "buy" else "max" if ks == "done" else "max per ora", 12, Color("ffffffa0")))
			if ks == "buy":
				kh.add_child(pbtn(price(k), buy.bind(k), 12))
	return p


func mach_card(i: int) -> Control:
	var m: Array = D.MACH[i]
	var locked: bool = m[3] > level
	var p := panel(Color("1a1c21") if locked else Color("2f343d"), 10, 12, Color("ffffff25") if locked else D.MCOL[m[1]], 2)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.custom_minimum_size = Vector2(390, 0)
	var v := vb(5)
	p.add_child(v)
	var h := hb()
	v.add_child(h)
	h.add_child(lbl(m[0], 16, Color("ffffff80") if locked else Color.WHITE, true))
	if fresh.has("m%d" % i):
		var t := tag()
		h.add_child(t)
		see(p, "m%d" % i, t)
	h.add_child(lbl(m[2], 13, Color("ffffffa0")))
	var b := hb()
	v.add_child(b)
	if locked:
		b.add_child(lbl("Bloccato: retrobottega %d" % m[3], 13, YEL, true))
		b.add_child(lbl(D.euro(m[4]), 13, Color("ffffff80")))
	else:
		b.add_child(lbl("%s · ne hai %d" % [m[5], mown[i]], 13, Color("ffffffa0"), true))
		mach_btns(b, i, 13)
	return p


# ------------------------------------------------------------ B · parete: una colonna per livello del retrobottega

func draw_b() -> void:
	goals(headB, true)
	clear(bodyB)
	for lv in range(2 if shop_mode else 1, mini(level + 1, 6) + 1):
		column(lv)


func column(lv: int) -> void:
	var locked := lv > level
	var items := []
	var tot := 0
	var have := 0
	if not shop_mode:
		for u in ups:
			if is_shops(u):
				if lv >= 2:
					items.append(u)
					tot += 1
					have += 0 if shops.any(func(s): return s < lv) else 1
				continue
			var idx := []
			for i in u.steps.size():
				if u.steps[i][0] == lv:
					idx.append(i)
			if idx.size():
				items.append(u)
				if not is_cons(u):
					tot += idx.size()
					have += clampi(n_of(u) - idx[0], 0, idx.size())
	if tot > 0 and have >= tot and not locked and not col_open.get(lv, false):
		var bb := btn("%d\n\n✓\n\n%d di %d" % [lv, have, tot], func():
			col_open[lv] = true
			refresh.call_deferred(), Color("57705a"), Color.WHITE, 14)
		bb.custom_minimum_size = Vector2(76, 0)
		bb.size_flags_vertical = Control.SIZE_EXPAND_FILL
		bodyB.add_child(bb)
		return
	var cur := lv == level
	var p := panel(Color("4a4038") if locked else Color("f1e9d8"), 6, 10, YEL if cur else Color.TRANSPARENT, 4 if cur else 0)
	p.custom_minimum_size = Vector2(390, 0)
	p.size_flags_vertical = Control.SIZE_EXPAND_FILL
	bodyB.add_child(p)
	var v := vb(6)
	p.add_child(v)
	var fc := Color("ffffff90") if locked else INK
	var h := hb()
	v.add_child(h)
	h.add_child(lbl("%d · %s" % [lv, D.LEVELS[lv]], 18, fc, true))
	if locked:
		h.add_child(lbl("bloccato", 14, YEL))
	elif not shop_mode:
		h.add_child(lbl("%d di %d" % [have, tot], 14, Color("6a5f4c")))
		v.add_child(bar(float(have) / maxi(tot, 1), GREEN, 6))
	var list := vb(3)
	scroll(v).add_child(list)
	if shop_mode:
		for i in D.MACH.size():
			var m: Array = D.MACH[i]
			if m[3] != lv:
				continue
			var r := hb()
			list.add_child(r)
			r.add_child(strip(Color("6b6158") if locked else D.MCOL[m[1]], 8, 34))
			var vv := vb(-3)
			r.add_child(vv)
			vv.add_child(lbl(m[0], 13, fc, true))
			vv.add_child(lbl("%s · %s" % [m[2], m[5] if locked else "ne hai %d" % mown[i]], 11, Color(fc, 0.6), true))
			if fresh.has("m%d" % i):
				r.add_child(tag())
			if not locked:
				mach_btns(r, i, 12)
		return
	for a in 3:
		var here: Array = items.filter(func(u): return D.AREA[u.tab] == a)
		if here.size():
			list.add_child(lbl(D.AREAS[a].to_upper(), 11, Color(fc, 0.6)))
			for u in here:
				b_row(list, u, lv, locked, fc)


func b_row(list: Control, u: Dictionary, lv: int, locked: bool, fc: Color) -> void:
	var r := hb(6)
	r.custom_minimum_size = Vector2(0, 28)
	r.add_child(strip(Color("6b6158") if locked else D.COL[u.tab], 6, 22))
	list.add_child(r)
	if is_shops(u):
		r.add_child(lbl("Negozi al livello %d" % lv, 13, fc, true))
		if locked:
			return
		var left: int = shops.filter(func(s): return s < lv).size()
		r.add_child(lbl("%d/%d" % [shops.size() - left, shops.size()], 12, Color(fc, 0.6)))
		var i: int = shops.find(lv - 1)
		if left == 0:
			r.add_child(lbl("✓", 15, GREEN))
		elif i >= 0:
			r.add_child(pbtn(up_price(i), buy_shop.bind(i), 12))
		else:
			r.add_child(lbl("prima il livello %d" % (lv - 1), 11, Color(fc, 0.6)))
		return
	var first := -1
	var cnt := 0
	for i in u.steps.size():
		if u.steps[i][0] == lv:
			cnt += 1
			if first < 0:
				first = i
	var n := n_of(u)
	var here := 0 if is_cons(u) else clampi(n - first, 0, cnt)
	var done := here >= cnt
	var what: String = u.steps[mini(first + here, first + cnt - 1)][2]
	var name_l := lbl(full(u) + (" · " + what if what != "" else ""), 13, Color(fc, 0.45) if done else fc, true)
	r.add_child(name_l)
	r.tooltip_text = u.eff
	if locked:
		return
	if fresh.has(u.id) and lv == level:
		var t := tag()
		r.add_child(t)
	if cnt > 1 and not done:
		r.add_child(lbl("%d/%d" % [here, cnt], 12, Color(fc, 0.6)))
	if done:
		r.add_child(lbl("✓", 15, GREEN))
	elif not is_cons(u) and n < first:
		r.add_child(lbl("prima quello sotto", 11, Color(fc, 0.6)))
	elif state(u) == "req":
		r.add_child(lbl("prima l'oggetto", 11, Color(fc, 0.6)))
	else:
		r.add_child(pbtn(price(u), buy.bind(u), 12))


func center_b() -> void:
	if variant == 1:
		await get_tree().process_frame
		await get_tree().process_frame
		scB.scroll_horizontal = 100000


# ------------------------------------------------------------ C · tablet: una lista sola, dal meno caro

func draw_c() -> void:
	goals(headC, false, true)
	var tabs := hb(4)
	headC.add_child(tabs)
	for t in [["I miei pezzi", -1], ["Ferramenta", 1], ["Potenziamenti", 0]]:
		var on: bool = int(shop_mode) == t[1]
		var b := btn(t[0], func():
			if t[1] >= 0:
				shop_mode = t[1] == 1
				refresh.call_deferred(), INK if on else Color("c9cdc4"), Color.WHITE if on else INK, 14)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tabs.add_child(b)
	clear(bodyC)
	if day:
		section("Di giorno si guarda soltanto: si compra la sera", true)
	if shop_mode:
		for lv in range(2, mini(level + 1, 6) + 1):
			section("Livello %d · %s%s" % [lv, D.LEVELS[lv], "  ·  bloccato" if lv > level else ""], lv > level)
			for i in D.MACH.size():
				if D.MACH[i][3] == lv:
					c_mach(i, lv > level)
		return
	var chips := hb(4)
	headC.add_child(chips)
	for t in range(-1, 6):
		var b := btn("Tutti" if t < 0 else D.TABS[t], func():
			filt = t
			refresh.call_deferred(), (INK if t < 0 else D.COL[t]) if t == filt else Color("d7dad2"), Color.WHITE if t == filt else INK, 12)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		chips.add_child(b)
	var news := []
	var can := []
	var far := []
	var done := []
	var next := []
	for u in ups:
		if filt >= 0 and u.tab != filt:
			continue
		match state(u):
			"buy":
				if fresh.has(u.id) and first_seen(u): news.append(u)
				elif money >= price(u): can.append(u)
				else: far.append(u)
			"done", "cap": done.append(u)
			"next": next.append(full(u))
	for g in [["Mai viste prima · retrobottega %d" % level, news, YEL], ["Te li puoi permettere", can, INK], ["Ci stai arrivando", far, INK]]:
		if g[1].size():
			g[1].sort_custom(func(a, b): return price(a) < price(b))
			section("%s  (%d)" % [g[0], g[1].size()], false, g[2])
			for u in g[1]:
				c_row(u)
	if level < 6 and next.size():
		section("Arriva col retrobottega %d  ·  bloccato" % (level + 1), true)
		for t in next:
			var r := panel(Color("e2e4de"), 6, 6)
			r.add_child(lbl(t, 13, Color("9a9d98")))
			bodyC.add_child(r)
	if done.size():
		bodyC.add_child(btn(("▼" if show_done else "▶") + "  Al massimo (%d)" % done.size(), func():
			show_done = not show_done
			refresh.call_deferred(), Color("c9cdc4"), INK, 13))
		if show_done:
			for u in done:
				var r := panel(Color("e2e4de"), 6, 6)
				var h := hb()
				r.add_child(h)
				h.add_child(lbl(full(u), 13, Color("6a6d68"), true))
				h.add_child(lbl(right_text(u), 12, Color("8a8d88")))
				bodyC.add_child(r)


func section(t: String, locked: bool, c := INK) -> void:
	var p := panel(Color("8a8d88") if locked else c, 5, 5)
	p.add_child(lbl(t, 13, Color.BLACK if c == YEL else Color.WHITE))
	bodyC.add_child(p)


func c_row(u: Dictionary) -> void:
	var r := panel(Color.WHITE, 6, 6)
	var v := vb(3)
	r.add_child(v)
	var h := hb()
	v.add_child(h)
	h.add_child(strip(D.COL[u.tab], 8, 34))
	var t := vb(-3)
	h.add_child(t)
	t.add_child(lbl(full(u), 14, INK, true))
	var g := gives(u)
	t.add_child(lbl(u.eff + (" · " if u.eff != "" and g != "" else "") + g, 11, Color("6a6d68"), true))
	if fresh.has(u.id) and not first_seen(u):
		h.add_child(tag())
	if not is_shops(u) and not is_cons(u) and u.steps.size() > 1:
		h.add_child(pips(u, false))
	h.add_child(pbtn(price(u), buy.bind(u), 13, "da  " if is_shops(u) else ""))
	var pr := float(money) / price(u)
	if pr < 1.0:
		v.add_child(bar(pr, YEL.darkened(0.1), 4))
	if is_shops(u) and show_shops:
		v.add_child(shop_tiles(false, 108))
	bodyC.add_child(r)


func c_mach(i: int, locked: bool) -> void:
	var m: Array = D.MACH[i]
	var r := panel(Color("e2e4de") if locked else Color.WHITE, 6, 6)
	var h := hb()
	r.add_child(h)
	h.add_child(strip(Color("b0b3b8") if locked else D.MCOL[m[1]], 8, 30))
	var fc := Color("9a9d98") if locked else INK
	var t := vb(-3)
	h.add_child(t)
	t.add_child(lbl(m[0], 14, fc, true))
	t.add_child(lbl("%s · %s" % [m[2], m[5]] + ("" if locked else " · ne hai %d" % mown[i]), 11, Color("8a8d88"), true))
	if fresh.has("m%d" % i):
		h.add_child(tag())
	if locked:
		h.add_child(lbl(D.euro(m[4]), 13, fc))
	else:
		mach_btns(h, i, 12)
	bodyC.add_child(r)


func say(t: String) -> void:
	toast.text = t
	toast.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(1.6)
	tw.tween_property(toast, "modulate:a", 0.0, 0.5)


# ------------------------------------------------------------ screenshot automatici

func snap(n: String) -> void:
	for _f in 12:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png("res://screenshots/%s.png" % n)


func shots() -> void:
	for v in 3:
		var k: String = ["a", "b", "c"][v]
		shop_mode = false
		tab = 0
		jump(3)
		set_variant(v)
		await snap(k + "_liv3")
		jump(5)
		tab = 1
		refresh()
		await snap(k + "_liv5")
		if v == 0:
			tab = 2
			refresh()
			await snap("a_strada5")
		buy_all()
		await snap(k + "_liv5_finito")
		jump(4)
		shop_mode = true
		refresh()
		await snap(k + "_ferramenta4")
		if v == 2:
			shop_mode = false
			day = true
			refresh()
			var before := money
			buy(by.giacca)
			assert(money == before)
			await snap("c_giorno")
			day = false
	# prova d'acquisto: i conti devono tornare
	shop_mode = false
	jump(2)
	buy(by.sbustatore)
	assert(money == 90 and got.sbustatore == 1)
	buy_shop(0)
	assert(money == 30 and shops[0] == 2)
	buy_shop(0)
	assert(money == 30 and shops[0] == 2)
	money = 500
	expand()
	assert(level == 3 and money == 0 and fresh.has("asp"))
	print("acquisti ok")
	get_tree().quit()
