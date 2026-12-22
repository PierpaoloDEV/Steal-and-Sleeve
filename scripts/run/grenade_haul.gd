class_name GrenadeHaul
extends RefCounted
## Il bottino di una Granata risucchiatutto (SPEC §3.8 B): quanto di un negozio finisce nel vortice.
## La parte presa è quella di pavimento coperta dal vortice, e un box vale le sue bustine:
## `scorta rimasta × min(1, π·raggio² ÷ superficie)`. I box si prendono solo interi: quello che
## non basta per un box si prende in bustine sfuse. Al Megastore il vortice passa da un piano
## all'altro, quindi conta la superficie della pianta.

## Bustine sfuse e box risucchiati.
var packs := 0
var boxes := 0


## Quante bustine sono in tutto, contando quelle dentro i box.
func total() -> int:
	return packs + boxes * Box.PACKS


## La parte di un negozio di `area` m² coperta da un vortice di raggio `radius`, da 0 a 1.
static func share(radius: float, area: float) -> float:
	return minf(1.0, PI * radius * radius / area) if area > 0.0 else 0.0


## Il bottino in un negozio di `area` m² dove restano `pack_stock` bustine e `box_stock` box da
## prendere.
static func of(pack_stock: int, box_stock: int, radius: float, area: float) -> GrenadeHaul:
	var part := share(radius, area)
	var out := GrenadeHaul.new()
	# Il margine è per gli arrotondamenti: tutto un negozio è tutto, non un box in meno.
	out.boxes = floori(box_stock * part + 1e-6)
	var wanted := roundi((pack_stock + box_stock * Box.PACKS) * part)
	out.packs = clampi(wanted - out.boxes * Box.PACKS, 0, pack_stock)
	return out
