class_name ShopData
extends Resource
## Un livello di negozio nei dati (SPEC §3.7, §12.3): da qui la scena `shop.tscn` costruisce
## pavimento, muri, scaffali e commessi, e il Run sa quante bustine ci sono sugli scaffali.
## Set in vendita, Vecchie edizioni, controllori, telecamere e punti chiave arriveranno coi
## loro ticket.

## Quante bustine sta su uno scaffale piccolo: 4 ripiani da 2.
const PACKS_PER_SHELF := 8

## I caratteri dei commessi (§4.4). Curioso e Girovago arriveranno col loro ticket.
enum ClerkKind { DISTRACTED }

@export var level := 1
## Facciata × profondità, in metri.
@export var size := Vector2(8, 8)
## Bustine sugli scaffali alla mattina.
@export var packs := 40
## Box nella vetrinetta alla mattina.
@export var boxes := 0
## Prezzo di una bustina al bancone, in centesimi (SPEC §7.1: 4 € al livello 1).
@export var pack_price := 400
## I commessi del negozio, uno per carattere elencato (§4.4: al livello 1 un Distratto).
@export var clerks: Array[ClerkKind] = [ClerkKind.DISTRACTED]


## Quanti scaffali servono per esporre tutte le bustine.
func shelf_count() -> int:
	return ceili(float(packs) / PACKS_PER_SHELF)
