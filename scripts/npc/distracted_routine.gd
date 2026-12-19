class_name DistractedRoutine
extends RefCounted
## Le abitudini fisse del commesso Distratto al bancone, quando è tranquillo (SPEC §4.4):
## telefono (5–7,5 s) → sospiro → occhiata larga (3,2 s) → cassa (3,5–5,5 s) → occhiata,
## e da capo. Si batte imparando il ritmo. Dice dove gira la testa rispetto al suo posto
## e quanto guarda in basso: col telefono e alla cassa il cono si accorcia (§4.1).

enum Habit { PHONE, SIGH, GLANCE, REGISTER }

## Un'abitudine è appena cominciata (il sospiro si sente).
signal habit_started(habit: Habit)

const ORDER: Array[Habit] = [Habit.PHONE, Habit.SIGH, Habit.GLANCE, Habit.REGISTER, Habit.GLANCE]
const PHONE_SECONDS := Vector2(5.0, 7.5)
const SIGH_SECONDS := 0.9
const GLANCE_SECONDS := 3.2
const REGISTER_SECONDS := Vector2(3.5, 5.5)
## Dove guarda rispetto al suo posto, in radianti (positivo a sinistra).
const PHONE_TURN := -0.2
const REGISTER_TURN := 0.6
## L'occhiata larga passa da un lato all'altro: da qui…
const GLANCE_FROM := -0.75
## …a qui, e la volta dopo al contrario.
const GLANCE_TO := 1.0
## Quanto guarda in basso, da 0 (davanti a sé) a 1 (il telefono in mano).
const PHONE_DOWN := 1.0
const SIGH_DOWN := 0.6
const REGISTER_DOWN := 0.8

var habit := Habit.PHONE
## Dove gira la testa rispetto al suo posto, in radianti.
var turn := PHONE_TURN
## Quanto guarda in basso, da 0 a 1.
var look_down := PHONE_DOWN

var _step := 0
var _left := 0.0
var _length := 1.0
var _glance_side := 1.0
var _rng: RandomNumberGenerator


func _init(rng: RandomNumberGenerator = null) -> void:
	_rng = rng if rng != null else RandomNumberGenerator.new()
	_begin(0)


## Avanza di `delta` secondi.
func update(delta: float) -> void:
	_left -= delta
	while _left <= 0.0:
		var over := -_left
		_begin(_step + 1)
		_left -= over
	if habit == Habit.GLANCE:
		var k := smoothstep(0.0, 1.0, 1.0 - _left / _length)
		turn = lerpf(GLANCE_FROM, GLANCE_TO, k) * _glance_side


## Ricomincia dal telefono, come quando torna al suo posto.
func restart() -> void:
	_begin(0)


## Secondi che mancano alla prossima abitudine.
func time_left() -> float:
	return _left


func _begin(step: int) -> void:
	_step = step % ORDER.size()
	habit = ORDER[_step]
	match habit:
		Habit.PHONE:
			_length = _rng.randf_range(PHONE_SECONDS.x, PHONE_SECONDS.y)
			turn = PHONE_TURN
			look_down = PHONE_DOWN
		Habit.SIGH:
			_length = SIGH_SECONDS
			look_down = SIGH_DOWN
		Habit.GLANCE:
			_length = GLANCE_SECONDS
			_glance_side = -_glance_side
			turn = GLANCE_FROM * _glance_side
			look_down = 0.0
		Habit.REGISTER:
			_length = _rng.randf_range(REGISTER_SECONDS.x, REGISTER_SECONDS.y)
			turn = REGISTER_TURN
			look_down = REGISTER_DOWN
	_left = _length
	habit_started.emit(habit)
