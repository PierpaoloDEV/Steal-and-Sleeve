class_name Market
extends RefCounted
## Il prezzo di mercato delle carte (SPEC §7.3):
## `valore_base_rarità × moltiplicatore_set × varianti × domanda × qualità_copia`, in centesimi.
## La qualità vale solo per le copie del Duplicatore (§6.8). Nelle città dopo la prima tutto è
## moltiplicato per `value_factor` (§9.8): il moltiplicatore delle carte della Notorietà per il calo
## dei ricavi della difficoltà; lo seguono anche i prezzi dei negozi.
## La domanda di ogni carta oscilla giorno per giorno entro ±30%: viene dal seed della
## partita, quindi non si salva. Al grossista ogni copia uguale venduta nello stesso giorno
## vale l'1% in meno della prima, fino al 40%: quelle sì si contano e si salvano. Si contano
## a parte anche le copie del Duplicatore vendute oggi, per il traguardo "Fabbrica di doppioni"
## (§2.4).

## Il valore base di ogni rarità nel set base, in centesimi (§7.2).
const BASE_VALUES: Array[int] = [5, 25, 150, 800, 4_000, 25_000]
## Di quanto può salire o scendere la domanda di una carta (§7.3).
const DEMAND_SWING := 0.3
## Ogni quanti giorni la domanda di una carta cambia direzione; in mezzo sfuma.
const DEMAND_DAYS := 4
## La saturazione al grossista (§7.3): -1% a copia uguale, non sotto il 40%.
const SATURATION_STEP := 0.01
const SATURATION_FLOOR := 0.4

## Il seed della partita, da cui viene la domanda.
var game_seed := 0
## Il giorno della partita, da 1.
var day := 1
## Copie vendute oggi al grossista, per carta ("CON:37").
var sold_today := {}
## Di quelle, quante erano copie del Duplicatore (§6.8), per carta.
var duplicates_today := {}
## Quanto vale una copia del Duplicatore sull'originale (§6.8): lo decide "Duplicatore: qualità".
var copy_quality := Duplicator.QUALITIES[0]
## Quanto vale tutto in questa città rispetto alla prima (§9.8): lo decide il Run.
var value_factor := 1.0


func _init(p_game_seed := 0) -> void:
	game_seed = p_game_seed


## Comincia un giorno nuovo: la domanda cambia e la saturazione riparte da zero.
func begin_day(p_day: int) -> void:
	day = p_day
	sold_today.clear()
	duplicates_today.clear()


## Quanto vale la carta oggi, in centesimi, senza la saturazione.
func price(card: Card) -> int:
	return roundi(base_price(card, copy_quality) * value_factor * demand(card))


## Il prezzo pieno in negozio, in questa città, di ciò che nella prima costa `cents` (§9.8).
func shop_price(cents: int) -> int:
	return roundi(cents * value_factor)


## Quanto vale la carta con la domanda nella media, in centesimi non arrotondati. Una copia del
## Duplicatore vale `quality` dell'originale (§6.8).
static func base_price(card: Card, quality := Duplicator.QUALITIES[0]) -> float:
	var value := BASE_VALUES[card.rarity()] * card.card_set.multiplier() * card.variant_multiplier()
	return value * quality if card.is_copy else value


## Quanto paga il grossista per la carta adesso, contando le copie uguali già vendute oggi.
func wholesale_price(card: Card) -> int:
	return wholesale_price_after(card, 0)


## Quanto pagherebbe il grossista per la carta dopo altre `more` copie uguali vendute oggi,
## oltre a quelle già vendute: serve per stimare un carico intero senza venderlo.
func wholesale_price_after(card: Card, more: int) -> int:
	return roundi(price(card) * saturation(sold_today.get(key(card), 0) + more))


## Una carta venduta al grossista: le copie uguali che seguono valgono un po' meno (§7.3).
## Le compere dei clienti non contano.
func record_wholesale(card: Card) -> void:
	var id := key(card)
	sold_today[id] = sold_today.get(id, 0) + 1
	if card.is_copy:
		duplicates_today[id] = duplicates_today.get(id, 0) + 1


## Le copie del Duplicatore della stessa carta vendute oggi al grossista, della carta che ne ha
## più: per il traguardo "Fabbrica di doppioni" ne servono 50 (§2.4).
func most_duplicates_today() -> int:
	var most := 0
	for count: int in duplicates_today.values():
		most = maxi(most, count)
	return most


## Quanto vale la prossima copia dopo averne vendute `sold` uguali oggi: la 2ª il 99%, la
## 51ª il 50%, mai sotto il 40%.
static func saturation(sold: int) -> float:
	return maxf(SATURATION_FLOOR, 1.0 - SATURATION_STEP * sold)


## La domanda della carta oggi, tra 0,7 e 1,3: un andamento che sfuma tra un valore a caso
## ogni `DEMAND_DAYS` giorni e il successivo.
func demand(card: Card) -> float:
	@warning_ignore("integer_division")
	var step := (day - 1) / DEMAND_DAYS
	var along := float((day - 1) % DEMAND_DAYS) / DEMAND_DAYS
	var eased := along * along * (3.0 - 2.0 * along)
	return 1.0 + DEMAND_SWING * lerpf(_knot(card, step), _knot(card, step + 1), eased)


## Un valore a caso tra -1 e 1, sempre uguale per questa carta e questo passo.
func _knot(card: Card, step: int) -> float:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([game_seed, card.card_set.id, card.index, step])
	return rng.randf_range(-1.0, 1.0)


## Come si conta una carta per la saturazione: set e numero ("CON:37"); le varianti non contano.
static func key(card: Card) -> String:
	return "%s:%d" % [card.card_set.id, card.index]


func to_dict() -> Dictionary:
	return {"sold_today": sold_today.duplicate(), "duplicates_today": duplicates_today.duplicate()}


## Il mercato di `to_dict`, per la partita col seed `p_game_seed` al giorno `p_day`.
static func from_reader(data: SaveReader, p_game_seed: int, p_day: int) -> Market:
	var market := Market.new(p_game_seed)
	market.day = p_day
	_read_counts(data, data.optional("sold_today"), market.sold_today)
	# I salvataggi di prima del Duplicatore non le hanno.
	var duplicates: Variant = data.optional("duplicates_today")
	if duplicates != null:
		_read_counts(data, duplicates, market.duplicates_today)
	return market


## Mette in `into` i conteggi per carta di `source`; se non sono conteggi, segna `data` come
## rovinato.
static func _read_counts(data: SaveReader, source: Variant, into: Dictionary) -> void:
	if not source is Dictionary:
		data.fail()
		return
	for key: Variant in source:
		var count: Variant = source[key]
		if not key is String or not ((count is float and count == floorf(count) and count >= 0) \
				or (count is int and count >= 0)):
			data.fail()
			continue
		into[key] = int(count)
