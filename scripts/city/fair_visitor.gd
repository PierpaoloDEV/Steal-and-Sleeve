class_name FairVisitor
extends Node3D
## Un visitatore della Fiera (SPEC §7.1), solo di scena: cammina lungo un percorso, si ferma a guardare e
## aspetta che la folla (`FairCrowd`) gli dica dove andare poi. Non ha un corpo fisico: non copre la vista
## a chi sorveglia, non ferma il giocatore e non si mette tra lui e le bustine.
## Le posizioni sono nello spazio della Fiera.

const MODEL_SCENE := preload("res://scenes/npc/visual/customer_model.tscn")
const SPEED := 1.1
## Camminando tiene la destra di tanti metri, dove c'è posto: chi si incrocia non si attraversa.
const KEEP_RIGHT := 0.25
const SIDE_SPEED := 0.6
const TURN_SPEED := 8.0
## Se il giocatore è così vicino, davanti, si ferma; dopo tanti secondi cambia strada.
const PLAYER_GAP := 0.9
const PATIENCE := 0.8
## Quanto gira la testa mentre guarda, e ogni quanti secondi.
const HEAD_TURN := deg_to_rad(28.0)
const HEAD_EVERY := Vector2(0.8, 2.2)

var model: CustomerModel
## Dove sta andando, o dov'è fermo.
var goal := Transform3D.IDENTITY

var _path := PackedVector3Array()
var _wait := 0.0
var _held := 0.0
var _head_goal := 0.0
var _head_in := 0.0
var _dice := RandomNumberGenerator.new()


## La persona `index` di `CustomerModel.PEOPLE`, ferma in `at` per `seconds`.
func setup(index: int, at: Transform3D, seconds: float, dice_seed: int) -> void:
	_dice.seed = dice_seed
	model = _model_scene().instantiate()
	model.name = "Model"
	model.set_person(index)
	model.keep_only_person()
	add_child(model)
	SmoothMotion.of(model)
	model.scale = Vector3.ONE * model.stature()
	model.set_skin(CharacterModel.SKIN_TONES[_dice.randi_range(0, CharacterModel.SKIN_TONES.size() - 1)])
	var look := ShopCustomer.EVERYDAY_LOOKS[_dice.randi_range(0, ShopCustomer.EVERYDAY_LOOKS.size() - 1)]
	if look != "":
		(model.get_node("Model/armature/Skeleton3D/Looks/" + look) as Node3D).visible = true
	goal = at
	position = at.origin
	rotation.y = at.basis.get_euler().y
	_wait = seconds


## La scena del modello: i passanti della strada ne hanno una con la tasca.
func _model_scene() -> PackedScene:
	return MODEL_SCENE


## Si incammina lungo `path` verso `to`, dove resterà a guardare per `seconds`.
func walk(path: PackedVector3Array, to: Transform3D, seconds: float) -> void:
	_path = path
	goal = to
	_wait = seconds
	_held = 0.0
	_head_goal = 0.0
	model.set_motion(CharacterModel.Motion.WALK, SPEED)


func is_walking() -> bool:
	return not _path.is_empty()


## Se ha finito di guardare, o ha il giocatore davanti da troppo: gli serve un posto nuovo.
func is_done() -> bool:
	return _held > PATIENCE if is_walking() else _wait <= 0.0


## Si ferma dov'è e lascia perdere dove andava: gli serve un posto nuovo.
func halt() -> void:
	_path = PackedVector3Array()
	_wait = 0.0
	model.set_motion(CharacterModel.Motion.IDLE)


## Non guarda più: lascia il posto.
func leave() -> void:
	if not is_walking():
		_wait = 0.0


## Va avanti di `delta` secondi; `player` è il giocatore (`Vector3.INF` se non c'è) e `is_free` dice se in
## un punto a terra c'è posto.
func advance(delta: float, player: Vector3, is_free: Callable) -> void:
	var side := 0.0
	if is_walking():
		side = _step(delta, player, is_free)
	else:
		_wait -= delta
		rotation.y = rotate_toward(rotation.y, goal.basis.get_euler().y, TURN_SPEED * delta)
		_look_around(delta)
	model.position.x = move_toward(model.position.x, side, SIDE_SPEED * delta)
	# Girando un angolo lo spostamento può finire in uno scaffale: lì torna subito sul percorso.
	if not is_free.call(transform * model.position):
		model.position.x = 0.0
	var head := model.get_node("Head") as Node3D
	head.rotation.y = lerp_angle(head.rotation.y, _head_goal, minf(1.0, 4.0 * delta))


## Un passo lungo il percorso; restituisce di quanto tenersi a destra.
func _step(delta: float, player: Vector3, is_free: Callable) -> float:
	var to := _path[0] - position
	to.y = 0.0
	var ahead := player - position
	ahead.y = 0.0
	if player.is_finite() and ahead.length() < PLAYER_GAP and ahead.dot(to) > 0.0:
		if _held == 0.0:
			model.set_motion(CharacterModel.Motion.IDLE)
		_held += delta
		return model.position.x
	if _held > 0.0:
		_held = 0.0
		model.set_motion(CharacterModel.Motion.WALK, SPEED)
	var step := SPEED * delta
	if to.length() > step:
		position += to.normalized() * step
		rotation.y = rotate_toward(rotation.y, atan2(-to.x, -to.z), TURN_SPEED * delta)
	else:
		position = _path[0]
		_path.remove_at(0)
		if _path.is_empty():
			model.set_motion(CharacterModel.Motion.IDLE)
			return 0.0
	return KEEP_RIGHT if is_free.call(transform * Vector3(KEEP_RIGHT, 0, 0)) else 0.0


func _look_around(delta: float) -> void:
	_head_in -= delta
	if _head_in <= 0.0:
		_head_in = _dice.randf_range(HEAD_EVERY.x, HEAD_EVERY.y)
		_head_goal = _dice.randf_range(-HEAD_TURN, HEAD_TURN)
