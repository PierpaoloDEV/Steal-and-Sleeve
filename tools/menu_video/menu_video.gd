extends Node
## Registra il video dietro al menu principale (SPEC §10): quattro riprese lente della prima città tutta
## aperta (strada, traversa dei fumetti, Galleria, Fiera), unite da dissolvenze anche tra l'ultima e la prima,
## così il giro si ripete senza stacchi. Da rifare quando cambia la grafica della città.
## Si fa in due passi, dalla cartella del progetto:
##   godot --path . --audio-driver Dummy --fixed-fps 30 res://tools/menu_video/menu_video.tscn -- riprese
##   godot --path . --audio-driver Dummy --fixed-fps 30 --write-movie assets/video/menu_city.ogv res://tools/menu_video/menu_video.tscn -- monta
## Il primo gira la città e scrive i fotogrammi (1,3 GB, da cancellare dopo) in user://menu_video, fuori dal
## progetto perché Godot non li importi; il secondo li monta e scrive anche l'immagine ferma.
## Per il secondo copia prima tools/menu_video/override.cfg nella cartella del progetto e toglilo appena finito:
## è l'unico modo di dire a Godot quanto è grande il filmato e quanto comprimerlo.
## Con `-- prove` si scatta solo l'inizio e la fine di ogni ripresa, per cambiare inquadratura; coi nomi in fondo
## (`-- riprese strada fiera`) si girano solo quelle.
## Niente viene salvato: le partite e le impostazioni vere non si toccano.

const FairBench := preload("res://tools/fair_bench/fair_bench.gd")
const CITY := "res://scenes/city/city.tscn"
const FRAMES_DIR := "user://menu_video"
const STILL := "res://assets/video/menu_city.webp"
const SIZE := Vector2i(1920, 1080)
const FPS := 30
## Ogni quanto comincia una ripresa, e quanto si sovrappone alla prossima, in fotogrammi.
const SHOT := 10 * FPS
const FADE := FPS
## Prima di riprendere si lascia riempire il posto di gente.
const WARM := 5 * FPS
const FOV := 60.0
## Più fine e poi rimpicciolita: bordi e ombre non sfarfallano nel video.
const SUPERSAMPLE := 1.5
## Ogni ripresa: da dove a dove va la telecamera, e cosa guarda all'inizio e alla fine. Quella nella Fiera è
## nelle coordinate del tendone.
const SHOTS: Array[Dictionary] = [
	{"name": "strada", "from": Vector3(10, 8.5, 3.5), "to": Vector3(22, 7.5, 2.5),
			"look": Vector3(75, 3, -1), "look_to": Vector3(87, 3, -1)},
	{"name": "fumetti", "from": Vector3(63.5, 3.3, -57), "to": Vector3(62.5, 3.3, -68),
			"look": Vector3(61, 3, -110), "look_to": Vector3(61.5, 3, -121)},
	{"name": "galleria", "from": Vector3(112, 3.4, 57), "to": Vector3(112.6, 3.4, 68),
			"look": Vector3(114.5, 3.2, 110), "look_to": Vector3(114.3, 3.2, 121)},
	{"name": "fiera", "from": Vector3(9, 3.2, 9), "to": Vector3(4, 3.2, 9.5),
			"look": Vector3(-3, 1.6, -3), "look_to": Vector3(-6, 1.6, -3), "fair": true},
]

var _run: Run
var _under: TextureRect
var _over: TextureRect
## Il fotogramma del montaggio; -1 quando non si monta.
var _cut := -1


func _ready() -> void:
	# Le impostazioni di chi registra non contano, e non si riscrivono.
	Settings.path = "user://menu_video_settings.cfg"
	var root := get_window()
	root.mode = Window.MODE_WINDOWED
	root.borderless = true
	root.content_scale_factor = 1.0
	root.size = SIZE
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var args := OS.get_cmdline_user_args()
	if "monta" in args:
		_start_cut()
	else:
		await _shoot_all("prove" in args)
		get_tree().quit()


func _shoot_all(only_ends: bool) -> void:
	Settings.set_value("quality", 2)
	Settings.set_value("shadows", GameSettings.SHADOWS_FULL)
	get_window().scaling_3d_scale = SUPERSAMPLE
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FRAMES_DIR))
	_run = FairBench.sunday()
	# Senza una partita scelta (`SaveSystem.slot` 0) non si scrive nessun salvataggio.
	Game.start(_run)
	var city := (load(CITY) as PackedScene).instantiate() as City
	add_child(city)
	_run.open_shop()
	for street in _run.ribbons_cut.size():
		_run.ribbons_cut[street] = true
	var camera := Camera3D.new()
	camera.fov = FOV
	add_child(camera)
	var player := city.get_node("Player") as Player
	player.process_mode = Node.PROCESS_MODE_DISABLED
	player.visible = false
	while city.fair == null:
		await get_tree().process_frame
	# Le due insegne che cambiano con la lingua restano senza scritta: il video è uno per tutte.
	for sign_words: Label3D in city.find_children("*", "Label3D", true, false):
		if sign_words.text in ["VILLA_FOR_SALE", RunShop.FAIR_NAME]:
			sign_words.visible = false
	var args := OS.get_cmdline_user_args()
	for i in SHOTS.size():
		# Coi nomi delle riprese in fondo al comando si girano solo quelle.
		if args.size() > 1 and not SHOTS[i].name in args:
			continue
		await _shoot(city, player, camera, i, only_ends)


func _shoot(city: City, player: Player, camera: Camera3D, index: int, only_ends: bool) -> void:
	var shot := SHOTS[index]
	var space := city.fair.global_transform if shot.has("fair") else Transform3D.IDENTITY
	var last := SHOT + FADE - 1
	var frames := range(-WARM, last + 1)
	if only_ends:
		frames = range(-FPS, 1) + range(last - 5, last + 1)
	var layers := city.find_children("*", "CanvasLayer", true, false)
	for frame: int in frames:
		var along := maxf(frame, 0.0) / last
		var at: Vector3 = space * (shot.from as Vector3).lerp(shot.to, along)
		camera.global_position = at
		camera.look_at(space * (shot.look as Vector3).lerp(shot.look_to, along))
		camera.make_current()
		# La città disegna quello che si vede da dove sta il giocatore.
		player.global_position = Vector3(at.x, 0, at.z)
		_run.ticks_left = _run.day_ticks
		for layer: CanvasLayer in layers:
			layer.visible = false
		await RenderingServer.frame_post_draw
		if frame >= 0 and (not only_ends or frame in [0, last]):
			get_viewport().get_texture().get_image().save_jpg(_frame_path(index, frame), 0.97)
		await get_tree().process_frame
	print("MENU_VIDEO ripresa ", shot.name)


func _frame_path(shot: int, frame: int) -> String:
	return ProjectSettings.globalize_path("%s/%s_%03d.jpg" % [FRAMES_DIR, SHOTS[shot].name, frame])


func _start_cut() -> void:
	_under = _screen()
	_over = _screen()
	_cut = 0
	_show_cut()
	_save_still()


func _save_still() -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_webp(ProjectSettings.globalize_path(STILL), true, 0.9)


func _screen() -> TextureRect:
	var out := TextureRect.new()
	out.set_anchors_preset(Control.PRESET_FULL_RECT)
	out.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	# Un filo oltre lo schermo: l'ultima riga di pixel della ripresa 3D è scura.
	for side: Side in [SIDE_LEFT, SIDE_TOP]:
		out.set_offset(side, -4.0)
	for side: Side in [SIDE_RIGHT, SIDE_BOTTOM]:
		out.set_offset(side, 4.0)
	add_child(out)
	return out


func _process(_delta: float) -> void:
	if _cut < 0:
		return
	_cut += 1
	if _cut >= SHOTS.size() * SHOT:
		_cut = -1
		get_tree().quit()
		return
	_show_cut()


## Si comincia a dissolvenza finita, così il primo fotogramma è pulito e fa anche da immagine ferma.
func _show_cut() -> void:
	var at := (_cut + FADE) % (SHOTS.size() * SHOT)
	@warning_ignore("integer_division")
	var shot := at / SHOT
	var frame := at % SHOT
	_under.texture = _frame(shot, frame)
	_over.visible = frame < FADE
	if _over.visible:
		_over.texture = _frame(posmod(shot - 1, SHOTS.size()), SHOT + frame)
		_over.modulate.a = 1.0 - (frame + 1.0) / (FADE + 1.0)


func _frame(shot: int, frame: int) -> ImageTexture:
	return ImageTexture.create_from_image(Image.load_from_file(_frame_path(shot, frame)))
