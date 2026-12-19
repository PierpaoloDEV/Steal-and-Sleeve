class_name Pack
extends RefCounted
## Una bustina chiusa, sullo scaffale, in tasca o nel Deposito (SPEC §7.2, §12.4). Il suo
## contenuto è deciso quando compare sullo scaffale: viene tutto dal suo `pack_seed`, così il
## Radar lo vede prima di aprirla, ricaricare non lo cambia e si salva solo set e seed.
## Ha 5 carte: 3 Comuni, il jolly e lo slot raro; 1 su 1.000 è una Bustina d'oro.

const COMMONS := 3
const CARD_COUNT := 5
## Bustina d'oro (§7.2): tutte e 5 le carte almeno Ultra rare. Da chiusa è uguale alle altre.
const GOLDEN_CHANCE := 0.001
## Probabilità di ogni rarità, dalla Comune alla Leggendaria (§7.2).
const WILDCARD_ODDS: Array[float] = [0.76, 0.205, 0.03, 0.004, 0.0008, 0.0002]
const RARE_SLOT_ODDS: Array[float] = [0.0, 0.6, 0.28, 0.09, 0.027, 0.003]
const GOLDEN_ODDS: Array[float] = [0.0, 0.0, 0.0, 0.75, 0.225, 0.025]
## Le varianti (§7.2): ogni carta le tira per conto suo, in qualunque slot.
const HOLO_CHANCE := 0.04
## Solo per Segrete e Leggendarie.
const FULL_ART_CHANCE := 0.05
const MISPRINT_CHANCE := 0.001

var card_set: CardSetData
var pack_seed := 0
## Le carte, nell'ordine in cui escono: 3 Comuni, jolly, slot raro.
var cards: Array[Card] = []
var golden := false
## Pagata al bancone (SPEC §3.5): il segno invisibile "comprata" passa alle sue carte e
## servirà a contare l'incasso da merce comprata (traguardo "Ho cambiato vita", §2.4).
var paid := false:
	set(value):
		paid = value
		for card in cards:
			card.paid = value


func _init(p_set: CardSetData = null, p_seed := 0) -> void:
	card_set = p_set
	pack_seed = p_seed
	if card_set != null:
		_fill()


func to_dict() -> Dictionary:
	return {"set": card_set.id, "seed": str(pack_seed), "paid": paid}


## La bustina di `to_dict`, riletta dal salvataggio: le carte tornano uguali dal seed.
static func from_reader(data: SaveReader) -> Pack:
	var found := CardSets.find(data.text("set"))
	if found == null:
		data.fail()
		found = CardSets.base_set()
	var pack := Pack.new(found, data.big_integer("seed"))
	pack.paid = data.boolean("paid")
	return pack


func _fill() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = pack_seed
	golden = rng.randf() < GOLDEN_CHANCE
	for slot in CARD_COUNT:
		var rarity := _roll_rarity(rng, _odds_for(slot))
		var card := Card.new(card_set, card_set.first_index(rarity) \
				+ rng.randi_range(0, card_set.rarity_count(rarity) - 1))
		card.holo = rng.randf() < HOLO_CHANCE
		card.full_art = rarity >= CardSetData.Rarity.SECRET and rng.randf() < FULL_ART_CHANCE
		if rng.randf() < MISPRINT_CHANCE:
			card.misprint = rng.randi_range(Card.Misprint.NAME, Card.Misprint.ART) as Card.Misprint
		cards.append(card)


## Le probabilità delle rarità nello slot `slot`; vuote per le Comuni fisse.
func _odds_for(slot: int) -> Array[float]:
	if golden:
		return GOLDEN_ODDS
	if slot == COMMONS:
		return WILDCARD_ODDS
	if slot == COMMONS + 1:
		return RARE_SLOT_ODDS
	return []


## Una rarità a caso con le probabilità `odds`; senza probabilità, Comune.
static func _roll_rarity(rng: RandomNumberGenerator, odds: Array[float]) -> CardSetData.Rarity:
	if odds.is_empty():
		return CardSetData.Rarity.COMMON
	var roll := rng.randf()
	var last := CardSetData.Rarity.COMMON
	for rarity in odds.size():
		if odds[rarity] <= 0.0:
			continue
		last = rarity as CardSetData.Rarity
		roll -= odds[rarity]
		if roll < 0.0:
			return last
	return last
