# PROTOTIPO USA E GETTA. La carta. mode 0 = A solo illustrazione, 1 = B + cornice, 2 = C tutta la carta.
# In tutti e tre i modi: stesse posizioni di nome, tipo, stelle, Attacco/Difesa, numero e titolo.
extends CardBase

const ART := Rect2(32, 96, 448, 448)
var sv: Creature
var rc: Color

func _init(card: Dictionary) -> void:
	c = card
	size = Vector2(W, H)
	sv = Creature.new(c)
	add_child(sv)
	if c.style == 2: texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

func _draw() -> void:
	rng.seed = c.seed
	rc = CardGen.RAR_COL[c.rarity]
	var st: int = c.style
	var body: int = st if c.mode == 2 else 0
	if not c.full: _body(body)
	var art := Rect2(0, 0, W, H) if c.full else ART
	if st == 1 and c.mode > 0 and not c.full: # vignetta storta
		var p := PackedVector2Array([Vector2(38, 108), Vector2(484, 92), Vector2(476, 548), Vector2(28, 536)])
		var uv := PackedVector2Array()
		for v in p: uv.append((v - ART.position) / ART.size)
		draw_colored_polygon(p, Color.WHITE, uv, sv.get_texture())
		p.append(p[0])
		draw_polyline(p, Color.WHITE, 22)
		draw_polyline(p, INK, 12)
		draw_circle(p[0], 6, INK)
	else:
		draw_texture_rect(sv.get_texture(), art, false)
	if not c.full:
		if c.mode == 0: draw_rect(art, INK, false, 5)
		elif st != 1: _frame(st)
	_data(body)

func _body(b: int) -> void:
	match b:
		1:
			rrect(Rect2(0, 0, W, H), rc, 30)
			halftone(Rect2(0, 330, W, H - 330), rc.darkened(0.3))
			halftone(Rect2(0, 0, W, 130), rc.lightened(0.35), false)
			rrect(Rect2(0, 0, W, H), Color.TRANSPARENT, 30, INK, 10)
		2:
			draw_colored_polygon(steps(Rect2(0, 0, W, H), 14), INK)
			draw_colored_polygon(steps(Rect2(14, 14, W - 28, H - 28), 14), rc.darkened(0.3))
			draw_colored_polygon(steps(Rect2(14, 14, W - 28, H - 42), 14), rc)
			draw_rect(Rect2(56, 14, W - 112, 14), rc.lightened(0.45))
		3:
			rrect(Rect2(0, 0, W, H), Color("0d0b16").lerp(rc, 0.10), 30)
			tube(round_path(Rect2(15, 15, W - 30, H - 30), 24), rc, 9)
		4:
			rrect(Rect2(0, 0, W, H), rc, 30)
			for i in 9: # venature del marmo
				wobble(Vector2(rng.randf_range(0, W), -10), Vector2(rng.randf_range(0, W), H + 10), Color(rc.lightened(0.55) if i % 2 else rc.darkened(0.4), 0.5), rng.randf_range(1.5, 5), 12)
			rrect(Rect2(0, 0, W, H), Color.TRANSPARENT, 30, Color("7a4e12"), 14)
			rrect(Rect2(4, 4, W - 8, H - 8), Color.TRANSPARENT, 26, Color("f3cf6b"), 6)
		5:
			rrect(Rect2(0, 0, W, H), Color("fbf8ee"), 30)
			scribble(Rect2(10, 10, W - 20, H - 20), Color(rc, 0.8), 12, 12)
			sketch_rect(Rect2(12, 12, W - 24, H - 24), rc.darkened(0.45), 4, 2)
		_: rrect(Rect2(0, 0, W, H), rc, 30)

func _frame(st: int) -> void:
	match st:
		0: draw_rect(ART, INK, false, 5)
		2: # gradini
			for k in [[14.0, INK], [0.0, Color("e8e6f0")]]:
				var r := ART.grow(k[0])
				for side in [Rect2(r.position + Vector2(28, 0), Vector2(r.size.x - 56, 14)), Rect2(Vector2(r.position.x + 28, r.end.y - 14), Vector2(r.size.x - 56, 14)), Rect2(r.position + Vector2(0, 28), Vector2(14, r.size.y - 56)), Rect2(Vector2(r.end.x - 14, r.position.y + 28), Vector2(14, r.size.y - 56))]:
					draw_rect(side, k[1])
				for q in [[r.position, 1, 1], [Vector2(r.end.x, r.position.y), -1, 1], [r.end, -1, -1], [Vector2(r.position.x, r.end.y), 1, -1]]:
					if k[0] == 0.0: # angolo coperto dal fondo
						for e in [Rect2(0, 0, 28, 14), Rect2(0, 0, 14, 28)]: draw_rect(Rect2(q[0] + Vector2(e.position.x * q[1], e.position.y * q[2]), Vector2(e.size.x * q[1], e.size.y * q[2])).abs(), INK)
					draw_rect(Rect2(q[0] + Vector2(14 * q[1], 14 * q[2]), Vector2(14 * q[1], 14 * q[2])).abs(), k[1])
		3:
			draw_rect(ART.grow(2), Color("0d0b16"), false, 22)
			tube(round_path(ART.grow(-3), 22), rc.lightened(0.15), 7)
		4: baroque(ART.grow(-2), 15)
		5:
			draw_rect(ART, Color("fbf8ee"), false, 18)
			sketch_rect(ART, Color("3a3a42"), 4, 3)
			for q in [ART.position, ART.end]: # scotch
				draw_set_transform(q, -PI / 4)
				draw_rect(Rect2(-46, -15, 92, 30), Color(0.96, 0.9, 0.62, 0.85))
				draw_set_transform(Vector2.ZERO)

func _data(b: int) -> void:
	var s: Dictionary = CardGen.SETS[c.set_i]
	var f := font(FONTS[b], 700)
	var col := Color.WHITE
	var oc := INK
	if b == 1: # nome in una didascalia
		draw_colored_polygon(PackedVector2Array([Vector2(24, 20), Vector2(402, 14), Vector2(396, 82), Vector2(28, 84)]), INK)
		draw_colored_polygon(PackedVector2Array([Vector2(30, 26), Vector2(396, 20), Vector2(390, 76), Vector2(34, 78)]), Color("fff6d0"))
		text(f, c.name.to_upper(), Vector2(44, 68), 340, 42, INK)
	elif b == 2: ptext(c.name.to_upper(), Vector2(38, 74), 370, 4.5, col)
	elif b == 3: text(f, c.name, Vector2(38, 72), 360, 44, rc.lerp(Color.WHITE, 0.82), HORIZONTAL_ALIGNMENT_LEFT, 12, Color(rc, 0.45))
	elif b == 5: text(f, c.name, Vector2(36, 72), 366, 42, INK, HORIZONTAL_ALIGNMENT_LEFT, 12, Color("fbf8ee"))
	else: text(f, c.name, Vector2(32, 70), 370, 46, col, HORIZONTAL_ALIGNMENT_LEFT, 12, oc)
	type_icon(Vector2(448, 54), 30)
	var sy := 500 if c.full else 572
	_stat(Vector2(66, sy), str(c.atk), Color("e0663a"), true)
	_stat(Vector2(W - 66, sy), str(c.def), Color("3f78b5"), false)
	for i in c.rarity + 1:
		var big: bool = c.full
		var p := Vector2(W / 2 + (i - c.rarity / 2.0) * (76 if big else 44), 608 if big else 594)
		star(p, 48 if big else 25, INK)
		star(p, 35 if big else 17, rc if big else Color("fff3c4"))
	var num := "%s %03d" % [s.code, c.num]
	if b == 2:
		ptext(num, Vector2(44, 680), 150, 2.5, col)
		ptext(c.title, Vector2(190, 680), 276, 2.5, col, HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		if b == 5:
			col = INK
			oc = Color("fbf8ee")
		text(f, num, Vector2(36, 682), 150, 26, col, HORIZONTAL_ALIGNMENT_LEFT, 9, oc)
		text(f, c.title, Vector2(190, 682), 284, 30, col, HORIZONTAL_ALIGNMENT_RIGHT, 9, oc)

func _stat(p: Vector2, t: String, col: Color, attack: bool) -> void:
	for layer in [[1.0, INK], [0.84, col]]:
		var k: float = layer[0] * 46
		if attack: star(p, k * 1.12, layer[1], 8, 0.78)
		else: draw_colored_polygon(PackedVector2Array([p + Vector2(-0.95, -0.85) * k, p + Vector2(0.95, -0.85) * k, p + Vector2(0.95, 0.25) * k, p + Vector2(0, 1.1) * k, p + Vector2(-0.95, 0.25) * k]), layer[1])
	text(font("Bahnschrift", 700), t, p + Vector2(-34, 12), 68, 36, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 7)
