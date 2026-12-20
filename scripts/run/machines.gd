class_name Machines
extends RefCounted
## Dove si trovano i macchinari della Ferramenta (SPEC §6.3): una risorsa `MachineData` per id
## in `data/machines/`. L'elenco è scritto qui, non letto dalla cartella, così funziona anche nel
## gioco esportato; un test controlla che ogni file della cartella ci sia.

const DIR := "res://data/machines/"
## Tutti i macchinari, nell'ordine del listino di §6.3: è quello delle liste del tablet dentro
## ogni livello del retrobottega.
const IDS: Array[String] = ["belt", "loading_bay", "unpacker_desk", "card_box", "splitter",
		"merger", "fast_belt", "rarity_sorter", "collector", "programmable_sorter",
		"vehicle_belt", "display_feeder", "shipping_hub", "duplicator", "robot_arm",
		"express_belt", "unpacking_line"]
## Il primo livello del retrobottega in cui si costruisce (§6.1): la Stanzetta non ha spazio.
const FIRST_BACKROOM := 2
## Quanti nastri compra il secondo pulsante della Ferramenta (§6.3).
const BELT_BATCH := 10

static var _loaded := {}


## Il macchinario `id`; null se non esiste.
static func find(id: String) -> MachineData:
	if _loaded.has(id):
		return _loaded[id]
	if not IDS.has(id):
		return null
	var data := load(DIR + id + ".tres") as MachineData
	if data != null and data.id == id:
		_loaded[id] = data
		return data
	return null


## Tutti i macchinari, nell'ordine di `IDS`.
static func all() -> Array[MachineData]:
	var out: Array[MachineData] = []
	for id in IDS:
		var data := find(id)
		if data != null:
			out.append(data)
	return out


## I macchinari che sblocca il retrobottega di livello `level`, nell'ordine di `IDS`.
static func of_level(level: int) -> Array[MachineData]:
	return all().filter(func(data: MachineData) -> bool: return data.backroom == level)
