class_name ShippingRules
extends RefCounted
## Le regole della Centralina di spedizione (SPEC §5.3): quando il veicolo parte da solo, di
## giorno e di sera. Valgono per tutti i veicoli (§5.2).
## - parte quando il carico è pieno almeno al **X%** (`fill_percent`);
## - **oppure** quando è in garage da **N minuti** (`every_minutes`), se ha qualcosa a bordo;
## - ma **non parte** se il carico vale meno di **X €** (`min_value`).
## Ogni regola scorre su una lista fissa di valori (`*_STEPS`); 0 vuol dire spenta. Una
## Centralina nuova parte a carico pieno, senza le altre due.

## I valori che si possono scegliere, nell'ordine in cui scorrono; 0 è "spenta".
const FILL_STEPS: Array[int] = [0, 25, 50, 75, 90, 100]
const EVERY_STEPS: Array[int] = [0, 1, 2, 3, 5, 10]
## In centesimi: da 10 € a 100.000 €.
const MIN_VALUE_STEPS: Array[int] = [0, 10_00, 50_00, 100_00, 500_00, 1_000_00, 5_000_00,
		10_000_00, 50_000_00, 100_000_00]

## Le tre regole, per `shift`.
enum Rule { FILL, EVERY, MIN_VALUE }

var fill_percent := 100
var every_minutes := 0
var min_value := 0


## Se il veicolo `vehicle` deve partire adesso: in garage, con qualcosa a bordo, una delle due
## regole che lo fanno partire scattata e il carico che vale abbastanza. Il valore si calcola
## solo quando serve, coi Contatti all'ingrosso (`bonus`).
func should_depart(vehicle: Vehicle, market: Market, bonus := 0) -> bool:
	if vehicle.is_away() or vehicle.is_empty():
		return false
	var full := fill_percent > 0 and vehicle.used_slots() * 100 >= vehicle.slots * fill_percent
	var waited := every_minutes > 0 \
			and vehicle.waited_ticks >= every_minutes * 60 * TickClock.TICKS_PER_SECOND
	if not full and not waited:
		return false
	return min_value <= 0 or vehicle.estimate(market, bonus) >= min_value


## La regola `rule` passa al valore dopo (`delta` 1) o prima (-1), fermandosi ai bordi.
func shift(rule: Rule, delta: int) -> void:
	match rule:
		Rule.FILL:
			fill_percent = _step(FILL_STEPS, fill_percent, delta)
		Rule.EVERY:
			every_minutes = _step(EVERY_STEPS, every_minutes, delta)
		Rule.MIN_VALUE:
			min_value = _step(MIN_VALUE_STEPS, min_value, delta)


## Il valore della regola `rule`.
func value(rule: Rule) -> int:
	match rule:
		Rule.FILL:
			return fill_percent
		Rule.EVERY:
			return every_minutes
	return min_value


static func _step(steps: Array[int], current: int, delta: int) -> int:
	var at := maxi(0, steps.find(current))
	return steps[clampi(at + delta, 0, steps.size() - 1)]


func to_dict() -> Dictionary:
	return {"fill_percent": fill_percent, "every_minutes": every_minutes, "min_value": min_value}


## Le regole di `to_dict`, rilette dal salvataggio. Un valore fuori dalle liste segna `data`.
static func from_reader(data: SaveReader) -> ShippingRules:
	var out := ShippingRules.new()
	out.fill_percent = data.integer("fill_percent")
	out.every_minutes = data.integer("every_minutes")
	out.min_value = data.integer("min_value")
	if not FILL_STEPS.has(out.fill_percent) or not EVERY_STEPS.has(out.every_minutes) \
			or not MIN_VALUE_STEPS.has(out.min_value):
		data.fail()
	return out
