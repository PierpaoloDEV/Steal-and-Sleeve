extends Node3D
## Stanza di prova dei suoni (SPEC §10.3): si ascoltano uno per uno, con i volumi e le distanze del
## gioco, e si prova a occhi chiusi se si capisce da dove arrivano: ci si gira verso il suono e si
## preme Spazio. Si apre nell'editor e si lancia con F6.

## Nome mostrato, suono, fin dove si sente (0: non arriva da un punto) e ogni quanto si ripete nella
## prova, in secondi.
const SOUNDS: Array[Array] = [
	["Fischietto del controllore", &"guard_whistle", Guard.WHISTLE_HEARD_FROM, 1.6],
	["Sirena della granata", &"siren", ShopGrenade.SIREN_HEARD_FROM, 0.0],
	["Ticchettio della granata", &"grenade_tick", 20.0, 0.28],
	["Risucchio della granata", &"grenade_wind", 40.0, 0.0],
	["Scoppio della granata", &"grenade_pop", 40.0, 1.0],
	["Campanello del corriere", &"courier_bell", 25.0, 2.2],
	["Clacson del corriere", &"courier_horn", 25.0, 1.0],
	["Motorino del corriere", &"courier_engine", 14.0, 0.0],
	["Campanella di chiusura", &"closing_bell", 0.0, 0.0],
	["Allarme della telecamera", &"alarm", SecurityCamera.ALARM_HEARD_FROM, 0.0],
	["Chiavi del controllore", &"guard_keys", Guard.KEYS_HEARD_FROM, 0.6],
	["Passi del commesso", &"clerk_step", Clerk.STEPS_HEARD_FROM, 0.5],
	["Applausi", &"applause", 16.0, 0.0],
	["Fuochi d'artificio", &"firework", 200.0, 1.9],
	["Scoppio del termometro", &"thermometer_pop", 40.0, 1.4],
	["Tuffo nelle carte", &"card_dive", 40.0, 2.2],
	["Riccone", &"guest_rich", 40.0, 2.0],
	["Influencer", &"guest_influencer", 40.0, 2.0],
	["Polaroid", &"polaroid", 40.0, 1.4],
	["Pickup che tossisce", &"garage_cough", 40.0, 2.6],
	["Clacson del furgone", &"garage_van_horn", 40.0, 1.2],
	["Clacson del camion", &"garage_truck_horn", 40.0, 1.4],
	["Tromba del Tir", &"garage_semi_horn", 40.0, 2.0],
	["Elicottero", &"garage_rotor", 40.0, 3.2],
	["UFO", &"garage_ufo", 40.0, 2.5],
	["Decollo dell'Astronave", &"garage_rocket", 40.0, 2.8],
]
const TURN_SPEED := 1.8
const MOUSE_TURN := 0.004
## Quanto si può sbagliare, in gradi, perché la direzione valga come trovata.
const GOOD_DEGREES := 25.0

var _speakers: Array[Node] = []
var _buttons: Array[Button] = []
var _motor: AudioStreamPlayer
var _distance: HSlider
var _distance_label: Label
var _title: Label
var _message: Label
var _menu: Control
## Il suono acceso; -1 se nessuno.
var _on := -1
var _blind := false
var _repeat := 0.0
var _tries := 0
var _found := 0


func _ready() -> void:
	for sound in SOUNDS:
		var heard_from: float = sound[2]
		_speakers.append(Audio.speaker(self, String(sound[1]), sound[1], heard_from) if heard_from > 0.0
				else Audio.flat(self, String(sound[1]), sound[1]))
	_motor = Audio.flat(self, "Motor", &"vacuum")
	_motor.volume_db = Vacuum.MOTOR_DB
	_build()


func _build() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var back := ColorRect.new()
	back.color = Color(0.08, 0.08, 0.1)
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(back)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(center)
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 900
	column.add_theme_constant_override("separation", 10)
	center.add_child(column)
	_title = _label(column, 30)
	_message = _label(column, 20)
	_menu = VBoxContainer.new()
	_menu.add_theme_constant_override("separation", 8)
	column.add_child(_menu)
	var grid := GridContainer.new()
	grid.columns = 3
	_menu.add_child(grid)
	for i in SOUNDS.size():
		var button := _button(SOUNDS[i][0], func() -> void: _listen(i))
		button.reparent(grid)
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		button.toggle_mode = SoundSpec.loops(_speakers[i].get(&"stream"))
		_buttons.append(button)
	var motor := _button("Aspiratore acceso (per sentire se copre gli altri)", func() -> void:
		if Audio.is_on(_motor):
			Audio.stop(_motor)
		else:
			Audio.play(_motor))
	motor.toggle_mode = true
	_distance_label = _label(_menu, 18)
	_distance = HSlider.new()
	_distance.focus_mode = Control.FOCUS_NONE
	_distance.min_value = 1.0
	_distance.max_value = 15.0
	_distance.value = 5.0
	_distance.value_changed.connect(func(_v: float) -> void: _show_distance())
	_menu.add_child(_distance)
	_show_distance()
	_button("▶ Prova a occhi chiusi", _start_blind)
	_rest()


func _show_distance() -> void:
	_distance_label.text = "Distanza: %d metri" % roundi(_distance.value)
	if _on >= 0 and not _blind:
		_place(Vector3.FORWARD)


func _label(parent: Node, size: int) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", size)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	parent.add_child(label)
	return label


func _button(text: String, pressed: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", 20)
	button.pressed.connect(pressed)
	_menu.add_child(button)
	return button


## Ferma tutto e torna all'elenco.
func _rest() -> void:
	_silence()
	_blind = false
	_menu.visible = true
	$Camera.rotation.y = 0.0
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_title.text = "Prova dei suoni"
	_message.text = "Clicca un suono per sentirlo davanti a te; quelli che si ripetono si spengono con un altro clic."


func _silence() -> void:
	if _on >= 0:
		Audio.stop(_speakers[_on])
	_on = -1
	for button in _buttons:
		button.set_pressed_no_signal(false)


func _listen(index: int) -> void:
	var again := _on == index and _buttons[index].toggle_mode
	_silence()
	if again:
		return
	_on = index
	_buttons[index].set_pressed_no_signal(true)
	_place(Vector3.FORWARD)
	Audio.play(_speakers[index])


func _place(direction: Vector3) -> void:
	if _speakers[_on] is Node3D:
		(_speakers[_on] as Node3D).position = direction * _distance.value


# --- la prova a occhi chiusi --------------------------------------------------------------

func _start_blind() -> void:
	_blind = true
	_tries = 0
	_found = 0
	_menu.visible = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_next("Chiudi gli occhi, girati verso il suono col mouse (o con A e D) e premi Spazio.")


## Un altro suono, da una direzione a caso.
func _next(message: String) -> void:
	_silence()
	var choices := range(SOUNDS.size()).filter(func(i: int) -> bool: return SOUNDS[i][2] > 0.0)
	_on = choices.pick_random()
	_distance.set_value_no_signal(minf(_distance.value, SOUNDS[_on][2] * 0.8))
	$Camera.rotation.y = 0.0
	_place(Vector3.FORWARD.rotated(Vector3.UP, randf_range(-PI, PI)))
	_repeat = SOUNDS[_on][3]
	Audio.play(_speakers[_on])
	_title.text = "Trovati %d su %d" % [_found, _tries]
	_message.text = message + "\nEsc per tornare all'elenco."


## Di quanti gradi si sta sbagliando la direzione del suono.
func _error() -> float:
	var camera: Camera3D = $Camera
	return rad_to_deg((-camera.global_basis.z).angle_to((_speakers[_on] as Node3D).global_position))


func _answer() -> void:
	var wrong := _error()
	_tries += 1
	if wrong <= GOOD_DEGREES:
		_found += 1
	_next("%s Era: %s, sbagliato di %d gradi. Ora un altro suono." \
			% ["Giusto!" if wrong <= GOOD_DEGREES else "No.", SOUNDS[_on][0], roundi(wrong)])


func _process(delta: float) -> void:
	if not _blind:
		return
	var turn := Input.get_axis("move_right", "move_left")
	$Camera.rotation.y += turn * TURN_SPEED * delta
	if SOUNDS[_on][3] > 0.0:
		_repeat -= delta
		if _repeat <= 0.0:
			_repeat = SOUNDS[_on][3]
			Audio.play(_speakers[_on])


func _input(event: InputEvent) -> void:
	if not _blind:
		return
	if event is InputEventMouseMotion:
		$Camera.rotation.y -= (event as InputEventMouseMotion).relative.x * MOUSE_TURN
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_SPACE:
			_answer()
		elif event.physical_keycode == KEY_ESCAPE:
			_rest()
