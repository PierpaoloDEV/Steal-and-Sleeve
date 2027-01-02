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

## Attacco e Difesa impossibili dell'errore di stampa (§7.2).
const ABSURD_STATS: Array[Vector2i] = [Vector2i(-7, 9999), Vector2i(9999, -7), Vector2i(0, -40),
		Vector2i(-1, 12345), Vector2i(777, -3), Vector2i(31415, 2)]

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
## Il timbro dorato del casinò (§3.11): per quanto moltiplica il valore, con al massimo un
## decimale; 1 se non c'è. Le copie non l'hanno mai.
var stamp := 1.0


func _init(p_set: CardSetData = null, p_index := 0) -> void:
	card_set = p_set
	index = p_index


func rarity() -> CardSetData.Rarity:
	return card_set.rarity_of(index)


## Cosa c'è stampato sopra.
func info() -> CardSetData.CardInfo:
	return card_set.card(index)


## Il seed della carta (§7.2): da qui vengono creatura e dettagli dell'errore di stampa,
## quindi la stessa carta è sempre uguale. Non dipende dalle varianti.
func art_seed() -> int:
	return hash([card_set.card_seed, index])


## Il nome come è stampato: con l'errore "nome storpiato" due lettere vicine sono scambiate.
func printed_name() -> String:
	var name := info().name
	if misprint != Misprint.NAME or name.length() < 3:
		return name
	var at := 1 + absi(art_seed()) % (name.length() - 2)
	while at < name.length() - 1 and name[at] == name[at + 1]:
		at += 1
	return name.left(at) + name[at + 1] + name[at] + name.substr(at + 2)


## Attacco e Difesa come sono stampati: con l'errore "statistiche assurde" sono numeri
## impossibili (es. −7 e 9999).
func printed_stats() -> Vector2i:
	if misprint == Misprint.STATS:
		return ABSURD_STATS[absi(art_seed()) % ABSURD_STATS.size()]
	return Vector2i(info().attack, info().defense)


## Quale immagine le serve: le olografiche usano quella della carta normale (l'olografica è un
## effetto di chi la mostra); Full art, errori di stampa, copie, col timbro "COPIA", e timbri dorati no.
func art_key() -> String:
	var key := "%s:%d:%d:%d" % [card_set.id, index, int(full_art), misprint]
	if stamp > 1:
		key += ":x%.1f" % stamp
	return key + ":copy" if is_copy else key


## Se è una Leggendaria unica, quella di una stanza segreta (§7.5).
func is_unique() -> bool:
	return card_set.is_unique()


## Se il Duplicatore può ancora fotocopiarla (§6.8): è un originale mai passato di lì, e non una
## Leggendaria unica.
func can_be_copied() -> bool:
	return not is_copy and not duplicated and not is_unique()


## La copia del Duplicatore (§6.8): stessa carta, col timbro "COPIA", che non si duplica più. Le
## varianti diventano normali, salvo olografica e Full art con l'Inchiostro olografico
## (`keep_variants`); il segno "comprata" passa alla copia (§3.5), il timbro dorato mai (§3.11).
func photocopy(keep_variants: bool) -> Card:
	var copy := Card.new(card_set, index)
	copy.is_copy = true
	copy.duplicated = true
	copy.paid = paid
	if keep_variants:
		copy.holo = holo
		copy.full_art = full_art
	return copy


## La stessa carta col timbro dorato `p_stamp` (§3.11). È un oggetto nuovo: chi si ricorda il prezzo di
## quella di prima non si confonde.
func with_stamp(p_stamp: float) -> Card:
	var out := Card.new(card_set, index)
	out.holo = holo
	out.full_art = full_art
	out.misprint = misprint
	out.duplicated = duplicated
	out.paid = paid
	out.stamp = p_stamp
	return out


## Il timbro che avrebbe vincendo `multiplier` volte: si moltiplica con quello che ha già, per difetto a un
## decimale e mai oltre il tetto.
func stamp_after(multiplier: float) -> float:
	return minf(floorf(stamp * multiplier * 10.0 + 0.001) / 10.0, Balance.shared().stamp_cap)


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
			and other.full_art == full_art and other.misprint == misprint \
			and other.is_copy == is_copy and other.stamp == stamp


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
		"stamp": stamp,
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
	# Il timbro è arrivato col casinò: le carte salvate prima non l'hanno.
	if data.optional("stamp") != null:
		var saved := roundf(data.number("stamp") * 10.0) / 10.0
		card.stamp = 1.0 if card.is_copy else clampf(saved, 1.0, Balance.shared().stamp_cap)
	if card.card_set == null:
		data.fail()
		card.card_set = CardSets.base_set()
	elif card.index < 0 or card.index >= card.card_set.card_count():
		data.fail()
		card.index = 0
	return card
