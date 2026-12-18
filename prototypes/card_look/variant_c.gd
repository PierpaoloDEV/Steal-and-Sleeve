# PROTOTIPO USA E GETTA. C - Mostriciattolo a pixel: nessuna parte disegnata, solo regole (maschera casuale specchiata).
# Rarità = colore di tutta la carta + stelle; più è rara, più la creatura è grande.
extends CardBase

func _draw() -> void:
	var s: Dictionary = CardGen.SETS[c.set_i]
	var rc: Color = CardGen.RAR_COL[c.rarity]
	var f := font("Consolas", 700)
	rrect(Rect2(0, 0, W, H), rc, 30)
	var r := RandomNumberGenerator.new()
	r.seed = c.seed
	# cielo a blocchi nei colori del set
	var box := Rect2(0, 32, 512, 576) if c.full else Rect2(32, 96, 448, 448)
	var rows := int(box.size.y / 32)
	for gy in rows:
		for gx in int(box.size.x / 32):
			var t := gy / float(rows) + r.randf_range(-0.12, 0.12)
			var col: Color = s.bg[0] if t < 0.45 else (s.bg[0].lerp(s.bg[1], 0.5) if t < 0.75 else s.bg[1])
			draw_rect(Rect2(box.position + Vector2(gx, gy) * 32, Vector2(32, 32)), col)
	var n: int = [10, 12, 14, 16, 18, 20][c.rarity]
	var px := floorf(box.size.x * 0.9 / 20.0)
	_sprite(r, n, px, Vector2(W / 2, box.end.y - px))
	text(f, c.name, Vector2(32, 74), 370, 46, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, 12)
	type_icon(Vector2(448, 58), 30)
	for i in c.rarity + 1:
		var p := Vector2(W / 2 + (i - c.rarity / 2.0) * 58, 592)
		star(p, 30, INK)
		star(p, 21, Color("fff3c4"))
	text(f, "%s %03d" % [s.code, c.num], Vector2(36, 676), 160, 28, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, 9)
	text(f, c.title, Vector2(200, 676), 276, 28, Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT, 9)

func _sprite(r: RandomNumberGenerator, n: int, px: float, foot: Vector2) -> void:
	var h := n / 2
	var g := {}
	# maschera casuale su mezza griglia, più densa al centro, poi due passate di automa cellulare
	for y in n:
		for x in h:
			var d := Vector2(x / float(h), (y - n * 0.5) / (n * 0.55)).length()
			g[Vector2i(x, y)] = r.randf() < 1.05 - d * 0.75
	for _i in 2:
		var g2 := {}
		for k in g:
			var cnt := 0
			for dx in range(-1, 2):
				for dy in range(-1, 2):
					if g.get(Vector2i(absi(k.x + dx), k.y + dy), false):
						cnt += 1
			g2[k] = cnt >= 5
		g = g2
	for y in range(int(n * 0.3), int(n * 0.75)): # tronco sempre pieno
		for x in maxi(2, n / 5):
			g[Vector2i(x, y)] = true
	var foot_x := maxi(1, n / 6)
	for y in range(int(n * 0.7), n):
		g[Vector2i(foot_x, y)] = true
	var horn := r.randi() % 3
	for i in 3:
		g[Vector2i([foot_x + 1, i + 1, foot_x + i][horn], maxi(0, int(n * 0.3) - 3 + i))] = true
	var at := func(x: int, y: int) -> Rect2:
		return Rect2(foot + Vector2(x * px, (y - n) * px), Vector2(px + 0.5, px + 0.5))
	var o := px * 0.45
	for k in g:
		if g[k]:
			for x in [k.x, -k.x - 1]:
				draw_rect(at.call(x, k.y).grow(o), INK)
	for k in g:
		if g[k]:
			var col: Color = c.col
			if not g.get(k + Vector2i(0, -1), false):
				col = col.lightened(0.3)
			elif not g.get(k + Vector2i(0, 1), false) or not g.get(k + Vector2i(1, 0), false):
				col = col.darkened(0.3)
			elif (k.x * 3 + k.y * 2 + c.num) % 7 == 0:
				col = c.col2
			for x in [k.x, -k.x - 1]:
				draw_rect(at.call(x, k.y), col)
	# occhi e bocca
	var ey := int(n * 0.38)
	var es := 2 if n < 16 else 3
	for sx in [-1, 1]:
		for a in es:
			for b in es:
				var x: int = a + (0 if c.eyes == 1 else 1)
				draw_rect(at.call(x if sx > 0 else -x - 1, ey + b), INK if a <= es - 2 and b >= es - 1 else Color.WHITE)
	for x in range(-2, 2):
		draw_rect(at.call(x, ey + es + 1), Color.WHITE if c.mouth % 2 and (x == -2 or x == 1) else Color("5a1826"))
