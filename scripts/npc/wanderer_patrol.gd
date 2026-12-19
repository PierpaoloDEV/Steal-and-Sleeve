class_name WandererPatrol
extends RefCounted
## Il giro del commesso Girovago tra gli scaffali (SPEC §4.4): da una sosta all'altra a
## 1,25 m/s, a ogni sosta si ferma 2–3,5 s a sistemare lo scaffale, e ogni tanto torna
## indietro perché si è dimenticato qualcosa. Il giro è fisso: le soste sono sempre quelle.

enum Step { WALK, TIDY }

## Ha cambiato idea e torna indietro.
signal turned_back

const SPEED := 1.25
const TIDY_SECONDS := Vector2(2.0, 3.5)
## Quanto guarda in basso mentre sistema.
const TIDY_DOWN := 0.4
## A ogni sosta, la probabilità di tornare indietro invece di proseguire.
const TURN_BACK_CHANCE := 0.2

## Le soste nel mondo: dove si ferma, e col -Z guarda lo scaffale da sistemare.
var stops: Array[Transform3D] = []
var step := Step.WALK
## La sosta verso cui va, o dove sta sistemando.
var target := 0

var _direction := 1
var _left := 0.0
var _rng: RandomNumberGenerator


func _init(p_stops: Array[Transform3D], start := 0, rng: RandomNumberGenerator = null) -> void:
	assert(not p_stops.is_empty())
	stops = p_stops
	target = start % stops.size()
	_rng = rng if rng != null else RandomNumberGenerator.new()


## Dove sta andando, a terra.
func goal() -> Vector3:
	return stops[target].origin


## Dove guarda mentre sistema: lo scaffale della sosta.
func facing() -> Vector3:
	return -stops[target].basis.z


## È arrivato alla sosta: si mette a sistemare.
func arrived() -> void:
	if step == Step.WALK:
		step = Step.TIDY
		_left = _rng.randf_range(TIDY_SECONDS.x, TIDY_SECONDS.y)


## Avanza di `delta` secondi: finito di sistemare riparte verso la sosta dopo.
func update(delta: float) -> void:
	if step != Step.TIDY:
		return
	_left -= delta
	if _left > 0.0:
		return
	if stops.size() > 2 and _rng.randf() < TURN_BACK_CHANCE:
		_direction = -_direction
		turned_back.emit()
	target = posmod(target + _direction, stops.size())
	step = Step.WALK


## Secondi che mancano alla fine della sosta.
func time_left() -> float:
	return _left if step == Step.TIDY else 0.0
