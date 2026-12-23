class_name Vacuum
extends Node3D
## L'Aspiratore a spalla (SPEC §3.8 A), davanti alla camera: tenendo premuto il tasto destro dentro
## un negozio aperto per te aspira le bustine in un cono di 60°, una dopo l'altra a ritmo costante.
## Quali e se si può lo dicono negozio e Run; qui ci sono il ritmo, il tubo che si vede e il
## motore. Il motore è basso e resta sotto i suoni delle telecamere (§10.3); si abbassa ancora
## quando qualcuno ti sta beccando.

const VISUAL_SCENE := preload("res://scenes/player/visual/vacuum.tscn")
## L'ampiezza del cono, in gradi: metà per lato di dove guardi.
const CONE_ANGLE := 60.0
## Se nel cono non c'è niente si riguarda dopo tanto, non a ogni fotogramma.
const RETRY_SECONDS := 0.08
## Il motore a pieno regime e senza silenziatore; il silenziatore lo abbassa di altrettanto quanto
## abbassa il rumore. `DUCK_DB` è quanto scende mentre qualcuno ti sta beccando.
const MOTOR_DB := -16.0
const DUCK_DB := -10.0
## Quanto in fretta il motore prende giri, si abbassa e torna su.
const REV_SPEED := 5.0
const DUCK_SPEED := 120.0
const UNDUCK_SPEED := 12.0
## A sacco pieno il motore si strozza.
const CHOKED_PITCH := 0.75
const SHAKE := 0.003

static var _motor_sound: AudioStreamWAV

var _on := false
## Interrotto (flagrante, scena): per riaccenderlo il tasto va mollato e ripremuto.
var _blocked := false
var _once := PressOnce.new("once_vacuum")
## Quante bustine deve ancora aspirare, col ritmo: a 1 se ne stacca una.
var _due := 0.0
var _shop: Shop
var _revs := 0.0
var _duck := 0.0
var _visual: Node3D
var _motor: AudioStreamPlayer


func _ready() -> void:
	_visual = VISUAL_SCENE.instantiate()
	add_child(_visual)
	for geometry: GeometryInstance3D in _visual.find_children("*", "GeometryInstance3D", true, false):
		geometry.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_motor = AudioStreamPlayer.new()
	_motor.name = "Motor"
	_motor.bus = &"Effects"
	add_child(_motor)
	_refresh()


## Se sta aspirando adesso: chi ti vede ti vede rubare, anche se nel cono non c'è niente.
func is_on() -> bool:
	return _on


## Quante volte più in fretta sale il sospetto di chi ti ha in periferia: 1 da spento.
func noise() -> float:
	return Perks.vacuum_noise(Game.run) if _on else 1.0


## Dove finiscono le bustine, nel mondo: la bocca del tubo.
func mouth() -> Vector3:
	return (_visual.get_node("Mouth") as Node3D).global_position


## Si spegne, e resta spento finché il tasto non viene mollato.
func cancel() -> void:
	_on = false
	_once.stop()
	_blocked = true


## Un passo: lo chiama il giocatore quando ha i comandi.
func update(delta: float, player: Player) -> void:
	var held := _once.read(&"vacuum") and not player.cursor_free
	if not Input.is_action_pressed("vacuum"):
		_blocked = false
	_shop = _shop_around(player) if held and not _blocked else null
	var on := _shop != null and _shop.run.can_use_vacuum(_shop.index)
	if on and not _on:
		_due = 0.0
		_shop.start_sweep()
	_on = on
	if not _on:
		# "Premi una volta": uscendo dal negozio si spegne, e rientrando non riparte da solo.
		_once.stop()
		return
	var rate := Perks.vacuum_rate(_shop.run)
	_due += rate * delta
	while _due >= 1.0:
		if not _shop.vacuum_next(player):
			_due = 1.0 - rate * RETRY_SECONDS
			return
		_due -= 1.0


## Il negozio in cui sei; null per strada o a casa.
func _shop_around(player: Player) -> Shop:
	for shop: Shop in get_tree().get_nodes_in_group(Shop.GROUP):
		if shop.contains(player.global_position):
			return shop
	return null


func _process(delta: float) -> void:
	_refresh()
	_revs = move_toward(_revs, 1.0 if _on else 0.0, delta * REV_SPEED)
	var caught := _shop != null and is_instance_valid(_shop) and _shop.is_onto_you()
	_duck = move_toward(_duck, DUCK_DB if caught else 0.0,
			delta * (DUCK_SPEED if caught else UNDUCK_SPEED))
	_visual.position = Vector3(randf_range(-SHAKE, SHAKE), randf_range(-SHAKE, SHAKE), 0) * _revs
	if _revs <= 0.0:
		_motor.stop()
		return
	if not _motor.playing:
		_motor.stream = motor_sound()
		_motor.play()
	_motor.volume_db = motor_db(Perks.vacuum_noise(Game.run)) + _duck + linear_to_db(_revs)
	_motor.pitch_scale = lerpf(0.6, 1.0, _revs) \
			* (CHOKED_PITCH if Game.run != null and Game.run.pockets_full() else 1.0)


## Si vede quando ce l'hai, di giorno e a mani libere; di sera è appeso.
func _refresh() -> void:
	var run: Run = Game.run
	visible = Perks.has_vacuum(run) and not run.is_evening() and run.hands_free()
	if visible:
		(_visual.get_node("WideNozzle") as Node3D).visible = Perks.vacuums_boxes(run)
		(_visual.get_node("Nozzle") as Node3D).visible = not Perks.vacuums_boxes(run)


## Il volume del motore a pieno regime col rumore `p_noise` (`Perks.vacuum_noise`).
static func motor_db(p_noise: float) -> float:
	return MOTOR_DB + linear_to_db(p_noise / Balance.shared().vacuum_noises[0])


## Il motore: un ronzio con del soffio, quasi tutto sotto i 700 Hz, per lasciare liberi i "bip bip"
## (1760 Hz). Un secondo che si ripete, fatto qui finché non arrivano i suoni veri.
static func motor_sound() -> AudioStreamWAV:
	if _motor_sound != null:
		return _motor_sound
	var rate := WatchSounds.RATE
	var dice := RandomNumberGenerator.new()
	dice.seed = 76
	var hiss := PackedFloat32Array()
	for i in rate:
		hiss.append(dice.randf_range(-1.0, 1.0))
	var data := PackedByteArray()
	data.resize(rate * 2)
	var low := 0.0
	var lower := 0.0
	# Il filtro parte già a regime, così la fine si attacca all'inizio senza stacco.
	for i in range(-1000, rate):
		low += (hiss[posmod(i, rate)] - low) * 0.12
		lower += (low - lower) * 0.2
		if i < 0:
			continue
		var t := float(i) / rate
		var wave := lower * 1.2 + sin(TAU * 110.0 * t) * 0.2 + sin(TAU * 220.0 * t) * 0.1 \
				+ sin(TAU * 330.0 * t) * 0.06
		data.encode_s16(i * 2, int(clampf(wave * (0.85 + 0.15 * sin(TAU * 14.0 * t)), -1.0, 1.0) * 30000.0))
	_motor_sound = AudioStreamWAV.new()
	_motor_sound.format = AudioStreamWAV.FORMAT_16_BITS
	_motor_sound.mix_rate = rate
	_motor_sound.data = data
	_motor_sound.loop_mode = AudioStreamWAV.LOOP_FORWARD
	_motor_sound.loop_end = rate
	return _motor_sound
