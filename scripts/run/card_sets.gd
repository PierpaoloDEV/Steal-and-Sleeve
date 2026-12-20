class_name CardSets
extends RefCounted
## Dove si trovano i set di carte della prima città (SPEC §7.1): una risorsa per sigla in
## `data/card_sets/`, `set_` più la sigla in minuscolo (solo `con.tres` non si può: su Windows
## CON è un nome riservato). I salvataggi li ritrovano da qui.

const DIR := "res://data/card_sets/"
## Il set base, l'unico dei negozi di livello 1 (§7.1).
const BASE_ID := "CON"
## Gli 11 set della prima città, nell'ordine della tabella di §7.1: dal livello 1 alla Fiera.
## È anche la numerazione dei chi e dei dove (da 0 a 10) per gli abbinamenti delle altre città.
const FIRST_CITY_IDS: Array[String] = ["CON", "VER", "PAR", "ELE", "OLT", "SPA", "ABI", "DIV",
		"NOB", "SCA", "INV"]

static var _loaded := {}


## Il set con la sigla `id`; null se non esiste.
static func find(id: String) -> CardSetData:
	if _loaded.has(id):
		return _loaded[id]
	var path := DIR + "set_" + id.to_lower() + ".tres"
	if id.is_empty() or not id.is_valid_ascii_identifier() or not ResourceLoader.exists(path):
		return null
	var card_set := load(path) as CardSetData
	if card_set != null and card_set.id == id:
		_loaded[id] = card_set
		return card_set
	return null


static func base_set() -> CardSetData:
	return find(BASE_ID)


## Gli 11 set della prima città, nell'ordine di `FIRST_CITY_IDS`.
static func first_city() -> Array[CardSetData]:
	var sets: Array[CardSetData] = []
	for id in FIRST_CITY_IDS:
		sets.append(find(id))
	return sets


## I set della prima città venduti al livello `level` (2 per livello, 1 al livello 1).
static func for_level(level: int) -> Array[CardSetData]:
	return first_city().filter(func(s: CardSetData) -> bool: return s.level == level)
