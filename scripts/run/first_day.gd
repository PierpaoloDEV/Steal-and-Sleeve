class_name FirstDay
extends RefCounted
## Il primo giorno della partita (SPEC §2.2): il Foglietto con le cinque cose da fare e gli
## aiuti nascosti, mai dichiarati. Solo dati: lo tiene il `Run`, che lo consulta solo nella
## prima città, così dopo il cambio città non c'è niente di tutto questo.
## - Il **Foglietto** si stacca dalla Bacheca a inizio partita e resta in mano finché le
##   cinque cose non sono tutte cancellate, anche nei giorni dopo; poi torna appeso.
## - L'**orologio** del primo giorno resta fermo sull'apertura fino al primo Scivolo o alla
##   prima cacciata.
## - La **Segreta garantita**: una delle prime `SECRET_AMONG` bustine aperte a mano il
##   primo giorno, di giorno o la sera, ha una Segreta nello slot raro; se il Deposito
##   finisce prima, l'ultima. Una volta sola.

## Le cinque cose da fare, nell'ordine in cui sono scritte.
enum Task { STEAL, CHUTE, OPEN, SELL, UPGRADE }

## Come si leggono, come chiavi di traduzione, e con quale tasto si fanno.
const TASK_KEYS: Array[String] = ["TODO_STEAL", "TODO_CHUTE", "TODO_OPEN", "TODO_SELL",
		"TODO_UPGRADE"]
const TASK_ACTIONS: Array[StringName] = [&"interact", &"interact", &"interact", &"interact",
		&"tablet"]
## Tra quante delle prime bustine aperte il primo giorno cade la Segreta garantita.
const SECRET_AMONG := 3

## Quali cose sono già cancellate, una per `Task`.
var done: Array[bool] = [false, false, false, false, false]
## Il Foglietto è già stato staccato dalla Bacheca (l'animazione d'inizio non si ripete).
var note_taken := false
## L'orologio è ancora fermo sulla giornata piena.
var clock_held := true
## La Segreta garantita deve ancora uscire, e la prima sera non è ancora finita.
var secret_pending := true
## Quale bustina aperta il primo giorno porta la Segreta, da 1.
var secret_at := 1
## Quante bustine si sono aperte finora il primo giorno.
var packs_opened := 0


## Il primo giorno di una partita nuova: la Segreta cade tra le prime bustine, a caso con `rng`.
static func start(rng: RandomNumberGenerator) -> FirstDay:
	var first := FirstDay.new()
	first.secret_at = rng.randi_range(1, SECRET_AMONG)
	return first


## Cancella `task` con una riga di penna. False se era già cancellata.
func cross_out(task: Task) -> bool:
	if done[task]:
		return false
	done[task] = true
	return true


## Se le cinque cose sono tutte cancellate: il Foglietto torna sulla Bacheca.
func finished() -> bool:
	return not done.has(false)


## Il primo Scivolo o la prima cacciata: da qui l'orologio corre.
func release_clock() -> void:
	clock_held = false


## Se `pack`, aperta il primo giorno, deve portare la Segreta garantita: è la bustina scelta, o
## l'ultima rimasta (`last`) prima di arrivarci. Conta l'apertura.
func wants_secret(last: bool) -> bool:
	if not secret_pending:
		return false
	packs_opened += 1
	return packs_opened >= secret_at or last


func to_dict() -> Dictionary:
	return {
		"done": done.duplicate(),
		"note_taken": note_taken,
		"clock_held": clock_held,
		"secret_pending": secret_pending,
		"secret_at": secret_at,
		"packs_opened": packs_opened,
	}


## Il primo giorno di `to_dict`, riletto dal salvataggio.
static func from_reader(data: SaveReader) -> FirstDay:
	var first := FirstDay.new()
	var saved := data.list("done")
	if saved.size() != Task.size():
		data.fail()
	for i in mini(saved.size(), Task.size()):
		if saved[i] is bool:
			first.done[i] = saved[i]
		else:
			data.fail()
	first.note_taken = data.boolean("note_taken")
	first.clock_held = data.boolean("clock_held")
	first.secret_pending = data.boolean("secret_pending")
	first.secret_at = data.integer("secret_at")
	first.packs_opened = data.integer("packs_opened")
	if first.secret_at < 1 or first.secret_at > SECRET_AMONG or first.packs_opened < 0:
		data.fail()
	return first
