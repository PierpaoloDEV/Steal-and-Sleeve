extends Node
## Quanti fotogrammi al secondo fa il gioco vero nei posti dove si sta di più (SPEC §12.6), con tutti i 20
## negozi in città: strada, traverse, tuo negozio, un negozio per livello, Fiera, la piazzetta della Statua,
## il cancello e l'obiettivo finale. In ogni posto la camera fa un giro su se stessa o guarda in una direzione.
##   godot --path . --disable-vsync res://tools/city_bench/city_bench.tscn -- [opzioni]
## Opzioni (niente viene salvato):
##   --quality=0..2      Bassa, Media, Alta
##   --shadows=0..2      spente, ridotte, complete (senza, come la qualità)
##   --city=1..4         provincia, mare, montagna, tropicale
##   --evening           la sera, coi lampioni accesi (niente negozi per livello né Fiera: sono chiusi)
##   --statue=N          la Statua comprata N volte: da 8 è il monumento nella piazzetta
##   --party             la festa finale, coi fuochi e i coriandoli (è sera)
##   --places=a,b        solo i posti il cui nome comincia così
##   --parts             in ogni posto spegne un pezzo alla volta e dice quanti ms fa risparmiare
##                       (sotto 1 ms circa è rumore)
##   --shots=CARTELLA    invece di misurare salva una foto per posto
## Per ogni posto: ms a fotogramma, il 99° percentile e il peggiore, CPU e GPU della vista (gli specchi e la
## logica del gioco sono fuori), draw call e triangoli in media.

const FairBench := preload("res://tools/fair_bench/fair_bench.gd")
const WARM_FRAMES := 60
## La luce scivola verso quella del posto nuovo in poco più di un secondo: si misura dopo.
const WARM_USEC := 1_500_000
const FRAMES := 200
const PARTY_FRAMES := 800
## Con `--parts`: quante volte si alterna acceso e spento, e i fotogrammi da buttare a ogni cambio.
const PART_ROUNDS := 3
const PART_WARM := 12
const PART_FRAMES := 90
const EYES := 1.65

## Un posto dove misurare. Con `look` a zero la camera gira su se stessa, se no guarda di là con un piccolo
## movimento; `radius` è il raggio del giro (nei negozi in parti del negozio).
class Place:
	var title := ""
	var at := Vector3.ZERO
	var look := Vector3.ZERO
	var radius := 0.0
	var shop: Shop

	func _init(p_title: String, p_at: Vector3, p_look := Vector3.ZERO, p_radius := 0.0, p_shop: Shop = null) -> void:
		title = p_title
		at = p_at
		look = p_look
		radius = p_radius
		shop = p_shop


## Le misure di una serie di fotogrammi.
class Sample:
	var times := PackedFloat64Array()
	var cpu := 0.0
	var gpu := 0.0
	var draws := 0.0
	var triangles := 0.0

	func add(ms: float, viewport: RID) -> void:
		times.append(ms)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(viewport) + RenderingServer.get_frame_setup_time_cpu()
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(viewport)
		draws += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		triangles += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)

	func mean() -> float:
		var sum := 0.0
		for ms in times:
			sum += ms
		return sum / times.size()

	func _to_string() -> String:
		var sorted := times.duplicate()
		sorted.sort()
		return "%.2f ms (%.0f fps)  p99 %.1f  il peggiore %.1f ms  cpu=%.2f  gpu=%.2f  draw=%.0f  tri=%.0f" % [mean(),
				1000.0 / mean(), sorted[int(sorted.size() * 0.99)], sorted[-1], cpu / times.size(), gpu / times.size(),
				draws / times.size(), triangles / times.size()]


var _city: City
var _camera: Camera3D
var _options := {}
var _tag := ""


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	get_window().size = Vector2i(1920, 1080)
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=")
		_options[parts[0]] = parts[1] if parts.size() > 1 else ""
	if _options.has("quality"):
		# Solo per questa prova: le impostazioni salvate non cambiano.
		Settings.values.set_value("quality", int(_options.quality))
		Settings._apply("quality")
	var shadows := int(_options.get("shadows", Settings.get_value("quality")))
	Settings.values.set_value("shadows", shadows)
	Settings._apply("shadows")
	var run := FairBench.sunday(City.all_lots(), int(_options.get("city", "1")))
	if _options.has("statue"):
		run.prestige.bonuses[PrestigeBonuses.STATUE_ID] = int(_options.statue)
	Game.start(run)
	_city = (load("res://scenes/city/city.tscn") as PackedScene).instantiate() as City
	add_child(_city)
	if not _is_evening():
		run.open_shop()
	_camera = Camera3D.new()
	_camera.fov = 75
	add_child(_camera)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	_tag = "citta=%s %s" % [_options.get("city", "1"), "sera" if _is_evening() else "giorno"]
	_run()


func _is_evening() -> bool:
	return _options.has("evening") or _options.has("party")


func _run() -> void:
	for i in 10:
		await get_tree().process_frame
	_player().set_physics_process(false)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	print("BENCH_INFO %s  qualita=%d  ombre=%d  finestra=%s  scheda=%s" % [_tag, Settings.get_value("quality"), Settings.get_value("shadows"),
			get_viewport().get_visible_rect().size, RenderingServer.get_video_adapter_name()])
	if _options.has("party"):
		await _start_party()
	for place in _places():
		if not _is_wanted(place.title):
			continue
		await _warm(place)
		if _options.has("shots"):
			_stand(place, 0.0)
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_jpg("%s/%s %s.jpg" % [_options.shots, _tag.validate_filename(), place.title])
			continue
		if _options.has("parts"):
			await _measure_parts(place)
		else:
			var sample := await _measure(place, PARTY_FRAMES if _options.has("party") else FRAMES, true)
			print("BENCH %s | %s | %s" % [_tag, place.title, sample])
	get_tree().quit()


func _is_wanted(title: String) -> bool:
	if not _options.has("places"):
		return true
	return Array((_options.places as String).split(",")).any(func(start: String) -> bool: return title.begins_with(start))


func _player() -> Player:
	return _city.get_node("Player") as Player


func _places() -> Array[Place]:
	var out: Array[Place] = []
	var east := Vector3.RIGHT
	if not _options.has("party"):
		out.append_array([Place.new("strada", Vector3.ZERO), Place.new("strada, a metà", Vector3(62, 0, 0)),
				Place.new("strada verso il cancello", Vector3(31, 0, 0), east),
				Place.new("strada verso la piazzetta", Vector3(31, 0, 0), -east),
				Place.new("fumetterie", Vector3(62, 0, -80)), Place.new("Galleria", Vector3(114, 0, 80)),
				Place.new("tuo negozio", Vector3(0, 0, 12), Vector3.ZERO, 0.5)])
		if not _is_evening():
			for level in range(1, 7):
				for shop in _city.shops:
					if shop.data.level == level:
						out.append(Place.new("negozio di livello %d" % level, Vector3.ZERO, Vector3.ZERO, 0.25, shop))
						break
			out.append(Place.new("Fiera", Vector3.ZERO, Vector3.ZERO, 0.25, _city.fair))
		# La piazzetta c'è dalla #146: per confrontare con prima la si salta.
		if _city.has_node("Scenery/WestSquare"):
			out.append_array([Place.new("piazzetta", Vector3(-27, 0, 0), Vector3.ZERO, 6.0),
					Place.new("piazzetta verso la strada", Vector3(-40, 0, 3), east)])
		out.append(Place.new("davanti al cancello", Vector3(113, 0, 0), east))
	# Il vialetto e la vista della festa, che ogni obiettivo ha.
	var driveway := _city.get_node("Scenery/Hill/Driveway") as Path3D
	var length := driveway.curve.get_baked_length()
	for spot: Array in [["obiettivo, vialetto", 0.45], ["obiettivo, in cima", 1.0]]:
		out.append(Place.new(spot[0], driveway.to_global(driveway.curve.sample_baked(length * spot[1]))))
	var view := (_city.get_node("Scenery/Hill/Party/ViewSpot") as Node3D).global_position
	var goal := (_city.get_node("Scenery/Hill/Party/LookSpot") as Node3D).global_position
	out.append(Place.new("obiettivo, veduta", view + Vector3.DOWN * EYES, goal - view))
	return out


## La camera (e il giocatore, che decide luce e cosa si disegna) in `place`; `turn` va da 0 a 1.
func _stand(place: Place, turn: float) -> void:
	var angle := TAU * turn
	var around := Vector3(cos(angle), 0, sin(angle)) * place.radius
	var at := place.at + around
	if place.shop != null:
		at = place.shop.to_global(around * Vector3(place.shop.data.size.x, 0, place.shop.data.size.y))
	if _camera.get_viewport().get_camera_3d() != _camera:
		_camera.make_current()
	_camera.global_position = at + Vector3(0, EYES, 0)
	if place.look == Vector3.ZERO:
		_camera.rotation = Vector3(0, -angle * 1.5, 0)
	else:
		_camera.look_at(_camera.global_position + place.look.rotated(Vector3.UP, sin(angle) * 0.35))
	_player().global_position = at


func _warm(place: Place) -> void:
	var start := Time.get_ticks_usec()
	var frame := 0
	while frame < WARM_FRAMES or Time.get_ticks_usec() - start < WARM_USEC:
		_stand(place, float(frame % WARM_FRAMES) / WARM_FRAMES)
		await get_tree().process_frame
		frame += 1


func _measure(place: Place, frames: int, whole_turn: bool) -> Sample:
	var out := Sample.new()
	var viewport := get_viewport().get_viewport_rid()
	var last := 0
	# Il primo fotogramma dà solo l'ora di partenza.
	for frame in frames + 1:
		_stand(place, float(frame) / frames if whole_turn else 0.0)
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		if frame > 0:
			out.add((now - last) / 1000.0, viewport)
		last = now
	return out


# --- un pezzo alla volta (`--parts`) ------------------------------------------------------

## Tutto acceso e senza un pezzo, a turno e sullo stesso giro della camera.
func _measure_parts(place: Place) -> void:
	# Le traverse si riaccendono da sole a ogni passo: la città si ferma, il resto va avanti.
	_city.set_physics_process(false)
	var parts := _parts()
	for part: String in parts:
		var things: Array = parts[part]
		if things.is_empty():
			continue
		var saved := PackedFloat64Array()
		var full: Sample
		var without: Sample
		for i in PART_ROUNDS:
			await _measure(place, PART_WARM, true)
			full = await _measure(place, PART_FRAMES, true)
			var before := _switch_off(things)
			await _measure(place, PART_WARM, true)
			without = await _measure(place, PART_FRAMES, true)
			_put_back(things, before)
			saved.append(full.mean() - without.mean())
		saved.sort()
		var frames := float(PART_FRAMES)
		print("PART %s | %s | senza %s | %.2f ms -> %.2f | risparmio %.2f (da %.2f a %.2f) | cpu %.2f | gpu %.2f | draw %.0f | tri %.0f" % [
				_tag, place.title, part, full.mean(), without.mean(), saved[PART_ROUNDS / 2], saved[0], saved[-1],
				(full.cpu - without.cpu) / frames, (full.gpu - without.gpu) / frames,
				(full.draws - without.draws) / frames, (full.triangles - without.triangles) / frames])
	_city.set_physics_process(true)


## I pezzi da spegnere: per ognuno le terne nodo (o risorsa), proprietà, valore da spento.
func _parts() -> Dictionary:
	var scenery := "Scenery/"
	var roofs: Array[String] = []
	for edge: String in ["", "/HomeWest", "/HomeSouth"]:
		roofs.append(scenery + "Edges" + edge + "/Roofs")
		roofs.append(scenery + "Edges" + edge + "/ThemeRoofs")
	var lamps: Array[Node] = []
	var lights: Array[Node] = []
	for i in range(1, 6):
		var lamp := _city.get_node_or_null(scenery + "StreetLamps/Square%d" % i)
		if lamp != null:
			lamps.append(lamp)
			lights.append(lamp.get_node("Light"))
	var shops: Array[Node] = []
	shops.assign(_city.shops)
	if _city.fair != null:
		shops.append(_city.fair)
	var hud: Array[Node] = _city.find_children("*", "CanvasLayer", true, false)
	var environment := _city.lighting.environment
	var out := {
		"obiettivo": _hide(_nodes([scenery + "Hill"])),
		"cancello": _hide(_nodes([scenery + "Edges/Gate"])),
		"tetti ai bordi": _hide(_nodes(roofs)),
		"arredo del tema": _hide(_nodes([scenery + "Decor"])),
		"modello della piazzetta": _hide(_nodes([scenery + "SquareModel", scenery + "ThemeSquare", scenery + "WestSquare"])),
		"case della piazzetta": _hide(_nodes(["StreetHouses/West", "StreetHouses/SquareNorth", "StreetHouses/SquareSouth",
				"StreetHouses/SquareNorthEast", "StreetHouses/SquareSouthEast"])),
		"lampioni della piazzetta": _hide(lamps),
		"ombre dei lampioni della piazzetta": _set_all(lights.filter(func(light: Light3D) -> bool:
			return light.shadow_enabled), "shadow_enabled", false),
		"Statua": _hide([_city.statue]),
		"negozi": _hide(shops),
		"palazzine": _hide(_nodes(["Lots", "StreetHouses"])),
		"arredo della strada": _hide(_nodes([scenery + "StreetFurniture"])),
		"tuo negozio": _hide([_city.your_shop]),
		"HUD": _hide(hud),
		"ombra del sole": [[_city.get_node("Sun"), "shadow_enabled", false]],
		"SSAO, SSIL e bagliore": [[environment, "ssao_enabled", false], [environment, "ssil_enabled", false],
				[environment, "glow_enabled", false]],
		"antialiasing": [[get_viewport(), "msaa_3d", Viewport.MSAA_DISABLED]],
		"logica della città": [[_city, "process_mode", Node.PROCESS_MODE_DISABLED]],
	}
	return out


func _nodes(paths: Array) -> Array[Node]:
	var out: Array[Node] = []
	for path: String in paths:
		var node := _city.get_node_or_null(path)
		if node != null:
			out.append(node)
	return out


func _hide(nodes: Array) -> Array:
	return _set_all(nodes, "visible", false)


func _set_all(nodes: Array, property: String, value: Variant) -> Array:
	return nodes.map(func(node: Node) -> Array: return [node, property, value])


func _switch_off(things: Array) -> Array:
	var before := things.map(func(thing: Array) -> Variant: return thing[0].get(thing[1]))
	for thing: Array in things:
		thing[0].set(thing[1], thing[2])
	return before


func _put_back(things: Array, before: Array) -> void:
	for i in things.size():
		things[i][0].set(things[i][1], before[i])


# --- la festa -----------------------------------------------------------------------------

## Compra l'obiettivo e aspetta che il cancello si apra: da lì la salita è libera, coi fuochi e i coriandoli.
func _start_party() -> void:
	var run := Game.run
	run.money = run.villa_price()
	_player().global_position = City.gate_position() + Vector3.LEFT * 3.0
	_city._buy_villa()
	while _city.finale.stage != VillaFinale.Stage.CLIMB:
		await get_tree().process_frame
	_tag += " festa"
