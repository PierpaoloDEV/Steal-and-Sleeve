# PROTOTIPO USA E GETTA. Attrezzi da disegno: testo, forme, cornici dei sei stili.
class_name CardBase extends Control

const W := 512.0
const H := 716.0
const INK := Color("241c2b")
const FONTS := ["Bahnschrift", "Comic Sans MS", "Consolas", "Bahnschrift", "Georgia", "Segoe Print"]
var c: Dictionary
var rng := RandomNumberGenerator.new()
static var _fonts := {}

static func font(n: String, w := 700, aa := true) -> Font:
	var k := n + str(w) + str(aa)
	if not _fonts.has(k):
		var f := SystemFont.new()
		f.font_names = PackedStringArray([n, "Segoe UI", "Arial"])
		f.font_weight = w
		if not aa:
			f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
			f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
		_fonts[k] = f
	return _fonts[k]

func text(f: Font, s: String, pos: Vector2, width: float, fs: int, col: Color, al := HORIZONTAL_ALIGNMENT_LEFT, outline := 0, ocol := INK) -> void:
	while fs > 10 and f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > width:
		fs -= 1
	if outline > 0:
		draw_string_outline(f, pos, s, al, width, fs, outline, ocol)
	draw_string(f, pos, s, al, width, fs, col)

# Testo a pixel: carattere senza sfumature disegnato piccolo e ingrandito
func ptext(s: String, pos: Vector2, width: float, px: float, col: Color, al := HORIZONTAL_ALIGNMENT_LEFT, outline := true) -> void:
	var f := FontVariation.new()
	f.base_font = font("Consolas", 700, false)
	f.spacing_glyph = 1
	while px > 2 and f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x * px > width:
		px -= 0.5
	if outline:
		for o in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1)]:
			draw_set_transform(pos + o * px, 0, Vector2(px, px))
			draw_string(f, Vector2.ZERO, s, al, width / px, 12, INK)
	draw_set_transform(pos, 0, Vector2(px, px))
	draw_string(f, Vector2.ZERO, s, al, width / px, 12, col)
	draw_set_transform(Vector2.ZERO)

func rrect(r: Rect2, col: Color, rad := 18.0, bcol := Color.TRANSPARENT, bw := 0) -> void:
	var sb := StyleBoxFlat.new()
	sb.bg_color = col
	sb.draw_center = col.a > 0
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
	star(p, rad * 0.55, Color.WHITE, 3 + c.type)

# rettangolo con gli angoli a gradini
func steps(r: Rect2, k: float, n := 3) -> PackedVector2Array:
	var q := PackedVector2Array()
	for i in n:
		q.append(Vector2(i, n - i) * k)
		q.append(Vector2(i + 1, n - i) * k)
	q.append(Vector2(n, 0) * k)
	var out := PackedVector2Array()
	for corner in 4:
		var part := PackedVector2Array()
		for v in q:
			match corner:
				0: part.append(r.position + v)
				1: part.append(Vector2(r.end.x - v.x, r.position.y + v.y))
				2: part.append(r.end - v)
				3: part.append(Vector2(r.position.x + v.x, r.end.y - v.y))
		if corner % 2 == 1: part.reverse()
		out.append_array(part)
	return out

func tube(pts: PackedVector2Array, col: Color, w := 7.0) -> void:
	for l in [[4.2, 0.10], [3.0, 0.16], [2.0, 0.3], [1.3, 0.8]]:
		draw_polyline(pts, Color(col, l[1]), w * l[0], true)
	draw_polyline(pts, col.lerp(Color.WHITE, 0.75), w * 0.6, true)

func round_path(r: Rect2, rad: float) -> PackedVector2Array:
	var mid := Vector2(r.position.x + r.size.x / 2, r.position.y)
	var out := PackedVector2Array([mid])
	var cs := [Vector2(r.end.x - rad, r.position.y + rad), r.end - Vector2(rad, rad), Vector2(r.position.x + rad, r.end.y - rad), r.position + Vector2(rad, rad)]
	for i in 4:
		for j in 9:
			out.append(cs[i] + Vector2.from_angle(-PI / 2 + i * PI / 2 + j * PI / 16) * rad)
	out.append(mid)
	return out

func wobble(a: Vector2, b: Vector2, col: Color, w := 3.0, amp := 3.0) -> void:
	var pts := PackedVector2Array()
	var n := int(a.distance_to(b) / 26) + 2
	for i in n + 1:
		pts.append(a.lerp(b, i / float(n)) + Vector2(rng.randf_range(-amp, amp), rng.randf_range(-amp, amp)))
	draw_polyline(pts, col, w, true)

func sketch_rect(r: Rect2, col: Color, w := 3.0, times := 2) -> void:
	for i in times:
		var q := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
		for k in 4:
			var d: Vector2 = (q[(k + 1) % 4] - q[k]).normalized() * rng.randf_range(2, 14)
			wobble(q[k] - d, q[(k + 1) % 4] + d, col, w)

func scribble(r: Rect2, col: Color, gap := 9.0, w := 7.0) -> void: # colorato a matita, avanti e indietro
	var pts := PackedVector2Array()
	var t := 0.0
	var i := 0
	while t < r.size.x + r.size.y:
		var a := Vector2(minf(t, r.size.x), maxf(0, t - r.size.x))
		var b := Vector2(maxf(0, t - r.size.y), minf(t, r.size.y))
		var j := Vector2(rng.randf_range(-4, 4), rng.randf_range(-4, 4))
		pts.append(r.position + (a if i % 2 else b) + j)
		pts.append(r.position + (b if i % 2 else a) - j)
		t += gap
		i += 1
	draw_polyline(pts, col, w, true)

func halftone(r: Rect2, col: Color, from_bottom := true, g := 15.0, mx := 0.62) -> void:
	var y := 0
	while y * g * 0.5 < r.size.y:
		var k := y * g * 0.5 / r.size.y
		if not from_bottom: k = 1 - k
		var x := 0.0 if y % 2 else g / 2
		while x < r.size.x:
			if k > 0.15: draw_circle(r.position + Vector2(x, y * g * 0.5), g * mx * (k - 0.1) * 0.9, col, true, -1, true)
			x += g
		y += 1

func gold_rect(r: Rect2, w: float) -> void:
	var cols := [Color("5c3a0c"), Color("b27c1e"), Color("f3cf6b"), Color("fff0b8"), Color("d39a2e"), Color("7a4e12")]
	for i in cols.size():
		draw_rect(r.grow(w - w * i / cols.size()), cols[i], false, w / cols.size() + 1)

func baroque(r: Rect2, w := 16.0, orn := 1.0) -> void:
	gold_rect(r, w)
	var mids := [Vector2(r.get_center().x, r.position.y), Vector2(r.get_center().x, r.end.y), Vector2(r.position.x, r.get_center().y), Vector2(r.end.x, r.get_center().y)]
	for i in 4:
		for k in [-1.0, 1.0]:
			var d := Vector2(k, 0) if i < 2 else Vector2(0, k)
			_scroll(mids[i] + d * 26 * orn, 13 * orn, k * (1 if i in [0, 3] else -1))
		_gem(mids[i], 13 * orn)
	for q in [[r.position, 1, 1], [Vector2(r.end.x, r.position.y), -1, 1], [r.end, -1, -1], [Vector2(r.position.x, r.end.y), 1, -1]]:
		var o: Vector2 = q[0]
		for v in [Vector2(34, 0), Vector2(62, 0), Vector2(0, 34), Vector2(0, 62)]:
			_scroll(o + Vector2(v.x * q[1], v.y * q[2]) * orn, (15 if v.length() < 40 else 10) * orn, q[1] * q[2])
		_gem(o, 21 * orn)

func _gem(p: Vector2, r: float) -> void:
	for l in [[1.0, "5c3a0c"], [0.86, "d39a2e"], [0.55, "fff0b8"], [0.4, "b27c1e"]]:
		draw_circle(p, r * l[0], Color(l[1]), true, -1, true)

func _scroll(p: Vector2, r: float, dir: float) -> void:
	for l in [[r * 0.75, "5c3a0c"], [r * 0.45, "e8b94c"], [r * 0.15, "fff0b8"]]:
		var pts := PackedVector2Array()
		for i in 22:
			pts.append(p + Vector2.from_angle(i * 0.42 * dir) * r * (1.0 - i * 0.04))
		draw_polyline(pts, Color(l[1]), l[0], true)
