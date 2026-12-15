# PROTOTIPO USA E GETTA. Retro della carta e disegno della bustina.
extends "res://variant_b.gd"

var kind := "back"

func _init(card: Dictionary = {}, k := "back") -> void:
	kind = k
	super(card)

func _build() -> void:
	if kind == "pack":
		super()
		sv.size = Vector2i(900, 900)

func _draw() -> void:
	var f := font("Bahnschrift", 700)
	if kind == "back":
		rrect(Rect2(0, 0, W, H), Color("2b2250"), 30, Color("f3e6c8"), 16)
		for i in 14:
			for j in 20:
				star(Vector2(20 + i * 38, 20 + j * 38), 5, Color("3f3474"), 4, 0.4)
		rrect(Rect2(16, 16, W - 32, H - 32), Color.TRANSPARENT, 20, Color("f3e6c8"), 5)
		draw_circle(Vector2(W / 2, H / 2), 150, Color("f3e6c8"), true, -1, true)
		draw_circle(Vector2(W / 2, H / 2), 136, Color("e0433f"), true, -1, true)
		text(f, "S&S", Vector2(W / 2 - 130, H / 2 + 42), 260, 120, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 18)
		return
	var s: Dictionary = CardGen.SETS[c.set_i]
	draw_rect(Rect2(0, 0, W, H), s.pal[0])
	for i in 9: # strisce della pellicola
		draw_colored_polygon(PackedVector2Array([Vector2(i * 120 - 300, H), Vector2(i * 120 - 240, H), Vector2(i * 120 + 60, 0), Vector2(i * 120, 0)]), s.pal[0].lightened(0.12))
	draw_texture_rect(sv.get_texture(), Rect2(26, 170, W - 52, W - 52), false)
	draw_rect(Rect2(26, 170, W - 52, W - 52), INK, false, 8)
	for yy in [0.0, H - 34.0]: # saldature
		draw_rect(Rect2(0, yy, W, 34), Color("d8dde6"))
		for i in 43:
			draw_rect(Rect2(i * 12, yy, 5, 34), Color("a9b1bf"))
	text(f, s.name.to_upper(), Vector2(22, 136), W - 44, 64, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 16)
	text(f, "5 CARTE", Vector2(22, H - 52), W - 44, 34, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 10)
