class_name Player
extends CharacterBody3D
## Il giocatore in prima persona (SPEC §10.1, §12.4): cammina, si guarda intorno, scatta,
## salta e si accovaccia, sempre dalle azioni dell'Input Map, mai da tasti scritti qui.
## Il raggio dalla camera trova l'`Interactable` mirato e la sua azione lo usa: premendola,
## o tenendola premuta finché la barra si riempie se l'oggetto ha `hold_seconds`.
## Gli `Interactable` nascosti dell'oggetto mirato (afferrare con F, §3.5 A) si usano col
## loro tasto senza prompt. Premendo F senza niente da afferrare, la bustina in mano torna
## sullo scaffale: si chiede al Run.

## Cambia l'oggetto mirato (null quando non miri niente).
signal focus_changed(interactable: Interactable)
## Cambia la barra dell'azione da tenere premuta, da 0 (vuota o nascosta) a 1.
signal hold_changed(fraction: float)

## Il gruppo in cui si trova il giocatore.
const GROUP := &"player"
## Chi riprende ciò che il giocatore posa con F (i negozi): `put_down(player)`.
const PUT_DOWN_GROUP := &"put_down"
const WALK_SPEED := 4.0
const SPRINT_SPEED := 7.0
## Accovacciati si va a metà della camminata (§10.1).
const CROUCH_SPEED_FACTOR := 0.5
## Piccolo: le Scarpe con le molle lo alzano un po' (§9.1.1, `Perks.jump_velocity`).
const JUMP_VELOCITY := Perks.BASE_JUMP
## Fin dove arriva la mano, in metri: oltre si ruba solo coi Guanti calamita (§9.1.4).
const REACH := 2.5
## Fin dove si lancia una Monetina, e quanto ci mette a cadere (§9.1).
const COIN_RANGE := 10.0
const COIN_FLIGHT := 0.45
const STAND_HEIGHT := 1.8
const CROUCH_HEIGHT := 1.0
const STAND_EYES := 1.6
const CROUCH_EYES := 0.85
## Quanto in fretta la camera scende e risale.
const EYES_SPEED := 8.0
## m/s²: si parte e ci si ferma quasi subito, ma senza scatti.
const ACCELERATION := 40.0
## L'oscillazione della testa camminando (§10.2): quanto si alza e si sposta la vista, in metri, e
## quanta strada fa un passo.
const BOB_HEIGHT := 0.018
const BOB_SWAY := 0.01
const BOB_STRIDE := 1.5
## Radianti per pixel di mouse.
@export var mouse_sensitivity := 0.0025

var is_crouching := false
var is_sprinting := false
## Mentre una scena lo muove (la cacciata, §4.2): niente passi, sguardo né interazioni.
var locked := false
## Sta scassinando una vetrinetta col Grimaldello (§9.1): chi lo vede lo vede rubare.
var picking := false
## Il mouse resta libero per un pannello che si usa camminando (il tablet, §9.0): niente
## sguardo, e un clic non lo ricattura.
var cursor_free := false
## Gli Occhiali speciali accesi (V, §9.1.3): si vedono i coni. Si accendono solo se li hai.
var glasses_on := false
var focused: Interactable = null
var hold := HoldProgress.new()
## La E che ha chiuso un pannello è ancora giù: finché non la lasci non usa quello che miri (#268).
var _wait_release := false
## Le azioni da tenere premute che le opzioni fanno "premi una volta" (§10.2).
var _steal_once := PressOnce.new("once_steal")
var _sprint_once := PressOnce.new("once_sprint")
var _crouch_once := PressOnce.new("once_crouch")
## Quanta strada ha fatto l'oscillazione della testa, e quanto si vede adesso (0 fermo, 1 pieno).
var _bob_phase := 0.0
var _bob_weight := 0.0
var _hidden: Array[Interactable] = []
var _hold_shown := 0.0
var _prompt_shown := ""

var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")

## Tra un passo di fisica e l'altro la vista scorre, non scatta (#247).
@onready var _smooth := SmoothMotion.of($Head/Camera)
@onready var _collision: CollisionShape3D = $Collision
@onready var _head: Node3D = $Head
@onready var _ray: RayCast3D = $Head/Camera/InteractRay
## L'Aspiratore a spalla (§3.8 A): si usa col tasto destro, se ce l'hai.
@onready var vacuum: Vacuum = $Head/Camera/Vacuum
## La mira della Granata risucchiatutto (§3.8 B).
@onready var grenade_aim: GrenadeAim = $GrenadeAim


func _ready() -> void:
	# I commessi lo trovano così, per guardarlo.
	add_to_group(GROUP)
	_ray.add_exception(self)
	focus_changed.connect($Hud/InteractionPrompt.show_for)
	hold_changed.connect($Hud/InteractionPrompt.show_progress)
	# Ogni giocatore ha la sua capsula: accovacciarsi la cambia.
	_collision.shape = _collision.shape.duplicate()
	_set_body_height(STAND_HEIGHT)
	Settings.changed.connect(_on_setting_changed)
	_on_setting_changed("fov")
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _unhandled_input(event: InputEvent) -> void:
	_scroll_bundle(event)
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not locked:
		look(event.screen_relative)
	elif event is InputEventMouseButton and event.pressed and not locked and not cursor_free:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## La rotella scorre il mazzetto in mano (§7.4). Si conta ogni scatto, anche più d'uno nello stesso
## fotogramma. Con un pannello aperto o costruendo la rotella non è sua.
func _scroll_bundle(event: InputEvent) -> void:
	if locked or cursor_free or Game.run == null or Game.run.building:
		return
	if event.is_action_pressed("bundle_next", true):
		Game.run.bundle_in_order().scroll(1)
	elif event.is_action_pressed("bundle_previous", true):
		Game.run.bundle_in_order().scroll(-1)


## Gira il corpo a destra/sinistra e la testa su/giù di uno spostamento del mouse in pixel,
## con la sensibilità e l'asse Y delle impostazioni (§10.2).
func look(relative: Vector2) -> void:
	var speed := Settings.mouse_radians_per_pixel(mouse_sensitivity)
	var vertical := -relative.y if Settings.get_value("invert_y") else relative.y
	rotate_y(-relative.x * speed)
	_head.rotation.x = clampf(_head.rotation.x - vertical * speed, -PI / 2 + 0.05, PI / 2 - 0.05)


func _on_setting_changed(key: String) -> void:
	if key == "fov":
		($Head/Camera as Camera3D).fov = Settings.get_value("fov")


## Dove sono gli occhi adesso: i coni dei commessi cercano la testa (§4.1), più bassa
## da accovacciati.
func eyes() -> Vector3:
	return _head.global_position


## Dove guarda, nel mondo.
func look_direction() -> Vector3:
	return -_head.global_basis.z


## La camera della prima persona.
func camera() -> Camera3D:
	return $Head/Camera


## Se sta rubando: la barra del furto sulla bustina mirata si sta riempiendo, o sta aspirando.
func is_stealing() -> bool:
	return picking or vacuum.is_on() or focused != null and focused.is_theft and hold.fraction(focused.hold_seconds) > 0.0


## Se sta guardando una bustina senza rubarla, come un cliente (il Curioso si calma, §4.4).
func is_browsing() -> bool:
	return focused != null and focused.is_theft and not is_stealing()


## La bustina gli scappa di mano (flagrante, §4.2): la barra si svuota, l'Aspiratore si spegne e
## per rubare ancora il tasto va mollato e ripremuto.
func cancel_steal() -> void:
	vacuum.cancel()
	_steal_once.stop()
	hold.retarget(true)
	_show_hold(0.0)


## La velocità a terra in questo istante, in m/s: le Scarpe la alzano (§9.1.1), un box in mano la
## abbassa (§3.6).
func current_speed() -> float:
	var shoes := Perks.speed_factor(Game.run) * Perks.load_factor(Game.run)
	if is_crouching:
		return WALK_SPEED * CROUCH_SPEED_FACTOR * shoes
	return (SPRINT_SPEED if is_sprinting else WALK_SPEED) * shoes


## Accende o spegne gli Occhiali speciali (§9.1.3); spenti se non li hai. Restituisce se sono
## accesi.
func toggle_glasses() -> bool:
	glasses_on = not glasses_on and Perks.glasses(Game.run) > 0
	return glasses_on


## Lancia una Monetina dove guardi (§9.1), se ne hai una: vola per un attimo e, cadendo, fa
## rumore lì. Restituisce dove cadrà; `Vector3.INF` se non l'hai lanciata.
func throw_coin() -> Vector3:
	if locked or Game.run == null or not Game.run.throw_coin():
		return Vector3.INF
	var from := eyes()
	var look: Vector3 = -(_head.get_node("Camera") as Node3D).global_basis.z
	var to := from + look * COIN_RANGE
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	var landing: Vector3 = hit.position if not hit.is_empty() else to
	var coin := MeshInstance3D.new()
	coin.name = "Coin"
	var disc := CylinderMesh.new()
	disc.top_radius = 0.02
	disc.bottom_radius = 0.02
	disc.height = 0.004
	coin.mesh = disc
	coin.top_level = true
	add_child(coin)
	coin.global_position = from + look * 0.3
	var tween := create_tween()
	tween.tween_property(coin, "global_position", landing, COIN_FLIGHT) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_callback(func() -> void:
		EventBus.coin_landed.emit(landing)
		coin.queue_free())
	return landing


## Passa i comandi a una scena: niente passi, sguardo né interazioni, e niente mirato.
func lock() -> void:
	locked = true
	velocity = Vector3.ZERO
	is_sprinting = false
	_sprint_once.stop()
	_bob_weight = 0.0
	_smooth.settle()
	camera().position = Vector3.ZERO
	cancel_steal()
	grenade_aim.cancel()
	_hidden.clear()
	if focused != null:
		focused = null
		_prompt_shown = ""
		focus_changed.emit(null)


## Ridà i comandi al giocatore.
func unlock() -> void:
	locked = false
	picking = false
	hold.retarget(true)
	_wait_release = Input.is_action_pressed("interact")


## Gira corpo e testa verso `point` (nel mondo); con `weight` sotto 1 solo un pezzo di strada.
func face(point: Vector3, weight := 1.0) -> void:
	var to := point - eyes()
	var flat := Vector2(to.x, to.z).length()
	if flat < 1e-3:
		return
	rotation.y = lerp_angle(rotation.y, atan2(-to.x, -to.z), weight)
	_head.rotation.x = lerpf(_head.rotation.x, clampf(atan2(to.y, flat), -1.2, 1.2), weight)


## Giù a terra, seduto sul marciapiede (la cacciata lampo, §4.2): resta accovacciato finché
## non torna ad alzarsi da solo.
func sit() -> void:
	is_crouching = true
	_crouch_once.stop()
	_set_body_height(CROUCH_HEIGHT)
	_head.position.y = CROUCH_EYES


func _physics_process(delta: float) -> void:
	if locked:
		return
	_update_crouch(delta)

	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var sprint_on := _sprint_once.read(&"sprint")
	is_sprinting = sprint_on and not is_crouching and input != Vector2.ZERO
	if not is_sprinting:
		# "Premi una volta": fermandosi si torna al passo.
		_sprint_once.stop()

	if not is_on_floor():
		velocity.y -= _gravity * delta
	elif Input.is_action_just_pressed("jump") and not is_crouching:
		velocity.y = Perks.jump_velocity(Game.run)
	if Input.is_action_just_pressed("glasses"):
		toggle_glasses()
	if Input.is_action_just_pressed("coin"):
		throw_coin()

	var direction := (transform.basis * Vector3(input.x, 0.0, input.y)).normalized()
	var target := direction * current_speed()
	velocity.x = move_toward(velocity.x, target.x, ACCELERATION * delta)
	velocity.z = move_toward(velocity.z, target.z, ACCELERATION * delta)
	move_and_slide()
	_update_bob(delta)
	grenade_aim.update()

	_update_focus()
	vacuum.update(delta, self)
	_update_use(delta)


## La testa dondola un po' coi passi, se le opzioni non la tengono ferma. Si muove solo la camera:
## gli occhi che cercano i commessi restano dove sono.
func _update_bob(delta: float) -> void:
	var speed := Vector2(velocity.x, velocity.z).length()
	var walking: bool = speed > 0.5 and is_on_floor() and Settings.get_value("head_bob")
	_bob_weight = move_toward(_bob_weight, 1.0 if walking else 0.0, delta * 5.0)
	if walking:
		_bob_phase = fmod(_bob_phase + speed * delta / BOB_STRIDE * PI, TAU)
	camera().position = Vector3(sin(_bob_phase) * BOB_SWAY, -absf(sin(_bob_phase)) * BOB_HEIGHT, 0.0) \
			* _bob_weight


func _update_crouch(delta: float) -> void:
	if _crouch_once.read(&"crouch"):
		if not is_crouching:
			is_crouching = true
			_set_body_height(CROUCH_HEIGHT)
	elif is_crouching and _can_stand_up():
		is_crouching = false
		_set_body_height(STAND_HEIGHT)
	var eyes_height := CROUCH_EYES if is_crouching else STAND_EYES
	_head.position.y = move_toward(_head.position.y, eyes_height, EYES_SPEED * delta)


## Sotto un ripiano basso si resta giù anche lasciando il tasto.
func _can_stand_up() -> bool:
	return not test_move(global_transform, Vector3.UP * (STAND_HEIGHT - CROUCH_HEIGHT))


func _set_body_height(height: float) -> void:
	var capsule := _collision.shape as CapsuleShape3D
	capsule.height = height
	_collision.position.y = height / 2.0


## Il raggio arriva fin dove arriva la mano, o più in là coi Guanti calamita (§9.1.4): oltre la
## mano si mira solo una bustina da rubare, una alla volta, e niente altro.
func _update_focus() -> void:
	var magnet := Perks.magnet_range(Game.run)
	_ray.target_position = Vector3(0, 0, -maxf(REACH, magnet))
	_ray.force_raycast_update()
	var collider: Object = _ray.get_collider() if _ray.is_colliding() else null
	var far := collider != null and _ray.get_collision_point().distance_to(_ray.global_position) > REACH
	var hit := Interactable.find_on(collider)
	if far and hit != null and (not hit.is_theft or hit.by_hand):
		hit = null
	_hidden.clear()
	for interactable in Interactable.all_on(collider):
		if not interactable.show_prompt and not far:
			_hidden.append(interactable)
	var prompt := hit.prompt_text() if hit != null else ""
	if hit != focused:
		var left: Interactable = focused if _hold_shown > 0.0 and is_instance_valid(focused) else null
		focused = hit
		_prompt_shown = prompt
		_steal_once.stop()
		hold.retarget(Input.is_action_pressed(_use_action()) and not _steal_once.enabled())
		focus_changed.emit(focused)
		if is_instance_valid(left) and left.enabled:
			_show_hold(0.0)
			left.given_up.emit(self)
	elif prompt != _prompt_shown:
		# Stesso oggetto, verbo cambiato (il prezzo, i soldi che hai): si riscrive il foglietto.
		# Se invece l'oggetto è stato tolto mentre lo miravi, qui diventa null e il foglietto sparisce.
		focused = hit
		_prompt_shown = prompt
		focus_changed.emit(focused)


## L'azione che usa l'oggetto mirato; senza un oggetto, quella d'interazione.
func _use_action() -> StringName:
	return StringName(focused.input_action) if focused != null else &"interact"


func _update_use(delta: float) -> void:
	# Vale ancora per questo passo: un tocco breve risulta appena premuto anche se E è già su.
	var spent := _wait_release
	_wait_release = _wait_release and Input.is_action_pressed("interact")
	_update_hidden_use()
	var action := _use_action()
	# Con l'Aspiratore acceso le mani sono occupate: niente barra.
	var held := Input.is_action_pressed(action) and not vacuum.is_on()
	if focused == null or focused.hold_seconds <= 0.0:
		_steal_once.stop()
		# Mollare conta anche senza mirare una barra: la prossima riparte da capo.
		if not held:
			hold.release()
		_show_hold(0.0)
		if focused != null and Input.is_action_just_pressed(action) \
				and not (spent and action == &"interact"):
			focused.interact(self)
		return
	# Con "premi una volta" una pressione comincia e un'altra ferma: mentre un commesso fa "Ah!" è
	# così che si sfrutta la grazia (§4.1).
	held = _steal_once.read(action)
	if vacuum.is_on():
		_steal_once.stop()
		held = false
	var started := _hold_shown > 0.0
	var done := hold.update(delta, held, focused.hold_seconds)
	_show_hold(hold.fraction(focused.hold_seconds))
	if done:
		_steal_once.stop()
		focused.interact(self)
	elif started and not held:
		focused.given_up.emit(self)


## Le azioni senza prompt si usano premendo il loro tasto. F a vuoto rimette giù la bustina
## in mano, o la chiave e il box nel loro negozio: con una bustina in mano non se ne afferrano altre, quindi F non fa le due cose.
func _update_hidden_use() -> void:
	for target in _hidden:
		if target.hold_seconds <= 0.0 and Input.is_action_just_pressed(target.input_action):
			target.interact(self)
			return
	if Input.is_action_just_pressed("grab") and Game.run != null:
		if not Game.run.put_back_held():
			get_tree().call_group(PUT_DOWN_GROUP, &"put_down", self)


func _show_hold(fraction: float) -> void:
	if fraction != _hold_shown:
		_hold_shown = fraction
		hold_changed.emit(fraction)
