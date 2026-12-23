class_name Notoriety
extends RefCounted
## Quanta Notorietà vale l'obiettivo finale di una città (SPEC §9.8): una base che cresce con la
## difficoltà della città e il bonus velocità, che guarda il giorno dell'acquisto. Per ora la mostra
## il post-it del Rogito; il cambio città la incasserà.

const BASE := 10
const MAX_DIFFICULTY := 3
const DIFFICULTY_STEP := 0.5
## Entro che giorno si prende il +40% e il +20%, città per città; dall'ultima in poi restano quelli.
const FAST_DAYS: Array[int] = [85, 50, 40, 40, 32]
const QUICK_DAYS: Array[int] = [100, 60, 50, 50, 40]
const FAST_PERCENT := 40
const QUICK_PERCENT := 20


## Il giorno entro cui la città `city` (da 1) dà il +40%.
static func fast_day(city: int) -> int:
	return FAST_DAYS[clampi(city, 1, FAST_DAYS.size()) - 1]


## Il giorno entro cui la città `city` dà il +20%.
static func quick_day(city: int) -> int:
	return QUICK_DAYS[clampi(city, 1, QUICK_DAYS.size()) - 1]


## Il bonus velocità di chi compra l'obiettivo finale di `city` al giorno `day`: 40, 20 o 0.
static func bonus_percent(city: int, day: int) -> int:
	if day <= fast_day(city):
		return FAST_PERCENT
	return QUICK_PERCENT if day <= quick_day(city) else 0


## La Notorietà per l'obiettivo finale di `city` comprato al giorno `day`.
static func earned(city: int, day: int) -> int:
	var base := BASE * (1.0 + DIFFICULTY_STEP * mini(city - 1, MAX_DIFFICULTY))
	return roundi(base * (100 + bonus_percent(city, day)) / 100.0)
