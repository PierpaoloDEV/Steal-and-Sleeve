class_name CharacterModel
extends Node3D
## L'aspetto di un personaggio (SPEC §12.6, guida di stile §2): il modello animato sullo
## scheletro condiviso, l'`AnimationTree` con le animazioni comuni e la faccia dipinta dallo
## shader della pelle. Chi lo usa (il commesso) dice cosa fa e che faccia ha; da qui non si
## decide niente. Come sono fatti scheletro, nomi delle animazioni ed export lo spiega
## `blender/README.md`.
## La testa la gira il codice: `Head` è il perno al collo, e `HeadTurn` copia la sua rotazione
## sull'osso della testa sopra l'animazione, così il cono visivo (figlio di `Head`) e la testa
## che si vede guardano dalla stessa parte.

## Cosa fa il corpo: un'animazione che va in loop finché non cambia.
enum Motion { IDLE, WALK, PHONE, WORK, GRAB }
## Le espressioni della guida di stile (§2.1).
enum Mood { CALM, SUSPICIOUS, ANGRY }

## Le animazioni in loop, una per `Motion`; i nomi sono quelli dell'export (README).
const MOTIONS: Array[StringName] = [&"idle", &"walk", &"phone", &"work", &"grab"]
## Le reazioni che partono una volta sopra quello che fa.
const SURPRISE := &"surprise"
const SHOUT := &"shout"
## Metri percorsi in un ciclo di `walk` alla velocità 1 (due passi).
const STRIDE := 1.5
## Secondi per passare da un'espressione all'altra.
const EXPRESSION_SECONDS := 0.15
## Ogni quanto sbatte le palpebre, e quanto dura.
const BLINK_EVERY := Vector2(3.0, 6.0)
const BLINK_SECONDS := 0.16
## Muovere lo scheletro costa: vicino e sullo schermo lo si fa a ogni fotogramma, da lontano ogni tanti
## secondi, e ancora meno quando è dietro la camera. Metri e secondi.
const NEAR := 10.0
const FAR_AWAY := 25.0
const FAR_STEP := 1.0 / 30.0
const FAR_AWAY_STEP := 1.0 / 15.0
const UNSEEN_STEP := 0.125
## I toni della pelle (guida di stile §2.1), scelti dal seed del personaggio.
const SKIN_TONES: Array[Color] = [
	Color("#f6d2b4"), Color("#f2c29b"), Color("#dba57c"),
	Color("#b97d55"), Color("#8d5a3b"), Color("#5e3a26"),
]

## Il colore di capelli, baffi e sopracciglia.
@export var hair := Color(0.537, 0.437, 0.382)

## L'espressione a cui va la faccia, e dove guardano le pupille (metri, x a sinistra).
var mood := Mood.CALM
var look := Vector2.ZERO
var motion := Motion.IDLE

## Le mesh con la pelle (una per corporatura) e quelle coi capelli.
var _faces: Array[GeometryInstance3D] = []
var _hairs: Array[GeometryInstance3D] = []
var _phone: Node3D
var _expression_now := 0.0
var _blink_in := 4.0
var _blink_left := 0.0
var _rng := RandomNumberGenerator.new()
var _tree: AnimationTree
var _skeleton: Skeleton3D
var _requested := -1
## Il tempo che lo scheletro non ha ancora vissuto.
var _owed := 0.0
var _shadow: MovingShadow


## I nodi della scena: ci sono già appena istanziata, anche prima di entrare nell'albero.
func _init_nodes() -> void:
	if _tree != null:
		return
	_tree = $AnimationTree
	_skeleton = find_children("*", "Skeleton3D", true, false).front()
	_faces = _with_material(self, "skin")
	_hairs = _with_material(self, "hair")
	_phone = find_child("Phone", true, false) as Node3D
	set_hair(hair)


func _ready() -> void:
	_init_nodes()
	_tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_tree.active = true
	if _skeleton != null:
		_skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	# Subito in posa, anche se è lontano.
	_owed = UNSEEN_STEP
	set_motion(motion)
	_blink_in = _rng.randf_range(BLINK_EVERY.x, BLINK_EVERY.y)
	_apply_face()
	# Chi posa per una foto, in un mondo suo, la sua ombra la tiene.
	if get_world_3d() == get_tree().root.find_world_3d():
		_shadow = MovingShadow.new(self)


## Mette il corpo a fare `p_motion`; `speed` (m/s) dà il passo quando cammina.
func set_motion(p_motion: Motion, speed := 1.0) -> void:
	_init_nodes()
	motion = p_motion
	if _requested != motion:
		_requested = motion
		_tree.set("parameters/motion/transition_request", String(MOTIONS[motion]))
	_tree.set("parameters/walk_speed/scale", maxf(speed, 0.3) / STRIDE)


## Fa partire una volta la reazione `name` (`SURPRISE` o `SHOUT`).
func react(name: StringName) -> void:
	_init_nodes()
	_tree.set("parameters/%s/request" % name, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)


## Se il telefono è in mano.
func show_phone(visible_now: bool) -> void:
	_init_nodes()
	if _phone != null:
		_phone.visible = visible_now


## Il tono della pelle: il seed del personaggio sceglie uno di `SKIN_TONES`.
func set_skin(color: Color) -> void:
	_init_nodes()
	for face in _faces:
		face.set_instance_shader_parameter(&"skin", color)


## Il colore dei capelli, e delle sopracciglia dipinte sulla faccia.
func set_hair(color: Color) -> void:
	_init_nodes()
	hair = color
	for part in _hairs + _faces:
		part.set_instance_shader_parameter(&"hair", color)


## L'espressione che ha adesso, da 0 (tranquillo) a 2 (arrabbiato): segue `mood`
## in `EXPRESSION_SECONDS`.
func expression_now() -> float:
	return _expression_now


func _process(delta: float) -> void:
	# Chi è nascosto (i tavoli vuoti, le feste) resta fermo.
	if not is_visible_in_tree():
		return
	_owed += delta
	if _owed >= step_for(get_viewport().get_camera_3d()):
		_tree.advance(_owed)
		if _skeleton != null:
			_skeleton.advance(_owed)
		_owed = 0.0
	_expression_now = move_toward(_expression_now, float(mood), delta / EXPRESSION_SECONDS)
	_blink_in -= delta
	if _blink_in <= 0.0:
		_blink_left = BLINK_SECONDS
		_blink_in = _rng.randf_range(BLINK_EVERY.x, BLINK_EVERY.y)
	_blink_left = maxf(0.0, _blink_left - delta)
	_apply_face()


## Ogni quanti secondi si muove lo scheletro visto da `viewer`; 0 a ogni fotogramma.
func step_for(viewer: Camera3D) -> float:
	if viewer == null:
		return 0.0
	var away := viewer.global_position.distance_to(global_position)
	if away <= NEAR:
		return 0.0
	if viewer.is_position_behind(global_position):
		return UNSEEN_STEP
	return FAR_STEP if away <= FAR_AWAY else FAR_AWAY_STEP


func _apply_face() -> void:
	var blink := 1.0 - absf(_blink_left / BLINK_SECONDS * 2.0 - 1.0) if _blink_left > 0.0 else 0.0
	for face in _faces:
		if not face.visible:
			continue
		face.set_instance_shader_parameter(&"expression", _expression_now)
		face.set_instance_shader_parameter(&"blink", blink)
		face.set_instance_shader_parameter(&"look", look)


## Le mesh sotto `node` che hanno il materiale `name` della libreria.
static func _with_material(node: Node, name: String) -> Array[GeometryInstance3D]:
	var out: Array[GeometryInstance3D] = []
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		var mesh := (node as MeshInstance3D).mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material is ShaderMaterial and material.resource_name == name:
				out.append(node)
				break
	for child in node.get_children():
		out.append_array(_with_material(child, name))
	return out
