class_name ClerkBrain
extends RefCounted
## La macchina a stati di un commesso (SPEC §4.2): Tranquillo, Sospettoso, Indaga, Flagrante.
## Non ha nodi: chi la usa le dice a ogni fotogramma cosa vede il cono e cosa fa il giocatore,
## e lei decide sospetto e stato e fa partire i segnali (le battute, il flagrante).
## Il commesso cammina, gira la testa e parla; i richiami li tiene il Run, del negozio.

enum State { CALM, SUSPICIOUS, INVESTIGATING, CAUGHT }

## Ti ha visto rubare nel cono diretto: "Ah!", si sente anche di spalle. Parte la grazia.
signal gasped
## Il sospetto ha passato la metà: "Mh?".
signal became_suspicious
## Il sospetto è al massimo: viene a controllare.
signal investigation_started
## A metà del controllo: "Ti tengo d'occhio…".
signal warned
## Il controllo è finito; `gave_up` se sei uscito dal negozio prima.
signal investigation_ended(gave_up: bool)
## Colto in flagrante: "EHI!", +1 richiamo per il negozio.
signal caught
## Hai mollato durante l'attimo di grazia: niente flagrante, per un pelo.
signal got_away
## Finita la scena del flagrante: torna tranquillo e ti fissa ancora un po'.
signal calmed

## Attimo di grazia nel cono diretto prima del flagrante (§4.1).
const GRACE_SECONDS := 0.4
## Quanto sale il sospetto, in punti al secondo, se rubi dove ti vede.
const STEAL_RISE := 60.0
## Sopra questa soglia è Sospettoso; al massimo Indaga.
const SUSPICIOUS_AT := 50.0
const MAX_SUSPICION := 100.0
## Da Sospettoso guarda dove ti ha visto almeno per tanto.
const LOOK_SECONDS := 2.0
## Indaga: ti tiene nel cono diretto per ~6 s quando ti ha raggiunto.
const WATCH_SECONDS := 6.0
## Se non riesce a raggiungerti lascia perdere dopo tanto.
const INVESTIGATE_TIMEOUT := 15.0
## A metà del controllo te lo dice.
const WARN_AT := 3.0
const AFTER_INVESTIGATION := 25.0
## Flagrante: dura ~1,5 s, poi ti fissa per 2 s; il sospetto resta al 40% e per 20 s
## cala a metà velocità.
const CAUGHT_SECONDS := 1.5
const GLARE_SECONDS := 2.0
const AFTER_CAUGHT := 40.0
const SLOW_FALL_SECONDS := 20.0
## Quanto cala il sospetto se non fai niente di strano: fuori dalla vista e sotto i suoi occhi.
const FALL_UNSEEN := 10.0
const FALL_SEEN := 5.0

var state := State.CALM
## Da 0 a 100.
var suspicion := 0.0
## Dove ti ha visto l'ultima volta: da Sospettoso guarda lì.
var last_seen := Vector3.ZERO
## Secondi in cui ti fissa ancora dopo il flagrante.
var glare := 0.0
## Quanto sale il sospetto in periferia rispetto al normale (Scarpe silenziose, §9.1; Aspiratore, §3.8 A) e quanto
## in fretta cala (Faccia d'angelo): li mette chi la usa, dai potenziamenti del giocatore.
var periphery_rise := 1.0
var fall_rate := 1.0
## Quanto più in fretta sale il sospetto nelle città più difficili (§9.8).
var rise_rate := 1.0
## L'attimo di grazia di chi la usa: il controllore ne dà meno (§4.4).
var grace_seconds := GRACE_SECONDS

var _grace := 0.0
var _timer := 0.0
var _slow := 0.0
var _watching := false
var _warned := false


## Avanza di `delta` secondi. `sight` è la zona del cono in cui cade la tua testa,
## `stealing` se stai rubando (la barra del furto si sta riempiendo), `inside` se sei nel
## negozio, `player_at` dove sei e `close` se il commesso ti è abbastanza vicino da controllarti.
## `nudge` è quanto il suo carattere spinge il sospetto, in %/s: il Curioso lo alza se corri o
## vai accovacciato e lo abbassa se fai il cliente (§4.4).
func update(delta: float, sight: VisionCone.Zone, stealing: bool, inside: bool,
		player_at: Vector3, close: bool, nudge := 0.0) -> void:
	if not inside:
		sight = VisionCone.Zone.NONE
	_slow = maxf(0.0, _slow - delta)
	glare = maxf(0.0, glare - delta)
	if sight != VisionCone.Zone.NONE:
		last_seen = player_at

	if state == State.CAUGHT:
		_timer -= delta
		if _timer <= 0.0:
			state = State.CALM
			glare = GLARE_SECONDS
			calmed.emit()
		return

	if _perceive(delta, sight, stealing, nudge if inside else 0.0):
		return

	match state:
		State.SUSPICIOUS:
			_timer -= delta
			if _timer <= 0.0 and suspicion <= SUSPICIOUS_AT:
				state = State.CALM
		State.INVESTIGATING:
			_investigate(delta, sight, inside, close)


## Viene subito a controllarti, col sospetto al massimo (come un allarme). Non durante il
## flagrante.
func investigate() -> void:
	if state == State.CAUGHT:
		return
	suspicion = MAX_SUSPICION
	_start_investigation()


## Ti ha preso senza bisogno di vederti rubare: il commesso dell'allarme ti ha raggiunto (§4.4).
func catch_now() -> void:
	if state != State.CAUGHT:
		_catch()


## Torna tranquillo come a inizio giornata, senza sospetto: dopo averti cacciato (§4.2)
## non c'è più nessuno da controllare.
func reset() -> void:
	state = State.CALM
	suspicion = 0.0
	glare = 0.0
	_grace = 0.0
	_timer = 0.0
	_slow = 0.0
	_watching = false
	_warned = false


## Se in questo momento ti sta guardando male: grazia in corso o flagrante.
func is_alarmed() -> bool:
	return state == State.CAUGHT or _grace > 0.0


## Se ti sta controllando da vicino (Indaga, dopo averti raggiunto).
func is_watching() -> bool:
	return state == State.INVESTIGATING and _watching


## Sospetto, grazia e passaggi di stato. True se c'è stato il flagrante.
func _perceive(delta: float, sight: VisionCone.Zone, stealing: bool, nudge: float) -> bool:
	var rise := 0.0
	if stealing and sight == VisionCone.Zone.DIRECT:
		if _grace == 0.0:
			gasped.emit()
		_grace += delta
		if _grace + 1e-6 >= grace_seconds:
			_catch()
			return true
		rise = STEAL_RISE
	else:
		# Mollato in tempo: niente flagrante, ma il sospetto è salito.
		var let_go := _grace > 0.0 and not stealing
		_grace = 0.0
		if let_go:
			got_away.emit()
		if stealing and sight == VisionCone.Zone.PERIPHERY:
			rise = STEAL_RISE * periphery_rise
	if rise == 0.0 and nudge > 0.0:
		rise = nudge

	if rise > 0.0:
		suspicion = minf(MAX_SUSPICION, suspicion + rise * rise_rate * delta)
	elif state != State.INVESTIGATING:
		var fall := FALL_UNSEEN if sight == VisionCone.Zone.NONE else FALL_SEEN
		fall = maxf(fall, -nudge) * fall_rate
		if _slow > 0.0:
			fall *= 0.5
		suspicion = maxf(0.0, suspicion - fall * delta)

	if suspicion >= MAX_SUSPICION and state != State.INVESTIGATING:
		_start_investigation()
	elif suspicion > SUSPICIOUS_AT and state == State.CALM:
		state = State.SUSPICIOUS
		_timer = LOOK_SECONDS
		became_suspicious.emit()
	return false


func _start_investigation() -> void:
	state = State.INVESTIGATING
	_timer = INVESTIGATE_TIMEOUT
	_watching = false
	_warned = false
	investigation_started.emit()


func _investigate(delta: float, sight: VisionCone.Zone, inside: bool, close: bool) -> void:
	if not inside:
		_end_investigation(true)
		return
	if not _watching and close and sight != VisionCone.Zone.NONE:
		_watching = true
		_timer = WATCH_SECONDS
	_timer -= delta
	if _watching and not _warned and _timer <= WARN_AT:
		_warned = true
		warned.emit()
	if _timer <= 0.0:
		_end_investigation(false)


func _end_investigation(gave_up: bool) -> void:
	state = State.CALM
	suspicion = AFTER_INVESTIGATION
	_watching = false
	investigation_ended.emit(gave_up)


func _catch() -> void:
	state = State.CAUGHT
	_timer = CAUGHT_SECONDS
	_grace = 0.0
	suspicion = AFTER_CAUGHT
	_slow = SLOW_FALL_SECONDS
	_watching = false
	caught.emit()
