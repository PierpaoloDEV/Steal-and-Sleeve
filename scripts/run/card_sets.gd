class_name CardSets
extends RefCounted
## Dove si trovano i set di carte (SPEC §7.1): gli stessi 11 in ogni città, una risorsa per sigla in
## `data/card_sets/`, `set_` più la sigla in minuscolo (solo `con.tres` non si può: su Windows
## CON è un nome riservato). I salvataggi li ritrovano da qui. Fino alla
## #225 le altre città avevano set rimescolati: `find` li sa ancora rifare per i salvataggi vecchi.

const DIR := "res://data/card_sets/"
## Il set base, l'unico dei negozi di livello 1 (§7.1).
const BASE_ID := "CON"
## Gli 11 set, nell'ordine della tabella di §7.1: dal livello 1 alla Fiera.
const IDS: Array[String] = ["CON", "VER", "PAR", "ELE", "OLT", "SPA", "ABI", "DIV",
		"NOB", "SCA", "INV"]
## Le Leggendarie uniche delle stanze segrete (§7.5): non stanno tra gli 11, quindi nessuno le vende.
const UNIQUE_ID := "UNI"

static var _loaded := {}


## Il set `id`: la sigla, o `city_id` per quelli rimescolati dei salvataggi vecchi; null se non esiste.
static func find(id: String) -> CardSetData:
	if _loaded.has(id):
		return _loaded[id]
	if id.contains("-"):
		return _of_later_city(id)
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


## Le 5 Leggendarie uniche (§7.5).
static func unique_set() -> CardSetData:
	return find(UNIQUE_ID)


## Gli 11 set, nell'ordine di `IDS`.
static func all() -> Array[CardSetData]:
	var sets: Array[CardSetData] = []
	for id in IDS:
		sets.append(find(id))
	return sets


## I set venduti al livello `level` (2 per livello, 1 al livello 1).
static func for_level(level: int) -> Array[CardSetData]:
	return all().filter(func(s: CardSetData) -> bool: return s.level == level)


## L'id di un set rimescolato dei salvataggi vecchi ("VER-2-CON-1-123"): chi, città, dove, livello e
## seed. Basta a rifarlo uguale.
static func city_id(who: String, city: int, where: String, level: int, card_seed: int) -> String:
	return "%s-%d-%s-%d-%d" % [who, city, where, level, card_seed]


static func _of_later_city(id: String) -> CardSetData:
	var parts := id.split("-")
	if parts.size() != 5 or not IDS.has(parts[0]) or not IDS.has(parts[2]):
		return null
	var city := parts[1].to_int()
	var level := parts[3].to_int()
	var card_seed := parts[4].to_int()
	if city < 2 or level < 1 or not CardSetData.RARITY_COUNTS.has(level) \
			or city_id(parts[0], city, parts[2], level, card_seed) != id:
		return null
	var card_set := CardSetData.combine(find(parts[0]).subject, find(parts[2]).place, level, card_seed)
	card_set.id = id
	_loaded[id] = card_set
	return card_set
