class_name Backroom
extends RefCounted
## Le misure del retrobottega (SPEC §6.1): una griglia di celle da 1,5 m che cresce a ogni
## espansione. Ogni livello ha la sua stanza (`backroom_l<n>.tscn`), grande quanto dice qui: il
## tuo negozio la attacca dietro il muro di mezzo e, quando la compri, sposta i muri da una
## all'altra (`YourShop`). Dal Capannone +1 in poi la stanza è quella del Capannone allungata
## (`build`).
## **Si allarga ai due lati finché può:** verso il primo negozio della strada si ferma a
## `STREET_SIDE_CELLS`, il confine del tuo lotto; da lì in poi cresce solo dall'altra parte.

## Il lato di una cella, in metri.
const CELL := 1.5
## Le celle di ogni livello, larghezza × profondità.
const CELLS := {
	1: Vector2i(4, 4), 2: Vector2i(6, 6), 3: Vector2i(10, 8),
	4: Vector2i(14, 11), 5: Vector2i(20, 15), 6: Vector2i(24, 19),
}
## Quante celle ci stanno al massimo a sinistra del centro (x negative), dalla parte del lotto
## accanto (`City`): più in là la stanza finirebbe dentro il primo negozio.
const STREET_SIDE_CELLS := 9
## Le stanze disegnate: `backroom_l<n>.tscn`. L'elenco è scritto qui, non letto dalla
## cartella, così funziona anche nel gioco esportato.
const SCENE := "res://scenes/home/visual/backroom_l%d.tscn"
const SCENE_LEVELS: Array[int] = [1, 2, 3, 4, 5, 6]
## I muri che si spostano quando la stanza si allarga, nella scena di ogni livello.
const MOVING_WALLS: Array[String] = ["LeftWall", "RightWall", "BackWall"]
## I pezzi davanti che chiudono la stanza dove è più larga del locale: scorrono col loro muro.
const FRONT_STUBS := {"FrontWallLeft": "LeftWall", "FrontWallRight": "RightWall"}


## Le celle del livello `level` (larghezza × profondità); dal 7 in poi +4 per lato a livello.
static func cells(level: int) -> Vector2i:
	if CELLS.has(level):
		return CELLS[level]
	if level > 6:
		return CELLS[6] + Vector2i(4, 4) * (level - 6)
	return Vector2i.ZERO


## Quanto è grande la stanza del livello `level`, in metri (larghezza × profondità).
static func size(level: int) -> Vector2:
	return Vector2(cells(level)) * CELL


## Quante celle della stanza di livello `level` stanno a sinistra del centro del muro di mezzo.
static func left_cells(level: int) -> int:
	return mini(cells(level).x / 2, STREET_SIDE_CELLS)


## Quanto sta a destra del centro del muro di mezzo il centro della stanza, in metri: 0 finché si
## allarga uguale ai due lati.
static func center_x(level: int) -> float:
	return (cells(level).x / 2.0 - left_cells(level)) * CELL


## Il livello della stanza disegnata da cui viene quella di livello `level`: la sua, o l'ultima
## che c'è.
static func scene_level(level: int) -> int:
	var best := SCENE_LEVELS[0]
	for have in SCENE_LEVELS:
		if have <= level:
			best = have
	return best


## La scena da cui viene la stanza di un retrobottega di livello `level`.
static func scene(level: int) -> PackedScene:
	return load(SCENE % scene_level(level)) as PackedScene


## La stanza per un retrobottega di livello `level`, grande quanto deve: oltre il Capannone, la
## sua allungata di quanto manca.
static func build(level: int) -> Node3D:
	var room := scene(level).instantiate() as Node3D
	var drawn := scene_level(level)
	if level > drawn:
		var grown := size(level) - size(drawn)
		_stretch(room, grown.x, grown.y)
	return room


## Allarga la stanza `room` di `wide` metri verso destra e di `deep` verso il fondo: i muri si
## allungano e si spostano, il garage segue il muro di fondo, le lampade si allontanano; i
## rivestimenti e le travi prendono altri moduli.
static func _stretch(room: Node3D, wide: float, deep: float) -> void:
	var before: Vector3 = (room.get_node("InteriorMax") as Node3D).position \
			- (room.get_node("InteriorMin") as Node3D).position
	var left: float = (room.get_node("InteriorMin") as Node3D).position.x
	for lamp: Node3D in room.find_children("Lamp*", "OmniLight3D", false, false):
		lamp.position.x = left + (lamp.position.x - left) * (before.x + wide) / before.x
		lamp.position.z *= (before.z + deep) / before.z
		(lamp as OmniLight3D).omni_range += maxf(wide, deep) / 4.0
	for path in ["Floor", "Roof"]:
		_grow_box(room.get_node(path), Vector3(wide, 0, deep), Vector3(wide, 0, -deep) / 2.0)
	_grow_box(room.get_node("LeftWall"), Vector3(0, 0, deep), Vector3(0, 0, -deep / 2.0))
	_grow_box(room.get_node("RightWall"), Vector3(0, 0, deep), Vector3(wide, 0, -deep / 2.0))
	_grow_box(room.get_node("FrontWallRight"), Vector3(wide, 0, 0), Vector3(wide / 2.0, 0, 0))
	_grow_box(room.get_node("BackWall/Right"), Vector3(wide, 0, 0), Vector3(wide / 2.0, 0, 0))
	for path in ["LeftWall/Trim", "RightWall/Trim"]:
		_repeat(room.get_node(path), Vector2(deep, 0))
	for path in ["FrontWallRight/Trim", "BackWall/Right/Trim"]:
		_repeat(room.get_node(path), Vector2(wide, 0))
	for path in ["Roof/Beams", "Roof/Neons"]:
		_repeat(room.get_node(path), Vector2(wide, deep))
	(room.get_node("BackWall") as Node3D).position.z -= deep
	(room.get_node("InteriorMin") as Node3D).position.z -= deep
	(room.get_node("InteriorMax") as Node3D).position.x += wide


## Allunga di `more` la scatola `node` (la sua mesh e la sua collisione) e la sposta di `move`.
static func _grow_box(node: Node3D, more: Vector3, move: Vector3) -> void:
	node.position += move
	var mesh := (node if node is MeshInstance3D else node.get_node("Mesh")) as MeshInstance3D
	mesh.mesh = mesh.mesh.duplicate()
	(mesh.mesh as BoxMesh).size += more
	var shape := node.get_node_or_null("Shape") as CollisionShape3D
	if shape != null:
		shape.shape = shape.shape.duplicate()
		(shape.shape as BoxShape3D).size += more


## Aggiunge moduli al rivestimento `trim` di una parete, o di un soffitto, cresciuta di `more` metri
## lungo i suoi moduli e lungo le sue file, e già spostata di metà. La scena dice in `step` il passo
## dei moduli e delle file (negativo se vanno all'indietro) e in `count` quanti sono.
static func _repeat(trim: MultiMeshInstance3D, more: Vector2) -> void:
	var step: Vector2 = trim.get_meta("step")
	var count: Vector2i = trim.get_meta("count")
	# Il primo modulo resta all'inizio della parete, che si è allontanato dal centro.
	trim.position -= trim.basis * Vector3(more.x * signf(step.x), 0, more.y * signf(step.y)) / 2.0
	count.x += floori(more.x / absf(step.x) + 0.001)
	if step.y != 0.0:
		count.y += floori(more.y / absf(step.y) + 0.001)
	trim.multimesh = trim.multimesh.duplicate()
	trim.multimesh.instance_count = count.x * count.y
	for i in trim.multimesh.instance_count:
		var at := Vector3(i % count.x * step.x, 0, i / count.x * step.y)
		trim.multimesh.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
	trim.set_meta("count", count)


# --- le celle ----------------------------------------------------------------------------
# Una cella è un `Vector2i(x, z)` che non cambia quando la stanza si allarga, così i pezzi
# piazzati restano dove sono (§6.1): `x` va da sinistra a destra con lo 0 subito a destra del
# centro del muro di mezzo, `z` dal muro di mezzo (0) verso il fondo. Nello spazio della stanza
# (origine al centro del muro di mezzo, la stanza verso -Z) la cella (x, z) copre
# x·1,5…(x+1)·1,5 di traverso e −z·1,5…−(z+1)·1,5 in profondità.

## Le celle contro il muro di mezzo dove stanno banco da lavoro e leggio, e quelle del passaggio
## dal locale: non si costruisce lì in nessun livello.
const BENCH_CELLS: Array[Vector2i] = [Vector2i(0, 0), Vector2i(1, 0)]
const DOORWAY_CELLS: Array[Vector2i] = [Vector2i(-2, 0), Vector2i(-1, 0)]
## Le colonne del varco del garage nel muro di fondo: la loro cella in fondo resta libera. Dal
## livello `WIDE_GARAGE_LEVEL` la porta è più larga.
const GARAGE_COLUMNS: Array[int] = [-1, 0]
const WIDE_GARAGE_COLUMNS: Array[int] = [-2, -1, 0, 1]
const WIDE_GARAGE_LEVEL := 4


## Se la cella `cell` sta dentro la stanza del livello `level`.
static func in_room(level: int, cell: Vector2i) -> bool:
	var count := cells(level)
	var left := left_cells(level)
	return cell.x >= -left and cell.x < count.x - left and cell.y >= 0 and cell.y < count.y


## Le celle fisse del livello `level` (§6.1): banco e leggio, il passaggio dal locale e il varco
## del garage. Ci si cammina, ma non ci si costruisce.
static func fixed_cells(level: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	out.append_array(BENCH_CELLS)
	out.append_array(DOORWAY_CELLS)
	for x in (WIDE_GARAGE_COLUMNS if level >= WIDE_GARAGE_LEVEL else GARAGE_COLUMNS):
		out.append(Vector2i(x, cells(level).y - 1))
	return out


## Se un pezzo sulle celle `own` stava bene nella stanza di livello `level` dei salvataggi di
## prima (allargata uguale ai due lati, con la porta del garage stretta) e adesso non più.
static func was_buildable(level: int, own: Array[Vector2i]) -> bool:
	var count := cells(level)
	var fixed := fixed_cells(level)
	var fits_now := true
	for cell in own:
		if cell.x < -count.x / 2 or cell.x >= count.x / 2 or cell.y < 0 or cell.y >= count.y \
				or cell in BENCH_CELLS or cell in DOORWAY_CELLS \
				or (cell.x in GARAGE_COLUMNS and cell.y == count.y - 1):
			return false
		if not in_room(level, cell) or cell in fixed:
			fits_now = false
	return not fits_now


## Il centro della cella `cell` a terra, nello spazio della stanza.
static func cell_center(cell: Vector2i) -> Vector3:
	return Vector3((cell.x + 0.5) * CELL, 0.0, -(cell.y + 0.5) * CELL)


## La cella che contiene il punto `local` (nello spazio della stanza), dentro la stanza o no.
static func cell_at(local: Vector3) -> Vector2i:
	return Vector2i(floori(local.x / CELL), floori(-local.z / CELL))
