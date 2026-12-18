class_name HoldProgress
extends RefCounted
## Una barra che si riempie tenendo premuto un tasto, come quella del furto (SPEC §3.5 B).
## Mollando prima si azzera e non succede niente; quando si completa, per la prossima
## bisogna mollare e ripremere, così non si ruba a raffica tenendo giù il tasto.

var _elapsed := 0.0
var _armed := true


## Avanza di `delta` secondi. Restituisce true nell'istante in cui la barra si completa.
func update(delta: float, held: bool, duration: float) -> bool:
	if not held:
		_elapsed = 0.0
		_armed = true
		return false
	if not _armed:
		return false
	_elapsed += maxf(delta, 0.0)
	if _elapsed + 1e-6 < duration:
		return false
	_elapsed = 0.0
	_armed = false
	return true


## Da 0 a 1, quanto è piena la barra.
func fraction(duration: float) -> float:
	return clampf(_elapsed / duration, 0.0, 1.0) if duration > 0.0 else 0.0


## Ricomincia da zero, per esempio quando si mira un'altra cosa.
func reset() -> void:
	_elapsed = 0.0
