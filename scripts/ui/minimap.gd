class_name Minimap
extends Control
## La minimappa della città nell'HUD (SPEC §3.1, §10), disegnata a mano su un foglietto
## Cartoleria: la strada, il tuo negozio con la stellina, la Ferramenta, i lotti (pieni i
## negozi, a tratteggio quelli in affitto), le traverse sbarrate, il cancello e la villa
## sulla collina. Tu sei la freccetta rossa. I tratti tremolano come a penna, ma sempre
## uguali: il tremolio viene da un seme fisso.

## Il foglietto e il pezzo di città che ci sta disegnato sopra (x lungo la strada, z).
const CARD := Vector2(260, 170)
const MARGIN := 24.0
const AREA := Rect2(-14, -46, 160, 92)
const PEN := 2.0
## Quanto trema la penna, in pixel, e ogni quanti pixel.
const WOBBLE := 1.2
const WOBBLE_STEP := 9.0
const TILT_DEGREES := -1.5
const ARROW := 9.0

var _city: City
## Le linee fisse già tremolate: [punti, colore, spessore].
var _strokes: Array = []


## Disegna la città `city`; da chiamare quando i negozi cambiano.
func setup(city: City) -> void:
	_city = city
	custom_minimum_size = CARD
	size = CARD
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	pivot_offset = CARD / 2.0
	rotation_degrees = TILT_DEGREES
	if not draw.is_connected(_draw_tape):
		draw.connect(_draw_tape)
	_sketch()
	queue_redraw()


## Dove cade sul foglietto un punto `world` della città, in pixel.
func to_map(world: Vector3) -> Vector2:
	var inner := CARD - Vector2.ONE * 2.0 * MARGIN
	var u := (world.x - AREA.position.x) / AREA.size.x
	var v := (world.z - AREA.position.y) / AREA.size.y
	return Vector2(MARGIN, MARGIN) + Vector2(u, v) * inner


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var style := Cartoleria.paper(Vector2.ZERO)
	draw_style_box(style, Rect2(Vector2.ZERO, CARD))
	for stroke in _strokes:
		draw_polyline(stroke[0], stroke[1], stroke[2], true)
	_draw_player()


## Il nastro adesivo che tiene il foglietto, sopra a tutto.
func _draw_tape() -> void:
	draw_set_transform(Vector2(CARD.x / 2.0, 0.0), deg_to_rad(-4.0))
	draw_rect(Rect2(-36, -10, 72, 20), Cartoleria.TAPE)
	draw_set_transform(Vector2.ZERO)


func _draw_player() -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player == null:
		return
	var at := to_map(player.global_position)
	var ahead := -player.global_basis.z
	var forward := Vector2(ahead.x, ahead.z).normalized()
	if forward == Vector2.ZERO:
		forward = Vector2.UP
	var right := forward.orthogonal()
	var points := PackedVector2Array([at + forward * ARROW, at - forward * ARROW * 0.6 + right * ARROW * 0.6,
			at - forward * ARROW * 0.3, at - forward * ARROW * 0.6 - right * ARROW * 0.6])
	draw_colored_polygon(points, Cartoleria.STAMP_RED)


func _sketch() -> void:
	_strokes.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = 3110
	var ink := Cartoleria.INK
	var faint := Color(ink, 0.45)
	var half := City.STREET_HALF
	var end := City.GATE_X
	# Le due facciate della strada, interrotte dalle traverse.
	for side: float in [-1.0, 1.0]:
		var from := City.WEST_X
		for x: float in [City.COMICS_STREET_X, City.GALLERY_X]:
			_line(rng, Vector3(from, 0, side * half), Vector3(x - City.CROSS_STREET_WIDTH / 2.0, 0, side * half), ink)
			from = x + City.CROSS_STREET_WIDTH / 2.0
		_line(rng, Vector3(from, 0, side * half), Vector3(end, 0, side * half), ink)
	# Le traverse sbarrate: una croce a ogni imbocco.
	for x: float in [City.COMICS_STREET_X, City.GALLERY_X]:
		for side: float in [-1.0, 1.0]:
			var a := Vector3(x - 1.5, 0, side * (half + 1.0))
			var b := Vector3(x + 1.5, 0, side * (half + 5.0))
			_line(rng, a, b, Cartoleria.STAMP_RED)
			_line(rng, Vector3(b.x, 0, a.z), Vector3(a.x, 0, b.z), Cartoleria.STAMP_RED)
	# Il tuo negozio, la Ferramenta e i lotti.
	_rect(rng, Vector3(0, 0, half + 9.0), Vector2(City.YOUR_SHOP_WIDTH, 18.0), ink)
	_star(rng, to_map(Vector3(0, 0, half + 9.0)))
	_rect(rng, Vector3(0, 0, -half - City.HARDWARE_SIZE.y / 2.0), City.HARDWARE_SIZE, faint)
	for lot in range(1, City.lot_count() + 1):
		var front := City.lot_front(lot)
		var side := signf(front.z)
		var owned := _city != null and lot - 1 < _city.shops.size()
		if owned:
			var shop_size: Vector2 = _city.shops[lot - 1].data.size
			_rect(rng, front + Vector3(0, 0, side * shop_size.y / 2.0), shop_size, ink)
			_hatch(rng, front + Vector3(0, 0, side * shop_size.y / 2.0), shop_size)
		else:
			_dashed_rect(front + Vector3(0, 0, side * 6.0), Vector2(City.LOT_WIDTH - 4.0, 12.0), faint)
	# Il cancello e la collinetta con la villa.
	_line(rng, Vector3(end, 0, -half), Vector3(end, 0, half), ink)
	var hill := PackedVector2Array()
	for i in 13:
		var angle := PI / 2.0 + PI * i / 12.0
		var p := Vector3(City.VILLA_X + 22.0 * cos(angle), 0, 24.0 * sin(angle))
		hill.append(to_map(p))
	_strokes.append([_wobble(rng, hill), Color(0.3, 0.5, 0.25), PEN])
	_rect(rng, Vector3(City.VILLA_X, 0, 0), Vector2(City.VILLA_SIZE.x, City.VILLA_SIZE.z), ink)


func _line(rng: RandomNumberGenerator, a: Vector3, b: Vector3, color: Color) -> void:
	_strokes.append([_wobble(rng, PackedVector2Array([to_map(a), to_map(b)])), color, PEN])


func _rect(rng: RandomNumberGenerator, center: Vector3, rect_size: Vector2, color: Color) -> void:
	var h := Vector3(rect_size.x / 2.0, 0, rect_size.y / 2.0)
	var corners := PackedVector2Array([
		to_map(center + Vector3(-h.x, 0, -h.z)), to_map(center + Vector3(h.x, 0, -h.z)),
		to_map(center + Vector3(h.x, 0, h.z)), to_map(center + Vector3(-h.x, 0, h.z)),
		to_map(center + Vector3(-h.x, 0, -h.z)),
	])
	_strokes.append([_wobble(rng, corners), color, PEN])


func _dashed_rect(center: Vector3, rect_size: Vector2, color: Color) -> void:
	var h := Vector3(rect_size.x / 2.0, 0, rect_size.y / 2.0)
	var corners: Array[Vector3] = [center + Vector3(-h.x, 0, -h.z), center + Vector3(h.x, 0, -h.z),
			center + Vector3(h.x, 0, h.z), center + Vector3(-h.x, 0, h.z)]
	for i in 4:
		var a := corners[i]
		var b := corners[(i + 1) % 4]
		var dashes := 4
		for d in dashes:
			var from := a.lerp(b, float(d) / dashes)
			var to := a.lerp(b, (d + 0.5) / dashes)
			_strokes.append([PackedVector2Array([to_map(from), to_map(to)]), color, PEN * 0.75])


## Il tratteggio a matita dentro un negozio posseduto.
func _hatch(rng: RandomNumberGenerator, center: Vector3, rect_size: Vector2) -> void:
	var h := Vector3(rect_size.x / 2.0, 0, rect_size.y / 2.0)
	var lines := 4
	for i in lines:
		var t := (i + 0.5) / lines
		var a := center + Vector3(-h.x + rect_size.x * t, 0, -h.z)
		var b := center + Vector3(-h.x, 0, -h.z + rect_size.y * t)
		_strokes.append([_wobble(rng, PackedVector2Array([to_map(a), to_map(b)])),
				Color(Cartoleria.INK, 0.35), PEN * 0.6])


func _star(rng: RandomNumberGenerator, at: Vector2) -> void:
	var points := PackedVector2Array()
	for i in 11:
		var r := 7.0 if i % 2 == 0 else 3.0
		var angle := -PI / 2.0 + i * PI / 5.0
		points.append(at + Vector2(cos(angle), sin(angle)) * r)
	_strokes.append([_wobble(rng, points), Cartoleria.STAMP_RED, PEN])


## La spezzata `points` ripassata a mano: ogni tratto lungo si spezza e trema un po'.
func _wobble(rng: RandomNumberGenerator, points: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in points.size():
		if i > 0:
			var a := points[i - 1]
			var b := points[i]
			var steps := maxi(1, ceili(a.distance_to(b) / WOBBLE_STEP))
			var normal := (b - a).normalized().orthogonal()
			for s in range(1, steps):
				out.append(a.lerp(b, float(s) / steps) + normal * rng.randf_range(-WOBBLE, WOBBLE))
		out.append(points[i] + Vector2(rng.randf_range(-WOBBLE, WOBBLE), rng.randf_range(-WOBBLE, WOBBLE)) * 0.5)
	return out
