extends Node
## Salvataggio solo automatico (SPEC §12.5), in JSON, un file per partita (`SaveFiles`).
## - Girando il Cartello su APERTO si salva la mattina, con una copia tra quelle delle ultime
##   3 mattine: è il punto da cui riparte la giornata se esci o il gioco si chiude di giorno.
## - Di giorno non si salva niente.
## - A inizio sera si salva il risultato della giornata; poi, di sera, ogni minuto di gioco,
##   quando esci e quando un acquisto o una vendita chiama `save_now`.
## Prima di ogni salvataggio parte `about_to_save`: la città ci scrive nel Run dove sei.
## Finché non c'è una partita scelta (`slot` 0, come nei test) non scrive niente.

## Sta per salvare `Game.run`: chi tiene qualcosa che il Run non sa (la posizione del
## giocatore) lo scrive adesso.
signal about_to_save

const SLOT_COUNT := SaveFiles.SLOT_COUNT
## Di sera si salva ogni minuto di gioco (la pausa non conta).
const EVENING_INTERVAL := 60.0

## La partita in corso, da 1 a `SLOT_COUNT`; 0 se nessuna.
var slot := 0
var files := SaveFiles.new()

var _since_save := 0.0
var _saved_at_msec := -1


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	EventBus.day_started.connect(func(_day: int) -> void: save_morning())
	EventBus.evening_started.connect(func(_lost: int) -> void: save_now())


## Una partita nuova nella partita `p_slot`, al posto di quella che c'era: comincia subito
## e si salva la prima mattina.
func new_game(p_slot: int) -> void:
	files.erase(p_slot)
	_begin(p_slot, Run.new_game())
	save_morning()


## Riprende la partita `p_slot` com'era all'ultimo salvataggio: di giorno dalla mattina, di
## sera dal punto esatto. `{"recovered": true}` se il file era rovinato e si riparte da una
## copia della mattina (avvisa con `run.day`); vuoto, senza cambiare niente, se non c'è niente.
func load_game(p_slot: int) -> Dictionary:
	var found := files.read(p_slot)
	if found.is_empty():
		return {}
	_begin(p_slot, found.run)
	if found.recovered:
		# Il file buono era rovinato: lo si rimette in piedi dalla copia.
		_write(false)
	return found


## Esci dalla partita (al menu o dal gioco): di sera si salva il punto esatto; di giorno
## non si salva niente e la giornata ripartirà dalla mattina (§12.5).
func close_game() -> void:
	save_now()
	slot = 0
	Game.run = null
	Game.paused = false
	_saved_at_msec = -1


## Salva adesso, se si può: solo di sera (di giorno vale la mattina, §12.5).
func save_now() -> bool:
	if slot == 0 or Game.run == null or not Game.run.is_evening():
		return false
	return _write(false)


## Salva la mattina appena cominciata, con la sua copia nascosta.
func save_morning() -> bool:
	if slot == 0 or Game.run == null or Game.run.phase != Run.Phase.DAY:
		return false
	return _write(true)


## Secondi dall'ultimo salvataggio (per il menu di pausa); -1 se non si è ancora salvato.
## Per una partita appena caricata vale l'ora scritta nel file.
func seconds_since_save() -> float:
	if _saved_at_msec >= 0:
		return (Time.get_ticks_msec() - _saved_at_msec) / 1000.0
	var saved_at := files.saved_at(slot) if slot > 0 else 0
	if saved_at <= 0:
		return -1.0
	return maxf(Time.get_unix_time_from_system() - saved_at, 0.0)


func _process(delta: float) -> void:
	if slot == 0 or Game.run == null or not Game.run.is_evening():
		_since_save = 0.0
		return
	if Game.paused:
		return
	_since_save += delta
	if _since_save >= EVENING_INTERVAL:
		save_now()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		save_now()


func _begin(p_slot: int, run: Run) -> void:
	slot = p_slot
	_saved_at_msec = -1
	Game.start(run)


func _write(morning: bool) -> bool:
	about_to_save.emit()
	_since_save = 0.0
	if not files.write(slot, Game.run, morning):
		push_error("Salvataggio della partita %d non riuscito" % slot)
		return false
	_saved_at_msec = Time.get_ticks_msec()
	return true
