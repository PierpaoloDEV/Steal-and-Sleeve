class_name GrenadeAim
extends Node3D
## La mira della Granata risucchiatutto (SPEC §3.8 B): tenendo premuto G si vedono l'arco di lancio,
## il cerchio del vortice e, con la Granata silenziosa, quello di chi la sentirà; mollando parte, con
## Q si rinuncia. Si lancia solo stando dentro un negozio, e deve cadere lì.
## Quante bustine prenderai e in quanti ti sentiranno li scrive `GrenadeHud`, che legge da qui.

## Il lancio: m/s in avanti e verso l'alto.
const THROW_SPEED := 9.0
const THROW_LIFT := 3.0
## Un punto dell'arco ogni tanti secondi, per non più di tanti punti.
const STEP := 1.0 / 30.0
const MAX_POINTS := 90
## La mano, rispetto agli occhi.
const HAND := Vector3(0.22, -0.2, -0.3)
## I muri e gli scaffali fermano la granata.
const WALLS := 1
const DOTS := 26
const DASHED := preload("res://assets/shaders/dashed_ring.gdshader")
const YELLOW := Color(1.0, 0.82, 0.24)
const RED := Color(1.0, 0.25, 0.19)

var aiming := false
var _once := PressOnce.new("once_grenade")
## Il negozio in cui stai mirando; null fuori dai negozi.
var shop: Shop
## L'arco, nel mondo, e il punto a terra dove si aprirà il vortice.
var path := PackedVector3Array()
var landing := Vector3.ZERO

var _dots: MultiMeshInstance3D
var _reach: MeshInstance3D
var _heard: MeshInstance3D

@onready var _player: Player = get_parent()


func _ready() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	var dot := SphereMesh.new()
	dot.radius = 0.025
	dot.height = 0.05
	dot.radial_segments = 8
	dot.rings = 4
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = dot
	multi.instance_count = DOTS
	_dots = MultiMeshInstance3D.new()
	_dots.name = "Dots"
	_dots.multimesh = multi
	_dots.material_override = _paint(YELLOW)
	_dots.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_dots)
	_reach = _ring("Reach", YELLOW)
	_heard = _ring("Heard", RED)
	# Tratteggiato: i due cerchi non si distinguono solo dal colore (§10.2).
	var dashes := ShaderMaterial.new()
	dashes.shader = DASHED
	dashes.set_shader_parameter("paint", RED)
	_heard.material_override = dashes
	visible = false


## Un passo, chiamato dal giocatore quando ha i comandi.
func update() -> void:
	if not Perks.has_grenade(Game.run) or _player.cursor_free:
		cancel()
		return
	var held := _once.read(&"grenade")
	if not aiming:
		if not Input.is_action_just_pressed("grenade"):
			return
		aiming = true
	if Input.is_action_just_pressed("put_away"):
		cancel()
		return
	aim()
	if not held:
		release()


## Rifà la mira da dove sei e dove guardi.
func aim() -> void:
	aiming = true
	shop = _shop_here()
	path = _arc()
	landing = path[-1]
	if shop != null:
		landing.y = shop.ground_at(landing)
	_draw()


## Perché adesso non si può lanciare: una chiave dei testi, vuota se si può.
func problem() -> String:
	if shop == null or not shop.contains(landing):
		return "GRENADE_OUTSIDE"
	if Game.run.grenades_left() <= 0:
		return "GRENADE_EMPTY"
	if Game.run.shop_at(shop.index).grenaded:
		return "GRENADE_USED_HERE"
	if not Game.run.can_throw_grenade(shop.index) or shop.grenade.is_busy() or shop.ejection != null:
		return "GRENADE_OUTSIDE"
	return ""


## Lancia, se si può, e smette di mirare. Restituisce se è partita.
func release() -> bool:
	var thrown := aiming and problem().is_empty() and shop.grenade.throw_along(path, STEP, _player)
	cancel()
	return thrown


func cancel() -> void:
	aiming = false
	_once.stop()
	visible = false


func _shop_here() -> Shop:
	for found: Shop in get_tree().get_nodes_in_group(Shop.GROUP):
		if found.contains(_player.global_position):
			return found
	return null


## I punti che la granata tocca, uno ogni `STEP` secondi: contro un muro ricade ai suoi piedi, e si
## ferma dove trova da appoggiarsi.
func _arc() -> PackedVector3Array:
	var look := _player.look_direction()
	var space := get_world_3d().direct_space_state
	var view := _player.camera().global_transform
	var at := view * HAND
	var velocity := look * THROW_SPEED + Vector3.UP * THROW_LIFT
	var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
	var points := PackedVector3Array([at])
	while points.size() < MAX_POINTS:
		velocity.y -= gravity * STEP
		var next := at + velocity * STEP
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at, next, WALLS,
				[_player.get_rid()]))
		if not hit.is_empty():
			var normal: Vector3 = hit.normal
			next = hit.position + normal * 0.09
			if normal.y > 0.5:
				points.append(next)
				break
			velocity = Vector3(0, minf(0.0, velocity.y), 0)
		at = next
		points.append(at)
	return points


func _draw() -> void:
	visible = shop != null
	if not visible:
		return
	for i in DOTS:
		var along := float(i) / (DOTS - 1) * (path.size() - 1)
		var from := floori(along)
		var at := path[from].lerp(path[mini(from + 1, path.size() - 1)], along - from)
		# Vicino agli occhi i puntini si rimpiccioliscono: sarebbero enormi.
		var size := Vector3.ONE * clampf((at.distance_to(_player.eyes()) - 0.5) / 3.0, 0.0, 1.0)
		_dots.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(size), at))
	_place_ring(_reach, Perks.grenade_radius(Game.run))
	_place_ring(_heard, Perks.grenade_heard_from(Game.run))


## Il cerchio a terra di raggio `radius` attorno a dove cade; senza raggio, o senza fine, non c'è.
func _place_ring(ring: MeshInstance3D, radius: float) -> void:
	ring.visible = radius > 0.0 and is_finite(radius)
	ring.global_position = landing + Vector3(0, 0.03, 0)
	if ring.visible:
		var torus := ring.mesh as TorusMesh
		torus.inner_radius = radius - 0.03
		torus.outer_radius = radius + 0.03


func _ring(ring_name: String, color: Color) -> MeshInstance3D:
	var torus := TorusMesh.new()
	torus.rings = 64
	torus.ring_segments = 6
	var ring := MeshInstance3D.new()
	ring.name = ring_name
	ring.mesh = torus
	ring.material_override = _paint(color)
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ring)
	return ring


static func _paint(color: Color) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.albedo_color = color
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.no_depth_test = true
	return paint
