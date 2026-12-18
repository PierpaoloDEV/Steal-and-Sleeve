class_name SprintStamina
extends RefCounted
## La riserva dello scatto (SPEC §10.1): si consuma mentre scatti e si ricarica quando smetti.
## Quando si svuota bisogna aspettare che torni almeno a `resume_fraction` prima di
## riscattare, così il giocatore non singhiozza tra scatto e camminata.

## Quanti secondi dura uno scatto da pieno. Le Scarpe da corsa professionali lo allungheranno.
var duration := 2.5
## Quanti secondi servono per ricaricare da vuoto a pieno.
var recharge_time := 4.0
## Da svuotata, quanta riserva serve per ripartire.
var resume_fraction := 0.3

## Da 0 (vuota) a 1 (piena).
var fraction := 1.0
var _exhausted := false


## Avanza di `delta` secondi. `wants_sprint` è il tasto tenuto premuto con il giocatore
## che si muove. Restituisce se in questo istante il giocatore scatta davvero.
func update(delta: float, wants_sprint: bool) -> bool:
	delta = maxf(delta, 0.0)
	var sprinting := wants_sprint and not _exhausted and fraction > 0.0
	if sprinting:
		fraction = maxf(fraction - delta / duration, 0.0)
		if fraction == 0.0:
			_exhausted = true
	else:
		fraction = minf(fraction + delta / recharge_time, 1.0)
		if _exhausted and fraction >= resume_fraction:
			_exhausted = false
	return sprinting


## Se adesso si può scattare.
func can_sprint() -> bool:
	return not _exhausted and fraction > 0.0
