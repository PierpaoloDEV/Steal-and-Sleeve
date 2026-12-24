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
## Ogni ripresa ridisegna tutto il negozio, e gli specchi in città sono più di cento: riprende solo
## quello che hai davanti agli occhi, abbastanza vicino da guardarci dentro.
const SEEN_FROM := 12.0
## Da più lontano basta un'immagine ferma; oltre `FORGOTTEN_FROM` la camera non c'è neanche (Godot ne
## regge 64 insieme).
const STILL_FROM := 30.0
const FORGOTTEN_FROM := 36.0
## Ogni quanti secondi uno specchio si aggiorna; a ogni fotogramma ne riprende al massimo uno, a turno.
const REFRESH_SECONDS := 0.05
## Quanto è largo il vetro dal centro: basta che se ne veda un bordo.
const RADIUS := 0.33

## Gli specchi che aspettano il loro turno, e il fotogramma dell'ultima ripresa.
static var _waiting: Array[AntiTheftMirror] = []
static var _taken_at := -1

var _viewport: SubViewport
## Secondi alla prossima ripresa.
var _rest := 0.0


func _exit_tree() -> void:
	_waiting.erase(self)


func _process(delta: float) -> void:
	_rest -= delta
	var viewer := get_viewport().get_camera_3d()
	if has_view() and viewer != null and viewer.global_position.distance_to(global_position) > FORGOTTEN_FROM:
		_waiting.erase(self)
		_show_view(null)
		_viewport.queue_free()
		_viewport = null
	elif _rest <= 0.0 and not _waiting.has(self) and is_seen_by(viewer, SEEN_FROM if has_view() else STILL_FROM):
		_waiting.append(self)
	if _waiting.is_empty() or _taken_at == Engine.get_process_frames():
		return
	_taken_at = Engine.get_process_frames()
	_waiting.pop_front()._take()


## Se lo specchio mostra già un'immagine del negozio.
func has_view() -> bool:
	return _viewport != null


## Se da `viewer`, entro `reach` metri, si vede il vetro: sta dalla parte che riflette e lo inquadra.
func is_seen_by(viewer: Camera3D, reach := SEEN_FROM) -> bool:
	if viewer == null or viewer.global_position.distance_to(global_position) > reach \
			or to_local(viewer.global_position).z <= 0.0:
		return false
	return [-RADIUS, 0.0, RADIUS].any(func(x: float) -> bool:
			return viewer.is_position_in_frustum(to_global(Vector3(x, 0, 0))))


func _take() -> void:
	_rest = REFRESH_SECONDS
	if _viewport == null:
		_build_view()
	_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE


func _build_view() -> void:
	_viewport = SubViewport.new()
	_viewport.name = "View"
	_viewport.size = Vector2i(VIEW_PIXELS, VIEW_PIXELS)
	# In uno specchio così piccolo le ombre delle lampade non si notano, e costerebbero più del resto.
	_viewport.positional_shadow_atlas_size = 0
	_viewport.use_occlusion_culling = true
	add_child(_viewport)
	var camera := Camera3D.new()
	camera.fov = FOV
	camera.near = 0.05
	camera.far = 30.0
	_viewport.add_child(camera)
	# La camera guarda fuori dallo specchio, verso il negozio (il suo -Z è il +Z dello specchio).
	camera.global_transform = global_transform * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, 0.05))
	camera.current = true
	_show_view(_viewport.get_texture())


func _show_view(texture: Texture2D) -> void:
	var glass := get_node("Glass") as MeshInstance3D
	(glass.material_override as ShaderMaterial).set_shader_parameter("view", texture)
