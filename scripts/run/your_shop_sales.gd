class_name YourShopSales
extends RefCounted
## La vendita al dettaglio del tuo negozio (SPEC §5.4, §9.7): gli espositori e i clienti, solo
## dati, dentro il `Run`. La scena del locale li legge e recita le visite già decise qui.
## - **Il livello** è quello del potenziamento "Il tuo negozio" (0 = bancone chiuso): dice quanti
##   espositori ci sono (`Balance.displays`), quanti clienti arrivano al minuto (`Balance.customers_per_minute`)
##   e da quando arrivano Influencer, Scaffale sigillati e Riccone.
## - **Gli espositori** tengono `DISPLAY_SLOTS` carte ciascuno, in una sola fila (`cards`): la
##   carta `i` sta nell'espositore `i / DISPLAY_SLOTS`. Dal livello 3 lo **Scaffale sigillati**
##   tiene bustine e box (`packs`, `boxes`), `SEALED_SLOTS` posti in tutto: una bustina ne
##   occupa uno, un box `BOX_SLOTS`, come sul veicolo (§5.2).
## - **I clienti** arrivano solo di giorno e solo se c'è qualcosa esposto: a ogni tick c'è la
##   probabilità `clienti al minuto / 600` che ne entri uno. Prende da 1 a 3 oggetti a caso tra
##   quelli esposti e paga una carta il prezzo di mercato di oggi +30% (`Balance.customer_markup`), una bustina o un
##   box il prezzo in negozio. Le loro compere non contano per la saturazione (§7.3).
## - **Il Riccone** (dal livello 4, un cliente su 10) paga il doppio (`Balance.rich_markup`).
## - **L'Influencer** (dal livello 2) passa circa un giorno su 7: deciso la mattina, è uno dei
##   clienti di quel giorno, e il giorno dopo arrivano il 30% di clienti in più.
## - Ogni visita finisce in `visits`, che la scena prende (`take_visits`) per recitarla.

## Chi è il cliente: uno qualsiasi, il Riccone o l'Influencer.
enum Kind { NORMAL, RICH, INFLUENCER }

## Le carte di un espositore (§5.4).
const DISPLAY_SLOTS := 20
## I posti dello Scaffale sigillati, e quanti ne prende un box.
const SEALED_SLOTS := 20
const BOX_SLOTS := 5
## Espositori e clienti al minuto a ogni livello, da 0 (bancone chiuso) a 5 (Boutique).
const MAX_LEVEL := 5
## Da che livello arrivano l'Influencer, lo Scaffale sigillati e il Riccone.
const INFLUENCER_FROM := 2
const SEALED_FROM := 3
const RICH_FROM := 4
## Un cliente su 10 è il Riccone; un giorno su 7 passa l'Influencer.
const RICH_CHANCE := 0.1
const INFLUENCER_DAY_CHANCE := 1.0 / 7.0
## Quando l'Influencer deve passare, ogni cliente ha questa probabilità di essere lui: così arriva
## a giornata già iniziata, non per primo.
const INFLUENCER_PICK_CHANCE := 0.1
## I clienti in più il giorno dopo l'Influencer.
const INFLUENCER_BOOST := 1.3
## Quanti oggetti prende un cliente, al minimo e al massimo.
const MIN_PICKS := 1
const MAX_PICKS := 3
const TICKS_PER_MINUTE := 60 * TickClock.TICKS_PER_SECOND
## Quante visite aspettano al massimo di essere recitate: se nessuno le guarda, le vecchie si
## perdono (i soldi no).
const MAX_PENDING_VISITS := 16

## Il livello del potenziamento "Il tuo negozio": lo tiene in pari il `Run`.
var level := 0
## Quello che c'è esposto: le carte negli espositori, bustine e box nello Scaffale sigillati.
var cards: Array[Card] = []
var packs: Array[Pack] = []
var boxes: Array[Box] = []
## Se oggi deve passare l'Influencer, e se è già passato (domani più clienti).
var influencer_due := false
var influencer_came := false
## Se oggi arrivano più clienti perché ieri è passato l'Influencer.
var boosted := false
## Quanto hanno pagato i clienti dall'ultimo resoconto, in centesimi.
var income_since_report := 0
## Se nell'ultimo tick è entrato il Riccone. Non si salva.
var rich_came := false
## Quanto dell'incasso dell'ultimo tick viene da merce comprata (§3.5). Non si salva.
var bought_income := 0
## Le visite decise e non ancora recitate dalla scena.
var visits: Array[Visit] = []


## Una visita: chi è entrato, cosa ha preso e quanto ha pagato.
class Visit:
	extends RefCounted
	var kind := Kind.NORMAL
	var cards: Array[Card] = []
	var packs: Array[Pack] = []
	var boxes: Array[Box] = []
	var paid := 0
	## Davanti a quale espositore si è fermato, da 0: quello della prima carta che ha preso; -1 lo
	## Scaffale sigillati.
	var display := -1


## Quanti espositori ci sono al livello `p_level`.
static func displays_at(p_level: int) -> int:
	return Balance.at(Balance.shared().displays, p_level)


## Quanti clienti arrivano al minuto al livello `p_level`, senza l'Influencer.
static func customers_at(p_level: int) -> int:
	return Balance.at(Balance.shared().customers_per_minute, p_level)


## Se il bancone è aperto: hai comprato almeno "Apri il bancone".
func is_open() -> bool:
	return level > 0


## Se c'è lo Scaffale sigillati.
func has_sealed_shelf() -> bool:
	return level >= SEALED_FROM


## Quante carte tengono in tutto gli espositori.
func card_capacity() -> int:
	return displays_at(level) * DISPLAY_SLOTS


func card_room() -> int:
	return maxi(0, card_capacity() - cards.size())


## Quanti posti sono liberi nello Scaffale sigillati; 0 se non c'è.
func sealed_room() -> int:
	if not has_sealed_shelf():
		return 0
	return maxi(0, SEALED_SLOTS - packs.size() - boxes.size() * BOX_SLOTS)


## Se non c'è niente esposto: allora non entra nessuno.
func is_empty() -> bool:
	return cards.is_empty() and packs.is_empty() and boxes.is_empty()


## Mette in vendita `card`, se c'è posto negli espositori.
func show_card(card: Card) -> bool:
	if card == null or card_room() <= 0:
		return false
	cards.append(card)
	return true


## Toglie `card` dagli espositori; false se non c'è.
func take_card(card: Card) -> bool:
	var at := cards.find(card)
	if at < 0:
		return false
	cards.remove_at(at)
	return true


## Mette in vendita la bustina sigillata `pack`, se c'è lo Scaffale sigillati e ha posto.
func show_pack(pack: Pack) -> bool:
	if pack == null or sealed_room() < 1:
		return false
	packs.append(pack)
	return true


## Mette in vendita il box sigillato `box`, se c'è lo Scaffale sigillati e ha posto.
func show_box(box: Box) -> bool:
	if box == null or sealed_room() < BOX_SLOTS:
		return false
	boxes.append(box)
	return true


## Mette negli espositori le carte più care di `from` finché c'è posto (§5.4, "Riempi con le più
## care"), togliendole da `from`. Restituisce quante ne ha messe.
func fill_with_priciest(from: Array[Card], market: Market) -> int:
	var count := mini(card_room(), from.size())
	if count == 0:
		return 0
	# Il prezzo si chiede una volta per carta: a fine città il mazzetto ne ha migliaia.
	var order: Array[Array] = []
	for i in from.size():
		order.append([-market.price(from[i]), i])
	order.sort()
	for pair: Array in order.slice(0, count):
		cards.append(from[pair[1]])
	for card: Card in cards.slice(-count):
		from.erase(card)
	return count


## Comincia una giornata: se ieri è passato l'Influencer oggi arrivano più clienti, e si decide
## se passa oggi.
func begin_day(rng: RandomNumberGenerator) -> void:
	boosted = influencer_came
	influencer_came = false
	influencer_due = level >= INFLUENCER_FROM and rng.randf() < INFLUENCER_DAY_CHANCE


## La probabilità che in un tick entri un cliente.
func arrival_chance() -> float:
	var rate := float(customers_at(level))
	if boosted:
		rate *= INFLUENCER_BOOST
	return rate / TICKS_PER_MINUTE


## Un tick di giornata: forse entra un cliente, sceglie, paga. Restituisce quanto ha pagato, in
## centesimi (0 se non è entrato nessuno). Va chiamato solo di giorno: la sera non entra nessuno.
func advance_tick(rng: RandomNumberGenerator, market: Market) -> int:
	rich_came = false
	bought_income = 0
	if not is_open() or is_empty():
		return 0
	if rng.randf() >= arrival_chance():
		return 0
	var visit := Visit.new()
	if influencer_due and rng.randf() < INFLUENCER_PICK_CHANCE:
		visit.kind = Kind.INFLUENCER
		influencer_due = false
		influencer_came = true
	elif level >= RICH_FROM and rng.randf() < RICH_CHANCE:
		visit.kind = Kind.RICH
		rich_came = true
	var markup := Balance.shared().rich_markup if visit.kind == Kind.RICH else Balance.shared().customer_markup
	var sealed_markup := Balance.shared().rich_markup if visit.kind == Kind.RICH else 1.0
	for i in rng.randi_range(MIN_PICKS, MAX_PICKS):
		var count := cards.size() + packs.size() + boxes.size()
		if count == 0:
			break
		var before := visit.paid
		var bought := false
		var pick := rng.randi_range(0, count - 1)
		if pick < cards.size():
			if i == 0:
				@warning_ignore("integer_division")
				visit.display = pick / DISPLAY_SLOTS
			var card: Card = cards.pop_at(pick)
			visit.cards.append(card)
			bought = card.paid
			visit.paid += roundi(market.price(card) * markup)
		elif pick < cards.size() + packs.size():
			var pack: Pack = packs.pop_at(pick - cards.size())
			visit.packs.append(pack)
			bought = pack.paid
			visit.paid += roundi(market.shop_price(pack.card_set.pack_price()) * sealed_markup)
		else:
			var box: Box = boxes.pop_at(pick - cards.size() - packs.size())
			visit.boxes.append(box)
			bought = box.paid
			visit.paid += roundi(Box.price_for(market.shop_price(box.card_set.pack_price())) * sealed_markup)
		if bought:
			bought_income += visit.paid - before
	income_since_report += visit.paid
	visits.append(visit)
	if visits.size() > MAX_PENDING_VISITS:
		visits.pop_front()
	return visit.paid


## Le visite decise dall'ultima volta, da recitare: dopo, la lista è vuota.
func take_visits() -> Array[Visit]:
	var out := visits
	visits = []
	return out


## Quanto hanno pagato i clienti dall'ultimo resoconto, e si riparte da zero.
func take_income() -> int:
	var out := income_since_report
	income_since_report = 0
	return out


func to_dict() -> Dictionary:
	return {
		"cards": cards.map(func(c: Card) -> Dictionary: return c.to_dict()),
		"packs": packs.map(func(p: Pack) -> Dictionary: return p.to_dict()),
		"boxes": boxes.map(func(b: Box) -> Dictionary: return b.to_dict()),
		"influencer_due": influencer_due,
		"influencer_came": influencer_came,
		"boosted": boosted,
		"income_since_report": income_since_report,
	}


## Il negozio di `to_dict`, al livello `p_level`. I dati sbagliati, o più merce di quanta ne stia
## agli espositori, segnano `data`. Le visite non si salvano: sono solo da recitare.
static func from_reader(data: SaveReader, p_level: int) -> YourShopSales:
	var out := YourShopSales.new()
	out.level = p_level
	for item: Variant in data.list("cards"):
		out.cards.append(Card.from_reader(data.child(item)))
	for item: Variant in data.list("packs"):
		out.packs.append(Pack.from_reader(data.child(item)))
	for item: Variant in data.list("boxes"):
		out.boxes.append(Box.from_reader(data.child(item)))
	out.influencer_due = data.boolean("influencer_due")
	out.influencer_came = data.boolean("influencer_came")
	out.boosted = data.boolean("boosted")
	out.income_since_report = data.integer("income_since_report")
	if out.cards.size() > out.card_capacity() \
			or out.income_since_report < 0 \
			or (not out.has_sealed_shelf() and not (out.packs.is_empty() and out.boxes.is_empty())) \
			or out.packs.size() + out.boxes.size() * BOX_SLOTS > SEALED_SLOTS:
		data.fail()
	return out
