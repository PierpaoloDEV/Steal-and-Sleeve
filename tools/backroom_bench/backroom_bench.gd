extends Node
## Quanto costa disegnare un capannone pieno (SPEC §6.7, §13): retrobottega di livello 6 con ~190 nastri che
## portano merce, curve comprese, e tutti i macchinari al lavoro. Stampa i millisecondi a fotogramma, da
## confrontare prima e dopo aver cambiato i modelli, a turno e più volte (`blender/README.md`):
##   godot --path . res://tools/backroom_bench/backroom_bench.tscn

const WARM_FRAMES := 240
const FRAMES := 900
const EYES := 1.65

var _run: Run
var _city: City
var _camera: Camera3D
var _frame := 0
var _clock := 0
var _cpu := 0.0
var _gpu := 0.0


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	get_window().size = Vector2i(1920, 1080)
	_run = Run.new_game(143)
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.backroom_level = 6
	_run.upgrades[Upgrades.UNPACKER_ID] = 4
	fill(_run.layout)
	for i in 4000:
		_run.deposit.append(Pack.new(CardSets.base_set(), i))
	for i in 600:
		_run.advance_tick()
	Game.start(_run)
	_city = (load("res://scenes/city/city.tscn") as PackedScene).instantiate() as City
	add_child(_city)
	_city.your_shop.builder.goods.always_draw = true
	_camera = Camera3D.new()
	_camera.fov = 75
	_city.your_shop.builder.add_child(_camera)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)


## Riempie `layout`: quattro linee automatiche, otto file di nastri dei tre tipi e una fila di
## macchinari di ogni tipo.
static func fill(layout: BackroomLayout) -> void:
	for i in 4:
		layout.add("unpacking_line", Vector2i(-9 + i * 6, 14), 2)
	var belts: Array[String] = ["belt", "fast_belt", "express_belt"]
	for row in 8:
		var id := belts[row % 3]
		for x in range(-9, 15):
			if layout.piece_at(Vector2i(x, 6 + row)) == null:
				var last := x == (14 if row % 2 == 0 else -9)
				layout.add(id, Vector2i(x, 6 + row), 2 if last else (1 if row % 2 == 0 else 3))
	var x := -9
	for id: String in ["loading_bay", "unpacker_desk", "robot_arm", "duplicator", "programmable_sorter",
			"rarity_sorter", "collector", "vehicle_belt", "display_feeder", "splitter", "merger", "card_box",
			"shipping_hub", "robot_arm", "unpacker_desk"]:
		layout.add(id, Vector2i(x, 3), 0)
		x += Machines.find(id).footprint.x
		if x > 14:
			break


func _process(_delta: float) -> void:
	_frame += 1
	_camera.make_current()
	# Un giro lento in mezzo alla stanza, ad altezza occhi.
	var turn := TAU * _frame / FRAMES
	_camera.position = Vector3(3.0 + cos(turn) * 6.0, EYES, -14.0 + sin(turn) * 6.0)
	_camera.look_at(_city.your_shop.builder.to_global(Vector3(3.0, 0.4, -14.0)))
	if _frame == WARM_FRAMES:
		_clock = Time.get_ticks_usec()
	if _frame > WARM_FRAMES:
		var viewport := get_viewport().get_viewport_rid()
		_cpu += RenderingServer.viewport_get_measured_render_time_cpu(viewport)
		_gpu += RenderingServer.viewport_get_measured_render_time_gpu(viewport)
	if _frame == WARM_FRAMES + FRAMES:
		var total := (Time.get_ticks_usec() - _clock) / 1000.0 / FRAMES
		print("BENCH pezzi=%d  fotogramma=%.2f ms (%.0f fps)  cpu=%.2f  gpu=%.2f  draw=%d  oggetti=%d  primitive=%d" % [
				_run.layout.pieces.size(), total, 1000.0 / total, _cpu / FRAMES, _gpu / FRAMES,
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME),
				RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
		get_tree().quit()
