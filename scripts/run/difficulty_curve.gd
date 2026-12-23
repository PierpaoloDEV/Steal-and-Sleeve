class_name DifficultyCurve
extends Resource
## Quanto è più dura ogni città dopo la prima (SPEC §9.8): tutti i moltiplicatori della difficoltà
## crescente in un posto solo, `data/difficulty_curve.tres`, così si bilanciano senza toccare il
## codice. Il livello di difficoltà sale di uno a ogni cambio città, fino a `max_level`.

const PATH := "res://data/difficulty_curve.tres"

## Oltre questo livello la difficoltà non sale più: dalla 4ª città in poi è sempre uguale.
@export var max_level := 3
## Il costo di potenziamenti, macchinari e obiettivo finale: `cost_growth^d`.
@export var cost_growth := 1.5
## Il ricavo di vendita, e con lui i prezzi dei negozi: `income_growth^d`.
@export var income_growth := 0.85
## Quanto in più, per livello, sale in fretta il sospetto.
@export var suspicion_step := 0.2
## Quanto in più, per livello, arrivano lontano i coni visivi.
@export var cone_step := 0.1
## Quanta Notorietà in più, per livello.
@export var notoriety_step := 0.5

static var _shared: DifficultyCurve


## La curva del gioco.
static func shared() -> DifficultyCurve:
	if _shared == null:
		_shared = load(PATH) as DifficultyCurve
	return _shared


## Il livello di difficoltà della città numero `city` (da 1): 0 nella prima.
func level(city: int) -> int:
	return clampi(city - 1, 0, max_level)


func cost(city: int) -> float:
	return pow(cost_growth, level(city))


func income(city: int) -> float:
	return pow(income_growth, level(city))


func suspicion(city: int) -> float:
	return 1.0 + suspicion_step * level(city)


func cones(city: int) -> float:
	return 1.0 + cone_step * level(city)


func notoriety(city: int) -> float:
	return 1.0 + notoriety_step * level(city)
