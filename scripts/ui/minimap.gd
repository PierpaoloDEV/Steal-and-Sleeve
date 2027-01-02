class_name Minimap
extends Control
## La minimappa della città nell'HUD (SPEC §3.1, §10), disegnata a mano su un foglietto
## Cartoleria: la strada con la piazzetta, il tuo negozio con la stellina, la Ferramenta, i lotti (a matita i
## negozi, col contorno leggero le palazzine), le traverse sbarrate finché sono chiuse, il cancello e la
## villa sulla collina. Tu sei la freccetta rossa. I tratti tremolano come a penna, ma sempre
## uguali: il tremolio viene da un seme fisso.
## Entrando in una traversa il foglietto cambia pagina e mostra quella, con la strada da cui si arriva.

## Il foglietto e il pezzo di città che ci sta disegnato sopra (x lungo la strada, z).
const CARD := Vector2(260, 170)
const MARGIN := 24.0
const AREA := Rect2(-44, -58, 202, 116)
## Le pagine delle due traverse, con le stesse proporzioni.
const CROSS_AREAS: Array[Rect2] = [Rect2(-53, -124, 230, 132.25), Rect2(-39, -8, 306, 175.95)]
const PEN := 2.0
## Quanto trema la penna, in pixel, e ogni quanti pixel.
const WOBBLE := 1.2
const WOBBLE_STEP := 9.0
const TILT_DEGREES := -1.5
const ARROW := 9.0

var _city: City
## La pagina che si vede: la traversa dove sei, -1 per la strada principale.
var _page := -1
## Le linee fisse già tremolate: [punti, colore, spessore].
var _strokes: Array = []
## La freccetta sta in un nodo suo che si sposta e basta: ridisegnare il foglietto a ogni fotogramma
## costerebbe quanto un negozio pieno.
var _arrow: Control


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
	if _arrow == null:
		_arrow = Control.new()
		_arrow.name = "Arrow"
		_arrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_arrow.draw.connect(_draw_arrow)
		add_child(_arrow)
	_sketch()


## Dove cade sul foglietto un punto `world` della città, in pixel.
func to_map(world: Vector3) -> Vector2:
	var area := AREA if _page < 0 else CROSS_AREAS[_page]
	var inner := CARD - Vector2.ONE * 2.0 * MARGIN
	var u := (world.x - area.position.x) / area.size.x
	var v := (world.z - area.position.y) / area.size.y
	return Vector2(MARGIN, MARGIN) + Vector2(u, v) * inner


func _process(_delta: float) -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if _arrow == null:
		return
	_arrow.visible = player != null
	if player == null:
		return
	turn_to(City.street_at(player.global_position))
	var ahead := -player.global_basis.z
	# In fondo al casinò (§3.11) saresti fuori dal foglietto: la freccetta si ferma sul bordo.
	_arrow.position = to_map(player.global_position).clamp(Vector2.ONE * ARROW, CARD - Vector2.ONE * ARROW)
	_arrow.rotation = Vector2(ahead.x, ahead.z).angle()


## Gira il foglietto alla pagina della traversa `street`; -1 per la strada principale.
func turn_to(street: int) -> void:
	if street == _page:
		return
	_page = street
	_sketch()


func _draw() -> void:
	var style := Cartoleria.paper(Vector2.ZERO)
	draw_style_box(style, Rect2(Vector2.ZERO, CARD))
	for stroke in _strokes:
		draw_polyline(stroke[0], stroke[1], stroke[2], true)


## Il nastro adesivo che tiene il foglietto, sopra a tutto.
func _draw_tape() -> void:
	draw_set_transform(Vector2(CARD.x / 2.0, 0.0), deg_to_rad(-4.0))
	draw_rect(Rect2(-36, -10, 72, 20), Cartoleria.TAPE)
	draw_set_transform(Vector2.ZERO)


## La freccetta, che punta verso +X.
func _draw_arrow() -> void:
	_arrow.draw_colored_polygon(PackedVector2Array([Vector2(1, 0) * ARROW, Vector2(-0.6, 0.6) * ARROW,
			Vector2(-0.3, 0) * ARROW, Vector2(-0.6, -0.6) * ARROW]), Cartoleria.STAMP_RED)


func _sketch() -> void:
	queue_redraw()
	_strokes.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = 3110
	var ink := Cartoleria.INK
	var faint := Color(ink, 0.45)
	if _page >= 0:
		_sketch_cross_street(rng, _page)
		return
	var half := City.STREET_HALF
	var end := City.GATE_X
	# Le due facciate della strada, interrotte ognuna dalla sua traversa.
	for side: float in [-1.0, 1.0]:
		var from := City.WEST_X
		for street in CrossStreet.X.size():
			if CrossStreet.SIDE[street] != side:
				continue
			var x := CrossStreet.X[street]
			_line(rng, Vector3(from, 0, side * half), Vector3(x - City.CROSS_STREET_WIDTH / 2.0, 0, side * half), ink)
			from = x + City.CROSS_STREET_WIDTH / 2.0
		_line(rng, Vector3(from, 0, side * half), Vector3(end, 0, side * half), ink)
	# La piazzetta in fondo a ovest, con l'aiuola della Statua.
	var square := City.WEST_SQUARE
	for side: float in [-1.0, 1.0]:
		var deep := side * square.size.y / 2.0
		_line(rng, Vector3(square.end.x, 0, side * half), Vector3(square.end.x, 0, deep), ink)
		_line(rng, Vector3(square.end.x, 0, deep), Vector3(square.position.x, 0, deep), ink)
	_line(rng, Vector3(square.position.x, 0, square.position.y), Vector3(square.position.x, 0, square.end.y), ink)
	var middle := Vector3(square.get_center().x, 0, square.get_center().y)
	var bed := PackedVector2Array()
	for i in 13:
		bed.append(to_map(middle + Vector3(4.0, 0, 0).rotated(Vector3.UP, TAU * i / 12.0)))
	_strokes.append([bed, faint, PEN])
	# Una croce sull'imbocco delle traverse ancora chiuse; quelle aperte si vedono cominciare.
	for street in CrossStreet.X.size():
		var x := CrossStreet.X[street]
		var side := CrossStreet.SIDE[street]
		if _city != null and _city.cross_streets[street].is_open():
			for wall: float in [-1.0, 1.0]:
				var corner := Vector3(x + wall * City.CROSS_STREET_WIDTH / 2.0, 0, side * half)
				_line(rng, corner, corner + Vector3(0, 0, side * 14.0), ink)
		else:
			var a := Vector3(x - 3.0, 0, side * (half + 1.0))
			var b := Vector3(x + 3.0, 0, side * (half + 5.0))
			_line(rng, a, b, Cartoleria.STAMP_RED)
			_line(rng, Vector3(b.x, 0, a.z), Vector3(a.x, 0, b.z), Cartoleria.STAMP_RED)
	# Il tuo negozio, la Ferramenta e i lotti.
	_rect(rng, Vector3(0, 0, half + 9.0), Vector2(City.YOUR_SHOP_WIDTH, 18.0), ink)
	_star(rng, to_map(Vector3(0, 0, half + 9.0)))
	_rect(rng, Vector3(0, 0, -half - City.HARDWARE_SIZE.y / 2.0), City.HARDWARE_SIZE, faint)
	for lot in range(1, City.lot_count() + 1):
		_lot(rng, lot, ink, faint)
	# Il cancello e la collinetta con la villa.
	_line(rng, Vector3(end, 0, -half), Vector3(end, 0, half), ink)
	var hill := PackedVector2Array()
	for i in 13:
		var angle := PI / 2.0 + PI * i / 12.0
		var p := Vector3(City.VILLA_X + 22.0 * cos(angle), 0, 24.0 * sin(angle))
		hill.append(to_map(p))
	_strokes.append([_wobble(rng, hill), CityTheme.of_city(_city.run.city).map_color, PEN])
	_rect(rng, Vector3(City.VILLA_X, 0, 0), Vector2(City.VILLA_SIZE.x, City.VILLA_SIZE.z), ink)


## La pagina di una traversa: la strada principale all'imbocco, il passaggio, i 6 lotti e, in fondo alla
## Galleria, la piazza col tendone quando c'è.
func _sketch_cross_street(rng: RandomNumberGenerator, street: int) -> void:
	var ink := Cartoleria.INK
	var faint := Color(ink, 0.45)
	var x := CrossStreet.X[street]
	var side := CrossStreet.SIDE[street]
	var near := side * City.STREET_HALF
	var start := side * CrossStreet.START
	var end := side * CrossStreet.SQUARE_Z
	for wall: float in [-1.0, 1.0]:
		var mouth := x + wall * City.CROSS_STREET_WIDTH / 2.0
		var facade := x + wall * CrossStreet.HALF
		_line(rng, Vector3(x + wall * 40.0, 0, near), Vector3(mouth, 0, near), ink)
		_line(rng, Vector3(mouth, 0, near), Vector3(mouth, 0, start), ink)
		_line(rng, Vector3(mouth, 0, start), Vector3(facade, 0, start), ink)
		_line(rng, Vector3(facade, 0, start), Vector3(facade, 0, end), ink)
	var first := City.lot_count() + street * CrossStreet.LOTS + 1
	for lot in range(first, first + CrossStreet.LOTS):
		_lot(rng, lot, ink, faint)
	if street != Run.CrossStreets.GALLERY:
		_line(rng, Vector3(x - CrossStreet.HALF, 0, end), Vector3(x + CrossStreet.HALF, 0, end), ink)
		return
	_rect(rng, Vector3(x, 0, (CrossStreet.SQUARE_Z + CrossStreet.SQUARE_END) / 2.0),
			Vector2(52, CrossStreet.SQUARE_END - CrossStreet.SQUARE_Z), faint)
	if _city != null and _city.fair != null:
		var size_fair := _city.fair.data.size
		_rect(rng, _city.fair.position, size_fair, Cartoleria.STAMP_RED)
		_star(rng, to_map(_city.fair.position))


## Il lotto `lot`: a matita dentro se c'è un negozio, solo il contorno leggero delle palazzine se no.
func _lot(rng: RandomNumberGenerator, lot: int, ink: Color, faint: Color) -> void:
	var front := City.lot_front(lot)
	# Nelle traverse la facciata corre lungo z.
	var turned := absf(City.lot_inward(lot).x) > 0.5
	if _city != null and lot - 1 < _city.shops.size():
		var shop_size := _city.shops[lot - 1].data.size
		var drawn := Vector2(shop_size.y, shop_size.x) if turned else shop_size
		var center := front + City.lot_inward(lot) * shop_size.y / 2.0
		_rect(rng, center, drawn, ink)
		_hatch(rng, center, drawn)
		return
	var span := City.lot_span(lot)
	var middle := front + City.lot_basis(lot) * Vector3((span.x + span.y) / 2.0, 0, -Palazzine.DEPTH / 2.0)
	var wide := span.y - span.x
	_rect(rng, middle, Vector2(Palazzine.DEPTH, wide) if turned else Vector2(wide, Palazzine.DEPTH), faint)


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
