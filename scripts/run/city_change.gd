class_name CityChange
extends RefCounted
## Un cambio città non ancora deciso (SPEC §9.8): quanta Notorietà dà la città finita, com'è la
## prossima e quali bonus hai scelto finora. È solo un foglio di appunti: il Run non cambia finché non si
## parte (`Run.next_city`), quindi chi lo butta via non ha perso niente e i bonus scelti si possono
## togliere.

## Una riga della lista dei bonus.
class Row:
	var bonus: PrestigeBonus
	## I livelli già tuoi e quelli scelti adesso.
	var owned := 0
	var chosen := 0
	## Il prezzo del prossimo livello; 0 se non ce n'è più.
	var price := 0

	func is_maxed() -> bool:
		return price == 0


## La città appena finita e il giorno in cui ne hai comprato l'obiettivo.
var city := 1
var bought_day := 1
var next_city := 2
## I punti avanzati dal cambio prima.
var left_over := 0
var chosen := {}

var _prestige: Prestige


func _init(run: Run) -> void:
	_prestige = run.prestige
	left_over = _prestige.points
	city = run.city
	next_city = city + 1
	if run.owns_villa():
		bought_day = run.deeds.back().day


func base() -> int:
	return Notoriety.BASE


func difficulty_factor() -> float:
	return DifficultyCurve.shared().notoriety(city)


func speed_percent() -> int:
	return Notoriety.bonus_percent(city, bought_day)


## La Notorietà che dà questa città.
func earned() -> int:
	return Notoriety.earned(city, bought_day)


func total_earned() -> int:
	return _prestige.earned + earned()


## Quanto varranno le carte nella prossima città.
func multiplier() -> float:
	return Prestige.multiplier_for(total_earned())


func spent() -> int:
	var total := 0
	for id: String in chosen:
		var bonus := PrestigeBonuses.find(id)
		for i in chosen[id] as int:
			total += bonus.price(_prestige.level(id) + i)
	return total


## I punti ancora da spendere.
func points() -> int:
	return left_over + earned() - spent()


## I livelli del bonus `id` con le scelte di adesso.
func level(id: String) -> int:
	return _prestige.level(id) + chosen.get(id, 0)


## Sceglie un livello in più del bonus `id`. False se è al massimo o non bastano i punti.
func add(id: String) -> bool:
	var bonus := PrestigeBonuses.find(id)
	if bonus == null or bonus.is_maxed(level(id)) or bonus.price(level(id)) > points():
		return false
	chosen[id] = chosen.get(id, 0) + 1
	return true


## Toglie un livello scelto adesso. False se non ce n'è: quelli delle città prima non si rimborsano.
func take_back(id: String) -> bool:
	if chosen.get(id, 0) <= 0:
		return false
	chosen[id] -= 1
	if chosen[id] == 0:
		chosen.erase(id)
	return true


## La lista dei bonus: dal meno caro, poi quelli al massimo, la Statua sempre per ultima.
func rows() -> Array[Row]:
	var out: Array[Row] = []
	for bonus in PrestigeBonuses.all():
		var row := Row.new()
		row.bonus = bonus
		row.owned = _prestige.level(bonus.id)
		row.chosen = chosen.get(bonus.id, 0)
		row.price = bonus.price(level(bonus.id))
		out.append(row)
	out.sort_custom(func(a: Row, b: Row) -> bool: return _rank(a) < _rank(b))
	return out


static func _rank(row: Row) -> int:
	var place := PrestigeBonuses.IDS.find(row.bonus.id)
	if row.bonus.id == PrestigeBonuses.STATUE_ID:
		return 1_000_000
	return (100_000 if row.is_maxed() else row.price * 100) + place


## La Notorietà com'è dopo la partenza: i punti incassati, i bonus comprati.
func result() -> Prestige:
	var out := Prestige.new()
	out.earned = total_earned()
	out.points = points()
	out.bonuses = _prestige.bonuses.duplicate()
	for id: String in chosen:
		out.bonuses[id] = level(id)
	return out
