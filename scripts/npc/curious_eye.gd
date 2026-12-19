class_name CuriousEye
extends RefCounted
## Quello che insospettisce il Curioso oltre al furto (SPEC §4.4, §10.1): il sospetto sale se
## corri o vai accovacciato davanti a lui (+25%/s, un cliente vero non gira a carponi) o se
## sparisci dietro uno scaffale per più di 7 s (+9%/s); cala di 20%/s se ti vede guardare le
## bustine senza rubare. Dà al suo `ClerkBrain` quanto spingere il sospetto, in %/s.

const ODD_RISE := 25.0
const HIDDEN_AFTER := 7.0
const HIDDEN_RISE := 9.0
const BROWSE_FALL := 20.0

## Da quanti secondi sei nel negozio dietro qualcosa, dove non ti vede.
var hidden_for := 0.0


## Avanza di `delta` secondi e restituisce la spinta al sospetto in %/s (negativa se cala).
## `seen` se ti ha nel cono, `hidden` se sei nel negozio con qualcosa in mezzo tra voi.
func update(delta: float, seen: bool, running: bool, crouching: bool, hidden: bool,
		browsing: bool) -> float:
	hidden_for = hidden_for + delta if hidden else 0.0
	if seen and (running or crouching):
		return ODD_RISE
	if hidden_for > HIDDEN_AFTER:
		return HIDDEN_RISE
	if seen and browsing:
		return -BROWSE_FALL
	return 0.0
