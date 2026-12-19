class_name Vehicle
extends RefCounted
## Il veicolo di vendita (SPEC §5.2): si carica di carte e bustine sigillate, parte, vende
## tutto al grossista in un colpo solo e torna dopo il viaggio, durante il quale non si carica.
## Per ora c'è solo il pickup scassato di partenza: 40 posti e 30 s di viaggio. I veicoli
## successivi, il gemello, i Contatti all'ingrosso e la Centralina arriveranno coi loro ticket.
## I box non sono ancora nel gioco: quando arriveranno occuperanno `BOX_SLOTS` posti e
## renderanno `BOX_SHARE` del loro prezzo.

## Il pickup scassato (§5.2, tier 0).
const PICKUP_SLOTS := 40
const PICKUP_TRIP_TICKS := 30 * TickClock.TICKS_PER_SECOND
## Quanto paga il grossista per la merce sigillata, sul prezzo in negozio (§5.2).
const PACK_SHARE := 0.4
const BOX_SHARE := 0.45
const BOX_SLOTS := 5

## Quanti posti ha: 1 carta = 1 posto, 1 bustina = 1 posto.
var slots := PICKUP_SLOTS
## Quanti tick dura il viaggio.
var trip_ticks := PICKUP_TRIP_TICKS
## Il carico, nell'ordine in cui è salito.
var cards: Array[Card] = []
var packs: Array[Pack] = []
## Tick che mancano al ritorno; 0 se è in garage.
var away_ticks := 0


## I posti occupati.
func used_slots() -> int:
	return cards.size() + packs.size()


func free_slots() -> int:
	return maxi(0, slots - used_slots())


func is_empty() -> bool:
	return used_slots() == 0


## In viaggio: non si carica e non riparte finché non torna.
func is_away() -> bool:
	return away_ticks > 0


## Quanto paga il grossista per una bustina sigillata, in centesimi (§5.2).
static func pack_price(pack: Pack) -> int:
	return roundi(pack.card_set.pack_price() * PACK_SHARE)


## Quanto incasserebbe partendo adesso, in centesimi: le carte al prezzo di mercato con la
## saturazione di oggi, contando anche le copie uguali che ha a bordo (§7.3). Non cambia il
## mercato.
func estimate(market: Market) -> int:
	var extra := {}
	var total := 0
	for card in cards:
		total += market.wholesale_price_after(card, extra.get(Market.key(card), 0))
		extra[Market.key(card)] = extra.get(Market.key(card), 0) + 1
	for pack in packs:
		total += pack_price(pack)
	return total


## Parte e vende tutto al grossista (§5.2): le carte contano per la saturazione di oggi, il
## carico si svuota e comincia il viaggio. Restituisce l'incasso, in centesimi; 0, senza
## partire, se è vuoto o già in viaggio.
func depart(market: Market) -> int:
	if is_away() or is_empty():
		return 0
	var total := 0
	for card in cards:
		total += market.wholesale_price(card)
		market.record_wholesale(card)
	for pack in packs:
		total += pack_price(pack)
	cards.clear()
	packs.clear()
	away_ticks = trip_ticks
	return total


## Un tick di simulazione: il viaggio va avanti in ogni fase, anche di sera (§6.7).
func advance_tick() -> void:
	if away_ticks > 0:
		away_ticks -= 1


## Secondi che mancano al ritorno, arrotondati in su; 0 se è in garage.
func away_seconds() -> int:
	return ceili(float(away_ticks) / TickClock.TICKS_PER_SECOND)


func to_dict() -> Dictionary:
	return {
		"cards": cards.map(func(c: Card) -> Dictionary: return c.to_dict()),
		"packs": packs.map(func(p: Pack) -> Dictionary: return p.to_dict()),
		"away_ticks": away_ticks,
	}


## Il veicolo di `to_dict`, riletto dal salvataggio. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> Vehicle:
	var out := Vehicle.new()
	for item: Variant in data.list("cards"):
		out.cards.append(Card.from_reader(data.child(item)))
	for item: Variant in data.list("packs"):
		out.packs.append(Pack.from_reader(data.child(item)))
	out.away_ticks = data.integer("away_ticks")
	if out.away_ticks < 0 or out.away_ticks > out.trip_ticks or out.used_slots() > out.slots:
		data.fail()
	return out
