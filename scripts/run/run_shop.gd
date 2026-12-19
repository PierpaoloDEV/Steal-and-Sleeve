class_name RunShop
extends RefCounted
## Un negozio della città nel Run: il suo livello e quali posti degli scaffali hanno ancora
## la bustina (SPEC §3.7). Il posto `i` è lo stesso che la scena mette sullo scaffale.
## Tiene anche i richiami presi lì (§4.3): sono del negozio, non del singolo commesso.

## I richiami sono sempre 3, qualunque sia il livello del negozio (§4.3).
const MAX_STRIKES := 3

var data: ShopData
## Richiami presi oggi in questo negozio, da 0 a `MAX_STRIKES`.
var strikes := 0
## Cacciato oggi (§4.2): il negozio resta chiuso per te fino a fine giornata.
var banned := false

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


## Un richiamo in più (flagrante). False, senza cambiare niente, se sono già tutti presi.
func add_strike() -> bool:
	if strikes >= MAX_STRIKES:
		return false
	strikes += 1
	return true


## La mattina il negozio si rifornisce (§3.7): ogni posto degli scaffali ha di nuovo la sua
## bustina.
func restock() -> void:
	_on_shelf.fill(1)


## I richiami si azzerano ogni giornata (§4.3), e il negozio riapre anche per te.
func reset_strikes() -> void:
	strikes = 0
	banned = false


## Il negozio come dati semplici per il salvataggio: il livello si scrive col percorso della
## sua risorsa, gli scaffali come una riga di 0 e 1.
func to_dict() -> Dictionary:
	return {
		"data": data.resource_path,
		"strikes": strikes,
		"banned": banned,
		"on_shelf": "".join(Array(_on_shelf).map(func(b: int) -> String: return str(b))),
	}


## Il negozio di `to_dict`, riletto dal salvataggio. Se i dati non tornano, segna `data`
## come rovinato e restituisce comunque un negozio, che il Run scarterà.
static func from_reader(saved: SaveReader) -> RunShop:
	var path := saved.text("data")
	var shop_data: ShopData = null
	if path.begins_with("res://") and ResourceLoader.exists(path):
		shop_data = load(path) as ShopData
	if shop_data == null:
		saved.fail()
		shop_data = ShopData.new()
	var shop := RunShop.new(shop_data)
	shop.strikes = saved.integer("strikes")
	shop.banned = saved.boolean("banned")
	var shelf := saved.text("on_shelf")
	if shelf.length() != shop._on_shelf.size() or not shelf.replace("0", "").replace("1", "").is_empty() \
			or shop.strikes < 0 or shop.strikes > MAX_STRIKES:
		saved.fail()
	else:
		for i in shelf.length():
			shop._on_shelf[i] = 1 if shelf[i] == "1" else 0
	return shop
