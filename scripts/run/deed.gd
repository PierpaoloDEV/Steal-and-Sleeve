class_name Deed
extends RefCounted
## Il **Rogito** (SPEC §2.1): l'"Atto di acquisto" dell'obiettivo finale di una città, con le sue
## statistiche ferme al giorno dell'acquisto. Il Run li tiene tutti, uno per città: stanno
## incorniciati sulla Mensola dei trofei. Come si stampa lo decide il foglio (`DeedSheet`).

## Come si legge il valore di una riga.
enum Value { COUNT, MONEY, TIME, CARD }

## I nomi delle città (§3.1), inventati e uguali in tutte le lingue. Le altre arrivano col cambio
## città (§9.8).
const CITY_NAMES: Array[String] = ["Valmora"]

## La città, da 1, e il giorno dell'acquisto.
var city := 1
var day := 1
var stats := CityStats.new()


## Il nome della città; dopo l'ultima si ricomincia.
func city_name() -> String:
	return CITY_NAMES[(city - 1) % CITY_NAMES.size()]


## Le righe del foglio, nell'ordine di stampa: `text` (chiave di traduzione), `value` e `kind`.
func lines() -> Array[Dictionary]:
	return [
		{"text": "DEED_DAYS", "value": day, "kind": Value.COUNT},
		{"text": "DEED_HOURS", "value": stats.ticks / TickClock.TICKS_PER_SECOND, "kind": Value.TIME},
		{"text": "DEED_STOLEN", "value": stats.packs_stolen, "kind": Value.COUNT},
		{"text": "DEED_BOUGHT", "value": stats.packs_bought, "kind": Value.COUNT},
		{"text": "DEED_EJECTED", "value": stats.ejections, "kind": Value.COUNT},
		{"text": "DEED_BEST_CARD", "value": stats.best_card_value, "kind": Value.CARD},
		{"text": "DEED_BEST_DAY", "value": stats.best_day, "kind": Value.MONEY},
		{"text": "DEED_EARNED", "value": stats.money_earned, "kind": Value.MONEY},
	]


func to_dict() -> Dictionary:
	return {"city": city, "day": day, "stats": stats.to_dict()}


## Il Rogito di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> Deed:
	var out := Deed.new()
	out.city = data.integer("city")
	out.day = data.integer("day")
	out.stats = CityStats.from_reader(data.child(data.optional("stats")))
	if out.city < 1 or out.day < 1:
		data.fail()
	return out
