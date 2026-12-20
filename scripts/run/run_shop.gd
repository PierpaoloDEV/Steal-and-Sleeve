class_name RunShop
extends RefCounted
## Un negozio della città nel Run: il suo livello e quali posti degli scaffali hanno ancora
## la bustina (SPEC §3.7). Il posto `i` è lo stesso che la scena mette sullo scaffale.
## Tiene anche i richiami presi lì (§4.3): sono del negozio, non del singolo commesso.
## Le bustine della mattina vengono tutte da `stock_seed` (§12.4): il contenuto di ognuna è
## deciso quando compare sullo scaffale, e per salvarle basta quel numero.

## I richiami sono sempre 3, qualunque sia il livello del negozio (§4.3).
const MAX_STRIKES := 3
## I nomi dei negozi, sempre questi e in quest'ordine: il negozio `i` del Run si chiama
## `NAMES[i]`, e dopo l'ultimo si ricomincia dal primo. Sono nomi propri: non si traducono.
const NAMES: Array[String] = [
	"Il Mazzo", "Carte & Co.", "Pianeta Carte", "Jolly Carte", "Il Collezionista",
	"Mondo Figurine", "Carta Vincente", "Asso Pigliatutto", "Il Doppione", "Bottega delle Carte",
]

var data: ShopData
## Il nome del negozio, da `NAMES`: lo leggono resoconto serale e insegne.
var shop_name := ""
## Richiami presi oggi in questo negozio, da 0 a `MAX_STRIKES`.
var strikes := 0
## Cacciato oggi (§4.2): il negozio resta chiuso per te fino a fine giornata.
var banned := false
## Il seed delle bustine messe sugli scaffali stamattina.
var stock_seed := 0

var _on_shelf := PackedByteArray()


func _init(shop_data: ShopData, p_name := "", p_stock_seed := 0) -> void:
	data = shop_data
	shop_name = p_name
	_on_shelf.resize(data.packs)
	restock(p_stock_seed)


## Il nome del negozio `index` del Run: sempre lo stesso, dalla lista `NAMES`.
static func name_for(index: int) -> String:
	return NAMES[posmod(index, NAMES.size())]


## Bustine ancora sugli scaffali.
func stock() -> int:
	return _on_shelf.count(1)


## I posti degli scaffali che hanno ancora la bustina, in ordine.
func filled_spots() -> PackedInt32Array:
	var out := PackedInt32Array()
	for spot in _on_shelf.size():
		if _on_shelf[spot] == 1:
			out.append(spot)
	return out


## Se il posto `spot` ha ancora la sua bustina.
func has_pack(spot: int) -> bool:
	return spot >= 0 and spot < _on_shelf.size() and _on_shelf[spot] == 1


## La bustina al posto `spot`, con il contenuto deciso stamattina: chiederla di nuovo dà le
## stesse carte. Serve al Radar, e a chi la prende.
func pack_at(spot: int) -> Pack:
	return Pack.new(data.sold_set(), hash([stock_seed, spot]))


## Toglie la bustina dal posto `spot` e la restituisce. Chi chiama ha già controllato
## `has_pack`.
func take(spot: int) -> Pack:
	_on_shelf[spot] = 0
	return pack_at(spot)


## Rimette la bustina al posto `spot`, rimasto vuoto quando è stata afferrata.
func put_back(spot: int) -> void:
	_on_shelf[spot] = 1


## Un richiamo in più (flagrante). False, senza cambiare niente, se sono già tutti presi.
func add_strike() -> bool:
	if strikes >= MAX_STRIKES:
		return false
	strikes += 1
	return true


## La mattina il negozio si rifornisce (§3.7): ogni posto degli scaffali ha di nuovo una
## bustina, nuova, che viene da `p_stock_seed`.
func restock(p_stock_seed: int) -> void:
	stock_seed = p_stock_seed
	_on_shelf.fill(1)


## I richiami si azzerano ogni giornata (§4.3), e il negozio riapre anche per te.
func reset_strikes() -> void:
	strikes = 0
	banned = false


## Il negozio come dati semplici per il salvataggio: il livello si scrive col percorso della
## sua risorsa, gli scaffali come una riga di 0 e 1, il seed come testo.
func to_dict() -> Dictionary:
	return {
		"data": data.resource_path,
		"strikes": strikes,
		"banned": banned,
		"on_shelf": "".join(Array(_on_shelf).map(func(b: int) -> String: return str(b))),
		"stock_seed": str(stock_seed),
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
	var shop := RunShop.new(shop_data, "", saved.big_integer("stock_seed"))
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
