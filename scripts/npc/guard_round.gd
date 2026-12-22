class_name GuardRound
extends RefCounted
## Il giro del controllore (SPEC §4.4): da un incrocio all'altro a ~1 m/s; a ognuno si ferma 2 s
## e guarda a destra, poi a sinistra. Il percorso lo sceglie il negozio ogni mattina e resta
## uguale per tutta la giornata. Se un commesso lo avvisa fa una deviazione (`detour_to`) e poi
## riprende il giro da dov'era.

enum Step { WALK, LOOK }

const SPEED := 1.0
const LOOK_SECONDS := 2.0
## Di quanto gira la testa a ogni lato, in radianti.
const LOOK_TURN := deg_to_rad(80.0)

## Gli incroci del giro, a terra, nel mondo.
var stops := PackedVector3Array()
var step := Step.WALK
## L'incrocio verso cui va, o dove sta guardando.
var target := 0
## Dove gira la testa rispetto a dove camminava, in radianti (positivo a sinistra).
var turn := 0.0

var _left := 0.0
var _detour := Vector3.INF


func _init(p_stops: PackedVector3Array) -> void:
	assert(not p_stops.is_empty())
	stops = p_stops


## Dove sta andando, a terra.
func goal() -> Vector3:
	return _detour if is_detouring() else stops[target]


## Se ha lasciato il giro per venire a vedere.
func is_detouring() -> bool:
	return _detour.is_finite()


## Devia verso `point`; il giro riprende dopo averci guardato attorno.
func detour_to(point: Vector3) -> void:
	_detour = point
	step = Step.WALK
	turn = 0.0


## È arrivato: si ferma a guardare a destra e a sinistra.
func arrived() -> void:
	if step == Step.WALK:
		step = Step.LOOK
		_left = LOOK_SECONDS
		turn = -LOOK_TURN


## Avanza di `delta` secondi: finito di guardare riparte.
func update(delta: float) -> void:
	if step != Step.LOOK:
		return
	_left -= delta
	turn = -LOOK_TURN if _left > LOOK_SECONDS / 2.0 else LOOK_TURN
	if _left > 0.0:
		return
	turn = 0.0
	step = Step.WALK
	if is_detouring():
		_detour = Vector3.INF
	else:
		target = (target + 1) % stops.size()
