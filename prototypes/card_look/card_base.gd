# PROTOTIPO USA E GETTA. Attrezzi da disegno comuni (nessun layout condiviso tra le varianti).
class_name CardBase extends Control

const W := 512.0
const H := 716.0
const INK := Color("241c2b")
var c: Dictionary
static var _fonts := {}

func _init(card: Dictionary = {}) -> void:
	c = card
	size = Vector2(W, H)

static func font(n: String, w := 700) -> Font:
	var k := n + str(w)
	if not _fonts.has(k):
		var f := SystemFont.new()
		f.font_names = PackedStringArray([n, "Segoe UI", "Arial"])
		f.font_weight = w
		_fonts[k] = f
	return _fonts[k]

func text(f: Font, s: String, pos: Vector2, width: float, fs: int, col: Color, al := HORIZONTAL_ALIGNMENT_LEFT, outline := 0, ocol := INK) -> void:
	while fs > 10 and f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > width:
		fs -= 1
	if outline > 0:
		draw_string_outline(f, pos, s, al, width, fs, outline, ocol)
	draw_string(f, pos, s, al, width, fs, col)

func rrect(r: Rect2, col: Color, rad := 18.0, bcol := Color.TRANSPARENT, bw := 0) -> void:
	var sb := StyleBoxFlat.new()
	sb.bg_color = col
	sb.set_corner_radius_all(int(rad))
	sb.border_color = bcol
	sb.set_border_width_all(bw)
	sb.corner_detail = 10
	draw_style_box(sb, r)

func star(p: Vector2, rad: float, col: Color, n := 5, inner := 0.45) -> void:
	var pts := PackedVector2Array()
	for i in n * 2:
		pts.append(p + Vector2.from_angle(-PI / 2 + PI * i / n) * (rad if i % 2 == 0 else rad * inner))
	draw_colored_polygon(pts, col)

func type_icon(p: Vector2, rad: float) -> void:
	draw_circle(p, rad, INK, true, -1, true)
	draw_circle(p, rad * 0.88, CardGen.TYPE_COL[c.type], true, -1, true)
	var q := rad * 0.5
	match c.type:
		0: draw_colored_polygon(PackedVector2Array([p + Vector2(0, -q * 1.2), p + Vector2(q, q * 0.6), p + Vector2(0, q), p + Vector2(-q, q * 0.6)]), Color.WHITE)
		1: draw_circle(p, q * 0.8, Color.WHITE, false, q * 0.5, true)
		2: draw_colored_polygon(PackedVector2Array([p + Vector2(q * 0.4, -q * 1.2), p + Vector2(-q * 0.8, q * 0.2), p + Vector2(-q * 0.05, q * 0.2), p + Vector2(-q * 0.4, q * 1.2), p + Vector2(q * 0.8, -q * 0.2), p + Vector2(q * 0.05, -q * 0.2)]), Color.WHITE)
		3:
			for o in [Vector2(-0.6, 0.4), Vector2(0.6, 0.4), Vector2(0, -0.6)]:
				draw_circle(p + o * q, q * 0.4, Color.WHITE, true, -1, true)
		4: star(p, q * 1.3, Color.WHITE)
		5:
			draw_circle(p + Vector2(0, q * 0.3), q * 0.7, Color.WHITE, true, -1, true)
			draw_colored_polygon(PackedVector2Array([p + Vector2(0, -q * 1.2), p + Vector2(q * 0.63, q * 0.05), p + Vector2(-q * 0.63, q * 0.05)]), Color.WHITE)
