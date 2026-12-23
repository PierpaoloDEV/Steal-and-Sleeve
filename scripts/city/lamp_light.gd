class_name LampLight
extends Resource
## Come si accendono le lampade di un gruppo in un preset di luce (`LightPreset`): tutte le
## luci della scena nel gruppo `group` prendono questo colore e questa energia.

## Il gruppo delle luci: `street_lamps`, `shop_lamps`, `megastore_lamps`, `your_shop_lamps`, `backroom_lamps`.
@export var group: StringName
@export var color := Color.WHITE
## 0 spegne la lampada.
@export_range(0.0, 8.0) var energy := 1.0
