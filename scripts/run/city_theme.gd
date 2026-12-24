class_name CityTheme
extends Resource
## Il tema di una città (SPEC §3.1): la pianta e l'interno dei negozi restano uguali, cambia l'esterno.
## Fondale, cancello, obiettivo finale col suo modellino, luce della strada. La 1ª città è la provincia
## con la villa, la 2ª il mare con lo yacht, la 3ª la montagna col castello, dalla 4ª in poi il
## tropico con l'isola privata.
## Le scene sono percorsi e si caricano quando servono: la Mensola dei trofei vuole solo il modellino.

const DIR := "res://data/city_themes/"
const IDS: Array[String] = ["province", "sea", "mountain", "tropical"]

@export var id := ""
## Chiavi di traduzione: il tema ("Città di mare"), l'obiettivo com'è scritto sul Rogito ("Yacht nel
## porto") e in breve sul termometro ("Yacht").
@export var name_key := ""
@export var goal_key := ""
@export var goal_short_key := ""
@export_file("*.tscn") var scenery := ""
## Il cancello e l'obiettivo: hanno gli stessi segnaposto di `villa_gate.tscn` e `villa_hill.tscn`.
@export_file("*.tscn") var gate := ""
@export_file("*.tscn") var goal := ""
@export_file("*.tscn") var trophy := ""
## La luce della strada di giorno e di sera.
@export var day: LightPreset
@export var evening: LightPreset
## Il colore dell'obiettivo sulla minimappa.
@export var map_color := Color(0.3, 0.5, 0.25)
## Le palazzine (`Palazzine`): i colori tra cui scelgono muri, persiane e portoni, tetti.
@export var house_walls: Array[Material] = []
@export var house_accents: Array[Material] = []
@export var house_roofs: Array[Material] = []
## Quanto sono ripidi i tetti (1 = come nel kit, 0 = solo cornicioni) e quanti restano comunque piatti.
@export_range(0.0, 2.0) var house_roof_pitch := 1.0
@export_range(0.0, 1.0) var house_flat_odds := 0.25


## Il nome del tema della città numero `city` (da 1), senza caricarlo: basta per confrontare due città.
static func id_of(city: int) -> String:
	return IDS[clampi(city, 1, IDS.size()) - 1]


## Il tema della città numero `city` (da 1). Se nessuno lo tiene si rilegge dal disco a ogni chiamata, con
## tutti i suoi materiali: mai a ogni fotogramma.
static func of_city(city: int) -> CityTheme:
	return load(DIR + id_of(city) + ".tres")
