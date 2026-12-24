extends Node
## Quanto costa la folla della Fiera (SPEC §7.1, §13): la domenica, col tendone in piazza, misura dentro e
## davanti coi visitatori veri (`FairCrowd`) e senza, a turno. Stampa i millisecondi a fotogramma di ogni giro;
## per confrontare due versioni dei modelli va fatta girare prima e dopo, a turno e più volte
## (`blender/README.md`):
##   godot --path . res://tools/fair_bench/fair_bench.tscn

const ROUNDS := 3
const WARM_FRAMES := 150
const FRAMES := 500
const EYES := 1.65
const VIEWS: Array[String] = ["dentro", "piazza"]

var _city: City
var _camera: Camera3D
## Il giro: vista, poi senza e con la folla, `ROUNDS` volte.
var _lap := 0
var _frame := 0
var _clock := 0
var _cpu := 0.0
var _gpu := 0.0


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	get_window().size = Vector2i(1920, 1080)
	var run := sunday(2)
	Game.start(run)
	_city = (load("res://scenes/city/city.tscn") as PackedScene).instantiate() as City
	add_child(_city)
	run.open_shop()
	_camera = Camera3D.new()
	_camera.fov = 75
	add_child(_camera)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)


## Un Run alla sera del sabato nella città numero `city`, con `shops` negozi e la Fiera comprata: aprendo il
## negozio è domenica.
static func sunday(shops := City.all_lots(), city := 1) -> Run:
	var run := Run.new_game(145)
	run.first_day = null
	for i in city - 1:
		run.phase = Run.Phase.EVENING
		run.close_report()
		run.money = run.villa_price()
		run.buy_villa()
		run = run.next_city(CityChange.new(run))
	while run.shops.size() < shops:
		var level := 1 + run.shops.size() % 6
		if run.sets_of_level(level).is_empty():
			# Il Megastore non ha set suoi (§7.1): tiene quello di quando era di livello 5.
			var big := run.shop_at(run.add_shop(ShopData.for_level(5)))
			big.level_up(ShopData.for_level(level), big.card_set, null)
		else:
			run.add_shop(ShopData.for_level(level))
	run.close_shops()
	run.arrive_home()
	run.report = null
	run.day = 6
	run.backroom_level = 6
	run.upgrades[Upgrades.FAIR_ID] = 1
	return run


func _view() -> int:
	return _lap % VIEWS.size()


func _with_crowd() -> bool:
	@warning_ignore("integer_division")
	return _lap / VIEWS.size() % 2 == 1


## Senza, i visitatori non si disegnano e non camminano.
func _show_crowd(shown: bool) -> void:
	var crowd := _city.fair.get_node("Crowd") as FairCrowd
	crowd.process_mode = Node.PROCESS_MODE_INHERIT if shown else Node.PROCESS_MODE_DISABLED
	crowd.visible = shown


func _process(_delta: float) -> void:
	if _city.fair == null:
		return
	if _frame == 0:
		_show_crowd(_with_crowd())
		(_city.get_node("Player") as Player).set_physics_process(false)
	_frame += 1
	_camera.make_current()
	var turn := TAU * _frame / FRAMES
	var at := Vector3(cos(turn) * 8.0, EYES, sin(turn) * 8.0)
	var to := Vector3(0, 1.2, 0)
	if _view() == 1:
		at = Vector3(sin(turn) * 12.0, EYES, 25.5)
		to = Vector3(0, 2.5, 15)
	_camera.global_position = _city.fair.to_global(at)
	_camera.look_at(_city.fair.to_global(to))
	(_city.get_node("Player") as Player).global_position = _city.fair.to_global(Vector3(at.x, 0, at.z))
	if _frame == WARM_FRAMES:
		_clock = Time.get_ticks_usec()
		_cpu = 0.0
		_gpu = 0.0
	if _frame > WARM_FRAMES:
		var viewport := get_viewport().get_viewport_rid()
		_cpu += RenderingServer.viewport_get_measured_render_time_cpu(viewport)
		_gpu += RenderingServer.viewport_get_measured_render_time_gpu(viewport)
	if _frame == WARM_FRAMES + FRAMES:
		_report()


func _report() -> void:
	var total := (Time.get_ticks_usec() - _clock) / 1000.0 / FRAMES
	print("BENCH fiera %s  %s  fotogramma=%.2f ms (%.0f fps)  cpu=%.2f  gpu=%.2f  draw=%d  primitive=%d" % [
			VIEWS[_view()], "con la folla" if _with_crowd() else "senza folla", total, 1000.0 / total,
			_cpu / FRAMES, _gpu / FRAMES,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	_lap += 1
	_frame = 0
	if _lap == VIEWS.size() * 2 * ROUNDS:
		get_tree().quit()
