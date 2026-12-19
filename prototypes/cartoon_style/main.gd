# PROTOTIPO USA E GETTA (#90): angolo di negozio in stile cartoon.
# Tasti 1-4 = inquadrature, E = effetti (AO, GI, ombre morbide, bagliore) on/off.
# Schermate: -- --shots <cartella>   Tempi: -- --bench
extends Node3D

const FOIL := [Color("e2453c"), Color("3c7de2"), Color("e8b437"), Color("9b4ce2"), Color("3cc27a"), Color("ff7fb0")]
const VIEWS := {
	"1_angolo": [Vector3(3.3, 1.75, 2.6), Vector3(-0.6, 1.0, -2.2), 62.0],
	"2_espressioni": [Vector3(0.0, 1.35, 4.6), Vector3(0.0, 0.95, 1.2), 36.0],
	"3_scaffale": [Vector3(-1.2, 1.6, -1.25), Vector3(-1.75, 1.05, -2.75), 70.0],
	"4_bancone": [Vector3(1.15, 1.62, 0.35), Vector3(1.5, 1.35, -2.0), 70.0],
}

var env: Environment
var cam: Camera3D
var sun: DirectionalLight3D
var lamps: Array[OmniLight3D] = []
var clerk: Node3D
var lineup: Array[Node3D] = []
var effects := true


func _ready() -> void:
	_build_world()
	_build_room()
	var args := OS.get_cmdline_user_args()
	if args.size() >= 2 and args[0] == "--shots":
		await _shots(args[1])
		get_tree().quit()
	elif args.size() >= 1 and args[0] == "--bench":
		await _bench()
		get_tree().quit()
	else:
		_view("1_angolo")


func _build_world() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.72, 0.85, 1.0)
	env.background_energy_multiplier = 1.6
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.78, 0.82, 0.95)
	env.ambient_light_energy = 0.38
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.05
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	_set_effects(true)

	sun = DirectionalLight3D.new()
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, Vector3(1.0, -0.6, 0.3))
	sun.light_color = Color(1.0, 0.92, 0.8)
	sun.light_energy = 2.4
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 25.0
	sun.light_angular_distance = 2.5
	sun.shadow_blur = 1.5

	var fill := DirectionalLight3D.new()
	add_child(fill)
	fill.look_at_from_position(Vector3.ZERO, Vector3(-0.3, -0.5, -1.0))
	fill.light_color = Color(0.8, 0.86, 1.0)
	fill.light_energy = 0.3

	for x in [-1.5, 1.5]:
		var l := OmniLight3D.new()
		l.position = Vector3(x, 2.55, -0.5)
		l.light_color = Color(1.0, 0.86, 0.66)
		l.light_energy = 1.6
		l.omni_range = 7.0
		l.shadow_enabled = true
		l.light_size = 0.25
		add_child(l)
		lamps.append(l)

	cam = Camera3D.new()
	add_child(cam)


func _build_room() -> void:
	var room: Node3D = load("res://models/room.glb").instantiate()
	add_child(room)
	var floor_mi := room.find_child("floor", true, false) as MeshInstance3D
	var fm := ShaderMaterial.new()
	fm.shader = load("res://floor.gdshader")
	floor_mi.material_override = fm

	for p in [[Vector3(-2.45, 0, -2.74), 0.0], [Vector3(-1.15, 0, -2.74), 0.0], [Vector3(-3.73, 0, 2.2), PI / 2]]:
		var shelf := _add("shelf", p[0], p[1])
		_fill_shelf(shelf)
		_label(shelf, "CARTE!", Vector3(0, 1.95, 0.1), 70, Color("fff4dc"))

	_add("counter", Vector3(1.5, 0, -1.3), 0.0)
	clerk = _add_clerk(Vector3(1.5, 0, -2.05), 0.0, 0)

	# insegna e poster inventati sulla parete di fondo
	var poster := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(2.1, 0.85, 0.03)
	poster.mesh = bm
	var pm := StandardMaterial3D.new()
	pm.albedo_color = Color("f6c445")
	pm.roughness = 0.5
	poster.material_override = pm
	poster.position = Vector3(1.5, 2.15, -2.98)
	add_child(poster)
	_label(poster, "CARTE MATTE", Vector3(0, 0.1, 0.02), 110, Color("2b2236"))
	_label(poster, "rare dal 1987", Vector3(0, -0.2, 0.02), 64, Color("c0392b"))

	for i in 3:
		lineup.append(_add_clerk(Vector3(-0.95 + i * 0.95, 0, 1.2), 0.0, i))
		lineup[i].visible = false


func _add(model: String, pos: Vector3, rot_y: float) -> Node3D:
	var n: Node3D = load("res://models/%s.glb" % model).instantiate()
	n.position = pos
	n.rotation.y = rot_y
	add_child(n)
	return n


func _add_clerk(pos: Vector3, rot_y: float, expression: int) -> Node3D:
	var c := _add("clerk", pos, rot_y)
	# niente visiera: la faccia è dipinta sulla pelle della testa
	(c.find_child("visor", true, false) as Node3D).visible = false
	var head := _head(c) as MeshInstance3D
	var m := ShaderMaterial.new()
	m.shader = load("res://face.gdshader")
	for s in head.mesh.get_surface_count():
		if head.mesh.surface_get_material(s).resource_name == "skin":
			head.set_surface_override_material(s, m)
	c.set_meta("face", m)
	_expression(c, expression)
	return c


func _expression(c: Node3D, e: int) -> void:
	(c.get_meta("face") as ShaderMaterial).set_shader_parameter("expression", e)


func _head(c: Node3D) -> Node3D:
	return c.find_child("head", true, false)


func _fill_shelf(shelf: Node3D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(shelf.position)
	var mats := []
	for col in FOIL:
		var m := StandardMaterial3D.new()
		m.albedo_color = col
		m.metallic = 0.85
		m.roughness = 0.28
		mats.append(m)
	for y in [0.12, 0.55, 0.98, 1.41]:
		for row in 2:
			var col_i := rng.randi() % FOIL.size()
			for i in 8:
				if rng.randf() < 0.12:
					continue
				var p: Node3D = load("res://models/pack.glb").instantiate()
				p.position = Vector3(-0.47 + i * 0.134, y, 0.07 - row * 0.15)
				p.rotation = Vector3(rng.randf_range(-0.12, 0.02), rng.randf_range(-0.15, 0.15), rng.randf_range(-0.05, 0.05))
				shelf.add_child(p)
				var mi := p.find_child("pack", true, false) as MeshInstance3D
				for s in mi.mesh.get_surface_count():
					if mi.mesh.surface_get_material(s).resource_name == "pack_foil":
						mi.set_surface_override_material(s, mats[(col_i + i / 3) % mats.size()])


func _label(parent: Node3D, text: String, pos: Vector3, size: int, color: Color) -> void:
	var l := Label3D.new()
	l.text = text
	l.font_size = size
	l.pixel_size = 0.0025
	l.modulate = color
	l.outline_size = 0
	l.shaded = true
	l.position = pos
	parent.add_child(l)


func _set_effects(on: bool) -> void:
	effects = on
	env.ssao_enabled = on
	env.ssao_radius = 1.0
	env.ssao_intensity = 3.0
	env.ssao_power = 1.6
	env.ssil_enabled = on
	env.ssil_intensity = 0.8
	env.glow_enabled = on
	env.glow_intensity = 0.5
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.2
	if sun:
		sun.light_angular_distance = 2.5 if on else 0.0
		for l in lamps:
			l.light_size = 0.25 if on else 0.0


func _view(name: String) -> void:
	var v: Array = VIEWS[name]
	cam.look_at_from_position(v[0], v[1])
	cam.fov = v[2]
	var line := name == "2_espressioni"
	for i in lineup.size():
		lineup[i].visible = line
		_head(lineup[i]).rotation.y = [0.25, 0.0, -0.2][i]
	clerk.visible = not line
	if name == "4_bancone":
		_expression(clerk, 1)
		_head(clerk).rotation = Vector3(0.0, -0.08, 0.0)
	else:
		_expression(clerk, 0)
		_head(clerk).rotation = Vector3(0.0, -0.55, 0.0)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed:
		var keys := VIEWS.keys()
		if e.keycode >= KEY_1 and e.keycode < KEY_1 + keys.size():
			_view(keys[e.keycode - KEY_1])
		elif e.keycode == KEY_E:
			_set_effects(not effects)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	for name in VIEWS:
		_view(name)
		await _frames(40)
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, name])
	_set_effects(false)
	_view("1_angolo")
	await _frames(40)
	get_viewport().get_texture().get_image().save_png("%s/1_angolo_senza_effetti.png" % dir)


func _bench() -> void:
	var rid := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	print("GPU ", RenderingServer.get_video_adapter_name())
	for cfg in ["tutti", "senza_ssil", "solo_ssao", "solo_ombre", "nessuno"]:
		_set_effects(cfg != "nessuno")
		env.ssil_enabled = cfg == "tutti"
		env.ssao_enabled = cfg in ["tutti", "senza_ssil", "solo_ssao"]
		env.glow_enabled = cfg in ["tutti", "senza_ssil"]
		var on: String = cfg
		for name in VIEWS:
			_view(name)
			await _frames(30)
			var gpu := 0.0
			var cpu := 0.0
			for i in 120:
				await get_tree().process_frame
				gpu += RenderingServer.viewport_get_measured_render_time_gpu(rid)
				cpu += RenderingServer.viewport_get_measured_render_time_cpu(rid)
			print("BENCH effetti=%s %s gpu=%.2fms cpu=%.2fms draw=%d prim=%d" % [
				on, name, gpu / 120.0, cpu / 120.0,
				Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
