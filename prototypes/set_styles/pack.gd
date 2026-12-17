# PROTOTIPO USA E GETTA. La bustina. A = stessa confezione per tutti, B = stessa confezione con cornice dello stile,
# C = confezione propria dello stile (materiale, forma, scritta).
extends "res://card.gd"

var s: Dictionary

func _draw() -> void:
	rng.seed = c.seed
	s = CardGen.SETS[c.set_i]
	rc = s.pal[0]
	if c.mode < 2 or c.style == 0:
		_foil()
		return
	var t := sv.get_texture()
	var n: String = s.name.to_upper()
	var a: Color = s.pal[0]
	var b: Color = s.pal[1]
	if c.set_i == 6: # Abissi: tubo magenta, per non confondersi con lo Spazio
		a = s.pal[1]
		b = s.pal[2]
	match c.style:
		1: # copertina di un albo a fumetti
			draw_rect(Rect2(0, 0, W, H), INK)
			draw_rect(Rect2(10, 10, W - 20, H - 20), s.bg[0])
			draw_texture_rect(t, Rect2(10, 150, W - 20, W - 20), false)
			draw_rect(Rect2(10, 640, W - 20, 66), a)
			draw_colored_polygon(PackedVector2Array([Vector2(10, 10), Vector2(W - 10, 10), Vector2(W - 10, 150), Vector2(10, 196)]), INK)
			draw_colored_polygon(PackedVector2Array([Vector2(10, 10), Vector2(W - 10, 10), Vector2(W - 10, 138), Vector2(10, 184)]), a)
			_two(n, 78, 62, 58, Color("ffe14a"), INK, "Comic Sans MS", -0.07)
			star(Vector2(402, 622), 96, INK, 12, 0.72)
			star(Vector2(402, 622), 84, Color("ffe14a"), 12, 0.72)
			text(font("Comic Sans MS"), "5", Vector2(352, 634), 100, 64, INK, HORIZONTAL_ALIGNMENT_CENTER)
			text(font("Comic Sans MS"), "CARTE!", Vector2(342, 660), 120, 27, INK, HORIZONTAL_ALIGNMENT_CENTER)
		2: # scatola da videogioco
			draw_colored_polygon(steps(Rect2(0, 0, W, H), 16), INK)
			draw_colored_polygon(steps(Rect2(16, 16, W - 32, H - 32), 16), a)
			draw_rect(Rect2(64, 16, W - 128, 16), a.lightened(0.5))
			draw_rect(Rect2(32, 160, W - 64, W - 64), INK)
			draw_texture_rect(t, Rect2(48, 176, W - 96, W - 96), false)
			var w2 := _split(n)
			ptext(w2[0], Vector2(48, 82), W - 96, 5, Color("ffe14a"), HORIZONTAL_ALIGNMENT_CENTER)
			ptext(w2[1], Vector2(48, 136), W - 96, 4, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER)
			for i in 5: draw_rect(Rect2(64 + i * 36, 628, 26, 36), Color("ffe14a"))
			ptext("5 CARTE", Vector2(256, 660), 200, 4, Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT)
		3: # pellicola nera con insegna al neon
			draw_rect(Rect2(0, 0, W, H), Color("0b0913"))
			_seals(Color("2a2638"), Color("16131f"))
			draw_texture_rect(t, Rect2(34, 190, W - 68, W - 68), false)
			draw_rect(Rect2(34, 190, W - 68, W - 68), Color("0b0913"), false, 26)
			tube(round_path(Rect2(34, 190, W - 68, W - 68), 40), a, 9)
			var f := font("Bahnschrift", 400)
			var w2 := _split(n)
			for i in 2:
				var q := [Vector2(24, 104), Vector2(24, 160)]
				var cc: Color = [b, a][i]
				var fs: int = [66, 46][i]
				for o in [30, 18, 9]: text(f, w2[i], q[i], W - 48, fs, Color.TRANSPARENT, HORIZONTAL_ALIGNMENT_CENTER, o, Color(cc, 0.22))
				text(f, w2[i], q[i], W - 48, fs, cc.lerp(Color.WHITE, 0.7), HORIZONTAL_ALIGNMENT_CENTER, 4, cc)
			text(f, "5 CARTE", Vector2(24, H - 42), W - 48, 24, b.lerp(Color.WHITE, 0.6), HORIZONTAL_ALIGNMENT_CENTER, 8, Color(b, 0.5))
		4: # busta di velluto con cornice barocca e ceralacca
			var vel: Color = s.bg[1].darkened(0.45) if s.bg[1].get_luminance() > 0.3 else s.bg[1].lightened(0.06)
			draw_rect(Rect2(0, 0, W, H), vel)
			for i in 12:
				for j in 17: star(Vector2(22 + i * 43 + (j % 2) * 21, 20 + j * 43), 11, vel.lightened(0.12), 4, 0.35)
			gold_rect(Rect2(12, 12, W - 24, H - 24), 10)
			var ar := Rect2(76, 190, 360, 360)
			draw_texture_rect(t, ar, false)
			baroque(ar, 26, 1.5)
			_two(n, 82, 136, 52, Color("f3cf6b"), Color("3a2406"), "Georgia", 0)
			var p := Vector2(W / 2, 630)
			star(p, 60, Color("7d1522"), 14, 0.88)
			draw_circle(p, 42, Color("a82434"), true, -1, true)
			text(font("Georgia"), "V", p + Vector2(-40, 18), 80, 52, Color("e88a90"), HORIZONTAL_ALIGNMENT_CENTER)
		5: # busta di carta da pacchi con un foglio attaccato
			draw_rect(Rect2(0, 0, W, H), Color("c79f6b"))
			for i in 60: draw_line(Vector2(rng.randf() * W, rng.randf() * H), Vector2(rng.randf() * W, rng.randf() * H), Color(0.45, 0.3, 0.15, 0.06), 2)
			draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(W, 0), Vector2(W, 40), Vector2(W / 2, 64), Vector2(0, 40)]), Color("b58a56"))
			draw_set_transform(Vector2(W / 2, 410), -0.035)
			draw_texture_rect(t, Rect2(-215, -215, 430, 430), false)
			sketch_rect(Rect2(-215, -215, 430, 430), Color("3a3a42"), 4, 2)
			draw_rect(Rect2(-60, -240, 120, 42), Color(0.96, 0.9, 0.62, 0.85))
			draw_set_transform(Vector2.ZERO)
			scribble(Rect2(24, 62, W - 48, 104), Color(a, 0.85), 11, 10)
			_two(n, 112, 156, 54, Color.WHITE, INK, "Segoe Print", 0)
			text(font("Segoe Print"), "5 carte (giuro)", Vector2(30, 690), W - 60, 44, INK, HORIZONTAL_ALIGNMENT_CENTER)

func _split(n: String) -> Array:
	var i := n.find(" ")
	if n.begins_with("SPAZIO"): i = n.rfind(" ")
	return [n.substr(0, i), n.substr(i + 1)]

func _two(n: String, y1: float, y2: float, fs: int, col: Color, oc: Color, fn: String, rot: float) -> void:
	var w2 := _split(n)
	draw_set_transform(Vector2(0, 14 if rot != 0 else 0), rot)
	text(font(fn), w2[0], Vector2(24, y1), W - 48, fs, col, HORIZONTAL_ALIGNMENT_CENTER, 14, oc)
	if rot != 0: y2 = y1 + 50
	text(font(fn), w2[1], Vector2(24, y2), W - 48, int(fs * 0.72), Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 12, oc)
	draw_set_transform(Vector2.ZERO)

func _seals(a: Color, b: Color) -> void:
	for yy in [0.0, H - 34.0]:
		draw_rect(Rect2(0, yy, W, 34), a)
		for i in 43: draw_rect(Rect2(i * 12, yy, 5, 34), b)

func _foil() -> void:
	draw_rect(Rect2(0, 0, W, H), s.pal[0])
	for i in 9:
		draw_colored_polygon(PackedVector2Array([Vector2(i * 120 - 300, H), Vector2(i * 120 - 240, H), Vector2(i * 120 + 60, 0), Vector2(i * 120, 0)]), s.pal[0].lightened(0.12))
	var ar := Rect2(32, 180, W - 64, W - 64)
	draw_texture_rect(sv.get_texture(), ar, false)
	if c.mode == 0 or c.style == 0: draw_rect(ar, INK, false, 8)
	elif c.style == 1:
		draw_rect(ar, Color.WHITE, false, 24)
		draw_rect(ar, INK, false, 12)
	else:
		draw_set_transform(Vector2(0, 84))
		_frame(c.style)
		draw_set_transform(Vector2.ZERO)
	_seals(Color("d8dde6"), Color("a9b1bf"))
	_two(s.name.to_upper(), 96, 146, 58, Color.WHITE, INK, "Bahnschrift", 0)
	text(font("Bahnschrift"), "5 CARTE", Vector2(22, H - 44), W - 44, 30, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 10)
