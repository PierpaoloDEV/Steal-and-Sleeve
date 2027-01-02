class_name CardSetData
extends Resource
## Un set di carte nei dati (SPEC §7.1, §12.3): 120 carte, divise per rarità secondo il
## livello del negozio che lo vende. Da `card_seed` vengono nome inventato, titolo, tipo,
## Attacco e Difesa di ogni carta: lo stesso seed dà sempre le stesse carte, e quello degli
## 11 set è scritto nei dati, così sono uguali in ogni città e in ogni partita.
## Un set è un chi (`SetSubject`: accessori, colori delle creature, 5 titoli) più un dove
## (`SetPlace`: sfondo e i suoi colori, altri 5 titoli). Coppie e nomi sono scritti a mano;
## `combine` rifà quelli rimescolati dei salvataggi di prima della #225.

## Ogni set ha 120 carte (§7.1), tranne le Leggendarie uniche (`card_count`).
const CARD_COUNT := 120
## Le rarità (§7.2), dalla più comune alla più rara.
enum Rarity { COMMON, UNCOMMON, RARE, ULTRA_RARE, SECRET, LEGENDARY }
## Il nome di ogni rarità, come chiave di traduzione.
const RARITY_KEYS: Array[String] = ["RARITY_COMMON", "RARITY_UNCOMMON", "RARITY_RARE",
		"RARITY_ULTRA_RARE", "RARITY_SECRET", "RARITY_LEGENDARY"]
## Il livello dei set della Fiera, che non è un livello di negozio (§7.1).
const FAIR_LEVEL := 7
## Il livello delle Leggendarie uniche (§7.5), che nessun negozio vende.
const UNIQUE_LEVEL := 0
## I loro nomi, scritti a mano e uguali in tutte le lingue: una carta per ogni stanza segreta.
const UNIQUE_NAMES: Array[String] = ["Sgraffilauro", "Tecamino", "Serrabrax", "Zittibombo", "Fantorchio"]
## Quante carte di ogni rarità ha un set, per livello (§7.1): salendo ci sono più Segrete e
## Leggendarie al posto di qualche Comune.
const RARITY_COUNTS := {
	UNIQUE_LEVEL: [0, 0, 0, 0, 0, 5],
	1: [48, 32, 22, 10, 6, 2],
	2: [48, 32, 22, 10, 6, 2],
	3: [47, 32, 22, 10, 6, 3],
	4: [44, 32, 22, 10, 8, 4],
	5: [40, 32, 22, 10, 10, 6],
	FAIR_LEVEL: [44, 32, 22, 10, 8, 4],
}
## I tipi inventati (§7.2): solo per gusto, come Attacco e Difesa.
enum Element { FRITTO, GOMMOSO, ELETTRICO, POLVEROSO, COSMICO, BAGNATO }
## Titoli per set (§7.2): i primi 5 vengono dal chi, gli altri 5 dal dove.
const TITLE_COUNT := 10
## Gli stili grafici (§7.2): dipendono solo dal livello, e i 2 set di un livello lo condividono.
enum Style { CLASSIC, COMIC, PIXEL, NEON, MUSEUM, SKETCH }
## Lo stile di ogni livello (§7.2): il Megastore (6) vende un set del 5, quindi Museo.
const STYLES := {
	UNIQUE_LEVEL: Style.CLASSIC,
	1: Style.CLASSIC,
	2: Style.COMIC,
	3: Style.PIXEL,
	4: Style.NEON,
	5: Style.MUSEUM,
	FAIR_LEVEL: Style.SKETCH,
}

## Le sillabe dei nomi inventati, uguali in tutte le lingue (§7.2).
const _SYLLABLES_START := ["Bron", "Gru", "Zum", "Pat", "Sgra", "Mor", "Cic", "Fro", "Bla", "Tru",
		"Gno", "Spe", "Ta", "Bu", "Ri", "Plo"]
const _SYLLABLES_MIDDLE := ["to", "bi", "la", "fo", "cco", "ga", "ru", "zzi", "mba", "ne", ""]
const _SYLLABLES_END := ["lauro", "zilla", "pone", "gnac", "tto", "dorso", "mino", "brax",
		"nocchio", "ldo", "ffo", "rello"]

## L'id del set nei salvataggi: la sigla (es. "CON"), nei rimescolati dei salvataggi vecchi anche
## tutto il necessario per rifarlo (`CardSets.city_id`). Quella stampata è `code`.
@export var id := ""
## Chi sono le creature: accessori, colori, titoli da 0 a 4.
@export var subject: SetSubject
## Dove stanno: sfondo, colori dello sfondo, titoli da 5 a 9.
@export var place: SetPlace
## Uno degli 11 set o le Leggendarie uniche, non un rimescolato dei salvataggi vecchi (§7.1): nome scritto a mano e frasi buffe nell'Album (§7.2).
@export var first_city := false
## Il livello del negozio che lo vende, da 1 a 5, o `FAIR_LEVEL` per la Fiera.
@export var level := 1
## Il seed delle sue carte.
@export var card_seed := 0

var _cards: Array[CardInfo] = []


## La sigla stampata sulle carte, quella del suo chi (es. "CON"): città diverse possono riusarla.
func code() -> String:
	return subject.id if subject != null else id


## Quante carte di rarità `rarity` ha il set.
func rarity_count(rarity: Rarity) -> int:
	return RARITY_COUNTS[level][rarity]


## Quante carte ha il set.
func card_count() -> int:
	return UNIQUE_NAMES.size() if is_unique() else CARD_COUNT


## Se sono le Leggendarie uniche delle stanze segrete (§7.5), fuori dagli 11 set.
func is_unique() -> bool:
	return level == UNIQUE_LEVEL


## Quanto vale il set rispetto al set base (§7.1).
func multiplier() -> float:
	return Balance.shared().set_multipliers[level]


## Quanto costa una sua bustina in negozio, in centesimi (§7.1).
func pack_price() -> int:
	return Balance.shared().pack_prices[level]


## La rarità della carta numero `index` (da 0): i numeri vanno dalle Comuni alle Leggendarie.
func rarity_of(index: int) -> Rarity:
	var first := 0
	for rarity in Rarity.values():
		first += rarity_count(rarity)
		if index < first:
			return rarity
	return Rarity.LEGENDARY


## Lo stile grafico del set (§7.2), dal suo livello.
func style() -> Style:
	return STYLES[level]


## Il colore principale della bustina (§7.2): uno dei colori delle creature, scelto dal chi.
func pack_color() -> Color:
	if subject == null or subject.creature_colors.is_empty():
		return Color("c4563f")
	return subject.creature_colors[clampi(subject.pack_color_index, 0, subject.creature_colors.size() - 1)]


## Il nome del set, tradotto: scritto a mano nella prima città ("Mostri del Condominio"),
## altrimenti chi più dove ("Verdure del Condominio").
func display_name() -> String:
	if first_city or subject == null or place == null:
		return tr("SET_NAME_%s" % id)
	return "%s %s" % [tr(subject.name_key()), tr(place.name_key())]


## La chiave di traduzione del titolo numero `title` (§7.2), es. "CARD_TITLE_CON_3": da 0 a
## 4 dal chi, da 5 a 9 dal dove.
func title_key(title: int) -> String:
	if title < SetPlace.FIRST_TITLE:
		return subject.title_key(title) if subject != null else "CARD_TITLE_%s_%d" % [id, title]
	return place.title_key(title) if place != null else "CARD_TITLE_%s_%d" % [id, title]


## Quante carte hanno una frase buffa (§7.2): le Segrete e le Leggendarie, solo nella prima
## città (122 in tutto).
func quip_count() -> int:
	if not first_city:
		return 0
	return rarity_count(Rarity.SECRET) + rarity_count(Rarity.LEGENDARY)


## La chiave di traduzione della frase buffa della carta `index`, che si legge nell'Album
## (§7.2, §7.4), es. "CARD_QUIP_CON_0"; vuota se la carta non ne ha.
func quip_key(index: int) -> String:
	var first := first_index(Rarity.SECRET)
	if not first_city or index < first or index >= card_count():
		return ""
	return "CARD_QUIP_%s_%d" % [id, index - first]


## Un set delle città dopo la prima (§7.1): il chi `p_subject` nel dove `p_place`, al livello
## `p_level`, con le carte del seed `p_seed`. La sigla è quella del chi.
static func combine(p_subject: SetSubject, p_place: SetPlace, p_level: int, p_seed: int) -> CardSetData:
	var card_set := CardSetData.new()
	card_set.id = p_subject.id
	card_set.subject = p_subject
	card_set.place = p_place
	card_set.level = p_level
	card_set.card_seed = p_seed
	return card_set


## Il primo indice delle carte di rarità `rarity`.
func first_index(rarity: Rarity) -> int:
	var first := 0
	for r in rarity:
		first += rarity_count(r)
	return first


## Cosa c'è stampato sulla carta numero `index`, da 0 a `card_count() - 1`.
func card(index: int) -> CardInfo:
	if _cards.is_empty():
		_cards = _make_cards()
	return _cards[index]


## Tutte le carte del set, dal seed: nomi inventati che non si ripetono, ogni titolo su 12
## carte, tipo e statistiche finte che crescono un po' con la rarità.
func _make_cards() -> Array[CardInfo]:
	var rng := RandomNumberGenerator.new()
	rng.seed = card_seed
	var titles: Array[int] = []
	for i in card_count():
		titles.append(i % TITLE_COUNT)
	if not is_unique():
		_shuffle(titles, rng)
	var used := {}
	var cards: Array[CardInfo] = []
	for index in card_count():
		var info := CardInfo.new()
		info.name = _pick(rng, _SYLLABLES_START) + _pick(rng, _SYLLABLES_MIDDLE) + _pick(rng, _SYLLABLES_END)
		while used.has(info.name):
			info.name = _pick(rng, _SYLLABLES_START) + _pick(rng, _SYLLABLES_MIDDLE) + _pick(rng, _SYLLABLES_END)
		if is_unique():
			info.name = UNIQUE_NAMES[index]
		used[info.name] = true
		var rarity := rarity_of(index)
		info.title = titles[index]
		info.element = rng.randi_range(0, Element.size() - 1) as Element
		info.attack = (1 + rarity + rng.randi_range(0, 3)) * 10
		info.defense = (3 + rarity * 2 + rng.randi_range(0, 3)) * 10
		cards.append(info)
	return cards


static func _pick(rng: RandomNumberGenerator, from: Array) -> String:
	return from[rng.randi_range(0, from.size() - 1)]


## Mescola col generatore dato, non con quello globale: così l'ordine dipende dal seed.
static func _shuffle(items: Array, rng: RandomNumberGenerator) -> void:
	for i in range(items.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var swap: Variant = items[i]
		items[i] = items[j]
		items[j] = swap


## Cosa c'è stampato su una carta del set (§7.2): uguale per tutte le sue copie.
class CardInfo:
	extends RefCounted
	## Il nome inventato, uguale in tutte le lingue; unico nel set.
	var name := ""
	## Quale dei 10 titoli del set: da 0 a 4 dal chi, da 5 a 9 dal dove.
	var title := 0
	var element := Element.FRITTO
	var attack := 0
	var defense := 0
