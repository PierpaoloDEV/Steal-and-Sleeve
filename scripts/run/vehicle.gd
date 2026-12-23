class_name Vehicle
extends RefCounted
## Il veicolo di vendita (SPEC §5.2): si carica di carte e bustine sigillate, parte, vende
## tutto al grossista in un colpo solo e torna dopo il viaggio, durante il quale non si carica.
## - **La scala dei veicoli** (`tier`): dal pickup scassato all'Astronave, poi Astronave +1, +2…
##   per il loop infinito. Ognuno sostituisce il precedente: cambiano posti e viaggio, il
##   carico a bordo resta.
## - **I Contatti all'ingrosso** (§9.2) alzano quello che paga il grossista: `bonus` in punti
##   percentuali sul totale.
## Un box sigillato occupa `BOX_SLOTS` posti e rende `BOX_SHARE` del suo prezzo in negozio.
## Il gemello e le regole della Centralina stanno nella `Fleet`.

## La scala dei veicoli (§5.2), tier per tier: posti e secondi di viaggio.
const TIER_SLOTS: Array[int] = [40, 120, 400, 1200, 3000, 10000, 40000]
const TIER_TRIP_SECONDS: Array[int] = [30, 30, 40, 50, 30, 8, 5]
## Le chiavi dei nomi, tier per tier; dall'Astronave in su si aggiunge "+N".
const TIER_NAME_KEYS: Array[String] = ["VEHICLE_PICKUP", "VEHICLE_VAN", "VEHICLE_TRUCK",
		"VEHICLE_SEMI", "VEHICLE_HELICOPTER", "VEHICLE_UFO", "VEHICLE_SPACESHIP"]
## L'ultimo tier della tabella: oltre, ogni Astronave +1 ha ×`PLUS_SLOTS_GROWTH` posti.
const LAST_TIER := 6
const PLUS_SLOTS_GROWTH := 1.5
## Il pickup scassato (§5.2, tier 0).
const PICKUP_SLOTS := 40
const PICKUP_TRIP_TICKS := 30 * TickClock.TICKS_PER_SECOND
## Quanto paga il grossista per la merce sigillata, sul prezzo in negozio (§5.2).
const PACK_SHARE := 0.4
const BOX_SHARE := 0.45
const BOX_SLOTS := 5

## Che veicolo è, nella scala di §5.2: 0 il pickup, 6 l'Astronave, oltre Astronave +1…
var tier := 0
## Quanti posti ha: 1 carta = 1 posto, 1 bustina = 1 posto,
## 1 box = `BOX_SLOTS` posti.
var slots := PICKUP_SLOTS
## Quanti tick dura il viaggio.
var trip_ticks := PICKUP_TRIP_TICKS
## Il carico, nell'ordine in cui è salito.
var cards: Array[Card] = []
var packs: Array[Pack] = []
var boxes: Array[Box] = []
## Tick che mancano al ritorno; 0 se è in garage.
var away_ticks := 0
## Tick passati in garage dall'ultimo ritorno: la regola "parti ogni N minuti" della
## Centralina (§5.3) li conta.
var waited_ticks := 0
## Quanto dell'ultimo incasso viene da merce comprata (§3.5), in centesimi. Non si salva.
var bought_income := 0


## I posti del veicolo al tier `p_tier` (§5.2).
static func slots_for(p_tier: int) -> int:
	if p_tier <= LAST_TIER:
		return TIER_SLOTS[maxi(0, p_tier)]
	return roundi(TIER_SLOTS[LAST_TIER] * pow(PLUS_SLOTS_GROWTH, p_tier - LAST_TIER))


## Quanti tick dura il viaggio del veicolo al tier `p_tier` (§5.2).
static func trip_ticks_for(p_tier: int) -> int:
	return TIER_TRIP_SECONDS[clampi(p_tier, 0, LAST_TIER)] * TickClock.TICKS_PER_SECOND


## Il nome del veicolo al tier `p_tier`, già tradotto: "Astronave +2" oltre la tabella.
static func tier_name(p_tier: int) -> String:
	var base := TranslationServer.translate(TIER_NAME_KEYS[clampi(p_tier, 0, LAST_TIER)])
	return base if p_tier <= LAST_TIER else "%s +%d" % [base, p_tier - LAST_TIER]


## Diventa il veicolo al tier `p_tier`: il carico resta a bordo. Se è in viaggio, non torna più
## tardi di quanto durerebbe il viaggio nuovo.
func set_tier(p_tier: int) -> void:
	tier = maxi(0, p_tier)
	slots = slots_for(tier)
	trip_ticks = trip_ticks_for(tier)
	away_ticks = mini(away_ticks, trip_ticks)


## I posti occupati.
func used_slots() -> int:
	return cards.size() + packs.size() + boxes.size() * BOX_SLOTS


func free_slots() -> int:
	return maxi(0, slots - used_slots())


func is_empty() -> bool:
	return used_slots() == 0


## In viaggio: non si carica e non riparte finché non torna.
func is_away() -> bool:
	return away_ticks > 0


## Carica `goods` (una carta o una bustina sigillata), se è in garage e c'è posto.
func load_goods(goods: Goods) -> bool:
	if is_away() or free_slots() <= 0:
		return false
	if goods.is_pack():
		packs.append(goods.pack)
	else:
		cards.append(goods.card)
	return true


## Quanto paga il grossista per una bustina sigillata, in centesimi (§5.2).
static func pack_price(pack: Pack, market: Market) -> int:
	return roundi(market.shop_price(pack.card_set.pack_price()) * PACK_SHARE)


## Quanto paga il grossista per un box sigillato, in centesimi (§5.2).
static func box_price(box: Box, market: Market) -> int:
	return roundi(Box.price_for(market.shop_price(box.card_set.pack_price())) * BOX_SHARE)


## Il totale `total` coi Contatti all'ingrosso: `bonus` punti percentuali in più (§9.2).
static func with_bonus(total: int, bonus: int) -> int:
	return roundi(total * (100 + bonus) / 100.0)


## Quanto incasserebbe partendo adesso, in centesimi: le carte al prezzo di mercato con la
## saturazione di oggi, contando anche le copie uguali che ha a bordo (§7.3), più i Contatti
## all'ingrosso (`bonus`, in punti percentuali). Non cambia il mercato.
func estimate(market: Market, bonus := 0) -> int:
	var extra := {}
	var total := 0
	for card in cards:
		total += market.wholesale_price_after(card, extra.get(Market.key(card), 0))
		extra[Market.key(card)] = extra.get(Market.key(card), 0) + 1
	for pack in packs:
		total += pack_price(pack, market)
	for box in boxes:
		total += box_price(box, market)
	return with_bonus(total, bonus)


## Parte e vende tutto al grossista (§5.2): le carte contano per la saturazione di oggi, il
## carico si svuota e comincia il viaggio. Restituisce l'incasso, in centesimi, coi Contatti
## all'ingrosso (`bonus`); 0, senza partire, se è vuoto o già in viaggio.
func depart(market: Market, bonus := 0) -> int:
	bought_income = 0
	if is_away() or is_empty():
		return 0
	var total := 0
	var bought := 0
	for card in cards:
		var price := market.wholesale_price(card)
		market.record_wholesale(card)
		total += price
		bought += price if card.paid else 0
	for pack in packs:
		total += pack_price(pack, market)
		bought += pack_price(pack, market) if pack.paid else 0
	for box in boxes:
		total += box_price(box, market)
		bought += box_price(box, market) if box.paid else 0
	bought_income = with_bonus(bought, bonus)
	cards.clear()
	packs.clear()
	boxes.clear()
	away_ticks = trip_ticks
	waited_ticks = 0
	return with_bonus(total, bonus)


## Un tick di simulazione: il viaggio va avanti in ogni fase, anche di sera (§6.7); in garage
## conta l'attesa.
func advance_tick() -> void:
	if away_ticks > 0:
		away_ticks -= 1
	else:
		waited_ticks += 1


## Secondi che mancano al ritorno, arrotondati in su; 0 se è in garage.
func away_seconds() -> int:
	return ceili(float(away_ticks) / TickClock.TICKS_PER_SECOND)


func to_dict() -> Dictionary:
	return {
		"cards": cards.map(func(c: Card) -> Dictionary: return c.to_dict()),
		"packs": packs.map(func(p: Pack) -> Dictionary: return p.to_dict()),
		"boxes": boxes.map(func(b: Box) -> Dictionary: return b.to_dict()),
		"away_ticks": away_ticks,
		"waited_ticks": waited_ticks,
	}


## Il veicolo di `to_dict` al tier `p_tier`, riletto dal salvataggio. I dati sbagliati segnano
## `data`.
static func from_reader(data: SaveReader, p_tier := 0) -> Vehicle:
	var out := Vehicle.new()
	out.set_tier(p_tier)
	for item: Variant in data.list("cards"):
		out.cards.append(Card.from_reader(data.child(item)))
	for item: Variant in data.list("packs"):
		out.packs.append(Pack.from_reader(data.child(item)))
	# I box sono arrivati dopo: i salvataggi di prima non ne hanno a bordo.
	if data.optional("boxes") != null:
		for item: Variant in data.list("boxes"):
			out.boxes.append(Box.from_reader(data.child(item)))
	out.away_ticks = data.integer("away_ticks")
	# L'attesa è arrivata con la Centralina: i salvataggi di prima ripartono da zero.
	if data.optional("waited_ticks") != null:
		out.waited_ticks = data.integer("waited_ticks")
	if out.away_ticks < 0 or out.away_ticks > out.trip_ticks or out.used_slots() > out.slots \
			or out.waited_ticks < 0:
		data.fail()
	return out
