class_name SetPlace
extends Resource
## Il "dove" di un set (SPEC §7.1, §12.3): dove stanno le creature. Porta lo sfondo, i suoi
## 2 colori e i titoli da 5 a 9. Il nome è un complemento che non cambia ("del Condominio"),
## così ogni chi più ogni dove fa un nome corretto in tutte le lingue.

## Il primo dei titoli del dove (§7.2): i titoli da 0 a 4 sono del chi.
const FIRST_TITLE := 5
const TITLE_COUNT := 5

## La sigla del set della prima città da cui viene (es. "CON"): dà nomi di modelli e chiavi.
@export var id := ""
## I 2 colori dello sfondo (§7.1): il fondo e la pedana.
@export var background_colors := PackedColorArray()


## La chiave di traduzione del complemento (es. "del Condominio").
func name_key() -> String:
	return "SET_PLACE_%s" % id


## Il nome della parte in `set_parts.glb` dello sfondo.
func background_part() -> String:
	return "background_%s" % id.to_lower()


## La chiave di traduzione del titolo numero `title`, da 5 a 9 (es. "senza Ascensore").
func title_key(title: int) -> String:
	return "CARD_TITLE_%s_%d" % [id, title]
