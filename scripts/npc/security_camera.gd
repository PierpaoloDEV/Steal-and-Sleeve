class_name SecurityCamera
extends Node3D
## Una telecamera del negozio (SPEC §4.4), appesa al soffitto: gira sempre con lo stesso ritmo
## (`CameraEye`) e guarda con un cono di 40° lungo 9 m, che scaffali e muri fermano; sotto di lei
## c'è un punto cieco. Si nota dalla lucina rossa e dal ronzio. Non ti becca lei: se non smetti
## entro il "bip bip" chiede l'allarme al negozio, che manda il commesso più vicino.
## Il suo cono si vede solo con gli Occhiali di livello 3 (§9.1.3).

const CAMERA_SCENE := preload("res://scenes/city/visual/security_camera.tscn")
## Il punto cieco: più vicino di così, in orizzontale, non ti vede.
const BLIND_SPOT := 1.5
## Quante volte al secondo lampeggia la lucina durante il "bip bip" e l'allarme.
const BLINKS_PER_SECOND := 6.0
## Con "riduci i lampi" (§10.2): sotto i 3 lampi al secondo.
const CALM_BLINKS_PER_SECOND := 1.5
const HUM_HEARD_FROM := 7.0
const BEEP_HEARD_FROM := 25.0
const ALARM_HEARD_FROM := 60.0

var eye: CameraEye
var cone: VisionCone
var cone_view: ConeView

var _shop: Shop
var _head: Node3D
var _light: Node3D
var _hum: AudioStreamPlayer3D
var _beep: AudioStreamPlayer3D
var _alarm: AudioStreamPlayer3D
var _ringing := false


## Accende la telecamera nel negozio `shop`; `start` è a che punto del giro comincia, in secondi.
func setup(shop: Shop, start := 0.0) -> void:
	_shop = shop
	eye = CameraEye.new(start)
	var visual: Node3D = CAMERA_SCENE.instantiate()
	visual.name = "Visual"
	add_child(visual)
	_head = visual.get_node("Head")
	_light = visual.get_node("Head/Case/Light")
	cone = VisionCone.new()
	cone.name = "VisionCone"
	# Tutto il cono è diretto: la telecamera non ha periferia.
	cone.direct_angle = CameraEye.CONE_ANGLE
	cone.direct_range = CameraEye.CONE_RANGE
	cone.periphery_angle = CameraEye.CONE_ANGLE
	cone.periphery_range = CameraEye.CONE_RANGE
	cone.blind_range = BLIND_SPOT
	cone.stretch = Perks.cone_range(shop.run)
	cone.position = (visual.get_node("Sight") as Node3D).position
	add_child(cone)
	cone_view = ConeView.new()
	cone_view.name = "ConeView"
	add_child(cone_view)
	_hum = Audio.speaker(self, "Hum", &"camera_hum", HUM_HEARD_FROM)
	_beep = Audio.speaker(self, "Beep", &"camera_beep", BEEP_HEARD_FROM)
	_alarm = Audio.speaker(self, "Alarm", &"alarm", ALARM_HEARD_FROM)
	eye.beeped.connect(func() -> void:
		Audio.play(_beep)
		EventBus.sound_heard.emit("CAPTION_BEEP", _beep, BEEP_HEARD_FROM))
	eye.relented.connect(func() -> void: Audio.stop(_beep))
	eye.tripped.connect(func() -> void:
		Audio.stop(_beep)
		_shop.start_alarm(self))
	_turn()


## Suona, o smette di suonare, l'allarme che ha fatto partire.
func ring(on: bool) -> void:
	_ringing = on
	if on:
		Audio.play(_alarm)
		EventBus.sound_heard.emit("CAPTION_ALARM", _alarm, ALARM_HEARD_FROM)
	else:
		Audio.stop(_alarm)


## Accesa o ferma, insieme ai commessi del negozio (§12.4).
func set_active(active: bool) -> void:
	process_mode = Node.PROCESS_MODE_INHERIT if active else Node.PROCESS_MODE_DISABLED
	if not active:
		cone_view.visible = false


## Se la lucina rossa è accesa adesso.
func light_on() -> bool:
	return _light.visible


## Se riprende la testa di `player`.
func sees(player: Player) -> bool:
	return cone.zone_of(player.eyes(), _looks_over(player)) == VisionCone.Zone.DIRECT


## I corpi che non le coprono la vista: sta al soffitto e guarda sopra le teste, quindi la fermano
## solo scaffali e muri. Senza, un commesso fermo lì sotto la accecherebbe.
func _looks_over(player: Player) -> Array[RID]:
	var bodies: Array[RID] = [player.get_rid()]
	for clerk in _shop.staff():
		bodies.append(clerk.body_rid())
	return bodies


func _physics_process(delta: float) -> void:
	if _shop == null:
		return
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	var inside := player != null and _shop.contains(player.global_position)
	# Con un allarme in corso non ne parte un secondo.
	var theft := inside and _shop.alarm_clerk == null and _shop.sees_theft(player) and sees(player)
	eye.update(delta, theft)
	_turn()
	_light.visible = not (eye.is_beeping() or _ringing) \
			or fmod(eye.time * _blinks(), 1.0) < 0.5
	if inside != Audio.is_on(_hum):
		if inside:
			Audio.play(_hum)
			EventBus.sound_heard.emit("CAPTION_HUM", _hum, HUM_HEARD_FROM)
		else:
			Audio.stop(_hum)
	var shown := player != null and player.glasses_on \
			and Perks.glasses(_shop.run) >= Perks.GLASSES_FOR_GUARDS
	cone_view.visible = shown
	if shown:
		cone_view.redraw(cone, global_position.y, false, _looks_over(player))


func _blinks() -> float:
	return CALM_BLINKS_PER_SECOND if Settings.get_value("reduce_flashes") else BLINKS_PER_SECOND


## La testa e il cono seguono il ritmo.
func _turn() -> void:
	var yaw := -deg_to_rad(eye.angle())
	_head.rotation.y = yaw
	cone.rotation.y = yaw
