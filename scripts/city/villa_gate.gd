class_name VillaGate
extends Node3D
## Il cancello dell'obiettivo finale, la villa nella prima città (SPEC §2.1, §3.1): il cartellone a termometro, l'agente immobiliare e le
## due ante.
## - Il **termometro** si riempie coi soldi che hai sul prezzo e dice la stessa percentuale del
##   tablet; sparisce quando la villa è tua.
## - L'**agente** vende solo di sera: di giorno borbotta e indica il cartello "Torno stasera". Di
##   sera, coi soldi, chiede alla città la conferma (`buy_asked`); dopo l'acquisto c'è solo di sera, per cambiare
##   città (`change_asked`).
## - Le **ante** sono chiuse finché la villa non è tua, poi restano aperte; durante la festa le muove
##   il finale (`VillaFinale`).
## L'aspetto sta in `villa_gate.tscn` e `agent_model.tscn` (§12.6). La scena non tocca i dati: legge
## il Run e si rimette in pari.

## Il giocatore vuole comprare la villa: la città chiede conferma.
signal buy_asked
## L'obiettivo è già tuo ed è sera: il giocatore vuole cambiare città (§9.8).
signal change_asked

const AGENT_SCENE := preload("res://scenes/npc/visual/agent_model.tscn")
const MUMBLE := "Mmh… bla bla…"
const BUBBLE_SECONDS := 3.5
const LEAF_SECONDS := 1.2
const LEAF_ANGLE := deg_to_rad(94.0)
## Quanto può traboccare la colonnina prima di scoppiare.
const OVERFLOW := 1.25
const GREET_FROM := 7.0

var run: Run
var agent: StaticBody3D
var use: Interactable
## Acceso dalla festa: ante e termometro li muove lei.
var staged := false

var _scene: Node3D
var _model: CharacterModel
var _thermometer: StaticBody3D
var _fill: Node3D
var _percent: Label3D
var _price: Label3D
var _voice: AudioStreamPlayer3D
var _bubble_left := 0.0
## Quanto sono aperte le ante, da 0 a 1.
var _open := 0.0
var _swing: Tween


func setup(p_run: Run, scene: Node3D) -> void:
	run = p_run
	_scene = scene
	_thermometer = scene.get_node("Thermometer")
	_fill = scene.get_node("Thermometer/Fill")
	_percent = scene.get_node("Thermometer/Percent")
	(scene.get_node("Thermometer/Title") as Label3D).text = CityTheme.of_city(run.city).goal_short_key
	_price = scene.get_node("Thermometer/Price")
	agent = StaticBody3D.new()
	agent.name = "Agent"
	add_child(agent)
	agent.global_transform = (scene.get_node("AgentSpot") as Marker3D).global_transform
	_model = AGENT_SCENE.instantiate()
	_model.name = "Model"
	agent.add_child(_model)
	_model.show_phone(false)
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.35
	capsule.height = 1.8
	shape.shape = capsule
	shape.position.y = 0.9
	agent.add_child(shape)
	use = Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "AGENT_TALK"
	use.interacted.connect(_on_talk)
	agent.add_child(use)
	_voice = Babble.speaker(agent, Babble.AGENT, 14.0)
	_set_open(1.0 if run.owns_villa() else 0.0)
	sync()


func _process(delta: float) -> void:
	if run == null:
		return
	if _bubble_left > 0.0:
		_bubble_left -= delta
		if _bubble_left <= 0.0:
			_label().visible = false
	sync()
	_watch_player()


## Rimette in pari termometro, agente, cartello e ante con il Run.
func sync() -> void:
	var owned := run.owns_villa()
	var evening := run.is_evening()
	var here := not staged and (evening or not owned)
	agent.visible = here
	agent.process_mode = Node.PROCESS_MODE_INHERIT if here else Node.PROCESS_MODE_DISABLED
	use.enabled = here
	(_scene.get_node("EveningSign") as Node3D).visible = here and not evening
	if staged:
		return
	_show_thermometer(not owned)
	if not owned:
		_set_fill(run.villa_fraction())
		_percent.text = Tablet.villa_percent(run)
		_price.text = Tablet.compact_money(run.villa_price())
	if (_swing == null or not _swing.is_running()) and _open != (1.0 if owned else 0.0):
		_set_open(1.0 if owned else 0.0)


## Se il cancello si può attraversare.
func is_open() -> bool:
	return _open > 0.9


## Apre o chiude le ante, piano.
func swing(open: bool) -> void:
	if _swing != null:
		_swing.kill()
	_swing = create_tween()
	_swing.tween_method(_set_open, _open, 1.0 if open else 0.0, LEAF_SECONDS) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


## Alla festa il termometro trabocca: `amount` da 0 (pieno) a 1 (sta per scoppiare).
func overflow(amount: float) -> void:
	_set_fill(lerpf(1.0, OVERFLOW, amount))
	_percent.text = NumberText.percent("100")
	_thermometer.scale = Vector3.ONE * (1.0 + 0.05 * amount * absf(sin(amount * 40.0)))


## Scoppiato: da qui il termometro non c'è più. Restituisce dove, nel mondo.
func pop() -> Vector3:
	var at := (_scene.get_node("Thermometer/PopSpot") as Marker3D).global_position
	_show_thermometer(false)
	return at


## Il centro del termometro, nel mondo.
func thermometer_center() -> Vector3:
	return _thermometer.global_position + Vector3.UP * 2.2


## Quello che dice l'agente adesso; vuoto se tace.
func said() -> String:
	return _label().text if _label().visible else ""


## La percentuale che si legge sul termometro; vuota se non c'è più.
func shown_percent() -> String:
	return _percent.text if _thermometer.visible else ""


func _on_talk(_by: Node) -> void:
	if not run.is_evening():
		# Di giorno non si compra (l'acquisto salva subito, §12.5): indica il cartello.
		_say(MUMBLE)
		_model.react(CharacterModel.SHOUT)
		var sign := _scene.get_node("EveningSign") as Node3D
		var tween := sign.create_tween()
		for angle: float in [0.12, -0.12, 0.08, 0.0]:
			tween.tween_property(sign, "rotation:x", angle, 0.12)
	elif run.owns_villa():
		_say(tr("AGENT_SOLD"))
		change_asked.emit()
	elif run.can_buy_villa():
		Babble.say(_voice)
		buy_asked.emit()
	else:
		_say(tr("AGENT_POOR") % MoneyText.text(run.villa_price() - run.money))


func _say(text: String) -> void:
	_label().text = text
	_label().visible = true
	Babble.say(_voice)
	EventBus.voice_heard.emit("CAPTION_AGENT", text, _voice, 14.0)
	_bubble_left = BUBBLE_SECONDS


func _label() -> Label3D:
	return _model.get_node("Bubble") as Label3D


## Segue con la testa chi si avvicina.
func _watch_player() -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	var head := _model.get_node("Head") as Node3D
	var turn := 0.0
	if player != null and agent.visible:
		var to := agent.to_local(player.global_position)
		if to.length() < GREET_FROM:
			turn = clampf(atan2(-to.x, -to.z), -1.1, 1.1)
	head.rotation.y = lerp_angle(head.rotation.y, turn, 0.1)


func _set_open(amount: float) -> void:
	_open = amount
	(_scene.get_node("LeafLeft") as Node3D).rotation.y = LEAF_ANGLE * amount
	(_scene.get_node("LeafRight") as Node3D).rotation.y = -LEAF_ANGLE * amount


func _set_fill(amount: float) -> void:
	_fill.scale.y = maxf(amount, 0.001)


func _show_thermometer(shown: bool) -> void:
	if _thermometer.visible != shown:
		_thermometer.visible = shown
		_thermometer.scale = Vector3.ONE
	_thermometer.process_mode = Node.PROCESS_MODE_INHERIT if shown else Node.PROCESS_MODE_DISABLED
