class_name MusicList
extends Resource
## L'elenco dei brani e di dove si usano (SPEC §10.3): `data/music.tres`. Per cambiare un brano si
## mette il file in `assets/audio/music/` e si cambia la sua riga lì, senza toccare il codice.

const PATH := "res://data/music.tres"

## Il brano di ogni posto: `menu`, `street_<tema della città>`, `radio_<livello del negozio>`,
## `radio_fair`, `backroom` e `villa`.
@export var tracks: Dictionary[StringName, AudioStream] = {}
## Di quanto si alza o si abbassa un posto, in dB; chi manca resta com'è.
@export var volumes: Dictionary[StringName, float] = {}


## Tutti i posti che hanno bisogno di un brano.
static func places() -> Array[StringName]:
	var out: Array[StringName] = [&"menu", &"backroom", &"villa", &"radio_fair"]
	for theme in CityTheme.IDS:
		out.append(StringName("street_" + theme))
	for level in ShopData.LEVELS:
		out.append(StringName("radio_%d" % level))
	return out
