class_name SoundFader
extends Node
## Suoni che si ripetono e si danno il cambio con una dissolvenza (SPEC §10.3): chi lo usa dice cosa si
## deve sentire adesso (`listen`), e qui ci si arriva piano, senza stacchi.
## Lo usano i rumori di fondo (`PlaceAmbience`) e la musica dei luoghi (`PlaceMusic`).

## Quanto dura la dissolvenza, in secondi.
var fade_seconds := 1.5
## Se un suono che torna riprende da dove era rimasto; altrimenti ricomincia da un punto a caso.
var resumes := false

var _wanted: Dictionary[StringName, float] = {}
var _players: Dictionary[StringName, AudioStreamPlayer] = {}
## Quanto si sente ogni suono, come ampiezza da 0 a 1: è questa che si muove piano.
var _gains: Dictionary[StringName, float] = {}
## Dove si è fermato ogni suono, in secondi.
var _left_at: Dictionary[StringName, float] = {}


## Da adesso si sente `wanted`: per ogni suono di `SoundBook`, di quanto cambia il suo volume in dB.
func listen(wanted: Dictionary[StringName, float]) -> void:
	_wanted = wanted


## Quanto si sente adesso il suono `id`, da 0 a 1 (per i test).
func gain(id: StringName) -> float:
	return _gains.get(id, 0.0)


func _process(delta: float) -> void:
	for id in _wanted:
		if not _gains.has(id):
			_start(id)
	for id: StringName in _gains.keys():
		var target := db_to_linear(_wanted[id]) if _wanted.has(id) else 0.0
		_gains[id] = move_toward(_gains[id], target, delta / fade_seconds)
		if _gains[id] <= 0.0 and target <= 0.0:
			_left_at[id] = _players[id].get_playback_position()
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
	if resumes:
		player.seek(_left_at.get(id, 0.0))
	else:
		player.seek(randf() * player.stream.get_length())
