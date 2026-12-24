class_name Guard
extends Clerk
## Il controllore (SPEC §4.4): punisce come un commesso, ma **guarda sempre**. Fa il suo giro tra
## gli incroci dei corridoi (`GuardRound`), vede più lontano e più stretto (50°, 8 m), dà meno
## grazia (0,3 s) e quando ti becca fischia. I commessi sospettosi lo avvisano, e lui viene a
## vedere. Si sente arrivare dal mazzo di chiavi.

const GUARD_SCENE := preload("res://scenes/npc/visual/guard_model.tscn")
const DIRECT_ANGLE := 50.0
const DIRECT_RANGE := 8.0
const GRACE_SECONDS := 0.3
## Le chiavi si sentono più lontano dei passi.
const KEYS_HEARD_FROM := 16.0
const WHISTLE_HEARD_FROM := 40.0

var tour: GuardRound

var _walk_yaw := 0.0
var _keys: AudioStreamPlayer3D
var _whistle: AudioStreamPlayer3D


## Mette il controllore nel negozio `shop`, sul giro di oggi `stops` (nel mondo).
func patrol_shop(shop: Shop, stops: PackedVector3Array) -> void:
	_shop = shop
	tour = GuardRound.new(stops)
	_settle(Transform3D(_first_look(), stops[0]), null)
	cone.direct_angle = DIRECT_ANGLE
	cone.direct_range = DIRECT_RANGE
	brain.grace_seconds = GRACE_SECONDS
	_keys = Audio.speaker(self, "Keys", &"guard_keys", KEYS_HEARD_FROM)
	_whistle = Audio.speaker(self, "Whistle", &"guard_whistle", WHISTLE_HEARD_FROM)
	stepped.connect(func() -> void:
		Audio.play(_keys)
		EventBus.sound_heard.emit("CAPTION_KEYS", _keys, KEYS_HEARD_FROM))
	brain.caught.connect(func() -> void: Audio.play(_whistle))


## Il giro di un'altra mattina: riparte dal suo inizio, senza sospetti.
func new_round(stops: PackedVector3Array) -> void:
	tour = GuardRound.new(stops)
	_hat().visible = true
	brain.reset()
	_path.clear()
	_path_goal = Vector3.INF
	global_position = stops[0]
	_post = stops[0]


## Dove ha il cappello, nel mondo.
func hat_place() -> Transform3D:
	return _hat().global_transform


## Una Granata risucchiatutto gli porta via il cappello (§3.8 B): lo restituisce, da far volare, e
## lui resta senza fino a domattina. Null se l'ha già perso.
func lose_hat() -> Node3D:
	var hat := _hat()
	if not hat.visible:
		return null
	var loose: Node3D = hat.duplicate()
	loose.transform = Transform3D.IDENTITY
	hat.visible = false
	return loose


func _hat() -> Node3D:
	return _visual.get_node("Model/armature/Skeleton3D/head/Hat")


## Un commesso si è insospettito ("Ehi, occhio a quello!"): devia il giro verso `point`.
func warn(point: Vector3) -> void:
	if escorting or brain.state != ClerkBrain.State.CALM:
		return
	tour.detour_to(point)
	_say(HM)


func _voice_tone() -> float:
	return Babble.GUARD


func _speaker_key() -> String:
	return "CAPTION_GUARD"


func _model_scene() -> PackedScene:
	return GUARD_SCENE


## I coni dei controllori si vedono solo con gli Occhiali di livello 3 (§9.1.3).
func _glasses_needed() -> int:
	return Perks.GLASSES_FOR_GUARDS


func _act_calm(delta: float, _player_at: Vector3, _inside: bool) -> bool:
	_target_down = 0.0
	if tour.step == GuardRound.Step.WALK:
		if _walk_to(tour.goal(), GuardRound.SPEED, delta):
			_walk_yaw = _target_yaw
			return true
		tour.arrived()
	tour.update(delta)
	_target_yaw = _walk_yaw + tour.turn
	return false


func _calm_motion() -> CharacterModel.Motion:
	return CharacterModel.Motion.IDLE


## All'inizio guarda verso il secondo incrocio.
func _first_look() -> Basis:
	var to := tour.stops[1 % tour.stops.size()] - tour.stops[0]
	_walk_yaw = _yaw_of(to) if Vector2(to.x, to.z).length() > 0.01 else 0.0
	return Basis(Vector3.UP, _walk_yaw)
