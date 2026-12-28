class_name ShopData
extends Resource
## Un livello di negozio nei dati (SPEC §3.7, §12.3): da qui la scena `shop.tscn` costruisce
## pavimento, muri, scaffali e commessi, e il Run sa quante bustine ci sono sugli scaffali.
## - **Il set nuovo** lo sceglie il Run per ogni negozio quando raggiunge il livello (§7.1): qui
##   c'è solo quello del livello 1, il set base.
## - **Le Vecchie edizioni** (§3.7, §7.1): dal livello 2 il 20% delle bustine, gli ultimi posti
##   degli scaffali.
## - **Quanto costa arrivarci** (§8.2, §8.3): un listino per quanti negozi hanno già quel livello.
## - **I box** (§3.6): quanti ce ne sono nelle vetrinette chiuse e i punti dove può essere
##   nascosta la chiave, uno a caso ogni mattina.
## - **Chi sorveglia** (§4.4): commessi, controllori e telecamere.
## - **I tavoli dei giocatori** (§3.7) ci sono a ogni livello, dove gli scaffali lasciano posto.
## - **Il Megastore** (livello 6) ha due piani di scaffali e le scale.
## - **La Fiera** (`fair.tres`, §7.1) è un negozio come gli altri nei dati, ma non è uno dei livelli.

## Quante bustine sta su uno scaffale piccolo: 4 ripiani da 2.
const PACKS_PER_SHELF := 8
## Quanti box sta in una vetrinetta.
const BOXES_PER_CABINET := 4
## Quanti giocatori siedono a un tavolo, ognuno con una bustina nella tasca dietro.
const PLAYERS_PER_TABLE := 4
## Dove stanno i livelli dei negozi: `shop_level_<n>.tres`. L'elenco è scritto qui, non letto
## dalla cartella, così funziona anche nel gioco esportato.
const DIR := "res://data/shops/"
const LEVELS: Array[int] = [1, 2, 3, 4, 5, 6]
## Lo scaffale "Vecchie edizioni" (§7.1): da questo livello, con questa parte delle bustine.
const OLD_EDITIONS_FROM := 2
const OLD_EDITIONS_SHARE := 0.2

## I caratteri dei commessi (§4.4).
enum ClerkKind { DISTRACTED, CURIOUS, WANDERER }

## Chi sorveglia a ogni livello (§4.4): più il negozio cresce, più commessi, mescolati.
const CLERKS_BY_LEVEL := {
	1: [ClerkKind.DISTRACTED],
	2: [ClerkKind.WANDERER],
	3: [ClerkKind.DISTRACTED, ClerkKind.WANDERER],
	4: [ClerkKind.CURIOUS, ClerkKind.WANDERER],
	5: [ClerkKind.CURIOUS, ClerkKind.WANDERER, ClerkKind.WANDERER],
	6: [ClerkKind.CURIOUS, ClerkKind.DISTRACTED, ClerkKind.WANDERER, ClerkKind.WANDERER],
}
## Quanti controllori e quante telecamere a ogni livello (§4.4); nessuno dove non è scritto.
const GUARDS_BY_LEVEL := {3: 1, 4: 1, 5: 2, 6: 3}
const CAMERAS_BY_LEVEL := {4: 2, 5: 3, 6: 6}

@export var level := 1
## Facciata × profondità, in metri.
@export var size := Vector2(8, 8)
## Quanti piani di scaffali: due al Megastore, metà scaffali per piano.
@export var floors := 1
## Il vano delle scale tra i due piani, visto da sopra (x e z dal centro del pavimento): si sale
## verso -Z. Vuoto con un piano solo.
@export var stairs := Rect2()
## Dove stanno i tavoli con le persone che si sfidano a carte, al piano terra (x e z dal centro del
## pavimento): lontani da scaffali, bancone e scale (lo controlla un test).
@export var table_spots := PackedVector2Array()
## Bustine sugli scaffali alla mattina.
@export var packs := 40
## Box nella vetrinetta alla mattina.
@export var boxes := 0
## Se le vetrinette stanno dietro al bancone (§4.4, dal livello 5) invece che tra gli scaffali.
@export var boxes_behind_counter := false
## I punti dove può essere nascosta la chiave delle vetrinette (§3.6), da 3 a 5: ogni mattina è
## in uno a caso. Vuoto se il negozio non ha box.
@export var key_spots: Array[KeySpot] = []
## Prezzo di una bustina al bancone, in centesimi (SPEC §7.1: 4 € al livello 1).
@export var pack_price := 400
## Il set delle sue bustine (§7.1). I livelli dal 2 lo avranno con gli 11 set (#59).
@export var card_set: CardSetData
## I commessi del negozio, uno per carattere elencato: di solito quelli di `CLERKS_BY_LEVEL`.
@export var clerks: Array[ClerkKind] = [ClerkKind.DISTRACTED]
## Controllori e telecamere: quelli di `GUARDS_BY_LEVEL` e `CAMERAS_BY_LEVEL`.
@export var guards := 0
@export var cameras := 0
## Le scene visive del negozio (SPEC §12.6): dentro (pavimento, muri, luce) e facciata (muro
## con la porta). Grandi quanto `size`: lo controlla un test.
@export_file("*.tscn") var interior_scene := "res://scenes/city/visual/shop_interior_l1.tscn"
@export_file("*.tscn") var facade_scene := "res://scenes/city/visual/shop_facade_l1.tscn"
## Insegna, tende e arredo davanti alla facciata, sulla strada principale (`StreetFront`); vuoto per la
## Fiera. Nelle traverse li mette il tema della via (`ShopFront`).
@export_file("*.tscn") var front_scene := ""
## Quanto costa portare un negozio a questo livello, in centesimi (§8.2, §8.3): il primo prezzo
## per il primo negozio che ci arriva, il secondo per il secondo… Dopo l'ultimo, ognuno costa
## `upgrade_growth` volte il precedente (1 = sempre l'ultimo prezzo). Vuoto al livello 1.
@export var upgrade_prices: PackedInt64Array = []
@export var upgrade_growth := 1.0

static var _loaded := {}


## Quanti scaffali servono per esporre tutte le bustine.
func shelf_count() -> int:
	return ceili(float(packs) / PACKS_PER_SHELF)


## Quante vetrinette servono per tutti i box; una chiave sola le apre tutte.
func cabinet_count() -> int:
	return ceili(float(boxes) / BOXES_PER_CABINET)


## Quante persone giocano ai tavoli.
func table_seats() -> int:
	return table_spots.size() * PLAYERS_PER_TABLE


## Quanto costa un box al bancone a prezzo pieno, in centesimi (§7.1).
func box_price() -> int:
	return Box.price_for(pack_price)


## Se è la Fiera (§7.1): un negozio a sé, che non si potenzia e non ha le Vecchie edizioni.
func is_fair() -> bool:
	return level == CardSetData.FAIR_LEVEL


## Quante bustine stanno sullo scaffale "Vecchie edizioni" (§3.7): il 20% dal livello 2,
## nessuna alla Fiera.
func old_edition_packs() -> int:
	return roundi(packs * OLD_EDITIONS_SHARE) if level >= OLD_EDITIONS_FROM and not is_fair() else 0


## Quanto costa portare a questo livello il negozio `nth` che ci arriva (da 0: il primo), in
## centesimi, arrotondato all'euro; 0 se il livello non si compra.
func upgrade_price(nth: int) -> int:
	if upgrade_prices.is_empty() or nth < 0:
		return 0
	if nth < upgrade_prices.size():
		return upgrade_prices[nth]
	var extra := nth - upgrade_prices.size() + 1
	return roundi(upgrade_prices[-1] * pow(upgrade_growth, extra) / 100.0) * 100


## Il negozio di livello `p_level`; null se quel livello non c'è ancora nei dati.
static func for_level(p_level: int) -> ShopData:
	if not LEVELS.has(p_level):
		return null
	if not _loaded.has(p_level):
		_loaded[p_level] = load(DIR + "shop_level_%d.tres" % p_level) as ShopData
	return _loaded[p_level]


## Il livello più alto che c'è nei dati.
static func top_level() -> int:
	return LEVELS[-1]


## Il set delle bustine sugli scaffali: finché un livello non ha il suo, il set base.
func sold_set() -> CardSetData:
	return card_set if card_set != null else CardSets.base_set()


## I commessi di un negozio di livello `p_level` (§4.4); nessuno per un livello sconosciuto.
static func clerks_for_level(p_level: int) -> Array[ClerkKind]:
	var kinds: Array[ClerkKind] = []
	kinds.assign(CLERKS_BY_LEVEL.get(p_level, []))
	return kinds
