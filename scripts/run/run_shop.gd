class_name RunShop
extends RefCounted
## Un negozio della città nel Run: il suo livello e quali posti degli scaffali hanno ancora
## la bustina (SPEC §3.7). Il posto `i` è lo stesso che la scena mette sullo scaffale.
## Tiene anche i richiami presi lì (§4.3): sono del negozio, non del singolo commesso.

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

var _on_shelf := PackedByteArray()


func _init(shop_data: ShopData, p_name := "") -> void:
	data = shop_data
	shop_name = p_name
	_on_shelf.resize(data.packs)
	_on_shelf.fill(1)


## Il nome del negozio `index` del Run: sempre lo stesso, dalla lista `NAMES`.
static func name_for(index: int) -> String:
	return NAMES[posmod(index, NAMES.size())]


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
