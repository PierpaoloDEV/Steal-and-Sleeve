class_name RouletteSpin
extends RefCounted
## Un giro di roulette in corso (SPEC §3.11): la carta puntata, su cosa, e il numero, già deciso appena si
## punta. Il tavolo lo recita soltanto: un giro interrotto, riletto dal salvataggio, finisce allo stesso modo.

## La carta sul tavolo: non è più nel mazzetto.
var card: Card
var bet := ""
var number := 0


func _init(p_card: Card = null, p_bet := "", p_number := 0) -> void:
	card = p_card
	bet = p_bet
	number = p_number


func won() -> bool:
	return Roulette.wins(bet, number)


func to_dict() -> Dictionary:
	return {"card": card.to_dict(), "bet": bet, "number": number}


## Il giro di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> RouletteSpin:
	var out := RouletteSpin.new(Card.from_reader(data.child(data.optional("card"))), data.text("bet"),
			data.integer("number"))
	if not Roulette.is_bet(out.bet) or out.number < 0 or out.number >= Roulette.NUMBERS:
		data.fail()
	return out
