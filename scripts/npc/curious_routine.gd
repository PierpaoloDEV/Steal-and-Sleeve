class_name CuriousRoutine
extends ClerkRoutine
## Le abitudini del commesso Curioso al bancone (SPEC §4.4): alterna la cassa (3–5 s) a
## occhiate dritte a te (1,5–2 s), ovunque tu sia. Si batte facendo il cliente.

enum Habit { REGISTER, LOOK }

## Un'abitudine è appena cominciata.
signal habit_started(habit: Habit)

const REGISTER_SECONDS := Vector2(3.0, 5.0)
const LOOK_SECONDS := Vector2(1.5, 2.0)
const REGISTER_TURN := 0.6
const REGISTER_DOWN := 0.8

var habit := Habit.REGISTER

var _left := 0.0
var _rng: RandomNumberGenerator


func _init(rng: RandomNumberGenerator = null) -> void:
	_rng = rng if rng != null else RandomNumberGenerator.new()
	_begin(Habit.REGISTER)


func update(delta: float) -> void:
	_left -= delta
	while _left <= 0.0:
		var over := -_left
		_begin(Habit.LOOK if habit == Habit.REGISTER else Habit.REGISTER)
		_left -= over


## Ricomincia dalla cassa, come quando torna al suo posto.
func restart() -> void:
	_begin(Habit.REGISTER)


func time_left() -> float:
	return _left


func _begin(next: Habit) -> void:
	habit = next
	watches_player = habit == Habit.LOOK
	if habit == Habit.REGISTER:
		_left = _rng.randf_range(REGISTER_SECONDS.x, REGISTER_SECONDS.y)
		turn = REGISTER_TURN
		look_down = REGISTER_DOWN
	else:
		_left = _rng.randf_range(LOOK_SECONDS.x, LOOK_SECONDS.y)
		turn = 0.0
		look_down = 0.0
	habit_started.emit(habit)
