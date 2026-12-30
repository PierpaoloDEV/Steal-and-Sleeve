class_name ShopThief
extends Node3D
## Un ladro della Banda che si vede in un negozio (SPEC §3.8 C): recita un colpo già deciso dal Run
## (`Gang.Raid`). Va davanti allo scaffale della prossima bustina, allunga la mano quando il Run
## l'ha presa e a fine colpo esce dalla porta: di corsa, se l'hanno beccato. Non tocca i dati.

## È uscito dalla porta: il negozio lo toglie.
signal left

const MODEL_SCENE := preload("res://scenes/npc/visual/thief_model.tscn")
const SPEED := 1.8
const FLEE_SPEED := 4.5
## Per quanto si vede la mano allungata sulla bustina.
const GRAB_SECONDS := 0.9

var raid: Gang.Raid
var model: CharacterModel

var _shop: Shop
var _path := PackedVector3Array()
## La bustina verso cui sta andando; -1 se deve ancora partire.
var _goal := -1
var _seen_tries := 0
var _grab_left := 0.0
var _leaving := false
var _speed := SPEED


## Il ladro di `p_raid` nel negozio `shop`, già nell'albero; entra dalla porta con `from_door`,
## altrimenti è già al lavoro davanti allo scaffale.
func setup(shop: Shop, p_raid: Gang.Raid, from_door: bool, skin: Color) -> void:
	_shop = shop
	raid = p_raid
	_seen_tries = raid.tries
	model = MODEL_SCENE.instantiate()
	model.name = "Model"
	add_child(model)
	SmoothMotion.of(model)
	model.set_skin(skin)
	model.show_phone(false)
	for geometry: GeometryInstance3D in model.find_children("*", "GeometryInstance3D", true, false):
		geometry.layers = Shop.FURNITURE_LAYERS
	if from_door:
		global_position = shop.sidewalk()
	else:
		_goal = raid.next
		var place := shop.shelf_front(raid.next)
		global_transform = Transform3D(place.basis.orthonormalized(), place.origin)


## Il colpo qui è finito: esce dalla porta; di corsa, con la faccia sorpresa, se è stato beccato.
func leave() -> void:
	if _leaving:
		return
	_leaving = true
	_grab_left = 0.0
	if raid.caught:
		_speed = FLEE_SPEED
		model.react(CharacterModel.SURPRISE)
	_path = _shop.path(global_position, _shop.door_inside())
	_path.append(_shop.door_inside())
	# A porta chiusa sparisce sulla soglia.
	if not _shop.is_door_closed():
		_path.append(_shop.sidewalk())


func is_leaving() -> bool:
	return _leaving


func _physics_process(delta: float) -> void:
	advance(delta)


## Va avanti di `delta` secondi (lo chiama anche il test).
func advance(delta: float) -> void:
	if not _leaving:
		if raid.tries != _seen_tries:
			_seen_tries = raid.tries
			if _path.is_empty():
				_grab_left = GRAB_SECONDS
				model.set_motion(CharacterModel.Motion.GRAB)
		if _grab_left > 0.0:
			_grab_left -= delta
			return
		if raid.next != _goal:
			_go_to(raid.next)
	if _path.is_empty():
		model.set_motion(CharacterModel.Motion.IDLE)
		return
	model.set_motion(CharacterModel.Motion.WALK, _speed)
	_walk(_speed * delta)
	if not _path.is_empty():
		return
	if _leaving:
		set_physics_process(false)
		left.emit()
	else:
		global_basis = _shop.shelf_front(_goal).basis.orthonormalized()


func _go_to(spot: int) -> void:
	_goal = spot
	var place := _shop.shelf_front(spot).origin
	if _on_the_street():
		_path = [_shop.door_inside()]
		_path.append_array(_shop.path(_shop.door_inside(), place))
	elif global_position.distance_to(place) < 0.05:
		_path.clear()
	else:
		_path = _shop.path(global_position, place)


func _on_the_street() -> bool:
	return not _shop.contains(global_position)


## Fa `step` metri lungo il percorso, girato dove va.
func _walk(step: float) -> void:
	while step > 0.0 and not _path.is_empty():
		var to := _path[0] - global_position
		if Vector2(to.x, to.z).length() > 0.01:
			global_rotation = Vector3(0, atan2(-to.x, -to.z), 0)
		if to.length() > step:
			global_position += to.normalized() * step
			return
		step -= to.length()
		global_position = _path[0]
		_path.remove_at(0)
