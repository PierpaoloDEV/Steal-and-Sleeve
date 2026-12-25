class_name CameraEye
extends RefCounted
## Il ritmo e l'allarme di una telecamera (SPEC §4.4), senza nodi: gira 4 s verso destra, sta
## ferma 1,5 s, 4 s verso sinistra, ferma 1,5 s, sempre uguale. Con un cono di 40° copre 100°. Se
## ti riprende mentre rubi la lucina lampeggia per 0,8 s, in silenzio: se smetti in tempo non succede
## niente, se no parte l'allarme. Niente sospetto: o vede o no.

## Ha cominciato a riprenderti mentre rubi: la lucina lampeggia.
signal warned
## Hai smesso in tempo.
signal relented
## Non hai smesso: parte l'allarme.
signal tripped

const TURN_SECONDS := 4.0
const HOLD_SECONDS := 1.5
const PERIOD := 2.0 * (TURN_SECONDS + HOLD_SECONDS)
const CONE_ANGLE := 40.0
const CONE_RANGE := 9.0
const COVERAGE := 100.0
## Quanto gira per lato, in gradi.
const SWING := (COVERAGE - CONE_ANGLE) / 2.0
const WARN_SECONDS := 0.8

var time := 0.0

var _recording := 0.0


func _init(start := 0.0) -> void:
	time = start


## Avanza di `delta` secondi. `theft` se in questo momento riprende un furto.
func update(delta: float, theft: bool) -> void:
	time += delta
	if not theft:
		if is_warning():
			_recording = 0.0
			relented.emit()
		return
	if not is_warning():
		warned.emit()
	_recording += delta
	if _recording + 1e-6 >= WARN_SECONDS:
		_recording = 0.0
		tripped.emit()


## Se ti sta riprendendo e la lucina lampeggia.
func is_warning() -> bool:
	return _recording > 0.0


## Dove guarda adesso rispetto al centro, in gradi (positivo a destra).
func angle() -> float:
	return angle_at(time)


static func angle_at(seconds: float) -> float:
	var t := fposmod(seconds, PERIOD)
	if t < TURN_SECONDS:
		return lerpf(-SWING, SWING, t / TURN_SECONDS)
	t -= TURN_SECONDS
	if t < HOLD_SECONDS:
		return SWING
	t -= HOLD_SECONDS
	if t < TURN_SECONDS:
		return lerpf(SWING, -SWING, t / TURN_SECONDS)
	return -SWING
