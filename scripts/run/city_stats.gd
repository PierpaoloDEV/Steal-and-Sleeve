class_name CityStats
extends RefCounted
## Le statistiche di una città (SPEC §2.1), tenute nel Run dal primo giorno e stampate sul Rogito
## quando si compra l'obiettivo finale. Contano solo quello che fai tu: le bustine della Banda no,
## come nel resoconto serale.

## Il tempo giocato in questa città, in tick.
var ticks := 0
## Bustine rubate (un box ne vale 12) e comprate al bancone.
var packs_stolen := 0
var packs_bought := 0
## Le volte che un negozio ti ha cacciato.
var ejections := 0
## Tutto quello che hanno pagato grossista, clienti e asta illegale, in centesimi.
var money_earned := 0
## Il totale del resoconto più ricco, in centesimi.
var best_day := 0
## La carta più preziosa uscita da una bustina o da un box, col suo valore a domanda media, in
## centesimi; null finché non ne esce una.
var best_card: Card = null
var best_card_value := 0


## Sono uscite `cards`: resta la più preziosa di sempre. `value_factor` è quello del mercato (§9.8).
func found(cards: Array[Card], value_factor := 1.0) -> void:
	for card in cards:
		var value := roundi(Market.base_price(card) * value_factor)
		if value > best_card_value:
			best_card_value = value
			best_card = card


## Una copia ferma a com'è adesso, per il Rogito.
func snapshot() -> CityStats:
	var out := CityStats.new()
	out.ticks = ticks
	out.packs_stolen = packs_stolen
	out.packs_bought = packs_bought
	out.ejections = ejections
	out.money_earned = money_earned
	out.best_day = best_day
	out.best_card = best_card
	out.best_card_value = best_card_value
	return out


func to_dict() -> Dictionary:
	return {
		"ticks": ticks,
		"packs_stolen": packs_stolen,
		"packs_bought": packs_bought,
		"ejections": ejections,
		"money_earned": money_earned,
		"best_day": best_day,
		"best_card": best_card.to_dict() if best_card != null else null,
		"best_card_value": best_card_value,
	}


## Le statistiche di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> CityStats:
	var out := CityStats.new()
	out.ticks = data.integer("ticks")
	out.packs_stolen = data.integer("packs_stolen")
	out.packs_bought = data.integer("packs_bought")
	out.ejections = data.integer("ejections")
	out.money_earned = data.integer("money_earned")
	out.best_day = data.integer("best_day")
	if data.optional("best_card") != null:
		out.best_card = Card.from_reader(data.child(data.optional("best_card")))
	out.best_card_value = data.integer("best_card_value")
	if mini(mini(out.ticks, out.packs_stolen), mini(out.packs_bought, out.ejections)) < 0:
		data.fail()
	return out
