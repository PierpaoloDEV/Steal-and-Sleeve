class_name Run
extends RefCounted
## Tutta la partita in un solo oggetto di dati (SPEC §12.2).
## Le scene non cambiano mai questi campi da sole: chiedono un'azione al Run.
## Per ora contiene solo il conteggio dei tick; i sistemi arriveranno ticket dopo ticket.

## Tick eseguiti dall'inizio della partita.
var tick_count := 0


## Fa avanzare la simulazione di un tick (1/10 di secondo di gioco).
func advance_tick() -> void:
	tick_count += 1
