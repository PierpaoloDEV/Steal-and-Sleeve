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
## Durante l'allarme ti corre incontro (§4.4): un po' più di te in ciabatte.
const CHASE_SPEED := 5.5
## Così vicino, durante l'allarme, ti ha preso.
const CHASE_REACH := 0.9
## Oltre questo dislivello siete su due piani diversi: non ti può controllare né prendere.
const SAME_FLOOR := 1.5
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
## Fin dove si sentono le voci, in metri.
const VOICE_HEARD_FROM := 14.0
const HM := "Mh?"
const HEY := "EHI!"
## La cacciata lampo (§4.2).
const OUT := "FUORI!"
## Il Girovago che torna indietro perché si è dimenticato qualcosa.
const OOPS := "Oh!"
## Lo Scontrino falso l'ha convinto: niente richiamo (§9.1).
const SORRY := "Ah… ok."
## Gli scaffali vuoti dopo una Granata risucchiatutto (§3.8 B).
const HUH := "Eh?!"
## Una Monetina che cade (§9.1): si gira verso il rumore per tanto, e la sente fin da tanto.
const NOISE_SECONDS := 3.0
const NOISE_HEARD_FROM := 12.0

## L'aspetto (SPEC §12.6): un `CharacterModel` a cui si dice cosa fa il corpo e che faccia ha;
## la testa (`Head`, perno al collo) la gira da qui. Occhi, mano e i posti dell'icona e della
## battuta sono `Marker3D` della scena.
const MODEL_SCENE := preload("res://scenes/npc/visual/clerk_model.tscn")
## Sotto questo `look_down`, fermo al bancone e senza telefono, sta lavorando alla cassa.
const WORK_DOWN := 0.7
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
## C'è un allarme e tocca a lui: ti corre incontro finché non ti prende o esci (§4.4).
var chasing := false
## Il cono disegnato a terra, che si vede solo con gli Occhiali speciali (§9.1.3).
var cone_view: ConeView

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
var _noise_left := 0.0
var _noise_at := Vector3.ZERO
## Di sasso dopo una granata, prima di inseguirti: quanto manca, e dove guarda.
var _stunned_left := 0.0
var _stunned_at := Vector3.ZERO

var _visual: CharacterModel
var _head: Node3D
var _hand: Node3D
var _last_position := Vector3.INF
var _mark: Label3D
var _bubble: Label3D
var _body: AnimatableBody3D
var _steps: AudioStreamPlayer3D
var _last_step := 0
static var _step_sound: AudioStreamWAV


## Mette il commesso del carattere `p_kind` al suo posto `post` (a terra, guardando verso -Z
## della trasformazione) nel negozio `shop`, che gli dà la strada e dice se sei dentro.
## Il Girovago parte dalla sosta `patrol_start` del giro del piano `level`, non dal posto.
func setup(shop: Shop, post: Transform3D, p_kind := ShopData.ClerkKind.DISTRACTED,
		rng: RandomNumberGenerator = null, patrol_start := 0, level := 0) -> void:
	_shop = shop
	kind = p_kind
	var world := shop.global_transform * post
	match kind:
		ShopData.ClerkKind.DISTRACTED:
			routine = DistractedRoutine.new(rng)
		ShopData.ClerkKind.CURIOUS:
			routine = CuriousRoutine.new(rng)
			curious = CuriousEye.new()
		ShopData.ClerkKind.WANDERER:
			patrol = WandererPatrol.new(shop.patrol_stops(level), patrol_start, rng)
			patrol.turned_back.connect(_say.bind(OOPS))
			world = patrol.stops[patrol.target]
	_settle(world, rng)


## Si mette in `world`, che è il suo posto, e prende forma. Muoversi nel mondo vuol dire che posto
## e angoli sono globali.
func _settle(world: Transform3D, rng: RandomNumberGenerator) -> void:
	top_level = true
	_post = world.origin
	_post_yaw = world.basis.get_euler().y
	head_yaw = _post_yaw
	body_yaw = _post_yaw
	_target_yaw = _post_yaw
	look_down = routine.look_down if routine != null else 0.0
	_target_down = look_down
	_build()
	# Il tono della pelle viene dal seed e dal posto, senza consumare numeri del generatore.
	var tones := CharacterModel.SKIN_TONES
	_visual.set_skin(tones[absi(hash([rng.seed if rng != null else 0, _post])) % tones.size()])
	if _visual is ClerkModel:
		# Negozi vicini hanno persone diverse, e anche i colleghi dello stesso negozio.
		(_visual as ClerkModel).set_person(hash(_shop.run.game_seed) % ClerkModel.LOOKS.size() + _shop.index
				+ _shop.clerks.size() * 7)
	global_position = _post
	brain.gasped.connect(_visual.react.bind(CharacterModel.SURPRISE))
	brain.gasped.connect(_say.bind(GASP))
	brain.became_suspicious.connect(_say.bind(HM))
	brain.caught.connect(_on_caught)
	_animate(0.0)


## Se è al suo posto dietro il bancone.
func is_at_post() -> bool:
	var d := global_position - _post
	d.y = 0.0
	return d.length() <= POST_TOLERANCE


## Dove ha la mano che riprende la bustina: il segnaposto `Hand`, che gira col corpo.
func hand_position() -> Vector3:
	return global_position + Basis(Vector3.UP, body_yaw) * _hand.position


## La battuta che si legge sopra la testa adesso; vuota se non parla.
func bubble_text() -> String:
	return _bubble.text if _bubble.visible else ""


## L'icona sopra la testa adesso: "?" sospettoso, "??" indaga, "!" flagrante; vuota se è tranquillo.
func mark_text() -> String:
	return _mark.text if _mark.visible else ""


## Un rumore in `point` (una Monetina che cade, §9.1): se è abbastanza vicino e il commesso è
## tranquillo o solo sospettoso, si gira a guardare lì per `NOISE_SECONDS`. True se l'ha sentito.
## `heard_from` è fin dove si sente, in metri: i colpetti del Grimaldello meno della Monetina.
func hear_noise(point: Vector3, heard_from := NOISE_HEARD_FROM) -> bool:
	if escorting or chasing or _flat_distance(point) > heard_from \
			or not _shop.same_floor(point, global_position):
		return false
	if brain.state != ClerkBrain.State.CALM and brain.state != ClerkBrain.State.SUSPICIOUS:
		return false
	_noise_left = NOISE_SECONDS
	_noise_at = point
	return true


## Se sta guardando verso un rumore.
func is_distracted_by_noise() -> bool:
	return _noise_left > 0.0


## Se ti vede adesso nel cono diretto, anche se non stai rubando: chi ti vede lanciare una granata
## se ne accorge sempre (§3.8 B).
func sees(player: Player) -> bool:
	return sees_at(player, player.eyes())


## Come `sees`, ma con la tua testa in `eyes` (nel mondo).
func sees_at(player: Player, eyes: Vector3) -> bool:
	if escorting or process_mode == Node.PROCESS_MODE_DISABLED:
		return false
	cone.reach = lerpf(1.0, LOOK_DOWN_REACH, look_down)
	var exclude: Array[RID] = [player.get_rid(), _body.get_rid()]
	return cone.zone_of(eyes, exclude) == VisionCone.Zone.DIRECT


## Ha sentito la Granata risucchiatutto (§3.8 B): resta di sasso `seconds` guardando `point`, poi ti
## corre incontro come per un allarme.
func startle(point: Vector3, seconds: float) -> void:
	brain.reset()
	start_chase()
	_stunned_left = seconds
	_stunned_at = point
	_say(GASP)
	_visual.react(CharacterModel.SURPRISE)


## Se è ancora di sasso per la granata.
func is_stunned() -> bool:
	return _stunned_left > 0.0


## Trova gli scaffali vuoti (§3.8 B): resta a bocca aperta a guardare `point` per `seconds`. Non se
## ha di meglio da fare: controllarti, o inseguirti.
func gape(point: Vector3, seconds: float) -> void:
	if escorting or chasing or (brain.state != ClerkBrain.State.CALM \
			and brain.state != ClerkBrain.State.SUSPICIOUS):
		return
	_noise_left = seconds
	_noise_at = point
	_say(HUH)
	_visual.react(CharacterModel.SURPRISE)


## Lo Scontrino falso l'ha convinto: si scusa invece di dare il richiamo.
func apologize() -> void:
	_say(SORRY)


## Nasconde il cono degli Occhiali: il commesso smette di ragionare (negozio lontano).
func hide_cone() -> void:
	cone_view.visible = false


## L'allarme (§4.4): lascia il suo posto e ti corre incontro.
func start_chase() -> void:
	chasing = true
	_noise_left = 0.0
	_path.clear()
	_path_goal = Vector3.INF
	_visual.react(CharacterModel.SHOUT)


## L'allarme è finito: torna a quello che faceva.
func stop_chase() -> void:
	chasing = false
	_stunned_left = 0.0
	_path.clear()
	_path_goal = Vector3.INF


## La cacciata (§4.2): da qui la muove la scena, che lo porta dove serve. Il commesso non
## guarda più coi coni e lascia le sue abitudini.
func begin_escort() -> void:
	escorting = true
	chasing = false
	_stunned_left = 0.0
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
	_visual.react(CharacterModel.SHOUT)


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
		cone_view.visible = false
		return
	if _player == null or not is_instance_valid(_player):
		_player = get_tree().get_first_node_in_group(Player.GROUP) as Player
	_noise_left = maxf(0.0, _noise_left - delta)
	var run := _shop.run
	# L'Aspiratore è rumoroso: chi ti ha in periferia si insospettisce più in fretta (§3.8 A).
	brain.periphery_rise = Perks.periphery_rise(run) \
			* (_player.vacuum.noise() if _player != null else 1.0)
	brain.fall_rate = Perks.suspicion_fall(run)
	brain.rise_rate = Perks.suspicion_rise(run)
	cone.stretch = Perks.cone_range(run)
	var inside := _player != null and _shop.contains(_player.global_position)
	if chasing:
		if _stunned_left > 0.0:
			_look_at(_stunned_at)
			_stunned_left -= delta
			if _stunned_left <= 0.0:
				_visual.react(CharacterModel.SHOUT)
		elif inside:
			_chase(delta, _player.global_position)
		_turn(delta)
		_animate(delta)
		_draw_cone(run)
		return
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
		stealing = _shop.sees_theft(_player)
		close = _near(player_at, WATCH_DISTANCE)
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
	_draw_cone(run)


## Il cono a terra si vede con gli Occhiali accesi (§9.1.3): il diretto dal livello 1, la
## periferia dal 2; i controllori solo dal 3 (`_glasses_needed`).
func _draw_cone(run: Run) -> void:
	var level := Perks.glasses(run)
	var shown := level >= _glasses_needed() and _player != null and _player.glasses_on
	cone_view.visible = shown
	if shown:
		var exclude: Array[RID] = [_player.get_rid(), _body.get_rid()]
		cone_view.redraw(cone, global_position.y, level >= 2, exclude)


## Da che livello di Occhiali si vede il suo cono.
func _glasses_needed() -> int:
	return 1


## Un passo di corsa verso di te. Se sei fermo in una schermata (il bancone) ti aspetta lì accanto:
## prenderti a metà di una scena la romperebbe.
func _chase(delta: float, player_at: Vector3) -> void:
	if not _near(player_at, CHASE_REACH):
		_walk_to(player_at, CHASE_SPEED, delta)
		return
	_path.clear()
	_path_goal = Vector3.INF
	_look_at(player_at)
	if not _player.locked or _player.picking:
		brain.catch_now()


func _act(delta: float, sight: VisionCone.Zone, player_at: Vector3, inside: bool) -> void:
	var walking := false
	if _noise_left > 0.0 and (brain.state == ClerkBrain.State.CALM \
			or brain.state == ClerkBrain.State.SUSPICIOUS):
		# La Monetina (§9.1): si ferma e guarda dove è caduta.
		_look_at(_noise_at)
		_path.clear()
		_path_goal = Vector3.INF
		return
	match brain.state:
		ClerkBrain.State.CALM:
			walking = _act_calm(delta, player_at, inside)
			if brain.glare > 0.0 and sight != VisionCone.Zone.NONE:
				_look_at(player_at)
		ClerkBrain.State.SUSPICIOUS:
			_look_at(brain.last_seen)
		ClerkBrain.State.INVESTIGATING:
			if not brain.is_watching() or not _near(player_at, WATCH_DISTANCE + 0.5):
				walking = _walk_to(player_at, INVESTIGATE_SPEED, delta)
			if sight != VisionCone.Zone.NONE or brain.is_watching():
				_look_at(player_at)
		ClerkBrain.State.CAUGHT:
			_look_at(player_at)
	if not walking:
		_path.clear()
		_path_goal = Vector3.INF


## Da tranquillo segue il suo carattere (§4.4). True finché cammina.
func _act_calm(delta: float, player_at: Vector3, inside: bool) -> bool:
	if patrol != null:
		return _patrol(delta)
	if is_at_post():
		routine.update(delta)
		_target_yaw = _post_yaw + routine.turn
		_target_down = routine.look_down
		if routine.watches_player and inside:
			_look_at(player_at)
		return false
	if _walk_to(_post, RETURN_SPEED, delta):
		return true
	routine.restart()
	return false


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
		# Anche in altezza: sulle scale del Megastore sale e scende.
		var to := _path[0] - global_position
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
	if brain.state == ClerkBrain.State.CAUGHT or _collar or chasing:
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
	# L'"Ah!" della grazia serve a giocare: sta tra i suoni, non tra le voci (§10.2).
	if interjection == GASP:
		EventBus.sound_heard.emit("CAPTION_GASP", self, VOICE_HEARD_FROM)
	else:
		EventBus.voice_heard.emit(_speaker_key(), interjection, self, VOICE_HEARD_FROM)


## Chi parla, nei sottotitoli.
func _speaker_key() -> String:
	return "CAPTION_CLERK"


func _on_caught() -> void:
	_say(HEY)
	_visual.react(CharacterModel.SHOUT)
	caught.emit(self)


func _flat_distance(point: Vector3) -> float:
	var d := point - global_position
	d.y = 0.0
	return d.length()


## Se `point` è entro `distance` metri, sullo stesso piano.
func _near(point: Vector3, distance: float) -> bool:
	return absf(point.y - global_position.y) < SAME_FLOOR and _flat_distance(point) <= distance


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
		EventBus.sound_heard.emit("CAPTION_STEPS", _steps, STEPS_HEARD_FROM)
		stepped.emit()
	_last_step = foot
	var speed := 0.0
	if delta > 0.0 and _last_position.is_finite():
		speed = Vector2(global_position.x - _last_position.x, global_position.z - _last_position.z).length() / delta
	_last_position = global_position
	_visual.set_motion(_motion(moving), speed)
	_visual.show_phone(_visual.motion == CharacterModel.Motion.PHONE)
	_visual.mood = _mood()
	# Gli occhi anticipano la testa: guardano già dove si sta girando, e in basso col telefono.
	_visual.look = Vector2(clampf(angle_difference(head_yaw, _target_yaw) * 0.015, -0.012, 0.012),
			-0.01 * look_down)

	var alarmed := brain.is_alarmed() or chasing
	_mark.visible = alarmed or brain.state == ClerkBrain.State.SUSPICIOUS \
			or brain.state == ClerkBrain.State.INVESTIGATING
	# Sospettoso e Indaga non si distinguono solo dal giallo e dall'arancione (§10.2).
	_mark.text = "!" if alarmed else ("??" if brain.state == ClerkBrain.State.INVESTIGATING else "?")
	if alarmed:
		_mark.modulate = MARK_ALARMED
	elif brain.state == ClerkBrain.State.SUSPICIOUS:
		_mark.modulate = MARK_SUSPICIOUS
	else:
		_mark.modulate = MARK_INVESTIGATING
	_bubble_left -= delta
	if _bubble_left <= 0.0:
		_bubble.visible = false


## Cosa fa il corpo (§4): cammina, tiene per il colletto nella cacciata, al bancone sta al
## telefono o lavora alla cassa, il Girovago sistema lo scaffale; altrimenti è fermo.
func _motion(moving: bool) -> CharacterModel.Motion:
	if escorting:
		if _collar:
			return CharacterModel.Motion.GRAB
		return CharacterModel.Motion.WALK if moving else CharacterModel.Motion.IDLE
	if moving:
		return CharacterModel.Motion.WALK
	if brain.state != ClerkBrain.State.CALM:
		return CharacterModel.Motion.IDLE
	return _calm_motion()


## Cosa fa il corpo da fermo e tranquillo.
func _calm_motion() -> CharacterModel.Motion:
	if patrol != null:
		if patrol.step == WandererPatrol.Step.TIDY:
			return CharacterModel.Motion.WORK
	elif is_at_post():
		if routine.on_phone():
			return CharacterModel.Motion.PHONE
		if routine.look_down >= WORK_DOWN:
			return CharacterModel.Motion.WORK
	return CharacterModel.Motion.IDLE


## La faccia (guida di stile §2.1): arrabbiato nel flagrante e nella cacciata, sospettoso
## mentre il sospetto sale o indaga (e il Curioso che ti squadra), altrimenti tranquillo.
func _mood() -> CharacterModel.Mood:
	if brain.is_alarmed() or escorting or chasing:
		return CharacterModel.Mood.ANGRY
	if brain.state == ClerkBrain.State.SUSPICIOUS or brain.state == ClerkBrain.State.INVESTIGATING \
			or brain.glare > 0.0:
		return CharacterModel.Mood.SUSPICIOUS
	return CharacterModel.Mood.CALM


func _model_scene() -> PackedScene:
	return MODEL_SCENE


## Il corpo che ferma il giocatore e la vista degli altri commessi.
func body_rid() -> RID:
	return _body.get_rid()


func _build() -> void:
	_visual = _model_scene().instantiate()
	_visual.name = "Visual"
	add_child(_visual)
	_head = _visual.get_node("Head")
	_hand = _visual.get_node("Hand")

	# Il cono visivo parte dagli occhi e segue la testa.
	cone = VisionCone.new()
	cone.name = "VisionCone"
	cone.position = (_head.get_node("Eyes") as Node3D).position
	_head.add_child(cone)
	cone_view = ConeView.new()
	cone_view.name = "ConeView"
	add_child(cone_view)

	_mark = _label(150, (_visual.get_node("MarkSpot") as Node3D).position)
	_mark.name = "Mark"
	_mark.visible = false
	_bubble = _label(56, (_visual.get_node("BubbleSpot") as Node3D).position)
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
	# Lo muove il commesso, non la fisica: con `sync_to_physics` resterebbe fermo dove è nato.
	_body.sync_to_physics = false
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
