class_name AntiTheftMirror
extends Node3D
## Lo specchio antitaccheggio tondo sopra gli scaffali (SPEC §4.1): mentre rubi dai le spalle
## al negozio, e alzando gli occhi vedi dov'è il commesso. C'è in tutti i negozi.
## Lo specchio guarda verso il suo +Z, già inclinato in giù da chi lo appende.
## Una piccola camera dietro lo specchio riprende il negozio con un grandangolo; lo specchio
## mostra l'immagine ribaltata, bombata come uno specchio convesso.
## L'aspetto (vetro `Glass` e cornice) sta nella scena `anti_theft_mirror.tscn`, col materiale
## del vetro proprio di ogni specchio; qui si accende la camera e se ne dà l'immagine al vetro.

const VIEW_PIXELS := 256
## Il grandangolo dello specchio convesso.
const FOV := 115.0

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
	var glass := get_node("Glass") as MeshInstance3D
	(glass.material_override as ShaderMaterial).set_shader_parameter("view", _viewport.get_texture())
