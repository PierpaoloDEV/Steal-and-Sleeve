class_name StreetCourier
extends Node3D
## Un corriere o un drone che si vede per strada (SPEC §9.5.1). Un drone ti segue,
## chi va a terra sta fermo davanti a una porta. Quando gli consegni il carico con [E] (`asked`) va
## allo Scivolo e torna in tempo per quando il Run lo dà di nuovo disponibile. Dove sta durante un viaggio dipende solo da quanto manca al ritorno: recita, non
## decide niente. Si può mirare ma non toccare: non può mai bloccarti.

## Il giocatore gli consegna il carico.
signal asked

## Le scene visive, dal primo tier al Drone cargo.
const SCENES: Array[PackedScene] = [
	preload("res://scenes/npc/visual/courier_bike.tscn"),
	preload("res://scenes/npc/visual/courier_scooter.tscn"),
	preload("res://scenes/npc/visual/drone.tscn"),
	preload("res://scenes/npc/visual/drone.tscn"),
	preload("res://scenes/npc/visual/cargo_drone.tscn"),
]
## Il primo tier che vola.
const FIRST_DRONE := 3
## La velocità normale in viaggio, in m/s, tier per tier: più in fretta solo se non farebbe in tempo.
const TRIP_SPEEDS: Array[float] = [5.0, 9.0, 13.0, 13.0, 16.0]
## Quanto del viaggio può passare in strada: il resto è il tempo di scaricare.
const ON_THE_ROAD := 0.9
## Quanto va veloce un drone che ti segue: più è lontano, più corre.
const FOLLOW_SPEED := 5.0
const CATCH_UP := 5.0
## Un drone aspetta all'altezza degli occhi, e in viaggio sale sopra i lampioni.
const HOVER := 1.75
const CRUISE := 7.0
const CLIMB := 0.7
## Metri di strada per un giro di pedali.
const PEDAL_METERS := 2.2
## Quanto è largo ciò che si mira: più del modello, così lo si prende al volo.
const RIDER_TARGET := Vector3(1.0, 1.9, 1.7)
const DRONE_TARGET := 0.6
const CARGO_DRONE_TARGET := 0.9

var tier := 0
var model: Node3D
## "[E] Consegna il carico".
var use: Interactable

var _body: StaticBody3D
var _cargo: Node3D
var _crank: Node3D
var _spinners: Array[Node3D] = []
var _engine: AudioStreamPlayer3D
var _taken: AudioStreamPlayer3D
## Da dove è partito col carico.
var _from := Vector3.ZERO
## Dove sta tornando: chi va a terra, una volta partito dallo Scivolo, non cambia strada.
var _back_to := Vector3.INF
var _travelling := false
var _time := 0.0


## Il mezzo del tier `p_tier` (dal 5 in poi il Drone cargo).
func setup(p_tier: int, skin: Color) -> void:
	tier = p_tier
	var kind := mini(tier, SCENES.size()) - 1
	model = SCENES[kind].instantiate()
	model.name = "Model"
	add_child(model)
	SmoothMotion.of(model)
	_cargo = model.get_node("Cargo")
	_cargo.visible = false
	_crank = model.get_node_or_null("Crank")
	for child in model.get_children():
		if child.name.begins_with("Wheel") or child.name.begins_with("Rotor"):
			_spinners.append(child)
	if not flies():
		_taken = Audio.speaker(self, "Taken",
				&"courier_bell" if tier == 1 else &"courier_horn", 25.0)
	if tier == 2:
		_engine = Audio.speaker(self, "Engine", &"courier_engine", 14.0)
	if not flies():
		_seat_rider(skin)
	_build_target()


func flies() -> bool:
	return tier >= FIRST_DRONE


func is_travelling() -> bool:
	return _travelling


func shows_cargo() -> bool:
	return _cargo.visible


## Gli hanno dato il carico: parte da qui.
func take_load() -> void:
	_from = global_position
	if _taken != null:
		Audio.play(_taken)


## Avanti di `delta` secondi. `spot` è dove dovrebbe stare quando non è in viaggio; `home` è la porta
## del tuo negozio. `seconds_left` è quanto manca al ritorno (0 se è disponibile) e `trip` quanto dura
## il viaggio intero.
func advance(delta: float, spot: Vector3, home: Vector3, seconds_left: float, trip: float) -> void:
	_time += delta
	# Mentre è in viaggio non copre quello che c'è dietro.
	_body.collision_layer = 0 if seconds_left > 0.0 else Shop.PACK_LAYER
	var before := global_position
	if seconds_left > 0.0:
		_travel(spot, home, seconds_left, trip)
	else:
		if _travelling:
			_travelling = false
			_back_to = Vector3.INF
			_cargo.visible = false
			visible = true
		_follow(delta, spot)
	var moved := global_position - before
	moved.y = 0.0
	if _engine != null:
		# Da parcheggiato il motore è spento.
		var running := visible and moved.length() > 0.002
		if running and not Audio.is_on(_engine):
			Audio.play(_engine)
		elif not running and Audio.is_on(_engine):
			Audio.stop(_engine)
	# Ricomparendo da un'altra parte non si gira di scatto.
	if visible and moved.length() > 0.002 and moved.length() < 8.0:
		var yaw := atan2(-moved.x, -moved.z)
		rotation.y = lerp_angle(rotation.y, yaw, minf(1.0, delta * 10.0))
	_animate(delta, moved.length())


## Mettilo subito in `spot`, senza farlo arrivare.
func place(spot: Vector3) -> void:
	global_position = spot + Vector3.UP * (HOVER if flies() else 0.0)


func _travel(spot: Vector3, home: Vector3, left: float, trip: float) -> void:
	_travelling = true
	if _back_to != Vector3.INF and not flies():
		spot = _back_to
	var start := Vector3(_from.x, 0, _from.z)
	var way_out := Road.between(start, home)
	var way_back := Road.between(home, spot)
	var out := Road.length(way_out)
	var back := Road.length(way_back)
	var speed := maxf(TRIP_SPEEDS[mini(tier, TRIP_SPEEDS.size()) - 1],
			(out + back) / (trip * ON_THE_ROAD))
	var gone := (trip - left) * speed
	var missing := left * speed
	_cargo.visible = gone < out
	if gone < out:
		_put(Road.at(way_out, gone), gone, out - gone)
	elif missing < back:
		_back_to = spot
		visible = true
		_put(Road.at(way_back, back - missing), missing, back - missing)
	else:
		# È dentro, allo Scivolo.
		visible = false
		global_position = home


## In viaggio nel punto `at`, a `near` e `far` metri dai due capi: i droni salgono e riscendono.
func _put(at: Vector3, near: float, far: float) -> void:
	if flies():
		at.y = minf(CRUISE, HOVER + minf(near, far) * CLIMB)
	global_position = at


## Un drone ti sta dietro; chi va a terra va alla sua porta col passo di sempre e lì si ferma.
func _follow(delta: float, spot: Vector3) -> void:
	var goal := spot
	var speed := TRIP_SPEEDS[mini(tier, TRIP_SPEEDS.size()) - 1]
	if flies():
		goal.y += HOVER + sin(_time * 2.0) * 0.08
		var distance := global_position.distance_to(goal)
		speed = maxf(FOLLOW_SPEED, distance * CATCH_UP) * minf(1.0, distance / 0.3)
	else:
		global_position = Road.at(Road.between(global_position, goal), speed * delta)
		return
	global_position = global_position.move_toward(goal, speed * delta)


func _animate(delta: float, meters: float) -> void:
	if flies():
		for rotor in _spinners:
			rotor.rotate_y(delta * 40.0)
		return
	for wheel in _spinners:
		wheel.rotate_x(-meters / 0.3)
	if _crank != null:
		_crank.rotate_x(-meters / PEDAL_METERS * TAU)


## Quello che il raggio del giocatore colpisce: sullo strato delle cose che si mirano e non fermano.
func _build_target() -> void:
	_body = StaticBody3D.new()
	_body.name = "Target"
	_body.collision_layer = Shop.PACK_LAYER
	_body.collision_mask = 0
	var shape := CollisionShape3D.new()
	if flies():
		var ball := SphereShape3D.new()
		ball.radius = CARGO_DRONE_TARGET if tier >= SCENES.size() else DRONE_TARGET
		shape.shape = ball
	else:
		var box := BoxShape3D.new()
		box.size = RIDER_TARGET
		shape.shape = box
		shape.position.y = RIDER_TARGET.y / 2.0
	_body.add_child(shape)
	use = Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "HAND_OVER"
	use.by_hand = true
	use.enabled = false
	use.interacted.connect(func(_by: Node) -> void: asked.emit())
	_body.add_child(use)
	add_child(_body)


func _seat_rider(skin: Color) -> void:
	var rider := model.get_node("Rider") as CharacterModel
	rider.set_skin(skin)
	rider.show_phone(false)
	var pose := rider.find_child("RiderPose", true, false) as RiderPose
	for side: String in ["L", "R"]:
		pose.feet.append(model.find_child("Foot" + side, true, false))
		pose.hands.append(model.find_child("Grip" + side, true, false))
