class_name LockpickGame
extends RefCounted
## Il minigioco del Grimaldello (SPEC §9.1), solo le regole: una punta va avanti e indietro lungo
## la serratura e va fermata nella zona verde, una volta per perno. Ogni perno ha la zona più
## stretta. Sbagliando si riprova lo stesso perno, ma si fa più rumore.

const PINS := 3
## Quanto è larga la zona verde di ogni perno, su una serratura lunga 1.
const ZONES: Array[float] = [0.26, 0.2, 0.15]
## Secondi per andare da un capo all'altro.
const SWEEP_SECONDS := 0.9
## Fin dove si sente un perno che scatta e un colpo a vuoto, in metri.
const CLICK_HEARD_FROM := 4.0
const SLIP_HEARD_FROM := 12.0

## Quanti perni sono scattati.
var pins := 0
## Dov'è la punta, da 0 a 1, e dove comincia la zona verde.
var tip := 0.0
var zone := 0.0

var _time := 0.0
var _rng: RandomNumberGenerator


func _init(rng: RandomNumberGenerator = null) -> void:
	_rng = rng
	if _rng == null:
		_rng = RandomNumberGenerator.new()
		_rng.randomize()
	_next_zone()


func update(delta: float) -> void:
	_time += delta
	tip = pingpong(_time / SWEEP_SECONDS, 1.0)


func is_open() -> bool:
	return pins >= PINS


func zone_width() -> float:
	return ZONES[mini(pins, PINS - 1)]


## Un colpo adesso. True se la punta era nella zona verde: il perno scatta.
func strike() -> bool:
	if is_open() or tip < zone or tip > zone + zone_width():
		return false
	pins += 1
	if not is_open():
		_next_zone()
	return true


func _next_zone() -> void:
	zone = _rng.randf_range(0.0, 1.0 - zone_width())
