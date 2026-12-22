class_name KeySpot
extends Resource
## Un punto del negozio dove può essere nascosta la chiave della vetrinetta (SPEC §3.6, §12.3):
## quale oggetto la nasconde e dove sta. I punti di ogni livello sono in `ShopData.key_spots`.

## Il nome del posto, come chiave di traduzione: lo dice la Soffiata ("sotto la cassa").
@export var name_key := ""
## La scena visiva dell'oggetto (§12.6), col segnaposto `KeySpot` dove sta la chiave.
@export_file("*.tscn") var scene := ""
## Dove sta nel negozio, in metri dal centro del pavimento, e di quanti gradi è girato.
@export var position := Vector3.ZERO
@export var turn_degrees := 0.0
## Quanto occupa a terra (larghezza × profondità): i commessi ci girano attorno. Zero se non
## intralcia (lo zerbino, la giacca appesa).
@export var footprint := Vector2.ZERO


## Dove sta nello spazio del negozio.
func transform() -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(turn_degrees)), position)
