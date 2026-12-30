class_name MachineData
extends Resource
## Un macchinario della Ferramenta nei dati (SPEC §6.1, §6.3, §12.3): una risorsa in
## `data/machines/`. Il tablet la mostra nelle schede I miei pezzi e Ferramenta, il Run la
## compra e la piazza nel retrobottega (`BackroomLayout`).
## - **L'ingombro** è in celle: `footprint.x` di traverso e `footprint.y` nel verso in cui guarda
##   (dietro → davanti). Ruotandolo di 90° si scambiano.
## - **Le aperture** (`ports`) dicono dove entra e dove esce la merce, con la regola unica "dietro
##   entra, davanti esce" e le sue eccezioni (§6.1, Collegamenti). Le frecce per terra le
##   disegnano così; la merce che le attraversa arriva con la simulazione (§6.7).

## Dove entra ed esce la merce (§6.1):
## - `STRAIGHT`: dietro entra, davanti esce (nastri, raccoglitore, braccio meccanico…).
## - `SPLIT`: dietro entra, esce davanti e ai lati (splitter, smistatori, duplicatore).
## - `MERGE`: entra dietro e ai lati, esce davanti (unione).
## - `OUT_ONLY`: solo l'uscita davanti (baia di carico, linea di spacchettamento automatica).
## - `IN_ANY`: solo l'ingresso, da qualunque lato (cassetta carte, nastro al veicolo…).
## - `FREE`: nessun lato fisso (la scrivania sbustatore prende e dà da ogni nastro accanto).
## - `NONE`: la merce non ci passa (la centralina di spedizione).
enum Ports { STRAIGHT, SPLIT, MERGE, OUT_ONLY, IN_ANY, FREE, NONE }

## Il nome del file e dei salvataggi: non cambia mai.
@export var id := ""
## Le chiavi di traduzione del nome e dell'effetto in breve.
@export var name_key := ""
@export var effect_key := ""
## Il livello del retrobottega che lo sblocca (§6.3).
@export var backroom := 2
## Il prezzo alla Ferramenta, in centesimi (§6.3); si rivende alla metà. 0: la Ferramenta non lo
## tratta, come la scrivania, che arriva con lo sbustatore (§6.5).
@export var price := 0
## Quante celle occupa: di traverso × nel verso in cui guarda.
@export var footprint := Vector2i.ONE
## Il colore del tipo di macchinario, nelle righe del tablet e sul modello.
@export var color := Color.WHITE
## Un nastro (normale, veloce, express): si stende tenendo premuto, fa le curve da solo e si
## piazza anche sulla cella dove sei in piedi.
@export var belt := false
## Per i nastri, quante celle al secondo fa la merce (§6.7): 1 il normale, 2 il veloce, 4
## l'express. Con 2 posti a cella la portata è il doppio: 2, 4 e 8 oggetti al secondo.
@export var speed := 0
## Dove entra ed esce la merce.
@export var ports := Ports.STRAIGHT
## Quanto è alto il corpo solido, in metri: ci si sbatte e lo sguardo lo trova. Il modello può sporgere sopra.
@export var height := 1.0


## Se la Ferramenta lo vende e lo ricompra.
func for_sale() -> bool:
	return price > 0


## Quanto rende rivenderlo alla Ferramenta: la metà del prezzo (§6.3).
func resale() -> int:
	return price / 2


## L'ingombro ruotato di `turns` quarti di giro: di traverso × in profondità nella stanza.
func size_turned(turns: int) -> Vector2i:
	return footprint if posmod(turns, 2) == 0 else Vector2i(footprint.y, footprint.x)


## L'ingombro da scrivere nel tablet: "2×3".
func footprint_text() -> String:
	return "%d×%d" % [footprint.x, footprint.y]
