class_name Goods
extends RefCounted
## Un oggetto della logistica del retrobottega (SPEC §6.7): una bustina o una carta su un nastro
## o dentro un macchinario. Sono solo dati, non nodi: il retrobottega li disegna con `MultiMesh`.
## - **Dove sta su un nastro:** `progress` va da 0 (appena entrata dal bordo) a
##   `BackroomSim.CELL_STEPS` (al bordo davanti, pronta a passare oltre), in passi interi così la
##   simulazione è uguale su ogni macchina.
## - **Da dove è entrata:** `entered` è il verso (0–3, come `BackroomLayout.DIRS`) in cui si
##   muoveva entrando nella cella: la vista la fa arrivare da quel lato, così le curve si vedono.
## - `last_progress` è dove stava al tick prima: la vista interpola tra i due.
## - **Il vassoio** (`tray`) è l'uscita dello Smistatore programmabile verso cui va la carta
##   (0–2, come `SorterRules.EXIT_SIDES`; -1 nessuna): lo smistatore lo colora appena decide e
##   resta visibile sul nastro finché la carta non entra in un altro macchinario (§6.4).
##   `reserved` dice che la carta è partita per un adesivo "manca nell'album": il suo posto è
##   prenotato e la prossima uguale non risulta più mancante.

var pack: Pack
var card: Card
var progress := 0
var last_progress := 0
var entered := 0
var tray := -1
var reserved := false


static func of_pack(p_pack: Pack) -> Goods:
	var goods := Goods.new()
	goods.pack = p_pack
	return goods


static func of_card(p_card: Card) -> Goods:
	var goods := Goods.new()
	goods.card = p_card
	return goods


func is_pack() -> bool:
	return pack != null


func to_dict() -> Dictionary:
	var out := {"p": progress, "in": entered}
	if tray >= 0:
		out["tray"] = tray
	if reserved:
		out["res"] = true
	if pack != null:
		out["pack"] = pack.to_dict()
	else:
		out["card"] = card.to_dict()
	return out


## L'oggetto di `to_dict`, riletto dal salvataggio. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> Goods:
	var goods := Goods.new()
	if data.optional("pack") != null:
		goods.pack = Pack.from_reader(data.child(data.optional("pack")))
	elif data.optional("card") != null:
		goods.card = Card.from_reader(data.child(data.optional("card")))
	else:
		data.fail()
		return null
	goods.progress = data.integer("p")
	goods.last_progress = goods.progress
	goods.entered = data.integer("in")
	# Vassoio e prenotazione sono arrivati con lo Smistatore programmabile.
	if data.optional("tray") != null:
		goods.tray = data.integer("tray")
	if data.optional("res") != null:
		goods.reserved = data.boolean("res")
	if goods.tray < -1 or goods.tray >= SorterRules.BOXES:
		data.fail()
	if goods.progress < 0 or goods.progress > BackroomSim.CELL_STEPS \
			or goods.entered < 0 or goods.entered > 3:
		data.fail()
	return goods
