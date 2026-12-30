class_name BundleOrder
extends RefCounted
## Il mazzetto in mano messo in ordine di valore, e quale carta sta in cima (SPEC §7.4). Il
## mazzetto del `Run` resta com'è: qui c'è solo l'ordine in cui la rotella lo scorre. Prendendo
## carte in cima c'è l'ultima presa; se la carta in cima se ne va, resta quella dopo.
## Rifà l'ordine solo quando il mazzetto o i prezzi cambiano, e ricorda i prezzi già calcolati: può
## avere migliaia di carte. Non si salva.

## Nelle chiavi da ordinare il posto nel mazzetto sta sotto il prezzo: fino a 16 milioni di carte.
const PLACES := 1 << 24

## Le carte dalla più cara, e il posto di quella in cima.
var cards: Array[Card] = []
var at := 0

## Carta → prezzo di oggi, delle carte in mano.
var _prices := {}
## Da cosa dipendono i prezzi: il giorno, la qualità delle copie e la città.
var _priced := []
var _first: Card
var _last: Card


## La carta in cima; null a mani vuote.
func top() -> Card:
	return cards[at] if not cards.is_empty() else null


## Quanto vale oggi la carta in cima, in centesimi.
func top_price() -> int:
	return _prices[top()] if not cards.is_empty() else 0


## Mette in cima la carta `step` posti più in là, verso le meno care; dopo l'ultima si ricomincia.
func scroll(step: int) -> void:
	if not cards.is_empty():
		at = posmod(at + step, cards.size())


## Si rimette in pari con `bundle` e i prezzi di `market`; non fa niente se non è cambiato nulla.
func sync(bundle: Array[Card], market: Market) -> void:
	var priced := [market.day, market.copy_quality, market.value_factor]
	var first: Card = bundle.front() if not bundle.is_empty() else null
	var last: Card = bundle.back() if not bundle.is_empty() else null
	if bundle.size() == cards.size() and first == _first and last == _last and priced == _priced:
		return
	var was := top()
	var grew := bundle.size() > cards.size()
	_sort(bundle, market, _prices if priced == _priced else {})
	_priced = priced
	_first = first
	_last = last
	var found := cards.find(last if grew else was)
	at = found if found >= 0 else clampi(at, 0, maxi(cards.size() - 1, 0))


func _sort(bundle: Array[Card], market: Market, known: Dictionary) -> void:
	_prices = {}
	var keys := PackedInt64Array()
	keys.resize(bundle.size())
	for i in bundle.size():
		var card := bundle[i]
		var price: int = known[card] if known.has(card) else market.price(card)
		_prices[card] = price
		keys[i] = -price * PLACES + i
	keys.sort()
	cards.clear()
	for key in keys:
		cards.append(bundle[posmod(key, PLACES)])
