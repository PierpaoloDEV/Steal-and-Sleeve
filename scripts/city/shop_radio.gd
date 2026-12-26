class_name ShopRadio
extends Node3D
## La radio di un negozio (SPEC §10.3): un altoparlante in alto sopra il bancone, col brano del livello.
## Dentro si sente dappertutto; da fuori arriva smorzata dai muri e si perde lungo la strada.
## È accesa a negozi aperti, e finché sei dentro anche dopo la chiusura.

## Fin dove si sente oltre i muri, in metri.
const HEARD_OUTSIDE := 16.0
## Quanto la smorzano i muri: volume in dB e acuti che passano, in Hz.
const WALLS_DB := -9.0
const WALLS_HZ := 1800.0
const OPEN_HZ := 20500.0
const HEIGHT := 2.8
const FADE_SECONDS := 1.0

## Se sei dentro, lo dice il negozio.
var listener_inside := false
## Se è accesa.
var on := false

var player: AudioStreamPlayer3D

var _db := 0.0
var _gain := 0.0
var _walls := 1.0


func setup(shop: Shop) -> void:
	var level := shop.data.level
	var id := &"music_radio_fair" if level == CardSetData.FAIR_LEVEL else StringName("music_radio_%d" % level)
	position = Shop.counter_position(shop.data)
	position.y = HEIGHT
	var half := shop.data.size / 2.0
	var reach := (half + Vector2(absf(position.x), absf(position.z))).length()
	player = Audio.speaker(self, "Speaker", id, reach + HEARD_OUTSIDE)
	# Più grande il negozio, più lontano arriva: in fondo alla sala cala appena.
	player.unit_size = reach
	player.max_db = 0.0
	_db = SoundBook.spec(id).db
	_apply()


func _process(delta: float) -> void:
	_gain = move_toward(_gain, 1.0 if on else 0.0, delta / FADE_SECONDS)
	_walls = move_toward(_walls, 0.0 if listener_inside else 1.0, delta / FADE_SECONDS)
	var wanted := _gain > 0.0 and _near()
	if wanted and not player.playing and not player.stream_paused:
		Audio.play(player)
		# Una radio va avanti anche quando non la senti.
		player.seek(fmod(Time.get_ticks_msec() / 1000.0, player.stream.get_length()))
	elif not wanted and Audio.is_on(player):
		Audio.stop(player)
	_apply()


## Troppo lontana non si sente comunque: spenta non costa niente.
func _near() -> bool:
	var camera := get_viewport().get_camera_3d()
	return camera != null and camera.global_position.distance_to(global_position) < player.max_distance


func _apply() -> void:
	player.volume_db = _db + WALLS_DB * _walls + linear_to_db(maxf(_gain, 0.0001))
	player.attenuation_filter_cutoff_hz = OPEN_HZ * pow(WALLS_HZ / OPEN_HZ, _walls)
