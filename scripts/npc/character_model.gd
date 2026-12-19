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
## I toni della pelle (guida di stile §2.1), scelti dal seed del personaggio.
const SKIN_TONES: Array[Color] = [
	Color("#f6d2b4"), Color("#f2c29b"), Color("#dba57c"),
	Color("#b97d55"), Color("#8d5a3b"), Color("#5e3a26"),
]

## L'espressione a cui va la faccia, e dove guardano le pupille (metri, x a sinistra).
var mood := Mood.CALM
var look := Vector2.ZERO
var motion := Motion.IDLE

var _face: GeometryInstance3D
var _phone: Node3D
var _expression_now := 0.0
var _blink_in := 4.0
var _blink_left := 0.0
var _rng := RandomNumberGenerator.new()
var _tree: AnimationTree
var _requested := -1


## I nodi della scena: ci sono già appena istanziata, anche prima di entrare nell'albero.
func _init_nodes() -> void:
	if _tree != null:
		return
	_tree = $AnimationTree
	_face = _find_skin(self)
	_phone = find_child("Phone", true, false) as Node3D


func _ready() -> void:
	_init_nodes()
	_tree.active = true
	set_motion(motion)
	_blink_in = _rng.randf_range(BLINK_EVERY.x, BLINK_EVERY.y)
	_apply_face()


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
	if _face != null:
		_face.set_instance_shader_parameter(&"skin", color)


## L'espressione che ha adesso, da 0 (tranquillo) a 2 (arrabbiato): segue `mood`
## in `EXPRESSION_SECONDS`.
func expression_now() -> float:
	return _expression_now


func _process(delta: float) -> void:
	_expression_now = move_toward(_expression_now, float(mood), delta / EXPRESSION_SECONDS)
	_blink_in -= delta
	if _blink_in <= 0.0:
		_blink_left = BLINK_SECONDS
		_blink_in = _rng.randf_range(BLINK_EVERY.x, BLINK_EVERY.y)
	_blink_left = maxf(0.0, _blink_left - delta)
	_apply_face()


func _apply_face() -> void:
	if _face == null:
		return
	var blink := 1.0 - absf(_blink_left / BLINK_SECONDS * 2.0 - 1.0) if _blink_left > 0.0 else 0.0
	_face.set_instance_shader_parameter(&"expression", _expression_now)
	_face.set_instance_shader_parameter(&"blink", blink)
	_face.set_instance_shader_parameter(&"look", look)


## La mesh che ha la pelle (lo shader della faccia).
static func _find_skin(node: Node) -> GeometryInstance3D:
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		var mesh := (node as MeshInstance3D).mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material is ShaderMaterial and material.resource_name == "skin":
				return node
	for child in node.get_children():
		var found := _find_skin(child)
		if found != null:
			return found
	return null
