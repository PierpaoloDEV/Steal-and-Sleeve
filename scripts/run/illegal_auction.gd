class_name IllegalAuction
extends RefCounted
## Un'asta illegale (SPEC §5.4): tre incappucciati si contendono la carta più cara rimasta negli
## espositori, se è almeno Ultra rara. Solo dati: com'è andata è già tutto deciso quando comincia
## la sera, e la scena (`AuctionStage`) la recita soltanto. Così un'asta interrotta, riletta dal
## salvataggio, riparte da capo e finisce allo stesso modo.
## Si parte dal prezzo di mercato e ogni rilancio vale +25% sul precedente: i primi `MIN_RAISES`
## ci sono sempre, dopo ognuno c'è `RAISE_CHANCE` di probabilità che ne arrivi un altro, fino a
## `MAX_RAISES` in tutto.

## La probabilità che bussino in una sera con una carta che li interessa.
const EVENING_CHANCE := 0.1
## Mai due aste in tanti giorni: dopo un'asta il giorno 10 la prossima è dal 15 in poi.
const MIN_DAYS_APART := 5
const MIN_RARITY := CardSetData.Rarity.ULTRA_RARE
const BIDDERS := 3
const MIN_RAISES := 2
const MAX_RAISES := 10
const RAISE_CHANCE := 0.75
const RAISE_FACTOR := 1.25

## La carta all'asta: non è più negli espositori.
var card: Card
## Il prezzo di mercato da cui si parte, in centesimi.
var start_price := 0
## Chi ha fatto ogni rilancio, da 0 a `BIDDERS` - 1, in ordine: mai due di fila lo stesso.
var raises: Array[int] = []


## La carta che gli incappucciati vorrebbero: la più cara di `cards` al mercato di oggi, se è
## almeno Ultra rara; null se no.
static func wanted(cards: Array[Card], market: Market) -> Card:
	var best: Card = null
	var best_price := -1
	for card in cards:
		var price := market.price(card)
		if price > best_price:
			best = card
			best_price = price
	return best if best != null and best.rarity() >= MIN_RARITY else null


## Se il giorno `day` può esserci un'asta, con l'ultima il giorno `last_day` (0 = mai).
static func far_enough(day: int, last_day: int) -> bool:
	return last_day <= 0 or day - last_day >= MIN_DAYS_APART


## L'asta di `p_card`, che oggi vale `price`: i rilanci li decide `rng`.
static func hold(p_card: Card, price: int, rng: RandomNumberGenerator) -> IllegalAuction:
	var out := IllegalAuction.new()
	out.card = p_card
	out.start_price = price
	while out.raises.size() < MAX_RAISES:
		if out.raises.size() >= MIN_RAISES and rng.randf() >= RAISE_CHANCE:
			break
		if out.raises.is_empty():
			out.raises.append(rng.randi_range(0, BIDDERS - 1))
		else:
			# Uno degli altri: nessuno rilancia su se stesso.
			out.raises.append((out.raises.back() + rng.randi_range(1, BIDDERS - 1)) % BIDDERS)
	return out


## Il prezzo dopo i primi `count` rilanci, in centesimi.
func price_after(count: int) -> int:
	return roundi(start_price * pow(RAISE_FACTOR, count))


## Quanto viene pagata la carta, in centesimi.
func final_price() -> int:
	return price_after(raises.size())


## Chi si porta via la carta: l'ultimo che ha rilanciato.
func winner() -> int:
	return raises.back()


func to_dict() -> Dictionary:
	return {"card": card.to_dict(), "start_price": start_price, "raises": raises.duplicate()}


## L'asta di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> IllegalAuction:
	var out := IllegalAuction.new()
	out.card = Card.from_reader(data.child(data.optional("card")))
	out.start_price = data.integer("start_price")
	for item: Variant in data.list("raises"):
		var valid: bool = (item is int or item is float) and item == floorf(item) \
				and item >= 0 and item < BIDDERS
		if not valid or (not out.raises.is_empty() and out.raises.back() == int(item)):
			data.fail()
			continue
		out.raises.append(int(item))
	if out.start_price < 0 or out.raises.size() < MIN_RAISES or out.raises.size() > MAX_RAISES:
		data.fail()
	return out
