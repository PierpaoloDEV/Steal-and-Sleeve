class_name BenchSounds
extends Node
## I suoni del banco da lavoro (SPEC §6.2): strappo, carte, stelle, tamburo e la frase di ogni rarità.
## Lo strappo cambia ogni volta un po' di tono e volume, così 40 bustine di fila non suonano uguali.
## Stelle, tamburo, frasi e luce dorata sono tutti in Fa maggiore, sulla melodia del retrobottega: chi
## ne rifà uno resti lì, perché si sentono insieme. Tutto va sul bus degli effetti.

const VOICES := 12
## I colpi di tamburo dell'attesa, in semitoni sopra il primo: restano nella tonalità.
const DRUM_STEPS: Array[int] = [0, 2, 4]
## Il volume della frase di ogni rarità, in dB: più è rara, più si sente.
const RARITY_DB: Array[float] = [-14.0, -8.0, -6.0, -3.0, -1.0, 0.0]

## Spento, non suona niente (i test).
var muted := DisplayServer.get_name() == "headless"

var _players: Array[AudioStreamPlayer] = []


func _ready() -> void:
	for i in VOICES:
		_players.append(Audio.flat(self, "Voice%d" % i, &"bench_tear"))
	if muted:
		return
	# Pronti subito: caricarli al momento farebbe uno scatto.
	for id in SoundBook.ids():
		if id.begins_with("bench_"):
			SoundBook.stream(id)


## Lo strappo della bustina, ogni volta un po' diverso.
func tear(speed := 1.0) -> void:
	_play(&"bench_tear", lerpf(1.0, speed, 0.12))


## La stella `step` (da 0) della scalata: la nota sale a ogni stella.
func star(step: int) -> void:
	_play("bench_star%d" % step, 1.0, step * 0.6)
	if step >= CardSetData.Rarity.RARE:
		_play(&"bench_drum", 1.0, -6.0 + step)


## Il colpo di tamburo `beat` (da 0), nell'attesa prima di girare una carta molto rara.
func drum(beat: int) -> void:
	_play(&"bench_drum", pow(2.0, DRUM_STEPS[beat] / 12.0))


## La carta che si gira.
func flip() -> void:
	_play(&"bench_flip", 1.0)


## Una carta che si posa sul banco o nel vassoio.
func deal() -> void:
	_play(&"bench_deal", 1.0)


## La frase della carta girata, secondo la sua rarità; l'olografica ha in più un brillio.
func reveal(rarity: CardSetData.Rarity, holo: bool) -> void:
	_play("bench_rarity%d" % rarity, 1.0, RARITY_DB[rarity])
	if holo:
		_play(&"bench_holo", 1.0)


## La luce dorata che esce da una Bustina d'oro strappata.
func golden() -> void:
	_play(&"bench_golden", 1.0)


## `db` si somma al volume scritto in `SoundBook`.
func _play(id: StringName, pitch: float, db := 0.0) -> void:
	if muted:
		return
	for player in _players:
		if not player.playing:
			Audio.load_sound(player, id)
			player.pitch_scale = pitch
			player.volume_db += db
			Audio.play(player)
			return
