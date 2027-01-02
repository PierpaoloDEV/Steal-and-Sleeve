class_name ShelfUnit
extends RefCounted
## Un mobile di scaffali come si vede nel negozio (SPEC §3.7): quello lungo copre tre scaffali
## affiancati, quello piccolo uno. Le regole continuano a contare per scaffale da
## `ShopData.PACKS_PER_SHELF` bustine (`Shop.shelves_of`); qui si decide solo quale mobile li mostra e
## su quale `PackSpot` sta ogni bustina.
## Le Vecchie edizioni (§7.1) hanno mobili loro, così la targa sta su un mobile intero.

const SMALL := preload("res://scenes/city/visual/shelf.tscn")
const LONG := preload("res://scenes/city/visual/shelf_long.tscn")
## Quanti scaffali affiancati copre il mobile lungo.
const LONG_BAYS := 3
## Quanto può scostarsi uno scaffale dal passo `Shop.SHELF_STEP` ed essere ancora "affiancato".
const GAP_MARGIN := 0.05

## Gli scaffali coperti (indici in `Shop.shelves_of`), da sinistra a destra guardando il fronte.
var shelves: Array[int] = []
## Dove sta il mobile, nello spazio del negozio.
var transform := Transform3D.IDENTITY


## La scena del mobile.
func scene() -> PackedScene:
	return LONG if shelves.size() == LONG_BAYS else SMALL


## Il segnaposto della bustina `pack` (da 0) dello scaffale `shelf`.
func pack_spot(shelf: int, pack: int) -> String:
	return "PackSpot%d" % (shelves.find(shelf) * ShopData.PACKS_PER_SHELF + pack)


## I mobili del negozio `data`: ogni fila di scaffali affiancati è fatta di mobili lunghi, coi piccoli
## ai capi per quelli che avanzano.
## Lo scaffale `alone` ha sempre un mobile piccolo tutto suo: è quello che copre il passaggio segreto.
static func units_of(data: ShopData, alone := -1) -> Array[ShelfUnit]:
	var placed := Shop.shelves_of(data)
	@warning_ignore("integer_division")
	var first_old := (data.packs - data.old_edition_packs()) / ShopData.PACKS_PER_SHELF
	var lanes := {}
	for i in placed.size():
		var t := placed[i]
		var key := [roundi(rad_to_deg(t.basis.get_euler().y)), snappedf(t.origin.dot(t.basis.z), 0.01),
				snappedf(t.origin.y, 0.01), i >= first_old]
		if not lanes.has(key):
			lanes[key] = []
		lanes[key].append(i)
	var out: Array[ShelfUnit] = []
	for lane: Array in lanes.values():
		var along := func(i: int) -> float: return placed[i].origin.dot(placed[i].basis.x)
		lane.sort_custom(func(a: int, b: int) -> bool: return along.call(a) < along.call(b))
		var row: Array[int] = []
		for i: int in lane:
			if i == alone:
				_split(row, placed, out)
				row.clear()
				_split([i] as Array[int], placed, out)
				continue
			if not row.is_empty() and along.call(i) - along.call(row.back()) > Shop.SHELF_STEP + GAP_MARGIN:
				_split(row, placed, out)
				row.clear()
			row.append(i)
		_split(row, placed, out)
	return out


## Divide la fila `row` in mobili e li aggiunge a `out`.
static func _split(row: Array[int], placed: Array[Transform3D], out: Array[ShelfUnit]) -> void:
	var sizes: Array[int] = []
	@warning_ignore("integer_division")
	sizes.resize(row.size() / LONG_BAYS)
	sizes.fill(LONG_BAYS)
	var spare := row.size() % LONG_BAYS
	if spare > 0:
		sizes.push_front(1)
	if spare > 1:
		sizes.push_back(1)
	var at := 0
	for size in sizes:
		var unit := ShelfUnit.new()
		unit.shelves = row.slice(at, at + size)
		@warning_ignore("integer_division")
		unit.transform = placed[unit.shelves[size / 2]]
		out.append(unit)
		at += size
