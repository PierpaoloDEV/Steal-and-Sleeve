class_name VacuumHaul
extends RefCounted
## Quanto si porta via con l'Aspiratore (SPEC §3.8 A): la formula del bottino, che serve a
## bilanciare prezzi e livelli. Si riempiono tasche e sacco, si esce a svuotarli e si torna dentro.


## Quante bustine ci stanno in un giro.
static func packs_per_trip(pockets: int, bag: int) -> int:
	return pockets + bag


## Quanto dura un giro, in secondi: riempirsi a `rate` bustine al secondo, più `away` secondi per
## svuotare e spostarsi.
static func trip_seconds(packs: int, rate: float, away: float) -> float:
	return packs / rate + away


## Quante bustine in `seconds` secondi di gioco, mai più della scorta `stock` rimasta nei negozi.
static func packs_in(seconds: float, pockets: int, bag: int, rate: float, away: float, stock: int) -> int:
	if rate <= 0.0:
		return 0
	var packs := packs_per_trip(pockets, bag)
	return mini(floori(seconds / trip_seconds(packs, rate, away) * packs), stock)
