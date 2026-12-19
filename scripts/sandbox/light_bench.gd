extends Node
## Banco di prova della luce (#93): la città con tutti gli 8 negozi, per fare gli screenshot
## dei preset e misurare quanto costa la luce sulla scheda video.
## Si lancia con la finestra (non headless), per esempio:
##   godot --path . --resolution 1920x1080 res://scenes/sandbox/light_bench.tscn -- --out=C:/tmp/luce --shots --bench
## `--shots` salva un PNG per ogni inquadratura, di giorno e di sera; `--bench` misura il tempo
## di GPU e gli fps nella strada con e senza illuminazione globale (SDFGI) e senza effetti, e
## scrive `bench.md` nella cartella di `--out`. Finito, il gioco si chiude.

const CITY_SCENE := preload("res://scenes/city/city.tscn")
const LEVEL_1 := preload("res://data/shops/shop_level_1.tres")
const LEVEL_2 := preload("res://data/shops/shop_level_2.tres")
## Quanti fotogrammi lasciar passare prima di uno scatto (luce che si assesta, SDFGI che
## si costruisce) e su quanti misurare.
const SETTLE_FRAMES := 150
const MEASURE_FRAMES := 300

var _out := "user://light_bench"
var _city: City
var _player: Player
var _vp: RID


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.trim_prefix("--out=")
	DirAccess.make_dir_recursive_absolute(_out)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var run := Run.new_game()
	while run.shops.size() < City.LOT_ORDER.size():
		run.add_shop(LEVEL_2 if run.shops.size() % 2 == 0 else LEVEL_1)
	Game.start(run)
	_city = CITY_SCENE.instantiate()
	add_child(_city)
	_player = _city.get_node("Player") as Player
	_vp = get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(_vp, true)
	# Niente HUD negli scatti.
	for layer in _city.find_children("*", "CanvasLayer", true, false):
		(layer as CanvasLayer).visible = false
	_run_bench.call_deferred()


func _run_bench() -> void:
	var args := OS.get_cmdline_user_args()
	if "--shots" in args:
		await _shots("giorno")
	if "--bench" in args:
		await _bench()
	if "--shots" in args:
		_city.run.close_shops()
		_put(_city.your_shop.home_spot(), _city.your_shop.home_spot() + Vector3(0, 0, -3))
		await _frames(30)
		_city.run.arrive_home()
		await _frames(120)
		await _shots("sera")
	get_tree().quit()


## Le inquadrature: la strada dalla tua porta verso la villa, dentro il primo negozio e
## dentro il tuo negozio. Di sera i negozi sono chiusi: si guarda la facciata da fuori.
func _shots(time: String) -> void:
	var door := City.YOUR_DOOR
	_put(door + Vector3(1, 0, -2.5), door + Vector3(40, 1.0, -9))
	await _snap("%s_strada" % time)
	_put(Vector3(60, 0, 0), Vector3(20, 1.5, 0))
	await _snap("%s_strada_indietro" % time)
	var shop := _city.shops[0]
	if time == "giorno":
		var inside := shop.door_inside()
		var back := shop.global_transform * Vector3(0, 1.0, -6)
		_put(inside, back)
		await _snap("%s_negozio" % time)
	else:
		_put(shop.sidewalk() + Vector3(0, 0, -5), shop.door_point())
		await _snap("%s_facciata" % time)
	var home := _city.your_shop.home_spot()
	_put(home, home + Vector3(0, 0.2, 4))
	await _snap("%s_tuo_negozio" % time)


func _snap(file: String) -> void:
	await _frames(SETTLE_FRAMES)
	var image := get_viewport().get_texture().get_image()
	image.save_png(_out.path_join(file + ".png"))
	print("scatto: ", file)


## Il costo della luce nella strada, guardando tutta la via con i negozi.
func _bench() -> void:
	var door := City.YOUR_DOOR
	_put(door + Vector3(1, 0, -2.5), door + Vector3(40, 1.0, -9))
	var world := _city.get_node("Environment") as WorldEnvironment
	var env := world.environment
	var lines: Array[String] = [
		"# Banco di prova della luce",
		"",
		"%s · %s · %s" % [
			RenderingServer.get_video_adapter_name(),
			str(get_viewport().get_visible_rect().size),
			Time.get_datetime_string_from_system()],
		"",
		"| Configurazione | GPU ms (media) | GPU ms (95°) | CPU render ms | logica ms | fps |",
		"|---|---|---|---|---|---|",
	]
	# Due giri, per non dare la colpa del primo fotogramma a una configurazione sola.
	var configs := [
		"preset", "preset + SDFGI", "lampade senza ombre", "senza effetti",
		"preset", "preset + SDFGI", "lampade senza ombre", "senza effetti",
	]
	for config: String in configs:
		env.sdfgi_enabled = config.ends_with("SDFGI")
		var effects := config != "senza effetti"
		env.ssao_enabled = effects
		env.ssil_enabled = effects
		env.glow_enabled = effects
		for group in [&"shop_lamps", &"your_shop_lamps"]:
			for lamp: Light3D in get_tree().get_nodes_in_group(group):
				lamp.shadow_enabled = config.begins_with("preset")
		await _frames(SETTLE_FRAMES)
		var gpu: Array[float] = []
		var cpu: Array[float] = []
		var logic: Array[float] = []
		var start := Time.get_ticks_usec()
		for i in MEASURE_FRAMES:
			await get_tree().process_frame
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(_vp))
			cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(_vp))
			logic.append((Performance.get_monitor(Performance.TIME_PROCESS) + Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)) * 1000.0)
		var seconds := (Time.get_ticks_usec() - start) / 1000000.0
		gpu.sort()
		lines.append("| %s | %.2f | %.2f | %.2f | %.2f | %.0f |" % [
			config, _mean(gpu), gpu[int(gpu.size() * 0.95)], _mean(cpu), _mean(logic),
			MEASURE_FRAMES / seconds])
		print(lines[-1])
	env.sdfgi_enabled = false
	env.ssao_enabled = true
	env.ssil_enabled = true
	env.glow_enabled = true
	var file := FileAccess.open(_out.path_join("bench.md"), FileAccess.WRITE)
	file.store_string("\n".join(lines) + "\n")


func _put(at: Vector3, look_at_point: Vector3) -> void:
	_player.global_position = at
	_player.velocity = Vector3.ZERO
	_player.face(look_at_point)


func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame


static func _mean(values: Array[float]) -> float:
	var sum := 0.0
	for v in values:
		sum += v
	return sum / maxf(values.size(), 1)
