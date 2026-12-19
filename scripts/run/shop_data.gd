class_name ShopData
extends Resource
## Un livello di negozio nei dati (SPEC §3.7, §12.3): da qui la scena `shop.tscn` costruisce
## pavimento, muri, scaffali e commessi, e il Run sa quante bustine ci sono sugli scaffali.
## Set in vendita, Vecchie edizioni, controllori, telecamere e punti chiave arriveranno coi
## loro ticket.

## Quante bustine sta su uno scaffale piccolo: 4 ripiani da 2.
const PACKS_PER_SHELF := 8

## I caratteri dei commessi (§4.4).
enum ClerkKind { DISTRACTED, CURIOUS, WANDERER }

## Chi sorveglia a ogni livello (§4.4): più il negozio cresce, più commessi, mescolati.
## Controllori e telecamere arriveranno coi loro ticket.
const CLERKS_BY_LEVEL := {
	1: [ClerkKind.DISTRACTED],
	2: [ClerkKind.WANDERER],
	3: [ClerkKind.DISTRACTED, ClerkKind.WANDERER],
	4: [ClerkKind.CURIOUS, ClerkKind.WANDERER],
	5: [ClerkKind.CURIOUS, ClerkKind.WANDERER, ClerkKind.WANDERER],
	6: [ClerkKind.CURIOUS, ClerkKind.DISTRACTED, ClerkKind.WANDERER, ClerkKind.WANDERER],
}

@export var level := 1
## Facciata × profondità, in metri.
@export var size := Vector2(8, 8)
## Bustine sugli scaffali alla mattina.
@export var packs := 40
## Box nella vetrinetta alla mattina.
@export var boxes := 0
## Prezzo di una bustina al bancone, in centesimi (SPEC §7.1: 4 € al livello 1).
@export var pack_price := 400
## Il set delle sue bustine (§7.1). I livelli dal 2 lo avranno con gli 11 set (#59).
@export var card_set: CardSetData
## I commessi del negozio, uno per carattere elencato: di solito quelli di `CLERKS_BY_LEVEL`.
@export var clerks: Array[ClerkKind] = [ClerkKind.DISTRACTED]
## Le scene visive del negozio (SPEC §12.6): dentro (pavimento, muri, luce) e facciata (muro
## con la porta). Grandi quanto `size`: lo controlla un test.
@export_file("*.tscn") var interior_scene := "res://scenes/city/visual/shop_interior_l1.tscn"
@export_file("*.tscn") var facade_scene := "res://scenes/city/visual/shop_facade_l1.tscn"


## Quanti scaffali servono per esporre tutte le bustine.
func shelf_count() -> int:
	return ceili(float(packs) / PACKS_PER_SHELF)


## Il set delle bustine sugli scaffali: finché un livello non ha il suo, il set base.
func sold_set() -> CardSetData:
	return card_set if card_set != null else CardSets.base_set()


## I commessi di un negozio di livello `p_level` (§4.4); nessuno per un livello sconosciuto.
static func clerks_for_level(p_level: int) -> Array[ClerkKind]:
	var kinds: Array[ClerkKind] = []
	kinds.assign(CLERKS_BY_LEVEL.get(p_level, []))
	return kinds
