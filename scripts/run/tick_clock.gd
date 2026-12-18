class_name TickClock
extends RefCounted
## Trasforma il tempo reale in tick fissi a 10 al secondo, staccati dagli fps.
## Il tempo avanzato tra un tick e l'altro resta nel resto (`fraction`), che il
## retrobottega userà per interpolare.

const TICKS_PER_SECOND := 10
const TICK_SECONDS := 1.0 / TICKS_PER_SECOND
## Oltre questo numero di tick in un solo fotogramma il ritardo si butta via,
## così un blocco lungo (finestra trascinata, debugger) non fa correre il gioco.
const MAX_TICKS_PER_FRAME := 10

var _accumulated := 0.0


## Aggiunge `delta` secondi reali e restituisce quanti tick vanno eseguiti adesso.
func advance(delta: float) -> int:
	_accumulated += maxf(delta, 0.0)
	var ticks := int(floor(_accumulated / TICK_SECONDS + 1e-9))
	_accumulated -= ticks * TICK_SECONDS
	if ticks > MAX_TICKS_PER_FRAME:
		ticks = MAX_TICKS_PER_FRAME
		_accumulated = 0.0
	return ticks


## Quanto manca al prossimo tick, da 0 a 1.
func fraction() -> float:
	return clampf(_accumulated / TICK_SECONDS, 0.0, 1.0)
