class_name UpgradeData
extends Resource
## Un potenziamento nei dati (SPEC §9, §12.3): una risorsa in `data/upgrades/`, che il tablet
## mostra nella scheda Potenziamenti (§9.0) e il Run compra un livello alla volta.
## - **Ogni livello** ha il retrobottega che lo sblocca (`unlock_levels`): il livello del
##   retrobottega apre i potenziamenti a gruppi (§9.0), e i livelli in più di una cosa che hai
##   già possono arrivare con le espansioni dopo.
## - **Il prezzo** di un livello è quello del listino (`prices`, §8.2, §8.3) se c'è; dove il
##   listino finisce, ogni livello costa `base_price × growth^livello` (+15% di default).
## - **Cosa dà** ogni livello si legge in `gives_keys` (un testo per livello, come i nomi delle
##   scarpe) oppure in `gives_format` riempito coi `gives_values` ("%s tasche" con "6").
## Gli effetti veri li applica chi li usa, leggendo il livello comprato dal Run.

## I filtri del tablet (§9.0), ognuno col suo colore.
enum Category { YOU, GADGET, STREET, GANG, WAREHOUSE, SELLING }

## La crescita di default dei prezzi dove il listino finisce: ogni livello +15%.
const DEFAULT_GROWTH := 1.15
## I colori dei filtri, nell'ordine di `Category`.
const CATEGORY_COLORS: Array[Color] = [Color("3f74ad"), Color("8152ad"), Color("b8862e"),
		Color("a8484f"), Color("3f8f5e"), Color("2f8a94")]
## Le chiavi dei nomi dei filtri, nell'ordine di `Category`.
const CATEGORY_KEYS: Array[String] = ["UPG_FILTER_YOU", "UPG_FILTER_GADGET", "UPG_FILTER_STREET",
		"UPG_FILTER_GANG", "UPG_FILTER_WAREHOUSE", "UPG_FILTER_SELLING"]

## Il nome del file e dei salvataggi: non cambia mai.
@export var id := ""
## Le chiavi di traduzione del nome e dell'effetto in breve.
@export var name_key := ""
@export var effect_key := ""
@export var category := Category.YOU
## L'id di ciò che bisogna avere per comprarlo (i potenziamenti dell'Aspiratore); vuoto se niente.
## Con più id separati da `|` ne basta uno (l'Overclock: bracci o linee).
@export var requires := ""
## Il livello del retrobottega che sblocca ogni livello, in ordine: quanti sono, tanti livelli.
@export var unlock_levels: PackedInt32Array = []
## Il listino, in centesimi, livello per livello; può essere più corto di `unlock_levels`.
@export var prices: PackedInt64Array = []
## Il prezzo del livello 0 e la crescita, per i livelli che il listino non ha.
@export var base_price := 0
@export var growth := DEFAULT_GROWTH
## Un consumabile (Monetina, Travestimento, §9.1): non ha livelli, se ne compra uno alla volta
## sempre allo stesso prezzo e il Run ne conta quanti ne hai. `unlock_levels` ha una voce sola,
## il retrobottega che lo sblocca.
@export var consumable := false
## Cosa dà ogni livello: una chiave per livello, oppure un formato con un valore per livello.
@export var gives_keys: PackedStringArray = []
@export var gives_format := ""
@export var gives_values: PackedStringArray = []


## Gli id di `requires`: basta averne uno. Vuoto se non serve niente.
func requirements() -> PackedStringArray:
	return requires.split("|", false)


## Quanti livelli ha in tutto.
func max_level() -> int:
	return unlock_levels.size()


## Quanto costa comprare il livello `level` (da 0: il primo acquisto è il livello 0), in
## centesimi: dal listino, oppure `base_price × growth^level` arrotondato all'euro.
func price(level: int) -> int:
	if level < prices.size():
		return prices[level]
	return roundi(base_price * pow(growth, level) / 100.0) * 100


## Il retrobottega che serve per il livello `level` (da 0); -1 se non esiste.
func unlock_level(level: int) -> int:
	return unlock_levels[level] if level >= 0 and level < unlock_levels.size() else -1


## Il primo retrobottega che lo fa vedere: quello del suo primo livello.
func first_backroom() -> int:
	return unlock_level(0)


## Quanti livelli sono comprabili col retrobottega `backroom`.
func levels_open(backroom: int) -> int:
	var count := 0
	for needed in unlock_levels:
		if needed <= backroom:
			count += 1
	return count


## Cosa dà il livello `level` (da 0), già tradotto; vuoto se non c'è scritto.
func gives(level: int) -> String:
	if level < 0 or level >= max_level():
		return ""
	if level < gives_keys.size():
		return TranslationServer.translate(gives_keys[level])
	if not gives_format.is_empty() and level < gives_values.size():
		return TranslationServer.translate(gives_format) % NumberText.decimal(gives_values[level])
	return ""
