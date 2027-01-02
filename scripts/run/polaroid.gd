class_name Polaroid
extends RefCounted
## Una **Polaroid** (SPEC §2.3): il ricordo di un momento, solo come dati. L'immagine non si salva
## mai: la rifà `PolaroidStudio` da quello che c'è scritto qui, come le carte.

## I momenti, **dal più comune al più raro**: se due capitano insieme vince l'ultimo dell'elenco.
enum Moment { STOLEN, MACHINE, UNPACKER, EJECTED, RICH, GRENADE, SIREN, SECRET, SET, AUCTION,
		LEGENDARY, FULL_ART, GOLDEN, BACKROOM, GOAL }
## Chi è in posa: tu, oppure chi ha aperto la bustina al posto tuo.
enum Who { PLAYER, UNPACKER, ARM, LINE }

## Il posto di chi sta nella scatola e non sulla Bacheca.
const IN_BOX := -1
## La scritta a penna di ogni momento (chiavi di traduzione, col giorno al posto di `%d`).
const CAPTIONS := {
	Moment.STOLEN: "POLAROID_STOLEN", Moment.MACHINE: "POLAROID_MACHINE",
	Moment.UNPACKER: "POLAROID_UNPACKER", Moment.EJECTED: "POLAROID_EJECTED",
	Moment.RICH: "POLAROID_RICH", Moment.GRENADE: "POLAROID_GRENADE",
	Moment.SIREN: "POLAROID_SIREN", Moment.SECRET: "POLAROID_SECRET",
	Moment.SET: "POLAROID_SET", Moment.AUCTION: "POLAROID_AUCTION",
	Moment.LEGENDARY: "POLAROID_LEGENDARY", Moment.FULL_ART: "POLAROID_FULL_ART",
	Moment.GOLDEN: "POLAROID_GOLDEN", Moment.BACKROOM: "POLAROID_BACKROOM",
	Moment.GOAL: "POLAROID_GOAL",
}
## I momenti che succedono in un negozio della città, e quelli che hanno una carta da mostrare.
const IN_SHOP: Array[Moment] = [Moment.STOLEN, Moment.EJECTED, Moment.GRENADE, Moment.SIREN]
const WITH_CARD: Array[Moment] = [Moment.SECRET, Moment.LEGENDARY, Moment.FULL_ART, Moment.GOLDEN,
		Moment.AUCTION, Moment.SET]

var moment := Moment.STOLEN
## Il giorno e la città dello scatto: li mette `Polaroids` quando la foto si fa davvero.
var day := 1
var city := 1
var who := Who.PLAYER
## Le carte in posa: una, o le cinque della Bustina d'oro. Vuoto se il momento non ne ha.
var cards: Array[Card] = []
## Il negozio del momento: il suo numero nella città e il livello che aveva; -1 e 0 se non ce n'è uno.
var shop := -1
var shop_level := 0
## Il macchinario acceso (`MachineData.id`); vuoto negli altri momenti.
var machine := ""
## Dove sta: da 0 a `Polaroids.SPOTS` - 1 sulla Bacheca, `IN_BOX` nella scatola.
var spot := IN_BOX


func _init(p_moment := Moment.STOLEN) -> void:
	moment = p_moment


## Una foto fatta nel negozio numero `p_shop`, di livello `level`.
static func in_shop(p_moment: Moment, p_shop: int, level: int) -> Polaroid:
	var photo := Polaroid.new(p_moment)
	photo.shop = p_shop
	photo.shop_level = level
	return photo


## Una foto con le carte `p_cards` in mano a `p_who`. Un errore di stampa nella foto non c'è: il
## gioco non lo segnala e la Polaroid lo svelerebbe (§2.3, §7.2).
static func with_cards(p_moment: Moment, p_cards: Array[Card], p_who := Who.PLAYER) -> Polaroid:
	var photo := Polaroid.new(p_moment)
	photo.who = p_who
	for card in p_cards:
		var shown := Card.new(card.card_set, card.index)
		shown.holo = card.holo
		shown.full_art = card.full_art
		shown.stamp = card.stamp
		photo.cards.append(shown)
	return photo


## La foto del macchinario `id` appena acceso.
static func of_machine(id: String) -> Polaroid:
	var photo := Polaroid.new(Moment.MACHINE)
	photo.machine = id
	return photo


## La carta in primo piano; null se il momento non ne ha.
func card() -> Card:
	return cards[0] if not cards.is_empty() else null


## La scritta a penna sul bordo, nella lingua del gioco: "Giorno 6, non volevano farmi uscire".
## Della prima città l'obiettivo è una villa: "è tutta mia" (§2.1).
func caption() -> String:
	var key: String = CAPTIONS[moment]
	if moment == Moment.GOAL and CityTheme.id_of(city) == CityTheme.id_of(1):
		key += "_VILLA"
	return tr(key) % day


func to_dict() -> Dictionary:
	return {
		"moment": Moment.keys()[moment],
		"day": day,
		"city": city,
		"who": Who.keys()[who],
		"cards": cards.map(func(c: Card) -> Dictionary: return c.to_dict()),
		"shop": shop,
		"shop_level": shop_level,
		"machine": machine,
		"spot": spot,
	}


## La foto di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> Polaroid:
	var photo := Polaroid.new(data.choice("moment", Moment) as Moment)
	photo.day = data.integer("day")
	photo.city = data.integer("city")
	photo.who = data.choice("who", Who) as Who
	for item: Variant in data.list("cards"):
		photo.cards.append(Card.from_reader(data.child(item)))
	photo.shop = data.integer("shop")
	photo.shop_level = data.integer("shop_level")
	photo.machine = data.text("machine")
	photo.spot = data.integer("spot")
	if photo.day < 1 or photo.city < 1 or photo.spot < IN_BOX or photo.spot >= Polaroids.SPOTS \
			or photo.cards.is_empty() == (photo.moment in WITH_CARD) \
			or (photo.moment in IN_SHOP) != photo._has_shop() \
			or (photo.moment == Moment.MACHINE) != (Machines.find(photo.machine) != null):
		data.fail()
	return photo


func _has_shop() -> bool:
	return shop >= 0 and (ShopData.LEVELS.has(shop_level) or shop_level == CardSetData.FAIR_LEVEL)
