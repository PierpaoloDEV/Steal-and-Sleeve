class_name Card
extends RefCounted
## Una carta posseduta (SPEC §7.2): quale carta di quale set, con le sue varianti. Si salva
## solo questo (§12.3): nome, titolo, tipo e statistiche si rileggono dal set.

## L'errore di stampa (§7.2): uno solo per carta, e più è vistoso più vale.
enum Misprint { NONE, NAME, STATS, ART }

## Le varianti (§7.2), moltiplicatori che si sommano a prodotto.
const HOLO_MULTIPLIER := 2.0
const FULL_ART_MULTIPLIER := 3.0
const MISPRINT_MULTIPLIERS := {
	Misprint.NONE: 1.0,
	Misprint.NAME: 3.0,
	Misprint.STATS: 5.0,
	Misprint.ART: 7.0,
}

var card_set: CardSetData
## Il numero della carta nel set, da 0 (sulla carta si legge `index + 1`/120).
var index := 0
var holo := false
## Solo Segrete e Leggendarie possono esserlo.
var full_art := false
var misprint := Misprint.NONE
## Fatta dal Duplicatore (§6.8): non entra nell'Album.
var is_copy := false
## Già passata dal Duplicatore: non si duplica di nuovo.
var duplicated := false
## Viene da una bustina pagata al bancone (§3.5).
var paid := false


func _init(p_set: CardSetData = null, p_index := 0) -> void:
	card_set = p_set
	index = p_index


func rarity() -> CardSetData.Rarity:
	return card_set.rarity_of(index)


## Cosa c'è stampato sopra.
func info() -> CardSetData.CardInfo:
	return card_set.card(index)


## Il moltiplicatore di tutte le sue varianti insieme (una Leggendaria Full art olografica
## vale ×6).
func variant_multiplier() -> float:
	var total: float = MISPRINT_MULTIPLIERS[misprint]
	if holo:
		total *= HOLO_MULTIPLIER
	if full_art:
		total *= FULL_ART_MULTIPLIER
	return total


## La stessa carta, varianti comprese: chi la vede la confonde con questa.
func same_as(other: Card) -> bool:
	return other.card_set == card_set and other.index == index and other.holo == holo \
			and other.full_art == full_art and other.misprint == misprint


func to_dict() -> Dictionary:
	return {
		"set": card_set.id,
		"index": index,
		"holo": holo,
		"full_art": full_art,
		"misprint": Misprint.keys()[misprint],
		"copy": is_copy,
		"duplicated": duplicated,
		"paid": paid,
	}


## La carta di `to_dict`, riletta dal salvataggio. Se il set non esiste o il numero è fuori
## dal set, segna `data` come rovinato e restituisce comunque una carta, che il Run scarterà.
static func from_reader(data: SaveReader) -> Card:
	var card := Card.new(CardSets.find(data.text("set")), data.integer("index"))
	card.holo = data.boolean("holo")
	card.full_art = data.boolean("full_art")
	card.misprint = data.choice("misprint", Misprint) as Misprint
	card.is_copy = data.boolean("copy")
	card.duplicated = data.boolean("duplicated")
	card.paid = data.boolean("paid")
	if card.card_set == null:
		data.fail()
		card.card_set = CardSets.base_set()
	elif card.index < 0 or card.index >= CardSetData.CARD_COUNT:
		data.fail()
		card.index = 0
	return card
