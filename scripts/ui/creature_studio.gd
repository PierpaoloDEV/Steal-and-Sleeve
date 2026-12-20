class_name CreatureStudio
extends Node3D
## Il set fotografico delle creature delle carte (SPEC §7.2, stile Classico): monta le parti
## comuni secondo una `CreatureRecipe`, sulla pedana, e inquadra la creatura in base alla sua
## altezza, così corna, orecchie e accessorio non finiscono sotto il nome. In testa mette
## l'accessorio del set, dietro il suo sfondo. Lo usa `CardArt` dentro un `SubViewport`.
## Luci, camera e sfondo sono nella scena `creature_studio.tscn`; le parti comuni vengono da
## `Parts` (`creature_parts.glb`), accessori e sfondi da `SetParts` (`set_parts.glb`),
## entrambi nascosti.
## Lo stile del set (§7.2) cambia solo come è fotografata: Fumetto, Pixel, Neon e Schizzo sono
## il filtro `StyleFilter` sulla foto, il Museo rifà la creatura in marmo con corna e
## accessorio d'oro.

const CAMERA_DISTANCE := 8.2
## Il bordo basso dell'inquadratura, sotto il piano della pedana.
const FLOOR := -0.45
## Lo spazio verticale minimo inquadrato: le creature basse non diventano enormi.
const MIN_SPAN := 4.1
## Spazio sopra la testa.
const HEADROOM := 0.18
## Full art (§7.2): la creatura sta nella parte alta, sotto ci sono stelle e statistiche.
const FULL_ART_MIN_SPAN := 4.6
const FULL_ART_SHARE := 0.62
const FULL_ART_DROP := 0.27
## Inclinazione delle braccia per posa, in gradi (braccio sinistro, braccio destro).
const ARM_POSES := {
	CreatureRecipe.Arms.DOWN: Vector2(24, 24),
	CreatureRecipe.Arms.UP: Vector2(140, 140),
	CreatureRecipe.Arms.WAVE: Vector2(145, 22),
}
## Metà della distanza tra gli occhi esterni, per tipo di occhi: dove vanno le sopracciglia.
const BROW_SPAN: Array[float] = [0.25, 0.2, 0.38, 0.22, 0.24, 0.26, 0.4, 0.24]
const BROW_HEIGHT: Array[float] = [0.3, 0.45, 0.26, 0.36, 0.36, 0.3, 0.22, 0.2]
const MARBLE := preload("res://assets/materials/creature_marble.tres")
const GOLD := preload("res://assets/materials/creature_gold.tres")
## Gli stili che sono un filtro sulla foto (§7.2).
const FILTERED: Array[CardSetData.Style] = [CardSetData.Style.COMIC, CardSetData.Style.PIXEL,
		CardSetData.Style.NEON, CardSetData.Style.SKETCH]

@onready var _parts: Node3D = $Parts
@onready var _set_parts: Node3D = $SetParts
@onready var _creature: Node3D = $Creature
@onready var _camera: Camera3D = $Camera
@onready var _environment: WorldEnvironment = $WorldEnvironment
@onready var _filter: MeshInstance3D = $StyleFilter


## Monta la creatura di `recipe` e la inquadra per una carta normale o Full art.
## `aspect` è altezza/larghezza dell'immagine che la fotografa.
func show_recipe(recipe: CreatureRecipe, full_art: bool, aspect: float) -> void:
	for child in _creature.get_children():
		_creature.remove_child(child)
		child.queue_free()
	_creature.rotation_degrees.y = recipe.turn
	_environment.environment.background_color = recipe.background_color
	_build(recipe)
	_frame(_top(), full_art, aspect)
	if not recipe.background_part.is_empty():
		# lo sfondo non gira con la creatura e non conta per l'inquadratura
		var backdrop := _add(recipe.background_part, Vector3.ZERO, _set_parts)
		backdrop.rotation_degrees.y = -recipe.turn
	for child in _creature.get_children():
		var part := child as GeometryInstance3D
		part.set_instance_shader_parameter("body_color", recipe.body_color)
		part.set_instance_shader_parameter("accent_color", recipe.accent_color)
		part.set_instance_shader_parameter("stage_color", recipe.stage_color)
		part.set_instance_shader_parameter("backdrop_color", recipe.background_color)
		if recipe.style == CardSetData.Style.MUSEUM:
			part.material_override = _museum_material(part.get_meta("part", ""))
	_filter.visible = recipe.style in FILTERED
	if _filter.visible:
		var filter := _filter.get_surface_override_material(0) as ShaderMaterial
		filter.set_shader_parameter("style", recipe.style)
		filter.set_shader_parameter("bg0", recipe.background_color)
		filter.set_shader_parameter("bg1", recipe.stage_color)


func _build(recipe: CreatureRecipe) -> void:
	_add("stage", Vector3.ZERO)
	var body_name := "body_%d" % recipe.body
	var size := Vector3(recipe.width, recipe.height, recipe.width)
	_add(body_name, Vector3.ZERO).scale = size
	var spot := func(point: String) -> Vector3:
		return (_parts.get_node("%s/%s_%s" % [body_name, body_name, point]) as Node3D).position * size
	var eyes: Vector3 = spot.call("Eyes")
	_add("eyes_%d" % recipe.eyes, eyes)
	_add("mouth_%d" % recipe.mouth, spot.call("Mouth"))
	if recipe.belly:
		_add("belly", spot.call("Belly")).scale = Vector3(recipe.width, recipe.height, 1)
	for side in [1.0, -1.0]:
		var suffix := "L" if side > 0 else "R"
		var horn := _add("horn_%d" % recipe.horns, spot.call("Horn" + suffix))
		horn.scale.x = side
		var arm := _add("arm", spot.call("Arm" + suffix))
		var pose: Vector2 = ARM_POSES[recipe.arms]
		arm.rotation_degrees.z = side * (pose.x if side > 0 else pose.y)
		_add("foot", spot.call("Foot" + suffix)).scale = Vector3(recipe.width, 1, 1)
		if recipe.angry:
			var brow := _add("brow", eyes + Vector3(side * BROW_SPAN[recipe.eyes], BROW_HEIGHT[recipe.eyes], 0.14))
			brow.rotation_degrees.z = side * 20.0
	if not recipe.accessory_part.is_empty():
		_add(recipe.accessory_part, spot.call("Top"), _set_parts)


## Una copia della parte `part_name` di `from` (la stessa mesh, condivisa) nel punto `at`.
func _add(part_name: String, at: Vector3, from: Node3D = null) -> MeshInstance3D:
	var source := (from if from != null else _parts).get_node(part_name) as MeshInstance3D
	var part := MeshInstance3D.new()
	part.mesh = source.mesh
	part.position = at
	part.set_meta("part", part_name)
	_creature.add_child(part)
	return part


## La cima della creatura, corna e accessorio compresi.
func _top() -> float:
	var top := 0.0
	for child in _creature.get_children():
		var part := child as MeshInstance3D
		var box := part.transform * part.mesh.get_aabb()
		top = maxf(top, box.end.y)
	return top


func _frame(top: float, full_art: bool, aspect: float) -> void:
	var span := maxf(top + HEADROOM - FLOOR, MIN_SPAN)
	var total := span
	var bottom := FLOOR
	if full_art:
		total = maxf(span, FULL_ART_MIN_SPAN) / FULL_ART_SHARE
		bottom = FLOOR - total * FULL_ART_DROP
	else:
		# la finestra dell'illustrazione è il quadrato al centro dell'immagine
		total = span * aspect
		bottom = FLOOR - (total - span) / 2.0
	_camera.position = Vector3(0, bottom + total / 2.0, CAMERA_DISTANCE)
	_camera.fov = rad_to_deg(2.0 * atan(total / 2.0 / CAMERA_DISTANCE))


## Il materiale di una parte nel Museo (§7.2): corna e accessorio d'oro, la pedana e lo
## sfondo come sono, tutto il resto marmo.
static func _museum_material(part_name: String) -> Material:
	if part_name.begins_with("horn_") or part_name.begins_with("accessory_"):
		return GOLD
	if part_name == "stage" or part_name.begins_with("background_"):
		return null
	return MARBLE
