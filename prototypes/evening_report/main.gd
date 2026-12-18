extends Node3D
## PROTOTIPO USA E GETTA - ticket "Come appare e come scorre il resoconto serale" (#36).
## Tre modi di far scorrere lo stesso resoconto (← →), tutti nello stile Cartoleria già deciso:
## A = Scontrino unico, B = Foglio dopo foglio, C = Prima il totale, poi tutto insieme.
## D cambia giornata (ricca / normale), Spazio o clic avanza, R rifà, S rallenta, H nasconde la barra.

const VARIANTS := [["A", "Scontrino unico"], ["B", "Foglio dopo foglio"], ["C", "Prima il totale"]]

# ------------------------------------------------------------ dati finti, uguali per tutti
const DAYS := [
	{"name": "giornata ricca", "day": 23, "packs": 143, "packs_prev": 128, "boxes": 2,
		"vehicle": 3420, "customers": 612, "auction": 1850, "income_prev": 5100,
		"kicked": ["Edicola Rossi"], "gold": ["Il Portinaio Supremo", "Leggendaria", "Sbustatore 2"],
		"sets": ["Il Condominio"],
		"trend": [["Gatto del 3° piano", 28], ["Ascensore guasto", 19], ["Zerbino maledetto", -24]]},
	{"name": "giornata normale", "day": 24, "packs": 96, "packs_prev": 143, "boxes": 0,
		"vehicle": 2310, "customers": 405, "auction": 0, "income_prev": 5882,
		"kicked": [], "gold": [], "sets": [],
		"trend": [["Vicina col bigodino", 22], ["Gatto del 3° piano", -12], ["Cassetta postale", 15]]},
]

const PAPER := Color("f4ecd8")
const RECEIPT := Color("fbfaf5")
const INK := Color("2b2a33")
const RED := Color("c8402f")
const GREEN := Color("2f8a3c")
const NOTE := Color("ffe680")
const GOLD := Color("f2c94c")
const NEWS := Color("e4e1d8")

var variant := 0
var dset := 0
var fast := false
var phase := 0
var slow := false
var refs := {}
var fonts := {}
var layer: CanvasLayer
var root: Control
var holder: Node
var dim: ColorRect
var bar: PanelContainer
var bar_label: Label
var hint: Label
var space_held := 0.0


func d() -> Dictionary:
	return DAYS[dset]


func income() -> int:
	return d().vehicle + d().customers + d().auction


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
	restart()
	if "shot" in OS.get_cmdline_user_args():
		shots()


func _input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
		advance()
		return
	if not (ev is InputEventKey and ev.pressed and not ev.echo):
		return
	match ev.physical_keycode:
		KEY_LEFT:
			variant = posmod(variant - 1, 3)
			restart()
		KEY_RIGHT:
			variant = posmod(variant + 1, 3)
			restart()
		KEY_D:
			dset = 1 - dset
			restart()
		KEY_R:
			restart()
		KEY_S:
			slow = not slow
			Engine.time_scale = 0.25 if slow else 1.0
			bar_text()
		KEY_H:
			bar.visible = not bar.visible
		KEY_F:
			if variant == 2 and phase == 9:
				fast = true
				clear()
				c_spread()
		KEY_SPACE, KEY_ENTER, KEY_E:
			space_held = 0.0
			advance()


## Solo per B: tenere premuto Spazio salta tutti i fogli.
func _process(delta: float) -> void:
	if variant == 1 and phase == 0 and Input.is_physical_key_pressed(KEY_SPACE):
		space_held += delta / Engine.time_scale
		if space_held > 0.6:
			space_held = -100.0
			b_skip_all()


func bar_text() -> void:
	bar_label.text = "◀  %s · %s  ▶   %s (D)   |  Spazio/clic avanza · R rifà · S rallenta%s · H nasconde" % [VARIANTS[variant][0], VARIANTS[variant][1], d().name, " (ON)" if slow else ""]


func clear() -> void:
	for c in root.get_children():
		root.remove_child(c)
		c.queue_free()
	if holder:
		holder.queue_free()
	holder = Node.new()
	add_child(holder)
	refs.clear()


func restart() -> void:
	fast = false
	phase = 0
	clear()
	bar_text()
	dim.color = Color(0.05, 0.04, 0.03, 0.5)
	call("start_%s" % ["a", "b", "c"][variant])


func advance() -> void:
	call("advance_%s" % ["a", "b", "c"][variant])


## Fine del resoconto: sei nel negozio, di sera.
func sera(extra := "") -> void:
	phase = 9
	clear()
	var t := create_tween()
	t.tween_property(dim, "color:a", 0.0, 0.4)
	var p := paper(root, Vector2(440, 640), Vector2(400, 44), 1, PAPER, false)
	lbl(p, "Sera, giorno %d · [Tab] tablet · R rifà il resoconto" % d().day, 14, INK, ah(), Vector2(14, 10))
	if extra != "":
		var n := paper(root, Vector2(24, 20), Vector2(170, 64), -4, NOTE)
		lbl(n, extra, 15, INK, ah(), Vector2(12, 8))
		appear(n, 0.2, Vector2(0, -20), 0.3)


func set_hint(text: String) -> void:
	if not refs.has("hint"):
		var p := paper(root, Vector2(870, 650), Vector2(390, 46), -2, PAPER, false)
		refs.hint = lbl(p, "", 15, INK, ah(), Vector2(14, 11))
	refs.hint.text = text


# ============================================================ A · SCONTRINO UNICO
## Tutto su un solo scontrino che si stampa riga per riga; il totale chiude gli incassi.

func a_rows() -> Array:
	var r := []
	r.append(["head", "BOTTINO"])
	r.append(["row", "Bustine portate a casa", d().packs, false, d().packs > d().packs_prev])
	if d().boxes > 0:
		r.append(["row", "Box", d().boxes, false, false])
	r.append(["head", "INCASSI"])
	r.append(["row", "Veicolo", d().vehicle, true, false])
	r.append(["row", "Clienti", d().customers, true, false])
	if d().auction > 0:
		r.append(["row", "Asta illegale", d().auction, true, false])
	r.append(["sep"])
	r.append(["tot", "TOTALE", income(), true, income() > d().income_prev])
	if not d().kicked.is_empty():
		r.append(["head", "NOTIZIE"])
		for k in d().kicked:
			r.append(["row", "Cacciato da", k, false, false])
	if not d().gold.is_empty():
		r.append(["star", "BUSTINA D'ORO!", "%s · %s" % [d().gold[0], d().gold[1]]])
	for s in d().sets:
		r.append(["star", "SET COMPLETATO", s])
	r.append(["head", "IN TENDENZA"])
	for tr in d().trend:
		r.append(["row", tr[0], ("▲ +%d%%" if tr[1] > 0 else "▼ %d%%") % tr[1], false, false])
	return r


func start_a() -> void:
	var rows := a_rows()
	var h := 104
	for r in rows:
		h += 52 if r[0] == "star" else (44 if r[0] == "tot" else 27)
	h += 50
	var rc := panel(root, sb(RECEIPT, Color(0, 0, 0, 0), 0, 0, Color(0, 0, 0, 0.4), 10, Vector2(4, 6)), Vector2(420, 12), Vector2(440, h), -1)
	rc.clip_contents = true
	refs.rc = rc
	var f := am()
	lbl(rc, "STEAL&SLEEVE", 24, INK, f, Vector2(0, 16), 440, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(rc, "resoconto del giorno %d" % d().day, 15, INK, f, Vector2(0, 50), 440, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(rc, "- ".repeat(20), 15, INK, f, Vector2(20, 74))
	var t := 0.3
	var y: int = 100
	var grow := rc.create_tween().set_parallel()
	if not fast:
		rc.size.y = 104
	for r in rows:
		var row := Control.new()
		row.position = Vector2(24, y)
		row.size = Vector2(392, 26)
		rc.add_child(row)
		var step := 0.32
		match r[0]:
			"head":
				lbl(row, "· %s ·" % r[1], 15, Color(INK, 0.7), f, Vector2(0, 2), 392, HORIZONTAL_ALIGNMENT_CENTER)
				step = 0.18
			"sep":
				lbl(row, "= ".repeat(20), 15, INK, f, Vector2(-4, 0))
				step = 0.12
			"row":
				lbl(row, r[1], 17, INK, f)
				var v := lbl(row, "", 17, INK, f, Vector2.ZERO, 392, HORIZONTAL_ALIGNMENT_RIGHT)
				if r[2] is int:
					count(v, r[2], 0.3, t, r[3], Tween.TRANS_LINEAR)
				else:
					v.text = r[2]
				if r[4]:
					stamp(rc, "RECORD!", Vector2(240, y - 12), t + 0.35, "prima: %d" % d().packs_prev)
					step += 0.35
			"tot":
				lbl(row, r[1], 24, INK, f, Vector2(0, 4))
				var v := lbl(row, "", 28, INK, f, Vector2(0, 0), 392, HORIZONTAL_ALIGNMENT_RIGHT)
				count(v, r[2], 0.9, t, true)
				step = 1.0
				if r[4]:
					stamp(rc, "RECORD!", Vector2(150, y - 8), t + 1.0, "prima: %s €" % eur(d().income_prev))
					step += 0.4
			"star":
				var box := panel(row, sb(Color(0, 0, 0, 0), INK, 2, 0), Vector2(0, 2), Vector2(392, 46))
				lbl(box, "★ %s ★" % r[1], 16, INK, f, Vector2(0, 0), 392, HORIZONTAL_ALIGNMENT_CENTER)
				lbl(box, r[2], 15, INK, f, Vector2(0, 22), 392, HORIZONTAL_ALIGNMENT_CENTER)
				step = 0.7
		appear(row, t, Vector2(0, -6), 0.08)
		y += 52 if r[0] == "star" else (44 if r[0] == "tot" else 27)
		if not fast:
			grow.tween_property(rc, "size:y", y + 10, 0.08).set_delay(t)
		t += step
	lbl(rc, "grazie e a domani", 14, Color(INK, 0.6), f, Vector2(0, h - 34), 440, HORIZONTAL_ALIGNMENT_CENTER)
	if not fast:
		grow.tween_property(rc, "size:y", h, 0.1).set_delay(t)
	set_hint("[Spazio] stampa tutto subito")
	later(t, func():
		phase = 1
		set_hint("[Spazio] strappa e vai alla sera"))


func advance_a() -> void:
	if phase == 0:
		fast = true
		clear()
		start_a()
	elif phase == 1:
		phase = 2
		var rc: Control = refs.rc
		var t := rc.create_tween().set_parallel()
		t.tween_property(rc, "position:y", -900.0, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
		t.tween_property(rc, "rotation_degrees", -8.0, 0.45)
		t.chain().tween_callback(func(): sera("Scontrino infilzato\nsul chiodo della cassa"))


# ============================================================ B · FOGLIO DOPO FOGLIO
## Ogni parte è un foglio a sé che cade al centro; Spazio lo manda sulla pila e fa cadere il prossimo.
## Il totale della giornata cresce su un post-it in alto. Tenere premuto Spazio salta tutto.

func b_keys() -> Array:
	var k := ["bottino", "incassi"]
	if not d().kicked.is_empty():
		k.append("notizie")
	if not d().gold.is_empty():
		k.append("oro")
	for s in d().sets:
		k.append("set")
	k.append("tendenza")
	return k


func start_b() -> void:
	refs.keys = b_keys()
	refs.i = 0
	refs.total = 0
	var run := paper(root, Vector2(1010, 24), Vector2(240, 100), 3, NOTE)
	lbl(run, "Oggi", 18, INK, ah(), Vector2(16, 6))
	refs.run = lbl(run, "0 €", 32, INK, ah(), Vector2(16, 36))
	refs.pages = lbl(root, "", 15, Color.WHITE, ah(), Vector2(600, 24))
	b_show(0)


func b_show(i: int) -> void:
	var key: String = refs.keys[i]
	refs.pages.text = "foglio %d di %d" % [i + 1, refs.keys.size()]
	var col := PAPER
	if key == "oro":
		col = GOLD
	elif key == "tendenza":
		col = NEWS
	var s := paper(root, Vector2(370, 90), Vector2(540, 440), randf_range(-2, 2), col)
	refs.cur = s
	call("b_" + key, s)
	if not fast:
		var p := s.position
		var r := s.rotation_degrees
		s.position = p + Vector2(0, -500)
		s.rotation_degrees = r + 10
		var t := s.create_tween().set_parallel()
		t.tween_property(s, "position", p, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		t.tween_property(s, "rotation_degrees", r, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	set_hint("[Spazio] avanti · tieni premuto: salta tutto")


func b_title(s: Control, text: String) -> void:
	lbl(s, text, 30, INK, ah(), Vector2(0, 22), 540, HORIZONTAL_ALIGNMENT_CENTER)
	drawer(s, Vector2(150, 70), Vector2(240, 6), func(c: Control): c.draw_line(Vector2(0, 3), Vector2(240, 1), RED, 3))


func b_bottino(s: Control) -> void:
	b_title(s, "Il bottino")
	lbl(s, "Bustine portate a casa", 22, INK, ah(), Vector2(50, 120))
	count(lbl(s, "", 54, INK, ah(), Vector2(50, 160)), d().packs, 0.8, 0.4, false)
	if d().packs > d().packs_prev:
		stamp(s, "RECORD!", Vector2(280, 170), 1.3, "prima: %d" % d().packs_prev)
	if d().boxes > 0:
		lbl(s, "Box", 22, INK, ah(), Vector2(50, 270))
		count(lbl(s, "", 40, INK, ah(), Vector2(50, 305)), d().boxes, 0.3, 1.2, false)


func b_incassi(s: Control) -> void:
	b_title(s, "Gli incassi")
	var rows := [["Veicolo", d().vehicle], ["Clienti", d().customers]]
	if d().auction > 0:
		rows.append(["Asta illegale", d().auction])
	var t := 0.4
	for i in rows.size():
		var y: int = 110 + i * 56
		lbl(s, rows[i][0], 24, INK, ah(), Vector2(50, y))
		count(lbl(s, "", 28, INK, ah(), Vector2(50, y), 440, HORIZONTAL_ALIGNMENT_RIGHT), rows[i][1], 0.6, t, true)
		b_add_total(rows[i][1], t + 0.6)
		t += 0.8
	drawer(s, Vector2(50, 290), Vector2(440, 6), func(c: Control): c.draw_line(Vector2(0, 3), Vector2(440, 3), INK, 2))
	lbl(s, "Totale", 30, INK, ah(), Vector2(50, 310))
	count(lbl(s, "", 36, INK, ah(), Vector2(50, 306), 440, HORIZONTAL_ALIGNMENT_RIGHT), income(), 0.8, t, true)
	if income() > d().income_prev:
		stamp(s, "RECORD!", Vector2(200, 360), t + 0.9, "prima: %s €" % eur(d().income_prev))


func b_add_total(n: int, delay: float) -> void:
	later(delay, func():
		refs.total += n
		var l: Label = refs.run
		l.text = eur(refs.total) + " €"
		floater(l, "+" + eur(n) + " €", true)
		wobble(l))


func b_notizie(s: Control) -> void:
	b_title(s, "Brutte notizie")
	for i in d().kicked.size():
		lbl(s, "Ti hanno cacciato da", 22, INK, ah(), Vector2(50, 120 + i * 90))
		var n := lbl(s, d().kicked[i], 32, INK, ah(), Vector2(50, 152 + i * 90))
		drawer(s, Vector2(46, 172 + i * 90), Vector2(260, 6), func(c: Control): c.draw_line(Vector2(0, 0), Vector2(250, 6), RED, 4))
		appear(n, 0.3)
	lbl(s, "Domani è chiuso per te.", 20, Color(INK, 0.7), ah(), Vector2(50, 360))


func b_oro(s: Control) -> void:
	var rays := drawer(s, Vector2(270, 230), Vector2(0, 0), func(c: Control):
		for i in 12:
			var a := TAU * i / 12.0
			c.draw_colored_polygon(PackedVector2Array([Vector2.ZERO, Vector2.from_angle(a - 0.08) * 260, Vector2.from_angle(a + 0.08) * 260]), Color(1, 1, 1, 0.25)))
	if not fast:
		rays.create_tween().set_loops().tween_property(rays, "rotation", TAU, 12.0).from(0.0)
	b_title(s, "Oggi è uscita una Bustina d'oro!")
	lbl(s, "l'ha aperta il tuo %s" % d().gold[2], 18, INK, ah(), Vector2(0, 90), 540, HORIZONTAL_ALIGNMENT_CENTER)
	var card := panel(s, sb(Color("e8e0ff"), INK, 3, 8, Color(0, 0, 0, 0.3), 6, Vector2(3, 4)), Vector2(200, 140), Vector2(140, 196), -4)
	lbl(card, "★★★★★", 18, Color("7a4fd0"), ah(), Vector2(0, 150), 140, HORIZONTAL_ALIGNMENT_CENTER)
	slam(card, 0.5, 1.8)
	lbl(s, "%s · %s" % [d().gold[0], d().gold[1]], 22, INK, ah(), Vector2(0, 360), 540, HORIZONTAL_ALIGNMENT_CENTER)


func b_set(s: Control) -> void:
	b_title(s, "Set completato!")
	lbl(s, d().sets[0], 26, INK, ah(), Vector2(0, 86), 540, HORIZONTAL_ALIGNMENT_CENTER)
	for i in 24:
		var c := panel(s, sb(Color.from_hsv(fmod(i * 0.07, 1.0), 0.35, 0.95), INK, 1, 2), Vector2(70 + (i % 8) * 52, 140 + (i / 8) * 66), Vector2(42, 58))
		appear(c, 0.2 + i * 0.03, Vector2(0, -10), 0.1)
	lbl(s, "120 di 120 nell'Album", 18, INK, ah(), Vector2(0, 360), 540, HORIZONTAL_ALIGNMENT_CENTER)
	stamp(s, "COMPLETATO", Vector2(170, 210), 1.2, "")


func b_tendenza(s: Control) -> void:
	lbl(s, "LA BORSA DELLE CARTE", 30, INK, news(), Vector2(0, 26), 540, HORIZONTAL_ALIGNMENT_CENTER)
	drawer(s, Vector2(40, 72), Vector2(460, 4), func(c: Control): c.draw_line(Vector2(0, 2), Vector2(460, 2), INK, 2))
	lbl(s, "domani al grossista", 16, INK, news(), Vector2(0, 80), 540, HORIZONTAL_ALIGNMENT_CENTER)
	for i in d().trend.size():
		var tr: Array = d().trend[i]
		var up: bool = tr[1] > 0
		var y: int = 130 + i * 70
		lbl(s, tr[0], 24, INK, news(), Vector2(50, y))
		var v := lbl(s, ("▲ +%d%%" if up else "▼ %d%%") % tr[1], 26, GREEN if up else RED, news(), Vector2(50, y), 440, HORIZONTAL_ALIGNMENT_RIGHT)
		appear(v, 0.3 + i * 0.25)


func advance_b() -> void:
	if phase == 1:
		phase = 2
		b_to_pile(refs.cur, 99)
		later(0.35, func(): sera("Fogli in pila\nsul banco da lavoro"))
		return
	if phase != 0:
		return
	b_to_pile(refs.cur, refs.i)
	refs.i += 1
	if refs.i < refs.keys.size():
		b_show(refs.i)
	else:
		b_end()


func b_to_pile(s: Control, i: int) -> void:
	var t := s.create_tween().set_parallel()
	var target := Vector2(-120 + (i % 7) * 6, 200 + (i % 7) * 10)
	t.tween_property(s, "position", target, 0.3).set_trans(Tween.TRANS_CUBIC)
	t.tween_property(s, "scale", Vector2.ONE * 0.4, 0.3)
	t.tween_property(s, "rotation_degrees", randf_range(-12, 12), 0.3)


func b_skip_all() -> void:
	fast = true
	clear()
	start_b()
	refs.total = income()
	refs.run.text = eur(income()) + " €"
	for i in refs.keys.size():
		b_to_pile(refs.cur, i)
		refs.i = i + 1
		if refs.i < refs.keys.size():
			b_show(refs.i)
	b_end()


func b_end() -> void:
	phase = 1
	refs.pages.text = ""
	refs.total = income()
	refs.run.text = eur(income()) + " €"
	var s := paper(root, Vector2(420, 180), Vector2(440, 300), 1, PAPER)
	refs.cur = s
	lbl(s, "Giorno %d" % d().day, 30, INK, ah(), Vector2(0, 24), 440, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(s, "%d bustine · %s €" % [d().packs, eur(income())], 24, INK, ah(), Vector2(0, 100), 440, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(s, "%d fogli finiti sulla pila" % refs.keys.size(), 16, Color(INK, 0.6), ah(), Vector2(0, 180), 440, HORIZONTAL_ALIGNMENT_CENTER)
	appear(s, 0.1, Vector2(0, -30))
	set_hint("[Spazio] vai alla sera")


# ============================================================ C · PRIMA IL TOTALE
## Il totale enorme sale per primo; poi tutto il resto si attacca intorno in un colpo solo
## e puoi già muoverti. Spazio stacca tutto; resta un foglietto da riaprire con F.

func start_c() -> void:
	var n := paper(root, Vector2(420, 170), Vector2(440, 300), -2, NOTE)
	refs.big = n
	lbl(n, "Oggi hai guadagnato", 26, INK, ah(), Vector2(0, 30), 440, HORIZONTAL_ALIGNMENT_CENTER)
	var v := lbl(n, "", 72, INK, ah(), Vector2(0, 90), 440, HORIZONTAL_ALIGNMENT_CENTER)
	count(v, income(), 1.8, 0.4, true, Tween.TRANS_EXPO)
	var parts := [["veicolo", d().vehicle], ["clienti", d().customers]]
	if d().auction > 0:
		parts.append(["asta", d().auction])
	for i in parts.size():
		var c := lbl(n, "+%s € %s" % [eur(parts[i][1]), parts[i][0]], 18, GREEN, ah(), Vector2(0, 196 + i * 24), 440, HORIZONTAL_ALIGNMENT_CENTER)
		appear(c, 0.5 + i * 0.4, Vector2(0, 20))
	if income() > d().income_prev:
		stamp(n, "RECORD!", Vector2(250, 60), 2.3, "")
	set_hint("[Spazio] salta")
	later(3.2, c_spread)


func c_spread() -> void:
	if phase == 1:
		return
	phase = 1
	var dt := create_tween()
	dt.tween_property(dim, "color:a", 0.15, 0.4)
	if not refs.has("big"):
		start_c_small()
	var n: Control = refs.big
	var t := n.create_tween().set_parallel()
	t.tween_property(n, "position", Vector2(-90, -60), 0.0 if fast else 0.4).set_trans(Tween.TRANS_CUBIC)
	t.tween_property(n, "scale", Vector2.ONE * 0.5, 0.0 if fast else 0.4)
	var dl := 0.3
	# bottino
	var b := paper(root, Vector2(40, 230), Vector2(250, 150), -3, PAPER)
	lbl(b, "Bottino", 20, INK, ah(), Vector2(16, 12))
	lbl(b, "%d bustine" % d().packs, 26, INK, ah(), Vector2(16, 48))
	if d().boxes > 0:
		lbl(b, "%d box" % d().boxes, 20, INK, ah(), Vector2(16, 90))
	if d().packs > d().packs_prev:
		stamp(b, "RECORD!", Vector2(120, 80), dl + 0.6, "")
	fall(b, dl)
	dl += 0.1
	# incassi in dettaglio
	var inc := paper(root, Vector2(40, 410), Vector2(250, 170), 2, PAPER)
	lbl(inc, "Veicolo  %s €\nClienti  %s €%s" % [eur(d().vehicle), eur(d().customers), ("\nAsta  %s €" % eur(d().auction)) if d().auction > 0 else ""], 17, INK, ah(), Vector2(16, 14))
	fall(inc, dl)
	dl += 0.1
	if not d().kicked.is_empty():
		var k := paper(root, Vector2(330, 470), Vector2(230, 110), -5, NOTE)
		lbl(k, "Cacciato da\n%s" % ", ".join(d().kicked), 18, INK, ah(), Vector2(14, 14))
		fall(k, dl)
		dl += 0.1
	# speciali, grandi al centro
	var x := 420.0
	if not d().gold.is_empty():
		var g := paper(root, Vector2(x, 140), Vector2(260, 220), 3, GOLD)
		lbl(g, "Bustina d'oro!", 24, INK, ah(), Vector2(0, 16), 260, HORIZONTAL_ALIGNMENT_CENTER)
		lbl(g, "%s\n%s\n\naperta dal tuo\n%s" % [d().gold[0], d().gold[1], d().gold[2]], 16, INK, ah(), Vector2(0, 60), 260, HORIZONTAL_ALIGNMENT_CENTER)
		fall(g, dl)
		dl += 0.15
		x += 290
	for st in d().sets:
		var sp := paper(root, Vector2(x, 160), Vector2(240, 190), -2, PAPER)
		lbl(sp, "Set completato", 22, INK, ah(), Vector2(0, 20), 240, HORIZONTAL_ALIGNMENT_CENTER)
		lbl(sp, st, 24, INK, ah(), Vector2(0, 70), 240, HORIZONTAL_ALIGNMENT_CENTER)
		stamp(sp, "COMPLETATO", Vector2(40, 120), dl + 0.5, "")
		fall(sp, dl)
		dl += 0.15
	# tendenza: ritaglio di giornale
	var nw := paper(root, Vector2(960, 400), Vector2(280, 190), 2, NEWS)
	lbl(nw, "LA BORSA DELLE CARTE", 18, INK, news(), Vector2(0, 14), 280, HORIZONTAL_ALIGNMENT_CENTER)
	for i in d().trend.size():
		var tr: Array = d().trend[i]
		var up: bool = tr[1] > 0
		lbl(nw, tr[0], 16, INK, news(), Vector2(16, 56 + i * 40))
		lbl(nw, ("▲ +%d%%" if up else "▼ %d%%") % tr[1], 17, GREEN if up else RED, news(), Vector2(16, 56 + i * 40), 248, HORIZONTAL_ALIGNMENT_RIGHT)
	fall(nw, dl)
	set_hint("Puoi già muoverti · [Spazio] stacca tutto")


func start_c_small() -> void:
	var n := paper(root, Vector2(420, 170), Vector2(440, 300), -2, NOTE)
	refs.big = n
	lbl(n, "Oggi hai guadagnato", 26, INK, ah(), Vector2(0, 30), 440, HORIZONTAL_ALIGNMENT_CENTER)
	lbl(n, eur(income()) + " €", 72, INK, ah(), Vector2(0, 90), 440, HORIZONTAL_ALIGNMENT_CENTER)


func advance_c() -> void:
	if phase == 0:
		fast = true
		clear()
		c_spread()
	elif phase == 1:
		phase = 2
		for c in root.get_children():
			if c is Control:
				var t := c.create_tween().set_parallel()
				t.tween_property(c, "position", Vector2(40, 30), 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
				t.tween_property(c, "scale", Vector2.ONE * 0.1, 0.35)
		later(0.4, func(): sera("Resoconto g.%d\n[F] riapri" % d().day))


# ------------------------------------------------------------ effetti Cartoleria

## Timbro rosso che sbatte sul foglio, con una nota piccola sotto ("prima: 128").
func stamp(p: Control, text: String, pos: Vector2, delay: float, note: String) -> void:
	var s := lbl(p, text, 26, RED, ah(), pos)
	s.add_theme_color_override("font_outline_color", Color(RED, 0.25))
	s.add_theme_constant_override("outline_size", 3)
	s.rotation_degrees = -12
	s.pivot_offset = Vector2(60, 18)
	slam(s, delay)
	if note != "":
		var n := lbl(p, note, 14, RED, ah(), pos + Vector2(14, 34))
		n.rotation_degrees = -12
		appear(n, delay + 0.25, Vector2.ZERO, 0.2)


func fall(c: Control, delay: float) -> void:
	if fast:
		return
	var p := c.position
	var r := c.rotation_degrees
	c.position = p + Vector2(0, -40)
	c.rotation_degrees = r + 8
	c.modulate.a = 0
	var t := c.create_tween().set_parallel()
	t.tween_property(c, "modulate:a", 1.0, 0.12).set_delay(delay)
	t.tween_property(c, "position", p, 0.35).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_property(c, "rotation_degrees", r, 0.4).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func floater(at: Control, text: String, good: bool) -> void:
	if fast:
		return
	var pos := at.get_global_rect().position + Vector2(at.size.x * 0.5, -6)
	var l := lbl(root, text, 22, GREEN if good else RED, ah(), pos)
	l.rotation_degrees = -6
	l.z_index = 10
	var t := l.create_tween().set_parallel()
	t.tween_property(l, "position:y", pos.y - 50, 1.0).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(l, "modulate:a", 0.0, 0.4).set_delay(0.8)
	t.chain().tween_callback(l.queue_free)


func wobble(l: Control) -> void:
	if fast:
		return
	l.pivot_offset = l.size / 2
	var t := l.create_tween()
	t.tween_property(l, "rotation_degrees", 4.0, 0.05)
	t.tween_property(l, "rotation_degrees", -4.0, 0.08)
	t.tween_property(l, "rotation_degrees", 0.0, 0.08)


# ------------------------------------------------------------ attrezzi

func later(t: float, fn: Callable) -> void:
	if fast:
		fn.call()
		return
	var tw := holder.create_tween()
	tw.tween_interval(t)
	tw.tween_callback(fn)


func font(names: Array, weight := 400) -> SystemFont:
	var key := "%s%d" % [names, weight]
	if not fonts.has(key):
		var f := SystemFont.new()
		f.font_names = PackedStringArray(names)
		f.font_weight = weight
		fonts[key] = f
	return fonts[key]


func ah() -> SystemFont:
	return font(["Segoe Print", "Comic Sans MS"], 700)


func am() -> SystemFont:
	return font(["Consolas", "Courier New"], 400)


func news() -> SystemFont:
	return font(["Times New Roman", "Georgia"], 700)


func lbl(p: Control, text: String, size: int, col: Color, f: Font, pos := Vector2.ZERO, w := 0.0, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.horizontal_alignment = align
	l.position = pos
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if w > 0:
		l.size.x = w
	p.add_child(l)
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


func paper(p: Control, pos: Vector2, size: Vector2, rot := 0.0, col := PAPER, tape := true) -> Panel:
	var n := panel(p, sb(col, Color(0, 0, 0, 0), 0, 1, Color(0, 0, 0, 0.35), 6, Vector2(3, 4)), pos, size, rot)
	if tape:
		var tp := panel(n, sb(Color(1, 0.97, 0.75, 0.6)), Vector2(size.x / 2 - 36, -10), Vector2(72, 22), -5)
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


## Fa salire un numero da 0 a `to` dentro un'etichetta.
func count(l: Label, to: int, dur: float, delay: float, money: bool, trans := Tween.TRANS_QUAD) -> void:
	if fast:
		l.text = (eur(to) + " €") if money else eur(to)
		return
	var t := l.create_tween()
	l.text = ""
	t.tween_interval(delay)
	t.tween_method(func(v: float): l.text = (eur(int(v)) + " €") if money else eur(int(v)), 0.0, float(to), dur).set_trans(trans).set_ease(Tween.EASE_OUT)


func appear(c: CanvasItem, delay: float, from := Vector2(0, 12), dur := 0.25) -> void:
	if fast:
		return
	c.modulate.a = 0
	var c2 := c as Control
	var end := c2.position
	c2.position += from
	var t := c.create_tween().set_parallel()
	t.tween_property(c, "modulate:a", 1.0, dur).set_delay(delay)
	t.tween_property(c, "position", end, dur).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func slam(c: Control, delay: float, from := 2.2) -> void:
	if fast:
		return
	c.modulate.a = 0
	c.scale = Vector2.ONE * from
	var t := c.create_tween().set_parallel()
	t.tween_property(c, "modulate:a", 1.0, 0.12).set_delay(delay)
	t.tween_property(c, "scale", Vector2.ONE, 0.22).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func switcher() -> void:
	bar = PanelContainer.new()
	bar.add_theme_stylebox_override("panel", sb(Color(1, 0, 1, 0.85), Color.WHITE, 2, 20))
	bar_label = Label.new()
	bar_label.add_theme_color_override("font_color", Color.WHITE)
	bar_label.add_theme_font_size_override("font_size", 13)
	bar.add_child(bar_label)
	bar.position = Vector2(250, 694)
	bar.custom_minimum_size = Vector2(780, 22)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(bar)


# ------------------------------------------------------------ il negozio dietro (3D finto)

func world() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("2a2f45")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("f0d9b0")
	e.ambient_light_energy = 0.6
	we.environment = e
	add_child(we)
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0, 3.4, -1)
	lamp.light_color = Color("ffd59a")
	lamp.omni_range = 10
	lamp.shadow_enabled = true
	add_child(lamp)
	box(Vector3(14, 0.2, 14), Vector3(0, -0.1, 0), Color("7d705f"))
	box(Vector3(14, 4, 0.3), Vector3(0, 2, -5), Color("c9b994"))
	box(Vector3(0.3, 4, 14), Vector3(-5, 2, 0), Color("b8a684"))
	box(Vector3(0.3, 4, 14), Vector3(5, 2, 0), Color("b8a684"))
	for sx in [-2.6, 0.0, 2.6]:
		box(Vector3(2.2, 2.2, 0.6), Vector3(sx, 1.1, -4.4), Color("6d4c33"))
		for row in 3:
			for i in 7:
				var c := Color.from_hsv(fmod(0.13 * i + sx * 0.21 + row * 0.33, 1.0), 0.6, 0.9)
				box(Vector3(0.22, 0.32, 0.06), Vector3(sx - 0.8 + i * 0.27, 0.55 + row * 0.62, -4.05), c)
	box(Vector3(2.6, 1.0, 0.8), Vector3(2.8, 0.5, -1.0), Color("8a6a4a"))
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


# ------------------------------------------------------------ screenshot automatici

func shots() -> void:
	bar.visible = false
	var plan := [
		[0, 0, 3.0, [], "a1_stampa"], [0, 0, 9.0, [], "a2_finito"], [0, 1, 7.0, [], "a3_normale"],
		[1, 0, 2.5, [], "b1_bottino"], [1, 0, 3.5, ["n"], "b2_incassi"], [1, 0, 2.0, ["n", "n"], "b3_notizie"],
		[1, 0, 2.0, ["n", "n", "n"], "b4_oro"], [1, 0, 2.0, ["n", "n", "n", "n"], "b5_set"],
		[1, 0, 1.5, ["n", "n", "n", "n", "n"], "b6_tendenza"], [1, 0, 1.0, ["n", "n", "n", "n", "n", "n"], "b7_fine"],
		[2, 0, 1.2, [], "c1_totale"], [2, 0, 5.0, [], "c2_tutto"], [2, 1, 5.0, [], "c3_normale"], [2, 0, 1.0, ["n", "n"], "c4_sera"],
	]
	for p in plan:
		variant = p[0]
		dset = p[1]
		restart()
		for a in p[3]:
			await get_tree().create_timer(0.6).timeout
			advance()
		await get_tree().create_timer(p[2]).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("res://screenshots/%s.png" % p[4])
	get_tree().quit()
