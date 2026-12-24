class_name BenchSounds
extends Node
## I suoni del banco da lavoro (SPEC §6.2). Lo strappo è una registrazione vera
## (`assets/audio/flat/tear.wav`), suonata ogni volta con un po' di tono e volume diversi così 40
## bustine di fila non suonano uguali. Gli altri (stelle, tamburo, la frase di ogni rarità,
## la fanfara della Leggendaria) sono fatti qui finché non arrivano quelli veri (§10.3).
## Tutto va sul bus degli effetti.

const TEAR := preload("res://assets/audio/flat/tear.wav")
const RATE := 22050
const VOICES := 12
## La nota di ogni stella della scalata, in semitoni sopra la prima: la nota sale.
const STAR_STEPS: Array[int] = [0, 2, 4, 7, 9, 12]
## Il volume della frase di ogni rarità, in dB: più è rara, più si sente.
const RARITY_DB: Array[float] = [-14.0, -8.0, -6.0, -3.0, 0.0, 2.0]

## Spento, non suona niente (i test).
var muted := DisplayServer.get_name() == "headless"

static var _sounds := {}
var _players: Array[AudioStreamPlayer] = []


func _ready() -> void:
	for i in VOICES:
		_players.append(Audio.flat(self, "Voice%d" % i, &"bench_tear"))
	if muted:
		return
	# Pronti subito: farli al momento farebbe uno scatto.
	for id in SoundBook.ids():
		if id.begins_with("bench_"):
			SoundBook.stream(id)


## Lo strappo registrato, per `SoundBook`.
static func tear_sound() -> AudioStreamWAV:
	return TEAR


## Il suono `id` del banco, fatto la prima volta che serve. Una frase per rarità, sempre più lunga:
## brillantini, tre note, poi su fino alla fanfara.
static func made(id: String) -> AudioStreamWAV:
	if not _sounds.has(id):
		_sounds[id] = _wav(_samples(id))
	return _sounds[id]


static func _samples(id: String) -> PackedFloat32Array:
	match id:
		"star":
			return _notes([880.0], 0.16, 14.0, 0.5)
		"drum":
			return _notes([62.0], 0.35, 9.0, 1.0)
		"swish":
			return _noise(0.14, 0.25, 4.0)
		"deal":
			return _noise(0.07, 0.3, 5.0)
		"rarity0":
			return _noise(0.07, 0.35, 5.0)
		"rarity1":
			return _notes([659.0], 0.3, 9.0, 0.35)
		"rarity2":
			return _notes([659.0, 784.0, 988.0], 0.6, 5.0, 0.45)
		"rarity3":
			return _notes([523.0, 659.0, 784.0, 1047.0], 0.9, 4.0, 0.5)
		"rarity4":
			return _mix([_notes([440.0, 554.0, 659.0, 880.0, 1109.0], 1.3, 3.0, 0.5),
					_notes([110.0], 1.0, 4.0, 0.6)])
		"rarity5":
			return _mix([_notes([523.0, 659.0, 784.0, 1047.0, 1319.0, 1568.0, 2093.0],
					2.4, 1.8, 0.4), _notes([131.0, 131.0, 196.0, 262.0], 2.0, 2.0, 0.5), _noise(0.9, 0.2, 2.5)])
		"golden":
			return _mix([_notes([1047.0, 1319.0, 1568.0, 2093.0], 1.2, 2.5, 0.35), _noise(1.0, 0.15, 3.0)])
	push_error("BenchSounds: suono sconosciuto " + id)
	return PackedFloat32Array()


## Lo strappo della bustina, ogni volta un po' diverso.
func tear(speed := 1.0) -> void:
	_play(&"bench_tear", lerpf(1.0, speed, 0.12))


## La stella `step` (da 0) della scalata: la nota sale a ogni stella.
func star(step: int) -> void:
	_play(&"bench_star", pow(2.0, STAR_STEPS[step] / 12.0), -5.0)
	if step >= CardSetData.Rarity.RARE:
		_play(&"bench_drum", 1.0 + step * 0.06, -6.0 + step)


## Un colpo di tamburo, nell'attesa prima di girare una carta molto rara.
func drum(pitch := 1.0) -> void:
	_play(&"bench_drum", pitch, -2.0)


## La carta che si gira.
func flip() -> void:
	_play(&"bench_swish", 1.0, -8.0)


## Una carta che si posa sul banco o nel vassoio.
func deal() -> void:
	_play(&"bench_deal", 0.94)


## La frase della carta girata, secondo la sua rarità; l'olografica ha in più un brillio.
func reveal(rarity: CardSetData.Rarity, holo: bool) -> void:
	_play("bench_rarity%d" % rarity, 1.0, RARITY_DB[rarity])
	if holo:
		_play(&"bench_rarity2", 1.8, -8.0)


## La luce dorata che esce da una Bustina d'oro strappata.
func golden() -> void:
	_play(&"bench_golden", 1.0, -2.0)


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


static func _noise(seconds: float, volume: float, decay: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var last := 0.0
	for i in int(seconds * RATE):
		var t := i / float(RATE)
		last = lerpf(last, randf_range(-1.0, 1.0), 0.55)
		out.append(last * volume * exp(-decay * t / seconds) * minf(1.0, t * 300.0))
	return out


## Note una dopo l'altra (85 ms di distanza), che si spengono piano.
static func _notes(freqs: Array[float], seconds: float, decay: float, volume: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(int(seconds * RATE))
	for k in freqs.size():
		var start := int(k * 0.085 * RATE)
		for i in range(start, out.size()):
			var t := (i - start) / float(RATE)
			var phase := TAU * freqs[k] * t
			out[i] += (sin(phase) + 0.35 * sin(phase * 2.0) + 0.15 * sin(phase * 3.01)) \
					* volume * 0.45 * exp(-decay * t) * minf(1.0, t * 400.0)
	return out


static func _mix(parts: Array[PackedFloat32Array]) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for part in parts:
		if part.size() > out.size():
			out.resize(part.size())
	for part in parts:
		for i in part.size():
			out[i] += part[i]
	return out


static func _wav(samples: PackedFloat32Array) -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(samples.size() * 2)
	for i in samples.size():
		data.encode_s16(i * 2, int(clampf(samples[i], -1.0, 1.0) * 32000.0))
	var sound := AudioStreamWAV.new()
	sound.format = AudioStreamWAV.FORMAT_16_BITS
	sound.mix_rate = RATE
	sound.data = data
	return sound
