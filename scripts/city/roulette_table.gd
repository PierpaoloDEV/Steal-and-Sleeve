class_name RouletteTable
extends CasinoTable
## Il tavolo della roulette del casinò (SPEC §3.11). Con E si apre il pannello (`RoulettePanel`): si sceglie la
## carta del mazzetto e su cosa puntarla. Il numero lo decide il Run appena si punta, e si salva subito: qui si
## fa solo girare la ruota finché la pallina non ci arriva. Se ricaricando c'è un giro a metà, riparte da capo.
## L'aspetto è in `roulette_table.tscn`, con l'origine a terra al centro.

const SCENE := preload("res://scenes/city/visual/roulette_table.tscn")
const SPIN_SECONDS := 6.0
## Da che punto del giro la pallina lascia il bordo, e quando è ferma nel suo numero.
const DROP_FROM := 0.6
const DROP_TO := 0.88
## Quanti giri fanno la ruota, e la pallina al contrario.
const WHEEL_TURNS := 2.0
const BALL_TURNS := 9.0
## Quanto dista dal centro la pallina sul bordo e nel numero, e quanto rimbalza cadendo.
const EDGE_RADIUS := 0.385
const POCKET_RADIUS := 0.275
const BOUNCE := 0.03
const RESULT_SECONDS := 4.0

var panel: RoulettePanel

var _wheel: Node3D
var _ball: Node3D
var _ball_height := 0.0
var _result: Label3D
var _result_left := 0.0
## Il giro che si sta vedendo, a che secondo è, e l'angolo della ruota quando è partito.
var _spin: RouletteSpin
var _time := 0.0
var _from := 0.0


func setup(p_run: Run) -> void:
	name = "RouletteTable"
	panel = RoulettePanel.new()
	_build(p_run, SCENE, "ROULETTE_PLAY", panel)
	panel.wagered.connect(_on_wagered)
	_wheel = _scene.get_node("Wheel")
	_ball = _scene.get_node("Ball")
	_ball_height = _ball.position.y
	_result = _scene.get_node("Result")


func _process(delta: float) -> void:
	if run == null or Game.paused:
		return
	if _result_left > 0.0:
		_result_left -= delta
		_result.visible = _result_left > 0.0
	if run.roulette != _spin:
		# Un giro nuovo, o finito senza di noi (è cominciata la giornata).
		_spin = run.roulette
		_show_start()
	play.enabled = _spin == null and not panel.visible
	if _spin == null:
		return
	_time += delta
	_pose(minf(_time / SPIN_SECONDS, 1.0))
	if _time >= SPIN_SECONDS:
		_finish()


func is_spinning() -> bool:
	return _spin != null


## Quello che si legge sopra la ruota; vuoto se non c'è niente.
func result_text() -> String:
	return _result.text if _result.visible else ""


## Il numero su cui sta adesso la pallina.
func number_under_ball() -> int:
	var at := _ball.position - _wheel.position
	var clockwise := atan2(at.x, -at.z) + _wheel.rotation.y
	return Roulette.WHEEL[posmod(roundi(clockwise / TAU * Roulette.NUMBERS), Roulette.NUMBERS)]


func _show_start() -> void:
	_lay(_spin.card if _spin != null else null)
	_time = 0.0
	_from = _wheel.rotation.y
	if _spin == null:
		return
	_result_left = 0.0
	_result.visible = false
	_ball.visible = true


## Mette ruota e pallina al punto `t` del giro, da 0 a 1. L'angolo della pallina si conta dal suo numero sulla
## ruota, e ci arriva a zero: così finisce sempre lì.
func _pose(t: float) -> void:
	var left := (1.0 - t) * (1.0 - t)
	_wheel.rotation.y = _from + WHEEL_TURNS * TAU * (1.0 - left)
	var pocket := Roulette.WHEEL.find(_spin.number) * TAU / Roulette.NUMBERS
	var still := clampf(1.0 - t / DROP_TO, 0.0, 1.0)
	var clockwise := pocket - _wheel.rotation.y + BALL_TURNS * TAU * still * still
	var fall := clampf((t - DROP_FROM) / (DROP_TO - DROP_FROM), 0.0, 1.0)
	var radius := lerpf(EDGE_RADIUS, POCKET_RADIUS, fall * fall)
	var hop := absf(sin(fall * 3.0 * PI)) * (1.0 - fall) * BOUNCE
	_ball.position = Vector3(_wheel.position.x + sin(clockwise) * radius, _ball_height + hop,
			_wheel.position.z - cos(clockwise) * radius)


func _finish() -> void:
	var spin := _spin
	var back := run.settle_roulette()
	_spin = null
	_lay(null)
	_result.text = "%d\n%s" % [spin.number, tr("ROULETTE_WON") % NumberText.factor(back.stamp) if back != null else tr("ROULETTE_LOST")]
	_result.modulate = RoulettePanel.number_color(spin.number).lightened(0.45)
	_result.visible = true
	_result_left = RESULT_SECONDS
	SaveSystem.save_now()


## La puntata è fatta: si salva adesso, prima che si veda com'è andata (§12.5).
func _on_wagered(card: Card, bet: String) -> void:
	if run.play_roulette(card, bet):
		SaveSystem.save_now()
		panel.close()
