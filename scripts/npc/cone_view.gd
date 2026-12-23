class_name ConeView
extends MeshInstance3D
## Il cono visivo disegnato a terra, che si vede solo con gli Occhiali speciali (SPEC §4.1,
## §9.1.3): il cono diretto **pieno** in rosso e, dal livello 2, la periferia **tratteggiata** in
## giallo (mai solo colore, §10.2). Muri e scaffali lo bloccano anche negli occhiali: un raggio
## per spicchio, all'altezza degli occhi, si ferma sul primo ostacolo e il disegno con lui.
## Segue il `VisionCone` che guarda (testa, ampiezze, lunghezze e `reach`); chi lo possiede lo
## ridisegna con `redraw` solo mentre si vede.

## Quanti spicchi per tutta la periferia: abbastanza per bordi lisci a 9 m.
const SEGMENTS := 28
## Appena sopra il pavimento, per non sfarfallare con lui.
const LIFT := 0.03
const DIRECT_COLOR := Color(1.0, 0.18, 0.12, 0.42)
const PERIPHERY_COLOR := Color(1.0, 0.82, 0.15, 0.5)
## Le righe della periferia: una ogni tanti metri, in diagonale.
const STRIPES_PER_METER := 3.0

const SHADER := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 tint : source_color;
uniform float stripes = 0.0;
varying vec3 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	if (stripes > 0.0 && fract((world.x + world.z) * stripes) > 0.5) {
		discard;
	}
	ALBEDO = tint.rgb;
	ALPHA = tint.a;
}
"""

static var _shader: Shader

var _mesh := ImmediateMesh.new()
var _direct_material: ShaderMaterial
var _periphery_material: ShaderMaterial


func _init() -> void:
	top_level = true
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh = _mesh
	if _shader == null:
		_shader = Shader.new()
		_shader.code = SHADER
	_direct_material = _material(DIRECT_COLOR, 0.0)
	_periphery_material = _material(PERIPHERY_COLOR, STRIPES_PER_METER)
	visible = false


## Ridisegna il cono di `cone` sul pavimento a quota `floor_y`: col diretto sempre, con la
## periferia se `periphery`. `exclude` sono i corpi che non fermano la vista.
func redraw(cone: VisionCone, floor_y: float, periphery: bool, exclude: Array[RID] = []) -> void:
	global_transform = Transform3D.IDENTITY
	_mesh.clear_surfaces()
	var eyes := cone.global_position
	var look := cone.forward()
	var direct := cone.direct_range * cone.stretch * cone.reach
	var outer := cone.periphery_range * cone.stretch * cone.reach
	var half := deg_to_rad(cone.periphery_angle) / 2.0
	var direct_half := deg_to_rad(cone.direct_angle) / 2.0
	var space := cone.get_world_3d().direct_space_state if cone.is_inside_tree() else null
	var angles: Array[float] = []
	var reach: Array[float] = []
	for i in SEGMENTS + 1:
		var angle := lerpf(-half, half, float(i) / SEGMENTS)
		angles.append(angle)
		reach.append(_free_distance(space, eyes, look.rotated(Vector3.UP, angle), outer, exclude))
	var ground := Vector3(eyes.x, floor_y + LIFT, eyes.z)
	_fan(ground, look, angles, reach, direct_half, direct, _direct_material, true, cone.blind_range)
	if periphery:
		_fan(ground, look, angles, reach, direct_half, direct, _periphery_material, false)


## Quanti triangoli ha il disegno adesso (per i test): 0 se non c'è niente.
func triangle_count() -> int:
	var count := 0
	for surface in _mesh.get_surface_count():
		var points: PackedVector3Array = _mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
		@warning_ignore("integer_division")
		count += points.size() / 3
	return count


## Quanto arriva lontano il cono diretto sullo spicchio centrale, dal disegno (per i test).
func direct_reach() -> float:
	if _mesh.get_surface_count() == 0:
		return 0.0
	var arrays := _mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var origin := points[0]
	var far := 0.0
	for p in points:
		far = maxf(far, Vector2(p.x - origin.x, p.z - origin.z).length())
	return far


## Uno spicchio per volta: il diretto da 0 (o dal punto cieco `blind`) al suo bordo (o all'ostacolo), la periferia fuori
## dal diretto da 0 e, davanti, dal bordo del diretto in là.
func _fan(ground: Vector3, look: Vector3, angles: Array[float], reach: Array[float],
		direct_half: float, direct: float, material: Material, is_direct: bool, blind := 0.0) -> void:
	var begun := false
	for i in angles.size() - 1:
		var a0 := angles[i]
		var a1 := angles[i + 1]
		var mid := (a0 + a1) / 2.0
		var inside := absf(mid) <= direct_half
		var near0 := 0.0
		var near1 := 0.0
		var far0 := reach[i]
		var far1 := reach[i + 1]
		if is_direct:
			if not inside:
				continue
			far0 = minf(far0, direct)
			far1 = minf(far1, direct)
			near0 = minf(blind, far0)
			near1 = minf(blind, far1)
		elif inside:
			near0 = minf(direct, far0)
			near1 = minf(direct, far1)
		if far0 <= near0 + 1e-3 and far1 <= near1 + 1e-3:
			continue
		if not begun:
			_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES, material)
			begun = true
		var d0 := look.rotated(Vector3.UP, a0)
		var d1 := look.rotated(Vector3.UP, a1)
		var p0 := ground + d0 * near0
		var p1 := ground + d1 * near1
		var q0 := ground + d0 * far0
		var q1 := ground + d1 * far1
		_mesh.surface_add_vertex(p0)
		_mesh.surface_add_vertex(q0)
		_mesh.surface_add_vertex(q1)
		_mesh.surface_add_vertex(p0)
		_mesh.surface_add_vertex(q1)
		_mesh.surface_add_vertex(p1)
	if begun:
		_mesh.surface_end()


## Fin dove si vede dagli occhi in direzione `direction`, al massimo `limit` metri.
static func _free_distance(space: PhysicsDirectSpaceState3D, eyes: Vector3, direction: Vector3,
		limit: float, exclude: Array[RID]) -> float:
	if space == null or limit <= 0.0:
		return limit
	var query := PhysicsRayQueryParameters3D.create(eyes, eyes + direction * limit,
			VisionCone.SIGHT_MASK, exclude)
	var hit := space.intersect_ray(query)
	return limit if hit.is_empty() else eyes.distance_to(hit.position)


static func _material(color: Color, stripes: float) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = _shader
	material.set_shader_parameter("tint", color)
	material.set_shader_parameter("stripes", stripes)
	return material
