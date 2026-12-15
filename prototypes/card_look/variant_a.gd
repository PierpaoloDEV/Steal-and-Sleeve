# PROTOTIPO USA E GETTA. A - Figurina 2D: parti vettoriali disegnate a codice, layout da carta classica.
# Rarità = simbolo + colore della cornice.
extends CardBase

func _draw() -> void:
	var s: Dictionary = CardGen.SETS[c.set_i]
	var rc: Color = CardGen.RAR_COL[c.rarity]
	var hf := font("Segoe UI Black", 900)
	var tf := font("Segoe UI", 600)
	var paper := Color("fbf3df")
	rrect(Rect2(0, 0, W, H), INK, 30)
	rrect(Rect2(6, 6, W - 12, H - 12), rc, 26)
	var art := Rect2(34, 98, W - 68, 330)
	if c.full:
		art = Rect2(22, 22, W - 44, H - 44)
	else:
		rrect(Rect2(22, 22, W - 44, H - 44), paper, 16)
	_bg(art, s)
	if c.full:
		_creature(Vector2(W / 2, 330), 1.45)
	else:
		_creature(art.get_center() + Vector2(0, 22), 1.0)
		draw_rect(Rect2(34, 428, W - 68, 24), paper) # la creatura non esce dalla finestra
		draw_rect(art, INK, false, 6)
	# intestazione
	if c.full:
		rrect(Rect2(28, 28, W - 56, 64), Color(1, 1, 1, 0.85), 14, INK, 4)
	type_icon(Vector2(64, 60), 24)
	text(hf, c.name, Vector2(98, 72), 270, 34, INK)
	text(hf, "PS %d" % c.hp, Vector2(372, 70), 104, 28, Color("c22f2f"), HORIZONTAL_ALIGNMENT_RIGHT)
	# striscia titolo + mossa
	var y := 520.0 if c.full else 446.0
	rrect(Rect2(46, y, W - 92, 42), rc.darkened(0.35), 12, INK, 4)
	text(hf, c.title, Vector2(56, y + 31), W - 112, 24, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER)
	if c.full:
		rrect(Rect2(34, y + 52, W - 68, 64), Color(1, 1, 1, 0.85), 12, INK, 4)
	var my := y + (95.0 if c.full else 104.0)
	type_icon(Vector2(66, my - 9), 17)
	text(hf, c.move, Vector2(94, my), 280, 26, INK)
	text(hf, str(c.atk), Vector2(380, my), 86, 32, INK, HORIZONTAL_ALIGNMENT_RIGHT)
	if not c.full:
		draw_line(Vector2(50, my + 22), Vector2(W - 50, my + 22), Color(INK, 0.3), 3)
		text(tf, "Tipo %s. Non accetta resi." % CardGen.TYPES[c.type], Vector2(50, my + 56), W - 100, 20, Color(INK, 0.75))
	# piè di pagina: simbolo di rarità
	var fy := 666.0
	if c.full:
		rrect(Rect2(34, 644, W - 68, 42), Color(1, 1, 1, 0.85), 10)
	text(tf, "%s %03d/060" % [s.code, c.num], Vector2(50, fy + 7), 200, 19, INK)
	_symbol(Vector2(W - 62, fy), rc)

func _symbol(p: Vector2, rc: Color) -> void:
	match c.rarity:
		0: draw_circle(p, 11, INK, true, -1, true)
		1: draw_colored_polygon(PackedVector2Array([p + Vector2(0, -14), p + Vector2(14, 0), p + Vector2(0, 14), p + Vector2(-14, 0)]), INK)
		_:
			for i in c.rarity - 1:
				star(p - Vector2(i * 30, 0), 17, INK)
				star(p - Vector2(i * 30, 0), 11, rc)

func _bg(r: Rect2, s: Dictionary) -> void:
	draw_rect(r, s.bg[0])
	var ctr := r.get_center()
	var box := PackedVector2Array([r.position, r.position + Vector2(r.size.x, 0), r.end, r.position + Vector2(0, r.size.y)])
	for i in 10: # raggi
		var a := TAU * i / 10.0
		var tri := PackedVector2Array([ctr, ctr + Vector2.from_angle(a) * 900, ctr + Vector2.from_angle(a + TAU / 20) * 900])
		for q in Geometry2D.intersect_polygons(tri, box):
			draw_colored_polygon(q, s.bg[1])

func _blob(p: Vector2, k: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var rx: float = 92.0 * c.wide * k
	var ry: float = 92.0 * c.tall * k
	for i in 48:
		var a := TAU * i / 48.0
		var x := cos(a)
		var y := sin(a)
		match c.body:
			0: x *= 1.0 + 0.28 * y # pera
			1: # squadrato
				x = signf(x) * pow(absf(x), 0.45)
				y = signf(y) * pow(absf(y), 0.45)
			2: # alto
				x *= 0.72
				y *= 1.18
			3: x *= 1.0 - 0.45 * maxf(0.0, y) # rapa: punta in basso
			4: # ciuffi
				var m := 1.0 + 0.09 * absf(sin(a * 7.0))
				x *= m
				y *= m
		pts.append(p + Vector2(x * rx, y * ry))
	return pts

func _shape(pts: PackedVector2Array, col: Color, lw: float) -> void:
	draw_colored_polygon(pts, col)
	var l := pts.duplicate()
	l.append(pts[0])
	l.append(pts[1])
	draw_polyline(l, INK, lw, true)

func _ell(p: Vector2, rx: float, ry: float, col: Color, lw := 0.0) -> void:
	var pts := PackedVector2Array()
	for i in 28:
		pts.append(p + Vector2(cos(TAU * i / 28.0) * rx, sin(TAU * i / 28.0) * ry))
	if lw > 0:
		_shape(pts, col, lw)
	else:
		draw_colored_polygon(pts, col)

func _limb(pts: PackedVector2Array, w: float, col: Color, lw: float) -> void:
	draw_polyline(pts, INK, w + lw * 2, true)
	draw_circle(pts[-1], w * 0.62 + lw, INK, true, -1, true)
	draw_polyline(pts, col, w, true)
	draw_circle(pts[-1], w * 0.62, col, true, -1, true)

func _creature(p: Vector2, k: float) -> void:
	var lw := 7.0 * k
	var col: Color = c.col
	var dark := col.darkened(0.25)
	var body := _blob(p, k)
	var top := p.y
	var bot := p.y
	for q in body:
		top = minf(top, q.y)
		bot = maxf(bot, q.y)
	var bw: float = 92.0 * c.wide * k
	_ell(Vector2(p.x, bot + 16 * k), bw * 0.95, 14 * k, Color(INK, 0.25))
	# corna / orecchie (dietro)
	for sx in [-1.0, 1.0]:
		var hp := Vector2(p.x + sx * bw * 0.5, top + 26 * k)
		match c.horns:
			0: _shape(PackedVector2Array([hp + Vector2(-16 * sx, 4) * k, hp + Vector2(26 * sx, -54) * k, hp + Vector2(24 * sx, 12) * k]), Color("f4ead2"), lw)
			1:
				_ell(hp + Vector2(6 * sx, -30) * k, 15 * k, 42 * k, col, lw)
				_ell(hp + Vector2(6 * sx, -30) * k, 6 * k, 26 * k, c.col2)
			2:
				draw_polyline(PackedVector2Array([hp, hp + Vector2(14 * sx, -46) * k]), INK, lw, true)
				_ell(hp + Vector2(14 * sx, -50) * k, 13 * k, 13 * k, c.col2, lw)
			3: _ell(hp + Vector2(14 * sx, -4) * k, 25 * k, 25 * k, dark, lw)
	# braccia e piedi
	for sx in [-1.0, 1.0]:
		var sh := Vector2(p.x + sx * bw * 0.7, p.y + 18 * k)
		var hand: Vector2 = [Vector2(52, 34), Vector2(50, -54), Vector2(48, 8 + sx * 34)][c.arms]
		_limb(PackedVector2Array([sh, sh + Vector2(hand.x * 0.65 * sx, hand.y * 0.25) * k, sh + Vector2(hand.x * sx, hand.y) * k]), 17 * k, col, lw * 0.9)
		_ell(Vector2(p.x + sx * bw * 0.4, bot + 6 * k), 28 * k, 16 * k, dark, lw)
	_shape(body, col, lw)
	# motivo
	match c.pattern:
		0: _ell(p + Vector2(0, 46 * k), bw * 0.5, 34 * k, col.lightened(0.35))
		1:
			for o in [Vector2(-0.45, -0.5), Vector2(0.45, -0.4), Vector2(0.4, 0.55), Vector2(-0.4, 0.5)]:
				_ell(p + o * bw * 0.9, 11 * k, 9 * k, dark)
		2:
			for i in 3:
				draw_line(p + Vector2(-bw * 0.35, (44 + i * 14) * k), p + Vector2(bw * 0.35, (44 + i * 14) * k), dark, 6 * k, true)
	# occhi
	var ey := p.y - 22 * k
	var n: int = [2, 1, 3, 2, 2][c.eyes]
	for i in n:
		var er: float = [25.0, 38.0, 20.0, 17.0, 25.0][c.eyes] * k
		var off := i - (n - 1) / 2.0
		var ep := Vector2(p.x + off * er * 2.15, ey)
		if c.eyes == 4 and i == 1:
			er *= 0.6
		_ell(ep, er, er, Color.WHITE, lw * 0.85)
		_ell(ep + Vector2(4, 3) * k, er * 0.45, er * 0.5, INK)
		_ell(ep + Vector2(0, -3 * k), er * 0.15, er * 0.15, Color.WHITE)
		if c.angry:
			var d := signf(off)
			draw_line(ep + Vector2(-er * 1.1, -er * (1.0 + 0.45 * -d)), ep + Vector2(er * 1.1, -er * (1.0 + 0.45 * d)), INK, 11 * k, true)
	# bocca
	var m := p + Vector2(0, 34 * k)
	match c.mouth:
		0: draw_arc(m - Vector2(0, 8 * k), 24 * k, 0.3, PI - 0.3, 16, INK, lw, true)
		1:
			_ell(m + Vector2(0, 4 * k), 32 * k, 20 * k, Color("6b1f2c"), lw)
			_ell(m + Vector2(0, 14 * k), 18 * k, 8 * k, Color("ea7a86"))
			for x in [-15, 15]:
				draw_colored_polygon(PackedVector2Array([m + Vector2(x - 8, -12) * k, m + Vector2(x + 8, -12) * k, m + Vector2(x, 5) * k]), Color.WHITE)
		2:
			var z := PackedVector2Array()
			for i in 7:
				z.append(m + Vector2(-33 + i * 11, 8 if i % 2 == 0 else -5) * k)
			draw_polyline(z, INK, lw, true)
		3: _ell(m + Vector2(0, 2 * k), 13 * k, 16 * k, Color("6b1f2c"), lw)
		4:
			rrect(Rect2(m + Vector2(-34, -10) * k, Vector2(68, 28) * k), Color.WHITE, 8 * k, INK, int(lw * 0.8))
			for i in 3:
				draw_line(m + Vector2(-17 + i * 17, -8) * k, m + Vector2(-17 + i * 17, 16) * k, INK, 3 * k)
	_accessory(Vector2(p.x, top), k, lw)

func _accessory(t: Vector2, k: float, lw: float) -> void:
	match c.set_i * 2 + c.acc:
		0: # tetto
			_shape(PackedVector2Array([t + Vector2(-62, 14) * k, t + Vector2(0, -42) * k, t + Vector2(62, 14) * k]), Color("a8402f"), lw)
		1: # antenna TV
			draw_line(t + Vector2(0, 8) * k, t + Vector2(0, -62) * k, INK, lw)
			for i in 3:
				draw_line(t + Vector2(-30 + i * 7, -56 + i * 16) * k, t + Vector2(30 - i * 7, -56 + i * 16) * k, INK, lw * 0.8)
		2: # ciuffo di foglie
			for a in [-0.7, 0.7, 0.0]:
				var d := Vector2.from_angle(a - PI / 2)
				_shape(PackedVector2Array([t + Vector2(0, 10) * k, t + (d * 34 + d.orthogonal() * 14) * k, t + d * 66 * k, t + (d * 34 - d.orthogonal() * 14) * k]), Color("4f9a3c"), lw * 0.8)
		3: # picciolo di pomodoro
			star(t + Vector2(0, 8) * k, 50 * k, INK)
			star(t + Vector2(0, 8) * k, 36 * k, Color("4f9a3c"))
			draw_line(t + Vector2(0, 6) * k, t + Vector2(10, -34) * k, INK, 18 * k)
			draw_line(t + Vector2(0, 6) * k, t + Vector2(9, -29) * k, Color("4f9a3c"), 7 * k)
		4: # cono stradale
			_shape(PackedVector2Array([t + Vector2(-30, 8) * k, t + Vector2(-9, -62) * k, t + Vector2(9, -62) * k, t + Vector2(30, 8) * k]), Color("ef7a2a"), lw)
			draw_colored_polygon(PackedVector2Array([t + Vector2(-19, -14) * k, t + Vector2(-13, -34) * k, t + Vector2(13, -34) * k, t + Vector2(19, -14) * k]), Color.WHITE)
			rrect(Rect2(t + Vector2(-44, 4) * k, Vector2(88, 14) * k), Color("ef7a2a"), 4, INK, int(lw * 0.7))
		5: # lampeggiante
			_ell(t + Vector2(0, -6) * k, 24 * k, 30 * k, Color("4aa3f0"), lw)
			rrect(Rect2(t + Vector2(-34, 2) * k, Vector2(68, 16) * k), Color("50585f"), 4, INK, int(lw * 0.7))
		6: # scolapasta spaziale
			var pts := PackedVector2Array()
			for i in 17:
				pts.append(t + Vector2(cos(PI + PI * i / 16.0) * 58, sin(PI + PI * i / 16.0) * 44 + 20) * k)
			_shape(pts, Color("c9d2dc"), lw)
			for x in [-28, 0, 28]:
				_ell(t + Vector2(x, -6 if x == 0 else 2) * k, 5 * k, 5 * k, INK)
		7: # pianetino con anello
			_ell(t + Vector2(0, -32) * k, 24 * k, 24 * k, Color("f0c23e"), lw)
			draw_line(t + Vector2(-40, -22) * k, t + Vector2(40, -42) * k, INK, 13 * k, true)
			draw_line(t + Vector2(-37, -23) * k, t + Vector2(37, -41) * k, Color("e06fa8"), 6 * k, true)
