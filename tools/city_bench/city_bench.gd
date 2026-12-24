extends Node
## Quanti fotogrammi al secondo fa il gioco vero nei posti dove si sta di più (SPEC §12.6): strada, traverse,
## tuo negozio, un negozio per livello e la Fiera, con tutti i 20 negozi in città. In ogni posto la camera
## fa un giro su se stessa. Con `-- --quality=0` prova la qualità Bassa (1 Media, 2 Alta).
##   godot --path . --disable-vsync res://tools/city_bench/city_bench.tscn

const FairBench := preload("res://tools/fair_bench/fair_bench.gd")
const WARM_FRAMES := 60
const FRAMES := 200
const EYES := 1.65

var _city: City
var _camera: Camera3D
## Nome, centro, negozio (o null) e raggio del giro, in parti del negozio.
var _places: Array[Array] = []
var _place := 0
var _frame := 0
var _clock := 0
var _last := 0
var _worst := 0


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	get_window().size = Vector2i(1920, 1080)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--quality="):
			# Solo per questa prova: le impostazioni salvate non cambiano.
			Settings.values.set_value("quality", int(arg.trim_prefix("--quality=")))
			Settings._apply("quality")
	var run := FairBench.sunday()
	Game.start(run)
	_city = (load("res://scenes/city/city.tscn") as PackedScene).instantiate() as City
	add_child(_city)
	run.open_shop()
	_camera = Camera3D.new()
	_camera.fov = 75
	add_child(_camera)


func _find_places() -> void:
	(_city.get_node("Player") as Player).set_physics_process(false)
	_places = [["strada", Vector3.ZERO, null, 0.0], ["strada, a metà", Vector3(62, 0, 0), null, 0.0],
			["fumetterie", Vector3(62, 0, -80), null, 0.0], ["Galleria", Vector3(114, 0, 80), null, 0.0],
			["tuo negozio", Vector3(0, 0, 12), null, 0.5]]
	for level in range(1, 7):
		for shop in _city.shops:
			if shop.data.level == level:
				_places.append(["negozio di livello %d" % level, Vector3.ZERO, shop, 0.25])
				break
	_places.append(["Fiera", Vector3.ZERO, _city.fair, 0.25])


func _process(_delta: float) -> void:
	if _city.fair == null:
		return
	if _places.is_empty():
		_find_places()
	var place := _places[_place]
	var turn := TAU * _frame / (WARM_FRAMES + FRAMES)
	var around := Vector3(cos(turn), 0, sin(turn)) * (place[3] as float)
	var shop := place[2] as Shop
	var at: Vector3 = place[1] + around if shop == null \
			else shop.to_global(around * Vector3(shop.data.size.x, 0, shop.data.size.y))
	_camera.make_current()
	_camera.global_position = at + Vector3(0, EYES, 0)
	_camera.rotation.y = -turn * 1.5
	(_city.get_node("Player") as Player).global_position = at
	_frame += 1
	var now := Time.get_ticks_usec()
	if _frame == WARM_FRAMES:
		_clock = now
		_worst = 0
	elif _frame > WARM_FRAMES:
		_worst = maxi(_worst, now - _last)
	_last = now
	if _frame == WARM_FRAMES + FRAMES:
		_report((now - _clock) / 1000.0 / FRAMES)


func _report(ms: float) -> void:
	print("BENCH %s  %.2f ms (%.0f fps)  il peggiore %.1f ms  draw=%d" % [_places[_place][0], ms, 1000.0 / ms,
			_worst / 1000.0, RenderingServer.get_rendering_info(
			RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	_place += 1
	_frame = 0
	if _place == _places.size():
		get_tree().quit()
