class_name SmoothMotion
extends Node
## Fa vedere fluido quello che si muove a passi di fisica (SPEC §12.4, #247). La fisica va avanti 60 volte
## al secondo e lo schermo spesso di più: senza, un fotogramma sì e uno no le cose restano ferme.
## Sposta solo `_shown`, la parte che si vede: tra un passo e l'altro la porta da dov'era a dov'è adesso.
## Prima di ogni passo la rimette al suo posto vero, quindi coni, raggi e regole non si accorgono di niente.
## Un salto più lungo di `JUMP` in un passo è un teletrasporto: si vede subito all'arrivo.

const JUMP := 1.0

var _shown: Node3D
## Il posto vero di `_shown` nel suo genitore, senza lo spostamento.
var _base := Vector3.ZERO
var _moved := false
## Dov'era, nel mondo, all'inizio dell'ultimo passo.
var _from := Vector3.INF


## Rende fluido `shown`: si aggancia al suo genitore e vive quanto lui.
static func of(shown: Node3D) -> SmoothMotion:
	var smooth := SmoothMotion.new()
	smooth.name = "SmoothMotion"
	smooth._shown = shown
	shown.get_parent().add_child(smooth)
	return smooth


func _init() -> void:
	# Prima degli altri: chi legge la camera in `_process` la trova già a posto.
	process_priority = -100


func _enter_tree() -> void:
	get_tree().physics_frame.connect(_before_step)


func _exit_tree() -> void:
	get_tree().physics_frame.disconnect(_before_step)
	settle()


## Rimette `_shown` al suo posto vero. Va chiamata prima di cambiarne la posizione fuori dalla fisica.
func settle() -> void:
	if _moved and is_instance_valid(_shown):
		_shown.position = _base
	_moved = false


func _before_step() -> void:
	settle()
	if is_instance_valid(_shown) and _shown.is_inside_tree():
		_from = _shown.global_position


func _process(_delta: float) -> void:
	if not is_instance_valid(_shown) or not _from.is_finite():
		return
	if not _moved:
		_base = _shown.position
	var parent := (_shown.get_parent() as Node3D).global_transform
	var at := parent * _base
	var gap := at.distance_to(_from)
	if gap < 1e-5 or gap > JUMP:
		settle()
		return
	_moved = true
	_shown.position = parent.affine_inverse() * _from.lerp(at, Engine.get_physics_interpolation_fraction())
