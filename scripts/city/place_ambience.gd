class_name PlaceAmbience
extends Node
## I rumori di fondo del posto dove sei (SPEC §10.3): la strada del tema di città, con gli animali finché
## è giorno, e il brusio dei negozi, che cresce col livello. La città dice cosa si deve sentire
## (`listen`); qui si passa da uno all'altro con una dissolvenza.
## Quelli dei macchinari hanno un posto nel mondo e stanno in `MachineSounds`.

## Quanto dura la dissolvenza, in secondi.
const FADE_SECONDS := 1.5
## Quanto resta della strada stando al chiuso, in dB.
const INDOORS_DB := -16.0
## Che brusio c'è in un negozio di ogni livello, e di quanto si alza, in dB.
const MURMURS := {
	1: [&"murmur_small", -4.0], 2: [&"murmur_small", 0.0],
	3: [&"murmur_medium", -1.5], 4: [&"murmur_medium", 0.0],
	5: [&"murmur_large", -1.5], 6: [&"murmur_large", 0.0],
	CardSetData.FAIR_LEVEL: [&"murmur_fair", 0.0],
}

var _wanted: Dictionary[StringName, float] = {}
var _players: Dictionary[StringName, AudioStreamPlayer] = {}
## Quanto si sente ogni rumore, come ampiezza da 0 a 1: è questa che si muove piano.
var _gains: Dictionary[StringName, float] = {}


## Cosa si sente nella città a tema `theme_id`. `shop_level` è il livello del negozio in cui sei, 0 se non
## sei in un negozio aperto; `indoors` se sei al chiuso; `day` finché non è sera.
static func sounds_for(theme_id: String, indoors: bool, shop_level: int, day: bool) -> Dictionary[StringName, float]:
	var out: Dictionary[StringName, float] = {}
	var street_db := INDOORS_DB if indoors else 0.0
	out[StringName("street_" + theme_id)] = street_db
	if day:
		out[StringName("animals_" + theme_id)] = street_db
	if MURMURS.has(shop_level):
		out[MURMURS[shop_level][0]] = MURMURS[shop_level][1]
	return out


## Da adesso si sente `wanted`: per ogni suono di `SoundBook`, di quanto cambia il suo volume in dB.
func listen(wanted: Dictionary[StringName, float]) -> void:
	_wanted = wanted


## Quanto si sente adesso il rumore `id`, da 0 a 1 (per i test).
func gain(id: StringName) -> float:
	return _gains.get(id, 0.0)


func _process(delta: float) -> void:
	for id in _wanted:
		if not _gains.has(id):
			_start(id)
	for id: StringName in _gains.keys():
		var target := db_to_linear(_wanted[id]) if _wanted.has(id) else 0.0
		_gains[id] = move_toward(_gains[id], target, delta / FADE_SECONDS)
		if _gains[id] <= 0.0 and target <= 0.0:
			Audio.stop(_players[id])
			_gains.erase(id)
		else:
			_players[id].volume_db = SoundBook.spec(id).db + linear_to_db(maxf(_gains[id], 0.0001))


func _start(id: StringName) -> void:
	if not _players.has(id):
		_players[id] = Audio.flat(self, String(id).to_pascal_case(), id)
	_gains[id] = 0.0
	var player := _players[id]
	player.volume_db = -80.0
	Audio.play(player)
	# Ogni volta da un punto diverso: rientrando non si risente lo stesso pezzo.
	player.seek(randf() * player.stream.get_length())
