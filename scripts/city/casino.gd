class_name Casino
extends Node3D
## Il casinò nascosto (SPEC §3.11): in fondo alla Via delle fumetterie, dietro l'edicola di destra, c'è un
## vicolo, e in fondo al vicolo una porta senza insegna: dietro, una scala scende al locale, sotto terra. Si bussa: dallo spioncino qualcuno chiede la
## parola d'ordine, che è scritta su un biglietto in una stanza segreta (§3.10). Solo di sera.
## La porta resta aperta finché sei lì e si richiude quando te ne vai; scala e locale si disegnano solo a porta
## aperta, così dalla strada non costa niente.
## Non tocca i dati: chiede al Run. L'aspetto è in `casino.tscn`, con l'origine al centro della porta.

const SCENE := preload("res://scenes/city/visual/casino.tscn")
## Dove sta la porta nella città, e quanto posto occupano vicolo, scala e locale (x e z del mondo).
const DOOR := Vector3(65.9, 0, -129.45)
const PLACE := Rect2(57.9, -147.0, 16.0, 25.5)
## Il soffitto della scala; il locale è tutto più in basso.
const TOP := 2.5
## Lo scavo: da qui si toglie il paesaggio di sfondo, che passerebbe sopra la scala.
const DUG := AABB(Vector3(57.5, -5.0, -147.3), Vector3(16.8, 7.6, 17.7))
## Più lontano di così dalla porta, per strada, chi sta dentro richiude.
const LEFT_FROM := 10.0
const HEARD_FROM := 14.0
const OPEN_ANGLE := deg_to_rad(100.0)
const SWING_SECONDS := 0.7
const HATCH_SLIDE := 0.4
const HATCH_SECONDS := 0.2
## Quanto restano a schermo le battute.
const ASK_SECONDS := 1.6
const LINE_SECONDS := 2.2

var run: Run
var knock: Interactable
var roulette: RouletteTable
var blackjack: BlackjackTable

var _scene: Node3D
var _door: StaticBody3D
var _hatch: Node3D
var _hatch_home := 0.0
var _room: Node3D
var _bubble: Label3D
var _voice: AudioStreamPlayer3D
var _knocking: AudioStreamPlayer3D
var _open := false
var _swing: Tween
## Le battute ancora da dire, `[testo, secondi]`, e quanto manca alla prossima.
var _lines: Array = []
var _line_left := 0.0
var _let_in := false


func setup(p_run: Run) -> void:
	run = p_run
	name = "Casino"
	position = DOOR
	_scene = SCENE.instantiate()
	add_child(_scene)
	_door = _scene.get_node("Door")
	_hatch = _scene.get_node("Door/Hatch")
	_hatch_home = _hatch.position.x
	_room = _scene.get_node("Room")
	_bubble = _scene.get_node("Bubble")
	var bouncer := _scene.get_node("Room/Bouncer/Model") as CharacterModel
	bouncer.show_phone(false)
	(bouncer.get_node("Model/armature/Skeleton3D/Hood/Rim1") as Node3D).visible = true
	knock = Interactable.new()
	knock.name = "Interactable"
	knock.prompt_key = "CASINO_KNOCK"
	knock.interacted.connect(_on_knock)
	_door.add_child(knock)
	_voice = Babble.speaker(_scene, Babble.HOODED, HEARD_FROM)
	_knocking = Audio.speaker(_scene, "Knock", &"auction_knock", HEARD_FROM)
	roulette = RouletteTable.new()
	_room.get_node("RouletteSpot").add_child(roulette)
	roulette.setup(run)
	blackjack = BlackjackTable.new()
	_room.get_node("BlackjackSpot").add_child(blackjack)
	blackjack.setup(run)
	_room.visible = false
	sync()


func _process(delta: float) -> void:
	if run == null:
		return
	_talk(delta)
	sync()


## Toglie da quello che c'è sotto `backdrop` (le colline dell'obiettivo) il pezzo che entra nello scavo.
static func dig(backdrop: Node3D) -> void:
	for shown: MeshInstance3D in backdrop.find_children("*", "MeshInstance3D", true, false):
		if shown.mesh == null or not (shown.global_transform * shown.get_aabb()).intersects(DUG):
			continue
		shown.mesh = MeshCutter.split(shown.mesh, shown.global_transform.affine_inverse() * DUG)[0]


## Se `point` (nel mondo) è nel vicolo o nel locale.
static func holds(point: Vector3) -> bool:
	return PLACE.has_point(Vector2(point.x, point.z))


## Se `point` (nel mondo) è oltre la porta, sulla scala o nel locale.
func contains(point: Vector3) -> bool:
	return holds(point) and point.z < DOOR.z and point.y < TOP


func is_open() -> bool:
	return _open


## Se alla porta stanno ancora parlando.
func is_talking() -> bool:
	return _bubble.visible


## Quello che si legge alla porta; vuoto se tacciono.
func said() -> String:
	return _bubble.text if _bubble.visible else ""


## Dove va il tavolo della roulette o del blackjack, nel mondo.
func table_spot(table: String) -> Transform3D:
	return (_room.get_node(table + "Spot") as Marker3D).global_transform


## Rimette in pari luce e porta con l'ora e con dove sei.
func sync() -> void:
	(_scene.get_node("Alley/Lit") as Node3D).visible = run.is_casino_open()
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player if is_inside_tree() else null
	if player == null:
		return
	var at := player.global_position
	if contains(at):
		# Ricaricando una partita salvata qui dentro la porta è già aperta.
		if not _open:
			_set_open(true)
	elif _open and (not run.is_casino_open() or at.distance_to(DOOR) > LEFT_FROM):
		_set_open(false)
	knock.enabled = not _open and not is_talking()


func _on_knock(_by: Node) -> void:
	Audio.play(_knocking)
	_let_in = run.can_enter_casino()
	if not run.is_evening():
		_lines = [[tr("CASINO_SHUT"), LINE_SECONDS]]
	elif _let_in:
		_lines = [[tr("CASINO_ASK"), ASK_SECONDS], ["«%s»" % tr("CASINO_PASSWORD"), ASK_SECONDS],
				[tr("CASINO_WELCOME"), LINE_SECONDS]]
	else:
		_lines = [[tr("CASINO_ASK"), ASK_SECONDS], ["…", ASK_SECONDS], [tr("CASINO_GO_AWAY"), LINE_SECONDS]]
	_slide_hatch(true)
	_next_line()


func _talk(delta: float) -> void:
	if not _bubble.visible:
		return
	_line_left -= delta
	if _line_left <= 0.0:
		_next_line()


## La battuta dopo. All'ultima, se la parola era giusta, la porta si apre; finite, lo spioncino si chiude.
func _next_line() -> void:
	_bubble.visible = not _lines.is_empty()
	if _lines.is_empty():
		_slide_hatch(false)
		return
	var line: Array = _lines.pop_front()
	_bubble.text = line[0]
	_line_left = line[1]
	# La parola d'ordine la dici tu, e il silenzio non ha voce.
	var yours := _lines.size() == 1
	if not yours:
		Babble.say(_voice)
		EventBus.voice_heard.emit("CAPTION_HOODED", _bubble.text, _voice, HEARD_FROM)
	if _lines.is_empty() and _let_in:
		_set_open(true)


func _slide_hatch(open: bool) -> void:
	(_scene.get_node("Door/Eyes") as Node3D).visible = open
	create_tween().tween_property(_hatch, "position:x", _hatch_home + (HATCH_SLIDE if open else 0.0), HATCH_SECONDS)


func _set_open(open: bool) -> void:
	_open = open
	if open:
		_room.visible = true
	if _swing != null:
		_swing.kill()
	_swing = create_tween()
	_swing.tween_property(_door, "rotation:y", OPEN_ANGLE if open else 0.0, SWING_SECONDS) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	if not open:
		_swing.tween_callback(_room.hide)
