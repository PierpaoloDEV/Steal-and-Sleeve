class_name SetSubject
extends Resource
## Il "chi" di un set (SPEC §7.1, §12.3): chi sono le creature. Porta i 5 accessori in testa,
## i 5 colori delle creature e i titoli da 0 a 4. Nella prima città ogni chi ha il suo dove;
## nelle altre si abbinano diversamente, e la sigla del set resta quella del chi.

## Quanti accessori e quanti titoli porta il chi (§7.1, §7.2).
const ACCESSORY_COUNT := 5
const TITLE_COUNT := 5

## La sigla del set della prima città da cui viene (es. "CON"): dà nomi di modelli e chiavi.
@export var id := ""
## I 5 colori delle creature (§7.1).
@export var creature_colors := PackedColorArray()
## Quale dei 5 colori fa da colore principale della bustina (§7.2): due set dello stesso
## livello devono distinguersi, e al Neon i tubi devono essere ben diversi (Abissi magenta,
## non ciano come lo Spazio).
@export var pack_color_index := 0


## La chiave di traduzione del nome plurale (es. "Condòmini").
func name_key() -> String:
	return "SET_SUBJECT_%s" % id


## Il nome della parte in `set_parts.glb` dell'accessorio numero `accessory`, da 0 a 4.
func accessory_part(accessory: int) -> String:
	return "accessory_%s_%d" % [id.to_lower(), accessory]


## La chiave di traduzione del titolo numero `title`, da 0 a 4 (es. "il Brontolone").
func title_key(title: int) -> String:
	return "CARD_TITLE_%s_%d" % [id, title]
