extends Control
## PROTOTIPO USA E GETTA. Variante A: la ruota che compare tenendo premuto Tab.
## Il mouse muove un puntatore invisibile: anello interno = categorie, fuori = i pezzi della categoria.

const D := preload("res://data.gd")
const R0 := 55.0
const R1 := 140.0
const RT := 262.0
const TILE := Vector2(146, 60)

var m: Node # main
var ptr := Vector2.ZERO
var cat := 0
var hover := -1
var font: Font


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	position = Vector2.ZERO
	size = Vector2(1280, 720)
	font = ThemeDB.fallback_font


func ang(i: int) -> float:
	return -PI / 2 + i * TAU / D.CATS.size()


func tiles() -> Array:
	var ids := []
	for i in m.pieces.size():
		if m.pieces[i].cat == cat:
			ids.append(i)
	var out := []
	var step := (TILE.x + 10) / RT
	for k in ids.size():
		var a := ang(cat) + (k - (ids.size() - 1) / 2.0) * step
		out.append({"i": ids[k], "pos": Vector2.from_angle(a) * RT})
	return out


func move(rel: Vector2) -> void:
	ptr += rel * 0.8
	if ptr.length() > 330:
		ptr = ptr.normalized() * 330
	var l := ptr.length()
	if l > R0:
		var best := 0
		var bd := 99.0
		for i in D.CATS.size():
			var d := absf(angle_difference(ptr.angle(), ang(i)))
			if d < bd:
				bd = d
				best = i
		var far := absf(angle_difference(ptr.angle(), ang(cat))) > 1.3
		if l < R1 + 25 or far:
			cat = best
	hover = -1
	if l > R1 + 25:
		var bd := 1e9
		for t in tiles():
			var d: float = (t.pos - ptr).length()
			if d < bd:
				bd = d
				hover = t.i
	queue_redraw()


func ctext(p: Vector2, t: String, s: int, c: Color, w := 240.0) -> void:
	draw_string(font, Vector2(p.x - w / 2, p.y + s * 0.35), t, HORIZONTAL_ALIGNMENT_CENTER, w, s, c)


func sector(i: int, col: Color) -> void:
	var pts := PackedVector2Array()
	var a0 := ang(i) - PI / D.CATS.size() + 0.03
	var a1 := ang(i) + PI / D.CATS.size() - 0.03
	var c := size / 2
	for k in 13:
		pts.append(c + Vector2.from_angle(lerpf(a0, a1, k / 12.0)) * R1)
	for k in 13:
		pts.append(c + Vector2.from_angle(lerpf(a1, a0, k / 12.0)) * R0)
	draw_colored_polygon(pts, col)


func _draw() -> void:
	var c := size / 2
	draw_circle(c, 340, Color(0, 0, 0, 0.45))
	for i in D.CATS.size():
		var col: Color = D.CAT_COL[i]
		sector(i, col.lightened(0.25) if i == cat else col.darkened(0.25))
		ctext(c + Vector2.from_angle(ang(i)) * (R0 + R1) / 2, D.CATS[i], 15, Color.WHITE, 110)
	for t in tiles():
		var p: Dictionary = m.pieces[t.i]
		var locked: bool = p.lv > m.level
		var r := Rect2(c + t.pos - TILE / 2, TILE)
		var sb := StyleBoxFlat.new()
		sb.set_corner_radius_all(8)
		sb.bg_color = Color("3a3d42") if locked else (D.CAT_COL[p.cat] as Color).darkened(0.1 if p.own > 0 else 0.45)
		if t.i == hover:
			sb.border_color = Color("ffdd33")
			sb.set_border_width_all(3)
		draw_style_box(sb, r)
		var fc := Color(1, 1, 1, 0.45) if locked or p.own == 0 else Color.WHITE
		ctext(r.get_center() + Vector2(0, -12), p.n, 12, fc, TILE.x - 6)
		ctext(r.get_center() + Vector2(0, 11), m.status(t.i), 15 if p.own > 0 and not locked else 12, fc, TILE.x - 6)
	# centro: dettagli del pezzo sotto il puntatore
	draw_circle(c, R0 - 4, Color(0, 0, 0, 0.7))
	if hover >= 0:
		var p: Dictionary = m.pieces[hover]
		ctext(c + Vector2(0, -R1 - 60), "%s  ·  %d×%d celle" % [p.n, p.w, p.d], 18, Color.WHITE, 500)
		ctext(c + Vector2(0, -R1 - 36), m.action_hint(hover), 14, Color("ffdd33"), 600)
	ctext(c, "Tab", 14, Color(1, 1, 1, 0.6), 80)
	ctext(c + Vector2(0, 360 - 18), "Soldi: %s   ·   Catalogo online: %s" % [D.euro(m.money), "sì" if m.online else "no"], 14, Color.WHITE, 500)
	draw_circle(c + ptr, 6, Color("ffdd33"))
