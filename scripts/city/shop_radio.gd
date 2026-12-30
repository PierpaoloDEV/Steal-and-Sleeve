class_name ShopRadio
extends Node3D
## La radio di un negozio (SPEC §10.3): un altoparlante in alto sopra il bancone, col brano del livello.
## Dentro si sente dappertutto; fuori no, o coprirebbe la musica della strada e le radio dei vicini.

## Quanto oltre l'angolo più lontano si azzererebbe il volume, in metri: in fondo alla sala cala appena.
const FALLOFF := 16.0
const HEIGHT := 2.8
const FADE_SECONDS := 1.0

## Se è accesa: lo dice il negozio, finché sei dentro.
var on := false

var player: AudioStreamPlayer3D

var _db := 0.0
var _gain := 0.0


func setup(shop: Shop) -> void:
	var level := shop.data.level
	var id := &"music_radio_fair" if level == CardSetData.FAIR_LEVEL else StringName("music_radio_%d" % level)
	position = Shop.counter_position(shop.data)
	position.y = HEIGHT
	var half := shop.data.size / 2.0
	var reach := (half + Vector2(absf(position.x), absf(position.z))).length()
	player = Audio.speaker(self, "Speaker", id, reach + FALLOFF)
	# Più grande il negozio, più lontano arriva.
	player.unit_size = reach
	player.max_db = 0.0
	_db = SoundBook.spec(id).db


func _process(delta: float) -> void:
	_gain = move_toward(_gain, 1.0 if on else 0.0, delta / FADE_SECONDS)
	player.volume_db = _db + linear_to_db(maxf(_gain, 0.0001))
	if _gain > 0.0 and not player.playing and not player.stream_paused:
		Audio.play(player)
		# Una radio va avanti anche quando non la senti.
		player.seek(fmod(Time.get_ticks_msec() / 1000.0, player.stream.get_length()))
	elif _gain <= 0.0 and Audio.is_on(player):
		Audio.stop(player)
