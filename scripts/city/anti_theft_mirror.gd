class_name AntiTheftMirror
extends Node3D
## Lo specchio antitaccheggio tondo sopra gli scaffali (SPEC §4.1): mentre rubi dai le spalle
## al negozio, e alzando gli occhi vedi dov'è il commesso. C'è in tutti i negozi.
## Lo specchio guarda verso il suo +Z, già inclinato in giù da chi lo appende.
## Una piccola camera dietro lo specchio riprende il negozio con un grandangolo; lo specchio
## mostra l'immagine ribaltata, bombata come uno specchio convesso.

const RADIUS := 0.32
const VIEW_PIXELS := 256
## Il grandangolo dello specchio convesso.
const FOV := 115.0

const SHADER := """
shader_type spatial;
render_mode unshaded;
uniform sampler2D view : source_color, filter_linear;
void fragment() {
	vec2 c = UV * 2.0 - 1.0;
	float r = length(c);
	if (r > 1.0) {
		discard;
	}
	// Bombato: il centro ingrandito, i bordi schiacciati.
	vec2 d = c * (0.8 + 0.2 * r * r);
	vec2 uv = vec2(0.5 - d.x * 0.5, 0.5 + d.y * 0.5);
	vec3 color = texture(view, uv).rgb;
	ALBEDO = mix(color, vec3(0.86, 0.9, 0.95), 0.1 + 0.3 * smoothstep(0.75, 1.0, r));
}
"""

var _viewport: SubViewport
var _camera: Camera3D


func _ready() -> void:
	_viewport = SubViewport.new()
	_viewport.name = "View"
	_viewport.size = Vector2i(VIEW_PIXELS, VIEW_PIXELS)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_viewport)
	_camera = Camera3D.new()
	_camera.fov = FOV
	_camera.near = 0.05
	_camera.far = 30.0
	_viewport.add_child(_camera)
	# La camera guarda fuori dallo specchio, verso il negozio (il suo -Z è il +Z dello specchio).
	_camera.global_transform = global_transform * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, 0.05))
	_camera.current = true

	var glass := MeshInstance3D.new()
	glass.name = "Glass"
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * RADIUS * 2.0
	glass.mesh = quad
	var shader := Shader.new()
	shader.code = SHADER
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter("view", _viewport.get_texture())
	glass.material_override = material
	glass.position.z = 0.03
	add_child(glass)

	var frame := MeshInstance3D.new()
	frame.name = "Frame"
	var disc := CylinderMesh.new()
	disc.top_radius = RADIUS + 0.03
	disc.bottom_radius = RADIUS + 0.03
	disc.height = 0.05
	var grey := StandardMaterial3D.new()
	grey.albedo_color = Color(0.35, 0.36, 0.4)
	disc.material = grey
	frame.mesh = disc
	frame.rotation.x = PI / 2.0
	add_child(frame)
