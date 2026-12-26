class_name VillaFinale
extends Node3D
## La festa dell'obiettivo finale (SPEC §2.1), dopo la conferma dell'agente: il termometro trabocca e
## scoppia, il cancello si apre e oltre il cancello **sali a piedi** il vialetto tra i cartonati dei
## personaggi incontrati, coi coriandoli e i fuochi. Davanti alla villa c'è il tuo veicolo; attraversi
## l'atrio, sbuchi in giardino e salti nella piscina di carte: lì i comandi si fermano e la camera si
## alza a guardare la villa. Poi esce `finished` e tocca al Rogito, coi fuochi che continuano dietro.
## Tenendo premuto Spazio si salta tutto. L'acquisto è già salvato: qui non si toccano i dati.
## I posti sono i segnaposto di `villa_hill.tscn` (`Party`, `Garden`).

## La festa è finita, o saltata: la camera guarda la villa e il giocatore è fermo.
signal finished

enum Stage { IDLE, POP, GATE, CLIMB, DIVE, ENDED }

const FIREWORK_SCENE := preload("res://scenes/city/visual/firework.tscn")
const CONFETTI_SCENE := preload("res://scenes/city/visual/confetti.tscn")
const CUTOUTS := 10
const POP_SECONDS := 2.0
## Quanti metri di vialetto più avanti guarda chi entra.
const AHEAD := 9.0
## Dopo lo scoppio si aspettano le ante, poi si cammina oltre il cancello.
const OPEN_SECONDS := 1.0
const WALK_SPEED := 3.6
const RISE_SECONDS := 3.5
const ADMIRE_SECONDS := 3.0
const SKIP_SECONDS := 1.0
const FIREWORK_EVERY := 0.65
## Con "riduci i lampi" (§10.2) i fuochi sono pochi e più scuri.
const CALM_FIREWORK_EVERY := 2.5
const CONFETTI_EVERY := 1.1
const FOV := 62.0
## Finito il volo, la camera si gira un po' così la villa resta accanto al Rogito.
const TURN_SECONDS := 1.5
const TURN := deg_to_rad(-25.0)
const COLORS: Array[Color] = [Color("#ff3020"), Color("#ffb000"), Color("#2080ff"),
		Color("#30e040"), Color("#ff40c0"), Color("#ffe0a0")]

var stage := Stage.IDLE
var cutouts: Array[Node3D] = []
var vehicle: Node3D

var _run: Run
var _gate: VillaGate
var _hill: Node3D
var _camera: Camera3D
var _old_camera: Camera3D
var _player: Player
var _time := 0.0
var _clock := 0.0
var _path: Array[Vector3] = []
var _from := Transform3D.IDENTITY
## La camera è sopra la piscina, per i titoli di coda.
var _above := false
var _next_firework := 0.0
var _skip_once := PressOnce.new("once_skip")
var _next_confetti := 0.0
var _hold := HoldProgress.new()
var _hint: PanelContainer
var _hint_text: Label
var _bar: ProgressBar
var _rng := RandomNumberGenerator.new()


func setup(run: Run, gate: VillaGate, hill: Node3D) -> void:
	_run = run
	_gate = gate
	_hill = hill
	_camera = Camera3D.new()
	_camera.name = "Camera"
	_camera.fov = FOV
	add_child(_camera)
	_build_hint()


## Se il giocatore è dentro la festa: niente tablet.
func is_playing() -> bool:
	return stage != Stage.IDLE and stage != Stage.ENDED


## Comincia, col giocatore davanti all'agente.
func play(player: Player) -> void:
	_player = player
	player.lock()
	_gate.staged = true
	_place_guests()
	_place_vehicle()
	_hold.retarget(not _skip_once.enabled())
	_skip_once.stop()
	_enter(Stage.POP)
	_hint.visible = true


## Al rientro con la scelta ancora da fare (§12.5): niente festa, la villa e i fuochi dietro il Rogito.
func show_end(player: Player) -> void:
	_player = player
	player.lock()
	_take_camera()
	_look_from("ViewSpot", "LookSpot")
	_enter(Stage.ENDED)


## Tenuto Spazio: si va dritti alla fine.
func skip() -> void:
	if is_playing():
		_player.lock()
		_gate.pop()
		_take_camera()
		_end()


## La camera dei titoli di coda, sopra la piscina; `false` per tornare alla villa.
func look_from_above(above: bool) -> void:
	_above = above
	if above:
		_camera.global_position = _spot("Party/AboveSpot")
		_camera.look_at(_spot("Party/AboveSpot") + Vector3.DOWN, Vector3.LEFT)
	else:
		_look_from("ViewSpot", "LookSpot")


## Tutto finito: via cartonati e veicolo, e la camera torna al giocatore.
func clear() -> void:
	for cutout in cutouts:
		cutout.queue_free()
	cutouts.clear()
	if vehicle != null:
		vehicle.queue_free()
		vehicle = null
	_hint.visible = false
	_gate.staged = false
	if is_instance_valid(_old_camera):
		_old_camera.make_current()
	_old_camera = null
	_above = false
	stage = Stage.IDLE


func _process(delta: float) -> void:
	if stage != Stage.IDLE:
		advance(delta)


## Va avanti di `delta` secondi (lo chiama anche il test).
func advance(delta: float) -> void:
	_time += delta
	_clock += delta
	if is_playing():
		if _hold.update(delta, _skip_once.read(&"jump"), SKIP_SECONDS):
			skip()
			return
		_bar.value = _hold.fraction(SKIP_SECONDS)
	_celebrate()
	match stage:
		Stage.POP:
			_player.face(_gate.thermometer_center(), minf(1.0, delta * 5.0))
			_gate.overflow(clampf(_time / POP_SECONDS, 0.0, 1.0))
			if _time >= POP_SECONDS:
				var at := _gate.pop()
				_burst(CONFETTI_SCENE, at)
				_play_at(&"thermometer_pop", at)
				_gate.swing(true)
				var entry := _spot("Party/EntrySpot")
				_path = [Vector3(City.GATE_X - 1.6, 0, 0), Vector3(City.GATE_X + 1.0, 0, 0.1), entry]
				_enter(Stage.GATE)
		Stage.GATE:
			_walk_in(delta)
		Stage.CLIMB:
			if is_in_pool(_player.global_position):
				_dive()
		Stage.DIVE:
			var rise := smoothstep(0.0, 1.0, clampf(_time / RISE_SECONDS, 0.0, 1.0))
			var goal := _view("ViewSpot", "LookSpot")
			_camera.global_transform = _from.interpolate_with(goal, rise)
			if _time >= RISE_SECONDS + ADMIRE_SECONDS:
				_end()
		Stage.ENDED:
			if not _above:
				var turned := _view("ViewSpot", "LookSpot")
				turned.basis = turned.basis.rotated(Vector3.UP, TURN * smoothstep(0.0, 1.0, clampf(_time / TURN_SECONDS, 0.0, 1.0)))
				_camera.global_transform = turned


## Se `point` (nel mondo) è caduto tra le carte della piscina.
func is_in_pool(point: Vector3) -> bool:
	var low := _spot("Garden/PoolMin")
	var high := _spot("Garden/PoolMax")
	return point.x > low.x and point.x < high.x and point.z > low.z and point.z < high.z \
			and point.y < high.y


func _enter(next: Stage) -> void:
	stage = next
	_time = 0.0


## Oltre il cancello ti ci porta la scena, poi si richiude e la salita è tua.
func _walk_in(delta: float) -> void:
	if _time < OPEN_SECONDS:
		_player.face(_path[1] + Vector3.UP * 1.6, minf(1.0, delta * 5.0))
		return
	var step := WALK_SPEED * delta
	while step > 0.0 and not _path.is_empty():
		var to := _path[0] - _player.global_position
		if to.length() > step:
			_player.global_position += to.normalized() * step
			step = 0.0
		else:
			step -= to.length()
			_player.global_position = _path.pop_front()
	_player.face(_hill_ahead(), minf(1.0, delta * 4.0))
	if _path.is_empty():
		_gate.swing(false)
		_player.unlock()
		_enter(Stage.CLIMB)


## Dove guarda chi entra: più avanti sul vialetto.
func _hill_ahead() -> Vector3:
	var driveway := _hill.get_node("Driveway") as Path3D
	return driveway.to_global(driveway.curve.sample_baked(AHEAD)) + Vector3.UP * 1.6


func _dive() -> void:
	_player.lock()
	_from = _player.camera().global_transform
	var at := _player.global_position
	_take_camera()
	_camera.global_transform = _from
	for i in 3:
		_burst(CONFETTI_SCENE, at + Vector3(i - 1, 0.3, 0))
	_play_at(&"card_dive", at)
	_enter(Stage.DIVE)
	EventBus.villa_dived.emit()


func _end() -> void:
	_look_from("ViewSpot", "LookSpot")
	_hint.visible = false
	_gate.swing(true)
	_enter(Stage.ENDED)
	finished.emit()


func _take_camera() -> void:
	if _old_camera == null:
		_old_camera = _player.camera()
	_camera.make_current()


func _look_from(at: String, target: String) -> void:
	_camera.global_transform = _view(at, target)


func _view(at: String, target: String) -> Transform3D:
	var from := _spot("Party/" + at)
	return Transform3D(Basis.IDENTITY, from).looking_at(_spot("Party/" + target))


## Fuochi, coriandoli e cartonati che saltellano.
func _celebrate() -> void:
	if _clock >= _next_firework:
		var calm: bool = Settings.get_value("reduce_flashes")
		_next_firework = _clock + (CALM_FIREWORK_EVERY if calm else FIREWORK_EVERY) * _rng.randf_range(0.6, 1.5)
		var at := _spot("Party/Firework%d" % _rng.randi_range(0, 7))
		_burst(FIREWORK_SCENE, at + Vector3(_rng.randf_range(-4, 4), _rng.randf_range(-3, 3), _rng.randf_range(-4, 4)),
				COLORS[_rng.randi_range(0, COLORS.size() - 1)].darkened(0.5 if calm else 0.0))
		_play_at(&"firework", at, 200.0)
	if stage == Stage.CLIMB and _clock >= _next_confetti:
		_next_confetti = _clock + CONFETTI_EVERY
		_burst(CONFETTI_SCENE, _spot("Party/Confetti%d" % _rng.randi_range(0, 3)))
	for i in cutouts.size():
		var beat := _clock * 6.0 + i * 1.7
		var figure := cutouts[i]
		figure.position.y = _spot("Party/Cutout%d" % i).y + absf(sin(beat)) * 0.14
		figure.rotation.z = sin(beat) * 0.07


func _place_guests() -> void:
	var guests := PartyGuests.line_up(_run, CUTOUTS)
	for i in guests.size():
		var figure := PartyGuests.cutout(guests[i], i)
		figure.name = "Cutout%d" % i
		add_child(figure)
		figure.global_transform = (_hill.get_node("Party/Cutout%d" % i) as Marker3D).global_transform
		cutouts.append(figure)
		var voice := Audio.speaker(figure, "Voice", &"applause", 16.0) if i % 3 == 0 \
				else Babble.speaker(figure, Babble.CUSTOMER + 0.04 * (i % 5 - 2), 16.0)
		if i % 3 != 0:
			var mutter := func() -> void:
				EventBus.voice_heard.emit("CAPTION_GUEST", tr("CAPTION_MUMBLE"), voice, 16.0)
			# Il borbottio finisce e ricomincia dopo un po', ognuno per conto suo.
			voice.finished.connect(func() -> void:
				var pause := voice.create_tween()
				pause.tween_interval(0.6 + 0.35 * (i % 4))
				pause.tween_callback(Audio.play.bind(voice))
				pause.tween_callback(mutter))
			mutter.call()
		Audio.play(voice)
		if i % 3 == 0:
			# Ognuno batte le mani da un punto diverso, o sembrerebbero uno solo.
			voice.seek(_rng.randf() * voice.stream.get_length())


## Il veicolo di vendita di adesso, parcheggiato davanti alla villa.
func _place_vehicle() -> void:
	var tier := clampi(_run.vehicle_at(0).tier, 0, Garage.SCENES.size() - 1)
	vehicle = Garage.SCENES[tier].instantiate()
	vehicle.name = "Vehicle"
	add_child(vehicle)
	vehicle.global_transform = (_hill.get_node("Party/VehicleSpot") as Marker3D).global_transform


func _burst(scene: PackedScene, at: Vector3, color := Color.WHITE) -> void:
	var burst: CPUParticles3D = scene.instantiate()
	add_child(burst)
	burst.global_position = at
	burst.color = color
	burst.finished.connect(burst.queue_free)
	burst.emitting = true


func _play_at(sound: StringName, at: Vector3, heard_from := 40.0) -> void:
	var speaker := Audio.speaker(self, "Bang", sound, heard_from)
	speaker.global_position = at
	speaker.unit_size = heard_from / 6.0
	speaker.finished.connect(speaker.queue_free)
	if not Audio.play(speaker):
		speaker.queue_free()


func _spot(path: String) -> Vector3:
	return (_hill.get_node(path) as Node3D).global_position


## "Tieni premuto Spazio per saltare", in basso, con la barra che si riempie.
func _build_hint() -> void:
	var layer := CanvasLayer.new()
	layer.name = "HintLayer"
	layer.layer = 9
	add_child(layer)
	_hint = Cartoleria.sheet(Vector2(14, 8), Cartoleria.PAPER, -1.0, false)
	_hint.name = "Hint"
	_hint.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_hint.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_hint.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_hint.offset_bottom = -20.0
	_hint.offset_top = -20.0
	layer.add_child(_hint)
	var column := VBoxContainer.new()
	_hint.add_child(column)
	_hint_text = Cartoleria.ink_label(18)
	column.add_child(_hint_text)
	_bar = ProgressBar.new()
	_bar.max_value = 1.0
	_bar.show_percentage = false
	_bar.custom_minimum_size = Vector2(0, 6)
	var track := StyleBoxFlat.new()
	track.bg_color = Color(Cartoleria.INK, 0.15)
	_bar.add_theme_stylebox_override("background", track)
	var ink := StyleBoxFlat.new()
	ink.bg_color = Cartoleria.STAMP_RED
	_bar.add_theme_stylebox_override("fill", ink)
	column.add_child(_bar)
	_hint.visible = false
	_hint.visibility_changed.connect(_write_hint)
	Settings.changed.connect(func(_key: String) -> void: _write_hint())


func _write_hint() -> void:
	_hint_text.text = tr("FINALE_SKIP_ONCE" if _skip_once.enabled() else "FINALE_SKIP") \
			% InputKeys.label_for("jump")
