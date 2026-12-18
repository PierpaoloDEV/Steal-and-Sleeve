class_name HoldProgress
extends RefCounted
## Una barra che si riempie tenendo premuto un tasto, come quella del furto (SPEC §3.5 B).
## Mollando prima si azzera e non succede niente. Per cominciare una barra il tasto va
## premuto da capo: dopo un furto, o se era già giù quando si è cominciato a mirare,
## bisogna prima mollarlo. Così non si ruba a raffica né spazzando gli scaffali col tasto giù.

var _elapsed := 0.0
var _armed := true


## Avanza di `delta` secondi. Restituisce true nell'istante in cui la barra si completa.
func update(delta: float, held: bool, duration: float) -> bool:
	if not held:
		release()
		return false
	if not _armed:
		return false
	_elapsed += maxf(delta, 0.0)
	if _elapsed + 1e-6 < duration:
		return false
	_elapsed = 0.0
	_armed = false
	return true


## Il tasto è su: la barra si svuota e la prossima pressione ne comincia una nuova.
func release() -> void:
	_elapsed = 0.0
	_armed = true


## Da 0 a 1, quanto è piena la barra.
func fraction(duration: float) -> float:
	return clampf(_elapsed / duration, 0.0, 1.0) if duration > 0.0 else 0.0


## Si mira un'altra cosa: la barra si svuota e, se il tasto è ancora giù, va mollato
## prima di cominciarne un'altra.
func retarget(held: bool) -> void:
	_elapsed = 0.0
	_armed = not held
