class_name PinBoard
extends Node3D
## La **Bacheca** (SPEC §2.2, §2.3): il pannello di sughero appeso sopra il banco da lavoro.
## - **Il Foglietto** ci sta quando non è in mano: a inizio partita, prima di staccarlo, e quando le
##   cinque cose sono tutte cancellate. Ha il suo angolo e non occupa posti.
## - **Le Polaroid** stanno in 12 posti, le altre nella scatola lì accanto. Quelle del giorno la sera
##   sono già appese; quelle della sera arrivano con un clic e un lampo leggero e si sviluppano in
##   pochi secondi, senza fermare niente. Le immagini le fa `PolaroidStudio`.
## - **Di sera "[E] Guarda la Bacheca"** la apre in primo piano (`PinBoardPanel`).
## L'aspetto sta in `pin_board.tscn` e `polaroid.tscn` (§12.6): l'origine è al centro del pannello e
## il fronte guarda +Z, verso chi sta al banco. La scena non tocca i dati: legge il Run e si rimette
## in pari.

const SCENE := preload("res://scenes/home/visual/pin_board.tscn")
const PHOTO_SCENE := preload("res://scenes/home/visual/polaroid.tscn")
## Il Foglietto appeso: un foglio a righe, poco storto, in alto a sinistra.
const NOTE_SIZE := Vector2(0.15, 0.2)
## Quanto ci mette il Foglietto a volare dalla Bacheca alla mano, all'inizio.
const TAKE_SECONDS := 0.7
## Dove sta chi guarda la Bacheca, a terra e davanti al banco.
const FRONT_DISTANCE := 1.5
const FLOOR_DROP := 1.55
## Quanto ci mette una foto a svilupparsi davanti a te.
const DEVELOP_SECONDS := 4.0
## Il lampo: leggero, e quasi niente con "Riduci i lampi" (§10.2).
const FLASH_ENERGY := 2.2
const FLASH_REDUCED := 0.15
const FLASH_SECONDS := 0.35
const FLASH_RANGE := 9.0
## Di giorno le foto si preparano solo se sei vicino: mentre rubi non c'è niente da vedere.
const NEAR := 14.0

var run: Run
## Il Foglietto appeso (anche mentre vola verso la mano).
var note: Node3D
## Chi prepara le immagini: le usano anche i titoli di coda.
var studio: PolaroidStudio
var panel: PinBoardPanel
## Se il lampo deve aspettare: il banco sta ancora girando le carte, e la foto le svelerebbe.
var hold := Callable()

var _visual: Node3D
var _use: Interactable
var _player: Player
var _flying: Tween
var _flash: OmniLight3D
var _click: AudioStreamPlayer3D
## Le Polaroid appese, per foto, e la parte di ognuna già sviluppata.
var _prints := {}
var _developed := {}


func setup(p_run: Run) -> void:
	run = p_run
	_build()
	_sync()


func _process(delta: float) -> void:
	if run == null:
		return
	_sync()
	_develop(delta)


## Se il Foglietto è appeso qui adesso: il primo giorno c'è ancora, e non è in mano.
func note_pinned() -> bool:
	var first := run.first_day_here()
	return first != null and (not first.note_taken or first.finished())


## Dove sta chi guarda la Bacheca (nel mondo): a terra, davanti al banco da lavoro.
func front_spot() -> Vector3:
	return to_global(Vector3(0, -FLOOR_DROP, FRONT_DISTANCE))


## Il Foglietto si stacca e vola verso `camera` (§2.2); `done` quando è in mano. Il primo
## giorno lo segna subito come staccato, così salvando a metà non si riattacca.
func take_note(camera: Camera3D, done: Callable) -> void:
	var first := run.first_day_here()
	if first == null or first.note_taken:
		return
	first.note_taken = true
	if _flying != null:
		_flying.kill()
	note.visible = true
	var target := camera.global_position - camera.global_basis.z * 0.3 if camera != null \
			else note.global_position
	_flying = create_tween()
	_flying.tween_property(note, "global_position", target, TAKE_SECONDS) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	_flying.parallel().tween_property(note, "scale", Vector3.ONE * 0.4, TAKE_SECONDS)
	_flying.tween_callback(func() -> void:
		note.visible = false
		note.transform = _spot("NoteSpot")
		done.call())


func is_taking() -> bool:
	return _flying != null and _flying.is_running()


# --- le Polaroid --------------------------------------------------------------------------------

## Se la Bacheca è in primo piano.
func is_open() -> bool:
	return panel.visible


## Porta la Bacheca in primo piano per `player`, che resta fermo finché non la chiude.
func open_for(player: Player) -> void:
	if not _can_open():
		return
	_player = player
	player.lock()
	panel.open(run, studio)


## Le foto da vedere adesso, sulla Bacheca e nella scatola: quelle appena scattate aspettano il lampo.
func visible_photos() -> Array[Polaroid]:
	return run.polaroids.photos.filter(func(p: Polaroid) -> bool:
		return run.can_see_polaroid(p) and not run.polaroids.is_fresh(p))


## La Polaroid appesa di `photo`; null se non è sulla Bacheca.
func print_of(photo: Polaroid) -> Node3D:
	return _prints.get(photo)


## Quanto è sviluppata `photo`, da 0 a 1.
func developed(photo: Polaroid) -> float:
	return _developed.get(photo, 0.0)


## Se il lampo è acceso adesso.
func is_flashing() -> bool:
	return _flash.light_energy > 0.0


func _can_open() -> bool:
	return run.is_evening() and not is_open() and not visible_photos().is_empty()


func _sync() -> void:
	if not is_taking():
		note.visible = note_pinned()
	if run.polaroids.has_fresh() and not (hold.is_valid() and hold.call()):
		_snap(run.polaroids.take_fresh())
	var shown := visible_photos()
	for photo: Polaroid in _prints.keys():
		if not shown.has(photo):
			(_prints[photo] as Node3D).queue_free()
			_prints.erase(photo)
	# Dalla scatola spunta solo l'ultima messa dentro.
	var peeking: Polaroid = null
	for photo in shown:
		if photo.spot == Polaroid.IN_BOX:
			peeking = photo
	for photo in shown:
		var up := photo.spot != Polaroid.IN_BOX or photo == peeking
		if not _prints.has(photo):
			if not up:
				continue
			_prints[photo] = _hang(photo)
		var sheet: Node3D = _prints[photo]
		sheet.visible = up
		sheet.transform = _spot("PhotoSpot%d" % photo.spot) if photo.spot != Polaroid.IN_BOX \
				else _spot("Box") * _spot("Box/BoxSpot")
		(sheet.get_node("Pin") as Node3D).visible = photo.spot != Polaroid.IN_BOX
		(sheet.get_node("Caption") as Label3D).text = photo.caption()
	_use.enabled = _can_open()


## Clic e lampo: le foto `fresh` si appendono ancora grigie e si sviluppano da sole.
func _snap(fresh: Array[Polaroid]) -> void:
	for photo in fresh:
		_developed[photo] = 0.0
	_flash.light_energy = FLASH_ENERGY * (FLASH_REDUCED if _reduced_flashes() else 1.0)
	create_tween().tween_property(_flash, "light_energy", 0.0, FLASH_SECONDS).set_ease(Tween.EASE_OUT)
	if DisplayServer.get_name() != "headless":
		_click.play()


## L'impostazione "Riduci i lampi", se il gioco ce l'ha.
static func _reduced_flashes() -> bool:
	return GameSettings.FIELDS.has("reduce_flashes") and Settings.get_value("reduce_flashes")


## Le immagini arrivate finiscono sulle Polaroid; quelle scattate adesso si sviluppano piano.
func _develop(delta: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if not run.is_evening() and (camera == null or camera.global_position.distance_to(global_position) > NEAR):
		return
	# Quelle in fondo alla scatola si preparano lo stesso: aprendola ci sono già.
	for photo in visible_photos():
		if not _prints.has(photo):
			studio.texture(photo)
	for photo: Polaroid in _prints:
		var now: float = _developed.get(photo, -1.0)
		if now >= 1.0:
			continue
		var film := (_prints[photo].get_node("Photo") as MeshInstance3D).material_override as ShaderMaterial
		if studio.is_working():
			var texture := studio.texture(photo)
			if texture == null:
				continue
			film.set_shader_parameter("photo", texture)
		# Le altre erano già appese: niente attesa.
		now = 1.0 if now < 0.0 else minf(1.0, now + delta / DEVELOP_SECONDS)
		_developed[photo] = now
		film.set_shader_parameter("developed", now)


func _hang(photo: Polaroid) -> Node3D:
	var sheet: Node3D = PHOTO_SCENE.instantiate()
	(sheet.get_node("Caption") as Label3D).font = Cartoleria.hand_font()
	# Tornata dalla scatola, la sua immagine c'è già: basta rimetterla.
	if _developed.get(photo, 0.0) >= 1.0:
		_developed.erase(photo)
	add_child(sheet)
	return sheet


func _on_used(by: Node) -> void:
	if by is Player:
		open_for(by as Player)


func _on_closed(changed: bool) -> void:
	if _player != null:
		_player.unlock()
		_player = null
	if changed:
		SaveSystem.save_now()


func _spot(id: String) -> Transform3D:
	return (_visual.get_node(id) as Node3D).transform


func _build() -> void:
	_visual = SCENE.instantiate()
	_visual.name = "Visual"
	add_child(_visual)
	_use = Interactable.new()
	_use.name = "Interactable"
	_use.prompt_key = "PIN_BOARD_LOOK"
	_use.enabled = false
	_use.interacted.connect(_on_used)
	_visual.get_node("Board").add_child(_use)
	studio = PolaroidStudio.new()
	studio.name = "Studio"
	add_child(studio)
	studio.setup(run)
	var layer := CanvasLayer.new()
	layer.name = "PanelLayer"
	layer.layer = 6
	add_child(layer)
	panel = PinBoardPanel.new()
	panel.name = "Panel"
	layer.add_child(panel)
	panel.closed.connect(_on_closed)
	_flash = OmniLight3D.new()
	_flash.name = "Flash"
	_flash.position = Vector3(0, 0.3, 1.0)
	_flash.omni_range = FLASH_RANGE
	_flash.light_energy = 0.0
	add_child(_flash)
	_click = AudioStreamPlayer3D.new()
	_click.name = "Click"
	_click.bus = &"Effects"
	_click.stream = PolaroidSounds.click()
	add_child(_click)
	_build_note()


func _build_note() -> void:
	note = Node3D.new()
	note.name = "Note"
	note.transform = _spot("NoteSpot")
	add_child(note)
	var sheet := MeshInstance3D.new()
	sheet.name = "Sheet"
	var quad := QuadMesh.new()
	quad.size = NOTE_SIZE
	sheet.mesh = quad
	sheet.material_override = _flat(Cartoleria.PAPER)
	note.add_child(sheet)
	var words := Label3D.new()
	words.name = "Words"
	words.text = "NOTE_TITLE"
	words.font = Cartoleria.hand_font()
	words.font_size = 28
	words.pixel_size = 0.0012
	words.modulate = Cartoleria.INK
	words.outline_size = 0
	words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.width = NOTE_SIZE.x * 0.85 / words.pixel_size
	words.position = Vector3(0, NOTE_SIZE.y * 0.3, 0.001)
	note.add_child(words)
	var pin := MeshInstance3D.new()
	pin.name = "Pin"
	var head := SphereMesh.new()
	head.radius = 0.012
	head.height = 0.024
	pin.mesh = head
	pin.material_override = _flat(Cartoleria.STAMP_RED)
	pin.position = Vector3(0, NOTE_SIZE.y / 2.0 - 0.02, 0.008)
	note.add_child(pin)


static func _flat(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	return material
