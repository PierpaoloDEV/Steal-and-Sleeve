class_name Prestige
extends RefCounted
## La Notorietà della partita (SPEC §9.8), che resta da una città all'altra: quanta ne hai guadagnata in
## tutto, quanta te ne resta da spendere e i bonus comprati. Si guadagna e si spende solo cambiando
## città (`CityChange`). Dalla Notorietà guadagnata, non da quella rimasta, viene il moltiplicatore
## delle carte. Qui sta anche la Statua: quanto è alta e dove.

## Il moltiplicatore delle carte: +0,15 per punto guadagnato, fino a ×12.
const MULTIPLIER_STEP := 0.15
const MAX_MULTIPLIER := 12.0
## La Statua cresce di mezzo metro ad acquisto; dal 4° sta sul marciapiede, dall'8° è un monumento.
const STATUE_STEP := 0.5
const SIDEWALK_FROM := 4
const MONUMENT_FROM := 8

enum StatuePlace { NONE, SHOP, SIDEWALK, MONUMENT }

## I punti guadagnati in tutta la partita, e quelli non ancora spesi.
var earned := 0
var points := 0
## Quanti livelli di ogni bonus, per id.
var bonuses := {}


## Quanto valgono le carte rispetto alla prima città con `total` punti guadagnati.
static func multiplier_for(total: int) -> float:
	return minf(MAX_MULTIPLIER, 1.0 + MULTIPLIER_STEP * total)


func multiplier() -> float:
	return multiplier_for(earned)


## Quanti livelli del bonus `id` hai.
func level(id: String) -> int:
	return bonuses.get(id, 0)


func statue_height() -> float:
	return STATUE_STEP * level(PrestigeBonuses.STATUE_ID)


## Dove sta la Statua, da quante volte l'hai comprata.
func statue_place() -> StatuePlace:
	return statue_place_for(level(PrestigeBonuses.STATUE_ID))


static func statue_place_for(bought: int) -> StatuePlace:
	if bought <= 0:
		return StatuePlace.NONE
	if bought < SIDEWALK_FROM:
		return StatuePlace.SHOP
	return StatuePlace.SIDEWALK if bought < MONUMENT_FROM else StatuePlace.MONUMENT


func to_dict() -> Dictionary:
	return {"earned": earned, "points": points, "bonuses": bonuses.duplicate()}


## La Notorietà di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> Prestige:
	var out := Prestige.new()
	out.earned = data.integer("earned")
	out.points = data.integer("points")
	if out.points < 0 or out.points > out.earned:
		data.fail()
	var saved: Variant = data.optional("bonuses")
	if not saved is Dictionary:
		data.fail()
		return out
	for id: Variant in saved:
		var count: Variant = saved[id]
		var known := PrestigeBonuses.find(id) if id is String else null
		if known == null or not (count is float or count is int) or count != floorf(count) \
				or count < 1 or (not known.endless and count > known.prices.size()):
			data.fail()
			continue
		out.bonuses[id] = int(count)
	return out
