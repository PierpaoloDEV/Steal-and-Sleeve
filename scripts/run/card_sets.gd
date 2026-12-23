class_name CardSets
extends RefCounted
## Dove si trovano i set di carte (SPEC §7.1). Quelli della prima città sono nei dati: una risorsa per sigla in
## `data/card_sets/`, `set_` più la sigla in minuscolo (solo `con.tres` non si può: su Windows
## CON è un nome riservato). I salvataggi li ritrovano da qui. Quelli
## delle altre città si fanno dal seed della partita (`of_city`).

const DIR := "res://data/card_sets/"
## Il set base, l'unico dei negozi di livello 1 (§7.1).
const BASE_ID := "CON"
## Gli 11 set della prima città, nell'ordine della tabella di §7.1: dal livello 1 alla Fiera.
## È anche la numerazione dei chi e dei dove (da 0 a 10) per gli abbinamenti delle altre città.
const FIRST_CITY_IDS: Array[String] = ["CON", "VER", "PAR", "ELE", "OLT", "SPA", "ABI", "DIV",
		"NOB", "SCA", "INV"]

## In quante città il chi incontra ogni volta un dove diverso; poi gli abbinamenti ricominciano.
const PAIRINGS := 10

static var _loaded := {}
## I set di ogni città dopo la prima, per seed e città.
static var _cities := {}


## Il set `id`: la sigla per quelli della prima città, `city_id` per gli altri; null se non esiste.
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


## Gli 11 set della prima città, nell'ordine di `FIRST_CITY_IDS`.
static func first_city() -> Array[CardSetData]:
	var sets: Array[CardSetData] = []
	for id in FIRST_CITY_IDS:
		sets.append(find(id))
	return sets


## I set della prima città venduti al livello `level` (2 per livello, 1 al livello 1).
static func for_level(level: int) -> Array[CardSetData]:
	return first_city().filter(func(s: CardSetData) -> bool: return s.level == level)


## Gli 11 set della città numero `city` (da 1) nella partita col seed `game_seed`, dal livello 1 alla
## Fiera (§7.1). Dopo la prima ogni chi `i` sta nel dove `(i + s) mod 11`: `s` cambia a ogni città, e
## anche il livello di ogni set e le sue carte vengono dal seed.
static func of_city(game_seed: int, city: int) -> Array[CardSetData]:
	if city <= 1:
		return first_city()
	var key := [game_seed, city]
	if _cities.has(key):
		return _cities[key]
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([game_seed, city, "sets"])
	var subjects := range(FIRST_CITY_IDS.size())
	_shuffle(subjects, dice)
	var shift := place_shift(game_seed, city)
	var levels := first_city().map(func(s: CardSetData) -> int: return s.level)
	var sets: Array[CardSetData] = []
	for slot in subjects.size():
		var who: int = subjects[slot]
		var where := (who + shift) % FIRST_CITY_IDS.size()
		sets.append(find(city_id(FIRST_CITY_IDS[who], city, FIRST_CITY_IDS[where], levels[slot], dice.randi())))
	_cities[key] = sets
	return sets


## I set venduti al livello `level` nella città `city`: 2 per livello, 1 al livello 1.
static func of_city_level(game_seed: int, city: int, level: int) -> Array[CardSetData]:
	return of_city(game_seed, city).filter(func(s: CardSetData) -> bool: return s.level == level)


## Di quanto si spostano i dove rispetto ai chi nella città `city`, da 1 a 10: diverso in ogni città
## finché ce ne sono, nell'ordine deciso dal seed della partita.
static func place_shift(game_seed: int, city: int) -> int:
	var order := range(1, PAIRINGS + 1)
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([game_seed, "shifts"])
	_shuffle(order, dice)
	return order[(city - 2) % PAIRINGS]


## L'id di un set delle città dopo la prima ("VER-2-CON-1-123"): chi, città, dove, livello e seed.
## Basta a rifarlo uguale, così salvataggi e Album lo ritrovano senza altro.
static func city_id(who: String, city: int, where: String, level: int, card_seed: int) -> String:
	return "%s-%d-%s-%d-%d" % [who, city, where, level, card_seed]


static func _of_later_city(id: String) -> CardSetData:
	var parts := id.split("-")
	if parts.size() != 5 or not FIRST_CITY_IDS.has(parts[0]) or not FIRST_CITY_IDS.has(parts[2]):
		return null
	var city := parts[1].to_int()
	var level := parts[3].to_int()
	var card_seed := parts[4].to_int()
	if city < 2 or not CardSetData.RARITY_COUNTS.has(level) \
			or city_id(parts[0], city, parts[2], level, card_seed) != id:
		return null
	var card_set := CardSetData.combine(find(parts[0]).subject, find(parts[2]).place, level, card_seed)
	card_set.id = id
	_loaded[id] = card_set
	return card_set


static func _shuffle(items: Array, dice: RandomNumberGenerator) -> void:
	for i in range(items.size() - 1, 0, -1):
		var j := dice.randi_range(0, i)
		var swap: Variant = items[i]
		items[i] = items[j]
		items[j] = swap
