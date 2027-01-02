class_name BlackjackHand
extends RefCounted
## Una mano di blackjack al casinò (SPEC §3.11): la carta puntata e il mazzo delle 48 Comuni del set base, in
## un ordine deciso quando si punta. Solo dati: le carte di tutti e due vengono dall'ordine del mazzo e da
## quante volte hai chiesto, quindi una mano riletta dal salvataggio va avanti identica.
## **Valori**, dal numero della Comune: 12 valori × 4 carte, cioè asso, da 2 a 9 e tre figure da 10.
## **Il banco** pesca fino a 16 e sta su ogni 17. Con un blackjack di uno dei due la mano finisce subito.

enum Outcome { PLAYING, WON, BLACKJACK, PUSH, LOST }

const DECK := 48
const SUITS := 4
const TARGET := 21
const DEALER_STANDS := 17
## Per quanto si moltiplica la carta puntata.
const PAYOUTS := {Outcome.WON: 2.0, Outcome.BLACKJACK: 2.5, Outcome.PUSH: 1.0, Outcome.LOST: 0.0}

## La carta puntata: non è più nel mazzetto.
var card: Card
## L'ordine del mazzo: i numeri delle Comuni. Le prime due sono tue, poi due del banco.
var deck: Array[int] = []
## Quante carte hai chiesto, e se hai detto "sto".
var hits := 0
var stood := false


## Una mano nuova, col mazzo mescolato da `rng`.
static func deal(p_card: Card, rng: RandomNumberGenerator) -> BlackjackHand:
	var out := BlackjackHand.new()
	out.card = p_card
	out.deck.assign(range(DECK))
	for i in range(DECK - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var swap := out.deck[i]
		out.deck[i] = out.deck[j]
		out.deck[j] = swap
	return out


## Quanto vale la Comune `index`: 1 l'asso, 10 le figure.
static func value(index: int) -> int:
	@warning_ignore("integer_division")
	return mini(index / SUITS + 1, 10)


## Quello che si legge sul bollino della Comune `index`: uguale in ogni lingua.
static func badge(index: int) -> String:
	return "A" if value(index) == 1 else str(value(index))


## Il punteggio di `cards`: un asso vale 11 se non fa sballare, se no 1.
static func total(cards: Array[int]) -> int:
	var sum := 0
	for index in cards:
		sum += value(index)
	return sum + 10 if _has_ace(cards) and sum + 10 <= TARGET else sum


static func is_blackjack(cards: Array[int]) -> bool:
	return cards.size() == 2 and total(cards) == TARGET


func player() -> Array[int]:
	return deck.slice(0, 2) + deck.slice(4, 4 + hits)


## Le carte del banco: due finché giochi; dopo, tutte quelle che pesca.
func dealer() -> Array[int]:
	var out := deck.slice(2, 4)
	var mine := player()
	if not is_over() or total(mine) > TARGET or is_blackjack(mine):
		return out
	var next := 4 + hits
	while total(out) < DEALER_STANDS:
		out.append(deck[next])
		next += 1
	return out


## Se non puoi più fare niente: hai detto "sto", hai 21, hai sballato, o il banco ha un blackjack.
func is_over() -> bool:
	return stood or total(player()) >= TARGET or is_blackjack(deck.slice(2, 4))


## "Carta". False se la mano è finita.
func hit() -> bool:
	if is_over():
		return false
	hits += 1
	return true


## "Sto". False se la mano è già finita.
func stand() -> bool:
	if is_over():
		return false
	stood = true
	return true


func outcome() -> Outcome:
	if not is_over():
		return Outcome.PLAYING
	var mine := player()
	var theirs := dealer()
	if is_blackjack(mine) or is_blackjack(theirs):
		if is_blackjack(mine) and is_blackjack(theirs):
			return Outcome.PUSH
		return Outcome.BLACKJACK if is_blackjack(mine) else Outcome.LOST
	if total(mine) > TARGET:
		return Outcome.LOST
	if total(theirs) > TARGET or total(mine) > total(theirs):
		return Outcome.WON
	return Outcome.PUSH if total(mine) == total(theirs) else Outcome.LOST


func to_dict() -> Dictionary:
	return {"card": card.to_dict(), "deck": deck.duplicate(), "hits": hits, "stood": stood}


## La mano di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> BlackjackHand:
	var out := BlackjackHand.new()
	out.card = Card.from_reader(data.child(data.optional("card")))
	out.hits = data.integer("hits")
	out.stood = data.boolean("stood")
	var seen := {}
	for item: Variant in data.list("deck"):
		if (item is int or item is float) and item == floorf(item) and item >= 0 and item < DECK:
			seen[int(item)] = true
			out.deck.append(int(item))
	# Più di 11 carte senza sballare non si può: quattro assi, quattro 2 e tre 3 fanno già 21.
	if seen.size() != DECK or out.deck.size() != DECK or out.hits < 0 or out.hits > 10:
		data.fail()
		out.deck.assign(range(DECK))
		out.hits = 0
	return out


static func _has_ace(cards: Array[int]) -> bool:
	return cards.any(func(index: int) -> bool: return value(index) == 1)
