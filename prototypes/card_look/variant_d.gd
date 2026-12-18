# PROTOTIPO USA E GETTA. D - Scelta dell'utente: layout di C (tutta la carta ha il colore della rarità + stelle)
# con le creature 3D di B. L'errore di stampa è un dato sbagliato (nome, numeri, illustrazione), non un filtro.
extends "res://variant_b.gd"

const ART := Rect2(32, 96, 448, 448)
const ART_FULL := Rect2(0, 0, W, H) # la Full art copre tutta la carta

func _build() -> void:
	super()
	if c.full:
		sv.size = Vector2i(1024, 1432)
		for n in sv.get_children():
			if n is Camera3D: # creatura più in alto: sotto servono stelle e testi
				n.fov = 37
				n.v_offset = -0.45
		return
	sv.size = Vector2i(896, 896)
	for n in sv.get_children():
		if n is Camera3D: # inquadratura quadrata, con spazio per le antenne
			n.fov = 31
			n.position.y = 2.4
			n.rotation_degrees.x = -4

func _draw() -> void:
	var s: Dictionary = CardGen.SETS[c.set_i]
	var rc: Color = CardGen.RAR_COL[c.rarity]
	var f := font("Bahnschrift", 700)
	var kind: String = c.get("misprint", "")
	rrect(Rect2(0, 0, W, H), rc, 30)
	var art := ART_FULL if c.full else ART
	if kind == "art":
		draw_set_transform(art.get_center(), PI, Vector2.ONE)
		draw_texture_rect(sv.get_texture(), Rect2(-art.size / 2, art.size), false)
		draw_set_transform(Vector2.ZERO)
	else:
		draw_texture_rect(sv.get_texture(), art, false)
	if not c.full:
		draw_rect(art, INK, false, 5)
	var nm: String = c.name
	if kind == "name":
		nm = nm[0] + nm[2] + nm[1] + nm[3] + nm[3] + nm.substr(5)
	text(f, nm, Vector2(32, 70), 370, 46, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, 12)
	type_icon(Vector2(448, 54), 30)
	var atk := str(c.atk)
	var def := str(c.hp)
	if kind == "stats":
		atk = "-7"
		def = "9999"
	_stat(Vector2(66, 500 if c.full else 572), atk, Color("e0663a"), true)
	_stat(Vector2(W - 66, 500 if c.full else 572), def, Color("3f78b5"), false)
	for i in c.rarity + 1:
		if c.full: # senza bordo colorato la rarità sta tutta nelle stelle: grandi e del suo colore
			var q := Vector2(W / 2 + (i - c.rarity / 2.0) * 76, 608)
			star(q, 48, INK)
			star(q, 35, rc)
		else:
			var p := Vector2(W / 2 + (i - c.rarity / 2.0) * 44, 594)
			star(p, 25, INK)
			star(p, 17, Color("fff3c4"))
	text(f, "%s %03d" % [s.code, c.num], Vector2(34, 684), 150, 26, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, 9)
	text(f, c.title, Vector2(190, 684), 288, 30, Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT, 9)
	if c.get("copy", false):
		draw_set_transform(Vector2(W / 2, 330), -0.32)
		rrect(Rect2(-170, -56, 340, 112), Color(1, 1, 1, 0.55), 14, Color("c22f2f"), 10)
		text(f, "COPIA", Vector2(-160, 32), 320, 92, Color("c22f2f"), HORIZONTAL_ALIGNMENT_CENTER)
		draw_set_transform(Vector2.ZERO)

# Attacco = gettone arancione con punta, Difesa = scudo blu: si distinguono anche senza colore.
func _stat(p: Vector2, t: String, col: Color, attack: bool) -> void:
	for layer in [[1.0, INK], [0.84, col]]:
		var k: float = layer[0] * 46
		if attack:
			star(p, k * 1.12, layer[1], 8, 0.78)
		else:
			draw_colored_polygon(PackedVector2Array([p + Vector2(-0.95, -0.85) * k, p + Vector2(0.95, -0.85) * k, p + Vector2(0.95, 0.25) * k, p + Vector2(0, 1.1) * k, p + Vector2(-0.95, 0.25) * k]), layer[1])
	text(font("Bahnschrift", 700), t, p + Vector2(-34, 12), 68, 36, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, 7)
