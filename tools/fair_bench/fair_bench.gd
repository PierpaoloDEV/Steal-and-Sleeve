extends Node
## Quanto costa disegnare la Fiera piena di clienti (SPEC §7.1, §13): la domenica, col tendone in piazza,
## `CROWD` clienti che camminano tra gli scaffali e poi in piazza (di più non ce ne stanno: finiscono i
## parametri d'istanza degli shader). Stampa i millisecondi a fotogramma dentro il tendone e davanti, da confrontare prima e dopo aver cambiato i modelli, a turno e più
## volte (`blender/README.md`):
##   godot --path . res://tools/fair_bench/fair_bench.tscn

const CUSTOMER := preload("res://scenes/npc/visual/customer_model.tscn")
const CROWD := 30
const PEOPLE := 12
const WARM_FRAMES := 150
const FRAMES := 500
const EYES := 1.65
const VIEWS: Array[String] = ["dentro", "piazza"]

var _city: City
var _camera: Camera3D
var _crowd: Array[CustomerModel] = []
var _view := 0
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


## I clienti, sparsi a caso ma sempre uguali: prima nel tendone, poi in piazza.
func _spread(fair: Shop) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 145
	for i in CROWD:
		if _view == 0:
			var model := CUSTOMER.instantiate() as CustomerModel
			fair.add_child(model)
			model.set_person(i % PEOPLE)
			model.set_motion(CharacterModel.Motion.WALK if i % 3 > 0 else CharacterModel.Motion.IDLE)
			_crowd.append(model)
		_crowd[i].position = Vector3(dice.randf_range(-17, 17), 0, dice.randf_range(-12, 12) if _view == 0
				else dice.randf_range(18, 25))
		_crowd[i].rotation.y = dice.randf_range(-PI, PI)


func _process(_delta: float) -> void:
	if _city.fair == null:
		return
	if _frame == 0:
		_spread(_city.fair)
		(_city.get_node("Player") as Player).set_physics_process(false)
	_frame += 1
	_camera.make_current()
	var turn := TAU * _frame / FRAMES
	var at := Vector3(cos(turn) * 8.0, EYES, sin(turn) * 8.0)
	var to := Vector3(0, 1.2, 0)
	if _view == 1:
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
	print("BENCH fiera %s  clienti=%d  fotogramma=%.2f ms (%.0f fps)  cpu=%.2f  gpu=%.2f  draw=%d  primitive=%d" % [
			VIEWS[_view], CROWD, total, 1000.0 / total, _cpu / FRAMES, _gpu / FRAMES,
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	_view += 1
	_frame = 0
	if _view == VIEWS.size():
		get_tree().quit()
