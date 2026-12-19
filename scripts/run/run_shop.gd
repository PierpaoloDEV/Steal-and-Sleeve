class_name RunShop
extends RefCounted
## Un negozio della città nel Run: il suo livello e quali posti degli scaffali hanno ancora
## la bustina (SPEC §3.7). Il posto `i` è lo stesso che la scena mette sullo scaffale.

var data: ShopData

var _on_shelf := PackedByteArray()


func _init(shop_data: ShopData) -> void:
	data = shop_data
	_on_shelf.resize(data.packs)
	_on_shelf.fill(1)


## Bustine ancora sugli scaffali.
func stock() -> int:
	return _on_shelf.count(1)


## Se il posto `spot` ha ancora la sua bustina.
func has_pack(spot: int) -> bool:
	return spot >= 0 and spot < _on_shelf.size() and _on_shelf[spot] == 1


## Toglie la bustina dal posto `spot`. Chi chiama ha già controllato `has_pack`.
func take(spot: int) -> void:
	_on_shelf[spot] = 0


## Rimette la bustina al posto `spot`, rimasto vuoto quando è stata afferrata.
func put_back(spot: int) -> void:
	_on_shelf[spot] = 1
