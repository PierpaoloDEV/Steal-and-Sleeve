class_name ClerkRoutine
extends RefCounted
## Le abitudini di un commesso al bancone quando è tranquillo (SPEC §4.4): dove gira la testa
## rispetto al suo posto e quanto guarda in basso. Ogni carattere ha le sue.

## Dove gira la testa rispetto al suo posto, in radianti (positivo a sinistra).
var turn := 0.0
## Quanto guarda in basso, da 0 (davanti a sé) a 1 (il telefono in mano): il cono si
## accorcia (§4.1).
var look_down := 0.0
## Se adesso ti guarda dritto, ovunque tu sia nel negozio (le occhiate del Curioso).
var watches_player := false


## Avanza di `delta` secondi.
func update(_delta: float) -> void:
	pass


## Ricomincia da capo, come quando torna al suo posto.
func restart() -> void:
	pass


## Secondi che mancano alla prossima abitudine.
func time_left() -> float:
	return 0.0


## Se ha il telefono in mano.
func on_phone() -> bool:
	return false
