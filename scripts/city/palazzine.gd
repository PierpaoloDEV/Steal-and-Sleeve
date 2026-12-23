class_name Palazzine
extends Node3D
## Una fila di palazzine attaccate l'una all'altra (SPEC §3.1): riempie esattamente il tratto di
## facciata che le si chiede, così nella strada non resta nessun varco. L'origine è sul filo delle
## facciate, a terra; le palazzine guardano +Z e vanno indietro verso -Z, le misure `from` e `to`
## corrono lungo X.
## Ogni palazzina è un muro pieno (la massa, con la collisione) con davanti i pezzi del kit
## `palazzine_kit.tscn`: piano terra, piani, tetto. I pezzi hanno larghezze intere e si allargano o
## si stringono di poco per chiudere giusti. Colori e tetti vengono dal tema della città. Le scelte
## seguono un seme: la stessa fila è sempre uguale.
## Tutta la fila diventa una mesh sola, una superficie per materiale, più una per le ombre; le file già
## fatte si riusano.

const KIT := preload("res://scenes/city/visual/palazzine_kit.tscn")
## Le altezze dei pezzi del kit (`blender/models/palazzine.py`).
const GROUND_HEIGHT := 3.1
const STOREY_HEIGHT := 2.95
## Quanto è profonda una palazzina, tetto compreso.
const DEPTH := 8.4
const SKIN_DEPTH := 0.3
## Una palazzina è larga al massimo così; i pezzi più larghi del kit sono di 8 m.
const MAX_WIDTH := 8.6
const WIDEST_PIECE := 8
## Da questa larghezza in giù ai lati di un negozio non ci sta una palazzina: è un pezzo di quella
## che gli sta sopra.
const NARROW := 2.0
## Ogni tanto un palazzo sale di uno o due piani sopra gli altri, mai due di fila; quelli stretti no,
## sembrerebbero torri.
const TALL_ODDS := 0.45
const TALL_EXTRA := 2
const TALL_FROM := 5.0
## Sotto questa larghezza non resta niente da riempire.
const NOTHING := 0.05
## Di quanto l'occlusore sta dentro ai muri.
const OCCLUDER_INSET := 0.1
## Lo strato delle ombre: ci pensa una mesh a parte, tutta in una superficie, che le lampade dentro i
## negozi saltano (`spare_lamps`). Stanno sotto un soffitto: ridisegnerebbero la fila sei volte per niente.
const SHADOW_LAYER := 1 << 2
## I materiali del kit che fanno da segnaposto per i colori del tema.
const WALL := "plaster_warm"
const ACCENT := "paint_shop"
const ROOF := "roof_slate"

## Il kit, per nome del pezzo, e le file già fuse (`[mesh, mesh dell'ombra]`), per ricetta: la città si
## rifà spesso.
static var _pieces := {}
static var _meshes := {}

var theme: CityTheme
## Le palazzine della fila: ognuna `{from, to, base, top, depth, floors, wall, accent, roof…}`.
var houses: Array[Dictionary] = []

## Se i piani alti possono avere il balcone; no dove davanti c'è un tetto di vetro.
var balconies := true

var _rng := RandomNumberGenerator.new()
var _last_wall := -1


func _init(p_theme: CityTheme = null, p_seed := 0) -> void:
	theme = p_theme
	_rng.seed = hash([p_seed, 134])


## Riempie da `from` a `to` con palazzine larghe al massimo `MAX_WIDTH`, alte da `floors.x` a
## `floors.y` piani, coi palazzi alti (`TALL_ODDS`) se le altezze sono libere. `flat` le vuole tutte col cornicione, `depth` profonde diversamente.
func row(from: float, to: float, floors := Vector2i(2, 3), flat := false, depth := DEPTH) -> void:
	if to - from <= NOTHING:
		return
	var count := ceili((to - from) / MAX_WIDTH)
	var step := (to - from) / count
	# Le divisioni non cadono tutte alla stessa distanza, dove c'è gioco.
	var slack := clampf(MAX_WIDTH - step, 0.0, 0.8) / 2.0
	var left := from
	var after_tall := false
	for i in count:
		var right := to if i == count - 1 else from + step * (i + 1) + _rng.randf_range(-slack, slack)
		var storeys := _rng.randi_range(floors.x, floors.y)
		after_tall = not after_tall and floors.x < floors.y and right - left >= TALL_FROM and _rng.randf() < TALL_ODDS
		if after_tall:
			storeys = floors.y + _rng.randi_range(1, TALL_EXTRA)
		_add(left, right, 0.0, storeys, flat, depth, _next_wall())
		left = right


## Un velo di facciate di tre piani, senza tetto, davanti a un palazzo che c'è già (gli edifici di bordo).
func cover(from: float, to: float) -> Palazzine:
	row(from, to, Vector2i(3, 3), true, SKIN_DEPTH)
	return self


## I piani sopra un negozio o un altro edificio alto `base`: `storeys` piani e il tetto.
func above(from: float, to: float, base: float, storeys := 1, flat := false, depth := DEPTH) -> void:
	_add(from, to, base, storeys, flat, depth, _next_wall())


## Il tratto `from`-`to` di un lotto con in mezzo un negozio largo `shop` (muri compresi) e alto
## `shop_top`: palazzine strette ai lati e piani sopra. Il negozio sta sull'origine.
func around_shop(from: float, to: float, shop: float, shop_top: float, storeys: int, flat := false) -> void:
	var left := -shop / 2.0
	var right := shop / 2.0
	var over := Vector2(left, right)
	if left - from >= NARROW:
		row(from, left, Vector2i(2, 3), flat)
	else:
		over.x = minf(from, left)
	var wall := _next_wall()
	_add(over.x, over.y if to - right >= NARROW else maxf(to, right), shop_top, storeys, flat, DEPTH, wall)
	# Le strisce troppo strette arrivano a terra con lo stesso muro dei piani sopra.
	if left - from < NARROW:
		_add_strip(from, left, shop_top, wall)
	if to - right >= NARROW:
		row(right, to, Vector2i(2, 3), flat)
	else:
		_add_strip(right, to, shop_top, wall)


## Costruisce mesh, collisioni e occlusori delle palazzine scelte.
func finish() -> Palazzine:
	houses.make_read_only()
	var meshes := _meshes_of(houses, theme)
	var mesh := MeshInstance3D.new()
	mesh.name = "Mesh"
	mesh.mesh = meshes[0]
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mesh)
	var shadow := MeshInstance3D.new()
	shadow.name = "Shadow"
	shadow.mesh = meshes[1]
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	shadow.layers = SHADOW_LAYER
	add_child(shadow)
	var body := StaticBody3D.new()
	body.name = "Walls"
	add_child(body)
	for house in houses:
		var size := Vector3(house.to - house.from, house.top - house.base, house.depth)
		var center := Vector3((house.from + house.to) / 2.0, (house.base + house.top) / 2.0, -house.depth / 2.0)
		var box := BoxShape3D.new()
		box.size = size
		var shape := CollisionShape3D.new()
		shape.shape = box
		shape.position = center
		body.add_child(shape)
		var hider := BoxOccluder3D.new()
		hider.size = (size - Vector3.ONE * OCCLUDER_INSET).max(Vector3.ONE * 0.05)
		var occluder := OccluderInstance3D.new()
		occluder.occluder = hider
		occluder.position = center
		add_child(occluder)
	return self


## Le lampade sotto `room` (un negozio) non disegnano l'ombra delle palazzine attorno.
static func spare_lamps(room: Node) -> void:
	for lamp: Light3D in room.find_children("*", "Light3D", true, false):
		lamp.shadow_caster_mask &= ~SHADOW_LAYER


func _next_wall() -> int:
	var count := theme.house_walls.size()
	if _last_wall < 0:
		_last_wall = _rng.randi_range(0, count - 1)
	else:
		_last_wall = (_last_wall + _rng.randi_range(1, count - 1)) % count
	return _last_wall


## Una palazzina di `floors` piani; con `base` a terra il primo è il piano terra.
func _add(from: float, to: float, base: float, floors: int, flat: bool, depth: float, wall: int) -> void:
	var grounded := is_zero_approx(base)
	var top := base + floors * STOREY_HEIGHT + (GROUND_HEIGHT - STOREY_HEIGHT if grounded else 0.0)
	houses.append({
		from = from, to = to, base = base, top = top, depth = depth, floors = floors,
		wall = wall, accent = _rng.randi_range(0, theme.house_accents.size() - 1),
		roof = _rng.randi_range(0, theme.house_roofs.size() - 1),
		flat = flat or theme.house_roof_pitch <= 0.0 or depth < DEPTH or _rng.randf() < theme.house_flat_odds,
		ground = "b" if _rng.randf() < 0.5 else "a",
		first = _rng.randi_range(0, 2), above = _rng.randi_range(0, 2), balconies = balconies,
		extra = _rng.randf(),
	})


func _add_strip(from: float, to: float, top: float, wall: int) -> void:
	if to - from <= NOTHING:
		return
	houses.append({from = from, to = to, base = 0.0, top = top, depth = DEPTH, floors = 0, wall = wall,
			accent = 0, roof = 0, flat = true, ground = "a", first = 0, above = 0, balconies = false, extra = 0.0})


## La mesh della fila `list` e quella della sua ombra, dalle file già fatte se ci sono.
static func _meshes_of(list: Array[Dictionary], p_theme: CityTheme) -> Array:
	var recipe := p_theme.id + var_to_str(list)
	if _meshes.has(recipe):
		return _meshes[recipe]
	if _pieces.is_empty():
		var kit := KIT.instantiate()
		for piece: MeshInstance3D in kit.find_children("*", "MeshInstance3D", true, false):
			_pieces[String(piece.name)] = piece.mesh
		kit.free()
		_pieces["wall"] = BoxMesh.new()
	var tools := {}
	for house in list:
		_build(tools, house, p_theme)
	var mesh := ArrayMesh.new()
	var shadow := SurfaceTool.new()
	for material: Material in tools:
		var tool: SurfaceTool = tools[material]
		tool.set_material(material)
		tool.commit(mesh)
		shadow.append_from(mesh, mesh.get_surface_count() - 1, Transform3D.IDENTITY)
	_meshes[recipe] = [mesh, shadow.commit()]
	return _meshes[recipe]


static func _build(tools: Dictionary, house: Dictionary, p_theme: CityTheme) -> void:
	var colors := {
		WALL: p_theme.house_walls[house.wall],
		ACCENT: p_theme.house_accents[house.accent],
		ROOF: p_theme.house_roofs[house.roof],
	}
	var width: float = house.to - house.from
	var center: float = (house.from + house.to) / 2.0
	var tall: float = house.top - house.base
	var stand := func(x: float, y: float, scale: Vector3) -> Transform3D:
		return Transform3D(Basis.from_scale(scale), Vector3(x, y, 0))
	_put(tools, "wall", Transform3D(Basis.from_scale(Vector3(width, tall, house.depth)),
			Vector3(center, house.base + tall / 2.0, -house.depth / 2.0)), colors)
	# Le strisce accanto a un negozio sono solo muro: un pezzo del kit non ci starebbe.
	if house.floors == 0:
		return
	var spans := ceili(width / MAX_WIDTH)
	var span := width / spans
	var piece := clampi(roundi(span), 1, WIDEST_PIECE)
	for i in spans:
		var x: float = house.from + span * (i + 0.5)
		var stretch := Vector3(span / piece, 1, 1)
		var y: float = house.base
		if is_zero_approx(y):
			_put(tools, "ground_%d_%s" % [piece, house.ground if piece > 2 else "a"], stand.call(x, y, stretch), colors)
			y += GROUND_HEIGHT
		for floor in house.floors if house.base > 0.0 else house.floors - 1:
			# Sopra un negozio niente balcone al primo piano: starebbe sulla sua insegna.
			var style := _storey_style(piece, house.first if floor == 0 else house.above,
					house.balconies and (floor > 0 or house.base == 0.0))
			_put(tools, "storey_%d_%s" % [piece, style], stand.call(x, y, stretch), colors)
			y += STOREY_HEIGHT
		if house.flat:
			_put(tools, "roof_%d_flat" % piece, stand.call(x, house.top, stretch), colors)
			continue
		var pitch := Vector3(1, p_theme.house_roof_pitch, 1)
		_put(tools, "roof_%d_pitched" % piece, stand.call(x, house.top, stretch * pitch), colors)
		if piece >= 6 and house.extra < 0.4:
			_put(tools, "dormer", stand.call(x, house.top, pitch), colors)
		elif piece >= 3:
			_put(tools, "chimney", stand.call(x + (house.extra - 0.7) * piece, house.top, pitch), colors)
	if width >= NARROW:
		for side: float in [house.from + 0.11, house.to - 0.11]:
			_put(tools, "edge", stand.call(side, house.base, Vector3(1, tall, 1)), colors)


## Le varianti di un piano largo `piece`: i pezzi stretti non hanno il balcone.
static func _storey_style(piece: int, pick: int, balcony: bool) -> String:
	if piece == 1:
		return "a"
	if piece < 4 or not balcony:
		return ["a", "c"][pick % 2]
	return ["a", "b", "c"][pick]


static func _put(tools: Dictionary, piece: String, at: Transform3D, colors: Dictionary) -> void:
	var mesh: Mesh = _pieces[piece]
	for surface in mesh.get_surface_count():
		var material := mesh.surface_get_material(surface)
		var slot := WALL if material == null else material.resource_path.get_file().get_basename()
		material = colors.get(slot, material)
		if not tools.has(material):
			tools[material] = SurfaceTool.new()
		(tools[material] as SurfaceTool).append_from(mesh, surface, at)
