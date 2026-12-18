extends Node
## Tiene il Run in corso e lo fa avanzare a 10 tick/s, staccati dagli fps (SPEC §12.2).
## Non tiene stato di gioco suo: tutto quello che conta sta nel Run.

var run: Run
## Il menu di pausa ferma il Run.
var paused := false

var _clock := TickClock.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


## Comincia a far girare un Run (nuova partita o partita caricata).
func start(new_run: Run) -> void:
	run = new_run
	_clock = TickClock.new()


func _process(delta: float) -> void:
	if run == null or paused:
		return
	for i in _clock.advance(delta):
		run.advance_tick()


## Quanto manca al prossimo tick, da 0 a 1, per interpolare ciò che si vede.
func tick_fraction() -> float:
	return _clock.fraction()
