class_name PrestigeBonuses
extends RefCounted
## Dove si trovano i bonus di Notorietà (SPEC §9.8): una risorsa `PrestigeBonus` per id in
## `data/prestige/`. L'elenco è scritto qui, così funziona anche nel gioco esportato.

const DIR := "res://data/prestige/"
const SUITCASE_ID := "suitcase"
const LINING_ID := "lining"
const APPRENTICE_ID := "apprentice"
const STATUE_ID := "statue"
const IDS: Array[String] = [SUITCASE_ID, LINING_ID, "grandpa_alarm", "grandma_vacuum",
		"childhood_courier", "thief_cousin", "trained_fingers", APPRENTICE_ID, "loyal_customers",
		"family_glasses", "pocket_catalog", "goodnight_grenade", STATUE_ID]

static var _loaded := {}


## Il bonus `id`; null se non esiste.
static func find(id: String) -> PrestigeBonus:
	if not _loaded.has(id):
		if not IDS.has(id):
			return null
		_loaded[id] = load(DIR + id + ".tres") as PrestigeBonus
	return _loaded[id]


## Tutti i bonus, nell'ordine di `IDS`.
static func all() -> Array[PrestigeBonus]:
	var out: Array[PrestigeBonus] = []
	for id in IDS:
		out.append(find(id))
	return out
