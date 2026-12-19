class_name Clerk
extends Node3D
## Un commesso del negozio (SPEC §4): sta al suo posto dietro il bancone e segue le sue
## abitudini; se ti vede rubare reagisce con la sua `ClerkBrain`. Gira la testa prima del
## corpo e il `VisionCone` segue la testa. Tre caratteri (§4.4): il Distratto e il Curioso
## stanno al bancone con le loro abitudini (il Curioso si insospettisce anche se corri, vai
## accovacciato o sparisci dietro gli scaffali); il Girovago fa il suo giro tra gli scaffali.
## I passi si sentono da dove cammina.
## Di sé fa vedere solo la faccia, la direzione della testa (visiera e nasone si leggono da
## lontano), l'icona sopra la testa e le interiezioni: nessun indicatore "ti vedono" sull'HUD.
## Non tocca il Run: il negozio ascolta `caught` e chiede il richiamo.

## Ti ha colto in flagrante.
signal caught(clerk: Clerk)
## Ha appena poggiato un piede: il passo si sente da dove si trova.
signal stepped

const EYES_HEIGHT := 1.62
## Da Indaga ti raggiunge camminando svelto; dopo torna al suo posto con calma.
const INVESTIGATE_SPEED := 2.0
const RETURN_SPEED := 1.6
## Abbastanza vicino per controllarti, in metri.
const WATCH_DISTANCE := 2.2
## Gradi al secondo con cui gira la testa: da tranquillo, all'erta e nel flagrante.
const TURN_CALM := 240.0
const TURN_ALERT := 300.0
const TURN_CAUGHT := 900.0
## Quando la testa è girata più di tanto, il corpo la segue.
const BODY_LAG := 1.2
## Guardando in basso il cono si accorcia fino al 30% (§4.1).
const LOOK_DOWN_REACH := 0.3
const POST_TOLERANCE := 0.15
## Fin dove si sentono i passi, in metri: abbastanza da sapere dov'è il Girovago.
const STEPS_HEARD_FROM := 14.0
## Le interiezioni (§10.3) si leggono sopra la testa finché non arriva il borbottio (le voci
## sono un ticket a parte); il resto delle battute sarà solo borbottio.
const BUBBLE_SECONDS := 1.6
const GASP := "Ah!"
const HM := "Mh?"
const HEY := "EHI!"
## La cacciata lampo (§4.2).
const OUT := "FUORI!"
## Il Girovago che torna indietro perché si è dimenticato qualcosa.
const OOPS := "Oh!"

const SKIN := Color(0.94, 0.73, 0.55)
const SHIRT := Color(0.29, 0.44, 0.71)
const APRON := Color(0.83, 0.33, 0.27)
const CAP := Color(0.83, 0.33, 0.27)
const DARK := Color(0.09, 0.09, 0.11)
const MARK_SUSPICIOUS := Color(1.0, 0.82, 0.24)
const MARK_INVESTIGATING := Color(1.0, 0.54, 0.12)
const MARK_ALARMED := Color(1.0, 0.25, 0.19)

var kind := ShopData.ClerkKind.DISTRACTED
var brain := ClerkBrain.new()
## Le abitudini al bancone (Distratto e Curioso); null per il Girovago.
var routine: ClerkRoutine
## Il giro tra gli scaffali del Girovago; null per gli altri.
var patrol: WandererPatrol
## Quello che insospettisce il Curioso oltre al furto; null per gli altri.
var curious: CuriousEye
var cone: VisionCone
## Dove gira la testa e il corpo (0 guarda verso -Z), e quanto guarda in basso (0–1).
var head_yaw := 0.0
var body_yaw := 0.0
var look_down := 0.0
## Durante la cacciata lo muove la scena (`pose`), non il suo cervello.
var escorting := false

var _shop: Shop
var _player: Player
var _post := Vector3.ZERO
var _post_yaw := 0.0
var _target_yaw := 0.0
var _target_down := 0.0
var _path := PackedVector3Array()
var _path_goal := Vector3.INF
var _walk_phase := 0.0
var _bubble_left := 0.0
var _stepping := false
var _collar := false

var _visual: Node3D
var _head: Node3D
var _legs: Array[Node3D] = []
var _arm_right: Node3D
var _brows: Array[MeshInstance3D] = []
var _phone: Node3D
var _mark: Label3D
var _bubble: Label3D
var _body: AnimatableBody3D
var _steps: AudioStreamPlayer3D
var _last_step := 0
static var _step_sound: AudioStreamWAV


## Mette il commesso del carattere `p_kind` al suo posto `post` (a terra, guardando verso -Z
## della trasformazione) nel negozio `shop`, che gli dà la strada e dice se sei dentro.
## Il Girovago parte dalla sosta `patrol_start` del giro del negozio, non dal posto.
func setup(shop: Shop, post: Transform3D, p_kind := ShopData.ClerkKind.DISTRACTED,
		rng: RandomNumberGenerator = null, patrol_start := 0) -> void:
	_shop = shop
	kind = p_kind
	# Il commesso si muove nel mondo: posto e angoli sono globali.
	top_level = true
	var world := shop.global_transform * post
	match kind:
		ShopData.ClerkKind.DISTRACTED:
			routine = DistractedRoutine.new(rng)
		ShopData.ClerkKind.CURIOUS:
			routine = CuriousRoutine.new(rng)
			curious = CuriousEye.new()
		ShopData.ClerkKind.WANDERER:
			patrol = WandererPatrol.new(shop.patrol_stops(), patrol_start, rng)
			patrol.turned_back.connect(_say.bind(OOPS))
			world = patrol.stops[patrol.target]
	_post = world.origin
	_post_yaw = world.basis.get_euler().y
	head_yaw = _post_yaw
	body_yaw = _post_yaw
	_target_yaw = _post_yaw
	look_down = routine.look_down if routine != null else 0.0
	_target_down = look_down
	_build()
	global_position = _post
	brain.gasped.connect(_say.bind(GASP))
	brain.became_suspicious.connect(_say.bind(HM))
	brain.caught.connect(_on_caught)
	_animate(0.0)


## Se è al suo posto dietro il bancone.
func is_at_post() -> bool:
	var d := global_position - _post
	d.y = 0.0
	return d.length() <= POST_TOLERANCE


## Dove ha la mano che riprende la bustina.
func hand_position() -> Vector3:
	return global_position + Vector3(0, 1.1, 0) + _facing(body_yaw) * 0.35


## La battuta che si legge sopra la testa adesso; vuota se non parla.
func bubble_text() -> String:
	return _bubble.text if _bubble.visible else ""


## L'icona sopra la testa adesso: "?" sospettoso o indaga, "!" flagrante; vuota se è tranquillo.
func mark_text() -> String:
	return _mark.text if _mark.visible else ""


## La cacciata (§4.2): da qui la muove la scena, che lo porta dove serve. Il commesso non
## guarda più coi coni e lascia le sue abitudini.
func begin_escort() -> void:
	escorting = true
	_path.clear()
	_path_goal = Vector3.INF


## Un passo della scena: il commesso si mette in `at` e si gira verso `toward`; con `grab`
## tiene il braccio teso, la mano sul tuo colletto.
func pose(at: Vector3, toward: Vector3, grab: bool) -> void:
	var moved := at - global_position
	moved.y = 0.0
	_stepping = moved.length() > 1e-4
	_walk_phase += moved.length() * 4.2
	global_position = at
	_look_at(toward)
	body_yaw = rotate_toward(body_yaw, _target_yaw, 0.25)
	_collar = grab


## Un'interiezione sopra la testa, detta dalla scena.
func shout(interjection: String) -> void:
	_say(interjection)


## Fine della scena: torna tranquillo, senza sospetti. Con `at_post` è già dietro il bancone
## (la cacciata lampo, che non si vede), altrimenti ci torna a piedi.
func end_escort(at_post: bool) -> void:
	escorting = false
	_collar = false
	_stepping = false
	brain.reset()
	if routine != null:
		routine.restart()
	if at_post:
		global_position = _post
		head_yaw = _post_yaw
		body_yaw = _post_yaw
		_target_yaw = _post_yaw


func _physics_process(delta: float) -> void:
	if _shop == null:
		return
	if escorting:
		_turn(delta)
		_animate(delta)
		_stepping = false
		return
	if _player == null or not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group(Player.GROUP) as Player
	var inside := _player != null and _shop.contains(_player.global_position)
	var sight := VisionCone.Zone.NONE
	var player_at := Vector3.ZERO
	var stealing := false
	var close := false
	var nudge := 0.0
	if inside:
		player_at = _player.global_position
		cone.reach = lerpf(1.0, LOOK_DOWN_REACH, look_down)
		var exclude: Array[RID] = [_player.get_rid(), _body.get_rid()]
		sight = cone.zone_of(_player.eyes(), exclude)
		stealing = _player.is_stealing()
		close = _flat_distance(player_at) <= WATCH_DISTANCE
		if curious != null:
			var hidden := not cone.can_see(_player.eyes(), exclude)
			nudge = curious.update(delta, sight != VisionCone.Zone.NONE, _player.is_sprinting,
					_player.is_crouching, hidden, _player.is_browsing())
	elif curious != null:
		curious.update(delta, false, false, false, false, false)
	brain.update(delta, sight, stealing, inside, player_at, close, nudge)
	_act(delta, sight, player_at, inside)
	_turn(delta)
	_animate(delta)


func _act(delta: float, sight: VisionCone.Zone, player_at: Vector3, inside: bool) -> void:
	var walking := false
	match brain.state:
		ClerkBrain.State.CALM:
			if patrol != null:
				walking = _patrol(delta)
			elif is_at_post():
				routine.update(delta)
				_target_yaw = _post_yaw + routine.turn
				_target_down = routine.look_down
				if routine.watches_player and inside:
					_look_at(player_at)
			else:
				walking = _walk_to(_post, RETURN_SPEED, delta)
				if not walking:
					routine.restart()
			if brain.glare > 0.0 and sight != VisionCone.Zone.NONE:
				_look_at(player_at)
		ClerkBrain.State.SUSPICIOUS:
			_look_at(brain.last_seen)
		ClerkBrain.State.INVESTIGATING:
			if not brain.is_watching() or _flat_distance(player_at) > WATCH_DISTANCE + 0.5:
				walking = _walk_to(player_at, INVESTIGATE_SPEED, delta)
			if sight != VisionCone.Zone.NONE or brain.is_watching():
				_look_at(player_at)
		ClerkBrain.State.CAUGHT:
			_look_at(player_at)
	if not walking:
		_path.clear()
		_path_goal = Vector3.INF


## Il giro del Girovago: cammina fino alla sosta, poi sistema lo scaffale guardandolo.
## True finché cammina.
func _patrol(delta: float) -> bool:
	if patrol.step == WandererPatrol.Step.WALK:
		if _walk_to(patrol.goal(), WandererPatrol.SPEED, delta):
			return true
		patrol.arrived()
	patrol.update(delta)
	if patrol.step == WandererPatrol.Step.TIDY:
		_target_yaw = _yaw_of(patrol.facing())
		_target_down = WandererPatrol.TIDY_DOWN
	return false


## Un passo verso `goal`. True finché cammina, false quando è arrivato.
func _walk_to(goal: Vector3, speed: float, delta: float) -> bool:
	if _path.is_empty() or _path_goal.distance_to(goal) > 0.5:
		_path = _shop.path(global_position, goal)
		_path_goal = goal
	var step := speed * delta
	while not _path.is_empty():
		var to := _path[0] - global_position
		to.y = 0.0
		if to.length() > step:
			global_position += to.normalized() * step
			body_yaw = rotate_toward(body_yaw, _yaw_of(to), delta * 7.0)
			_target_yaw = _yaw_of(to)
			_target_down = 0.0
			_walk_phase += step * 4.2
			return true
		global_position += to
		step -= to.length()
		_path.remove_at(0)
	return false


func _look_at(point: Vector3) -> void:
	var to := point - global_position
	to.y = 0.0
	if to.length_squared() > 1e-4:
		_target_yaw = _yaw_of(to)
	_target_down = 0.0


func _turn(delta: float) -> void:
	var speed := TURN_CALM
	if brain.state == ClerkBrain.State.CAUGHT or _collar:
		speed = TURN_CAUGHT
	elif brain.state != ClerkBrain.State.CALM:
		speed = TURN_ALERT
	head_yaw = rotate_toward(head_yaw, _target_yaw, deg_to_rad(speed) * delta)
	look_down = move_toward(look_down, _target_down, delta * 2.2)
	if absf(angle_difference(body_yaw, head_yaw)) > BODY_LAG:
		body_yaw = rotate_toward(body_yaw, head_yaw, delta * 6.0)


## Un'interiezione sopra la testa. Le interiezioni sono uguali in tutte le lingue (§10.3):
## non si traducono.
func _say(interjection: String) -> void:
	_bubble.text = interjection
	_bubble.visible = true
	_bubble_left = BUBBLE_SECONDS


func _on_caught() -> void:
	_say(HEY)
	caught.emit(self)


func _flat_distance(point: Vector3) -> float:
	var d := point - global_position
	d.y = 0.0
	return d.length()


## L'angolo che guarda verso `direction` (0 = -Z).
static func _yaw_of(direction: Vector3) -> float:
	return atan2(-direction.x, -direction.z)


static func _facing(yaw: float) -> Vector3:
	return Vector3(-sin(yaw), 0.0, -cos(yaw))


# --- Aspetto ---

func _animate(delta: float) -> void:
	_visual.rotation.y = body_yaw
	_head.rotation = Vector3(-look_down * 0.65, angle_difference(body_yaw, head_yaw), 0.0)
	var moving := not _path.is_empty() or _stepping
	var foot := floori(_walk_phase / PI)
	if moving and foot != _last_step:
		_steps.play()
		stepped.emit()
	_last_step = foot
	var swing := sin(_walk_phase) * 0.5 if moving else 0.0
	_legs[0].rotation.x = swing
	_legs[1].rotation.x = -swing
	var on_phone := not escorting and brain.state == ClerkBrain.State.CALM \
			and routine != null and routine.on_phone() \
			and not moving
	_phone.visible = on_phone
	var arm := -swing * 0.7
	if on_phone:
		arm = 1.25
	if brain.state == ClerkBrain.State.CAUGHT or _collar:
		arm = 1.5
	_arm_right.rotation.x = lerp_angle(_arm_right.rotation.x, arm, minf(1.0, delta * 14.0))

	# Flagrante e cacciata: sopracciglia aggrottate, la faccia arrabbiata (§4.2).
	var angry := 1.0 if brain.is_alarmed() or escorting else 0.0
	for i in _brows.size():
		var side := -1.0 if i == 0 else 1.0
		_brows[i].rotation.z = lerpf(_brows[i].rotation.z, side * 0.5 * angry, minf(1.0, delta * 12.0))
		_brows[i].position.y = lerpf(_brows[i].position.y, 0.33 - 0.03 * angry, minf(1.0, delta * 12.0))
	var alarmed := brain.is_alarmed()
	_mark.visible = alarmed or brain.state == ClerkBrain.State.SUSPICIOUS \
			or brain.state == ClerkBrain.State.INVESTIGATING
	_mark.text = "!" if alarmed else "?"
	if alarmed:
		_mark.modulate = MARK_ALARMED
	elif brain.state == ClerkBrain.State.SUSPICIOUS:
		_mark.modulate = MARK_SUSPICIOUS
	else:
		_mark.modulate = MARK_INVESTIGATING
	_bubble_left -= delta
	if _bubble_left <= 0.0:
		_bubble.visible = false


func _build() -> void:
	_visual = Node3D.new()
	_visual.name = "Visual"
	add_child(_visual)
	for side: float in [-1.0, 1.0]:
		var leg := Node3D.new()
		leg.position = Vector3(side * 0.11, 0.75, 0)
		_visual.add_child(leg)
		_box(leg, Vector3(0, -0.36, 0), Vector3(0.15, 0.72, 0.17), Color(0.22, 0.25, 0.31))
		_box(leg, Vector3(0, -0.7, -0.05), Vector3(0.16, 0.1, 0.3), DARK)
		_legs.append(leg)
	_box(_visual, Vector3(0, 1.05, 0), Vector3(0.46, 0.62, 0.28), SHIRT)
	_box(_visual, Vector3(0, 0.93, -0.145), Vector3(0.38, 0.6, 0.02), APRON)
	_box(_visual, Vector3(0.1, 1.18, -0.16), Vector3(0.12, 0.05, 0.01), Color(1, 0.96, 0.87))
	for side: float in [-1.0, 1.0]:
		var arm := Node3D.new()
		arm.position = Vector3(side * 0.29, 1.3, 0)
		_visual.add_child(arm)
		_box(arm, Vector3(0, -0.22, 0), Vector3(0.12, 0.5, 0.14), SHIRT)
		_box(arm, Vector3(0, -0.52, 0), Vector3(0.11, 0.14, 0.12), SKIN)
		if side > 0.0:
			_arm_right = arm
	_phone = _box(_arm_right, Vector3(-0.06, -0.6, -0.06), Vector3(0.09, 0.02, 0.17), DARK)

	_head = Node3D.new()
	_head.name = "Head"
	_head.position = Vector3(0, 1.42, 0)
	_head.rotation_order = EULER_ORDER_YXZ
	_visual.add_child(_head)
	_box(_head, Vector3(0, 0.2, 0), Vector3(0.36, 0.38, 0.34), SKIN)
	# Il nasone e la visiera: si capisce da lontano dove guarda.
	_box(_head, Vector3(0, 0.15, -0.22), Vector3(0.09, 0.1, 0.14), Color(0.9, 0.6, 0.45))
	_box(_head, Vector3(0, 0.075, -0.185), Vector3(0.22, 0.05, 0.04), Color(0.35, 0.23, 0.13))
	_box(_head, Vector3(0, 0.41, 0.01), Vector3(0.39, 0.09, 0.37), CAP)
	_box(_head, Vector3(0, 0.38, -0.27), Vector3(0.34, 0.03, 0.22), CAP.darkened(0.2))
	for side: float in [-1.0, 1.0]:
		_box(_head, Vector3(side * 0.09, 0.25, -0.172), Vector3(0.11, 0.11, 0.02), Color.WHITE)
		_box(_head, Vector3(side * 0.085, 0.245, -0.185), Vector3(0.045, 0.06, 0.01), DARK)
		# Le sopracciglia: si aggrottano quando è arrabbiato.
		_brows.append(_box(_head, Vector3(side * 0.09, 0.33, -0.18), Vector3(0.13, 0.035, 0.02), DARK))

	cone = VisionCone.new()
	cone.name = "VisionCone"
	cone.position = Vector3(0, EYES_HEIGHT - _head.position.y, 0)
	_head.add_child(cone)

	_mark = _label(150, Vector3(0, 2.15, 0))
	_mark.name = "Mark"
	_mark.visible = false
	_bubble = _label(56, Vector3(0, 2.45, 0))
	_bubble.name = "Bubble"
	_bubble.visible = false

	_steps = AudioStreamPlayer3D.new()
	_steps.name = "Steps"
	_steps.stream = _footstep()
	_steps.max_distance = STEPS_HEARD_FROM
	_steps.unit_size = 3.0
	add_child(_steps)

	_body = AnimatableBody3D.new()
	_body.name = "Body"
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.25
	capsule.height = 1.8
	shape.shape = capsule
	shape.position.y = 0.9
	_body.add_child(shape)
	add_child(_body)


func _label(font_size: int, at: Vector3) -> Label3D:
	var label := Label3D.new()
	label.font_size = font_size
	label.outline_size = floori(font_size / 4.0)
	label.pixel_size = 0.003
	label.position = at
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(label)
	return label


static func _box(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	box.material = material
	mesh.mesh = box
	mesh.position = at
	parent.add_child(mesh)
	return mesh


## Il rumore di un passo: un tonfo breve e sordo, fatto qui finché non arrivano i suoni veri.
static func _footstep() -> AudioStreamWAV:
	if _step_sound != null:
		return _step_sound
	var rate := 22050
	var samples := int(rate * 0.08)
	var data := PackedByteArray()
	data.resize(samples * 2)
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var smooth := 0.0
	for i in samples:
		var t := float(i) / rate
		smooth = lerpf(smooth, rng.randf_range(-1.0, 1.0), 0.15)
		var thump := sin(TAU * 90.0 * t) * 0.6 + smooth * 0.8
		data.encode_s16(i * 2, int(clampf(thump * exp(-t * 45.0), -1.0, 1.0) * 26000.0))
	_step_sound = AudioStreamWAV.new()
	_step_sound.format = AudioStreamWAV.FORMAT_16_BITS
	_step_sound.mix_rate = rate
	_step_sound.data = data
	return _step_sound
