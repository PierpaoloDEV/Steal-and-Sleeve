class_name Ejection
extends Node
## La cacciata dal negozio (SPEC §4.2 (5)), al terzo richiamo. Due scene:
## - **accompagnata** (la prima della giornata): il commesso ti raggiunge, ti prende per il
##   colletto e ti porta fuori camminando, tu all'indietro davanti alla sua faccia arrabbiata;
##   poi torna dentro e ti sbatte la porta in faccia, col cartello "CHIUSO" che dondola;
## - **lampo** (le altre): "FUORI!", lo schermo si chiude a cerchio, sei già seduto sul
##   marciapiede e la porta sbatte. Circa 2 secondi.
## La scena muove giocatore e commesso ma non tocca il Run: la cacciata è già decisa.

## Fine della scena: il giocatore ha di nuovo i comandi.
signal finished

enum Phase { REACH, GRAB, DRAG, STEP_BACK, SLAM, SHOUT, CLOSE, DARK, OPEN, DONE }

## m/s del commesso che ti raggiunge, e di voi due che uscite.
const REACH_SPEED := 2.5
const DRAG_SPEED := 1.4
## Dal fondo di un negozio grande si va più svelti: fuori in non più di tanti secondi.
const DRAG_SECONDS := 9.0
## Quanto ti sta lontano il commesso che ti tiene per il colletto.
const COLLAR_DISTANCE := 0.75
## La precisione con cui si cerca quel punto lungo la strada.
const ARM_STEP := 0.02
const GRAB_SECONDS := 0.5
const STEP_BACK_SECONDS := 0.5
const SLAM_SECONDS := 0.2
## Dopo lo sbattere, il cartello dondola ancora un po' prima di ridarti i comandi.
const AFTER_SLAM_SECONDS := 1.4
## La scena lampo: "FUORI!", cerchio che si chiude, buio, cerchio che si apre e porta che sbatte.
const SHOUT_SECONDS := 0.6
const IRIS_SECONDS := 0.35
## Con "riduci i lampi" (§10.2) lo schermo sfuma più piano di quanto il cerchio si chiuda.
const FADE_SECONDS := 0.8
const DARK_SECONDS := 0.15
const FLASH_SLAM_SECONDS := 0.12
const FLASH_AFTER_SECONDS := 0.45
## Se il commesso non ti raggiunge in tempo, ti si materializza davanti: la scena non si
## incaglia mai.
const REACH_TIMEOUT := 6.0
## Raggio del cerchio aperto: oltre gli angoli dello schermo.
const IRIS_OPEN := 1.2

var escorted := false
var phase := Phase.DONE

var _shop: Shop
var _clerk: Clerk
var _player: Player
var _time := 0.0
var _reach := PackedVector3Array()
var _route := PackedVector3Array()
var _travelled := 0.0
var _gap := 0.0
var _clerk_out := Vector3.ZERO
var _iris: ColorRect


## Parte la scena: da qui il giocatore non ha più i comandi.
func start(shop: Shop, clerk: Clerk, player: Player, p_escorted: bool) -> void:
	_shop = shop
	_clerk = clerk
	_player = player
	escorted = p_escorted
	_player.lock()
	_clerk.begin_escort()
	if escorted:
		_plan_reach()
		_enter(Phase.REACH)
	else:
		_build_iris()
		_clerk.shout(Clerk.OUT)
		_enter(Phase.SHOUT)


## Il raggio del cerchio che chiude lo schermo nella scena lampo: 0 buio, `IRIS_OPEN` aperto.
func iris_radius() -> float:
	if _iris == null:
		return IRIS_OPEN
	return (_iris.material as ShaderMaterial).get_shader_parameter("radius")


func _physics_process(delta: float) -> void:
	if phase == Phase.DONE:
		return
	_time += delta
	match phase:
		Phase.REACH:
			_step_reach(delta)
		Phase.GRAB:
			_hold_collar()
			if _time >= GRAB_SECONDS:
				_plan_route()
				_enter(Phase.DRAG)
		Phase.DRAG:
			_step_drag(delta)
		Phase.STEP_BACK:
			var from := _clerk_out
			var back := _shop.door_inside()
			_clerk.pose(from.lerp(back, minf(1.0, _time / STEP_BACK_SECONDS)), _player.eyes(), false)
			_player.face(_clerk.global_position + Vector3(0, Clerk.EYES_HEIGHT, 0), 0.2)
			if _time >= STEP_BACK_SECONDS:
				_shop.set_door_closed(true, SLAM_SECONDS)
				_enter(Phase.SLAM)
		Phase.SLAM:
			_player.face(_shop.door_point(), 0.1)
			if _time >= SLAM_SECONDS + AFTER_SLAM_SECONDS:
				_clerk.end_escort(false)
				_finish()
		Phase.SHOUT:
			_player.face(_clerk.global_position + Vector3(0, Clerk.EYES_HEIGHT, 0), 0.3)
			if _time >= SHOUT_SECONDS:
				_enter(Phase.CLOSE)
		Phase.CLOSE:
			_set_iris(IRIS_OPEN * (1.0 - minf(1.0, _time / _iris_seconds())))
			if _time >= _iris_seconds():
				_set_iris(0.0)
				_land_on_sidewalk()
				_enter(Phase.DARK)
		Phase.DARK:
			if _time >= DARK_SECONDS:
				_shop.set_door_closed(true, FLASH_SLAM_SECONDS)
				_enter(Phase.OPEN)
		Phase.OPEN:
			_set_iris(IRIS_OPEN * minf(1.0, _time / _iris_seconds()))
			if _time >= _iris_seconds() + FLASH_AFTER_SECONDS:
				_finish()


func _enter(next: Phase) -> void:
	phase = next
	_time = 0.0


# --- Accompagnata ---

## Il commesso si mette davanti a te, dalla parte opposta alla porta: così uscendo cammini
## all'indietro guardandolo in faccia.
func _plan_reach() -> void:
	var toward_door := _shop.path(_player.global_position, _shop.door_inside())
	var away := Vector3.BACK
	if not toward_door.is_empty():
		away = _player.global_position - toward_door[0]
		away.y = 0.0
		if away.length() < 0.05 and toward_door.size() > 1:
			away = _player.global_position - toward_door[1]
			away.y = 0.0
	var spot := _player.global_position + away.normalized() * COLLAR_DISTANCE
	spot.y = _shop.ground_at(_player.global_position)
	_reach = _shop.path(_clerk.global_position, spot)
	_reach.append(spot)


func _step_reach(delta: float) -> void:
	_player.face(_clerk.global_position + Vector3(0, Clerk.EYES_HEIGHT, 0), minf(1.0, delta * 6.0))
	var step := REACH_SPEED * delta
	var at := _clerk.global_position
	while not _reach.is_empty() and step > 0.0:
		var to := _reach[0] - at
		if to.length() > step:
			at += to.normalized() * step
			step = 0.0
		else:
			at += to
			step -= to.length()
			_reach.remove_at(0)
	if _time >= REACH_TIMEOUT:
		var from := _clerk.global_position - _player.global_position
		from.y = 0.0
		at = _player.global_position + from.normalized() * COLLAR_DISTANCE
		at.y = _shop.ground_at(_player.global_position)
		_reach.clear()
	var toward := _reach[0] if not _reach.is_empty() else _player.global_position
	_clerk.pose(at, toward, false)
	if _reach.is_empty():
		_enter(Phase.GRAB)


func _hold_collar() -> void:
	_clerk.pose(_clerk.global_position, _player.global_position, true)
	_player.face(_clerk.global_position + Vector3(0, Clerk.EYES_HEIGHT, 0), 0.25)


## La strada di voi due: dal commesso a te, poi da te alla porta e al marciapiede. Tu stai
## davanti sulla strada, lui ti segue alla distanza del braccio.
func _plan_route() -> void:
	_route = PackedVector3Array([_clerk.global_position, _player.global_position])
	_route.append_array(_shop.path(_player.global_position, _shop.door_inside()))
	_route.append(_shop.sidewalk())
	_gap = _flat(_route[1] - _route[0])
	_travelled = _gap


func _step_drag(delta: float) -> void:
	var length := _route_length()
	_travelled = minf(length, _travelled + maxf(DRAG_SPEED, length / DRAG_SECONDS) * delta)
	var you := _point_at(_travelled)
	var him := _arm_behind(you)
	_player.global_position = you
	_clerk.pose(him, _player.global_position, true)
	_player.face(him + Vector3(0, Clerk.EYES_HEIGHT, 0), 0.3)
	if _travelled >= length:
		_clerk_out = him
		_enter(Phase.STEP_BACK)


## Dove sta il commesso quando tu sei in `you`: dietro di te sulla strada, alla distanza del braccio in
## linea d'aria, così girando un angolo non ti finisce addosso.
func _arm_behind(you: Vector3) -> Vector3:
	var along := _travelled - _gap
	var him := _point_at(along)
	while along > 0.0 and _flat(you - him) < _gap - ARM_STEP:
		along -= ARM_STEP
		him = _point_at(along)
	return him


func _route_length() -> float:
	var total := 0.0
	for i in range(1, _route.size()):
		total += _flat(_route[i] - _route[i - 1])
	return total


## Il punto a `distance` metri lungo la strada.
func _point_at(distance: float) -> Vector3:
	var left := maxf(0.0, distance)
	for i in range(1, _route.size()):
		var piece := _flat(_route[i] - _route[i - 1])
		if left <= piece and piece > 0.0:
			return _route[i - 1].lerp(_route[i], left / piece)
		left -= piece
	return _route[_route.size() - 1]


static func _flat(v: Vector3) -> float:
	return Vector2(v.x, v.z).length()


# --- Lampo ---

## Al buio: sei già fuori, seduto sul marciapiede davanti alla porta, e il commesso è già
## tornato dietro il bancone.
func _land_on_sidewalk() -> void:
	var out := _shop.sidewalk()
	_player.global_position = out
	_player.sit()
	_player.face(_shop.door_point())
	_clerk.end_escort(true)


func _build_iris() -> void:
	var layer := CanvasLayer.new()
	layer.name = "Iris"
	layer.layer = 50
	add_child(layer)
	_iris = ColorRect.new()
	_iris.set_anchors_preset(Control.PRESET_FULL_RECT)
	_iris.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var shader := Shader.new()
	shader.code = """
shader_type canvas_item;
uniform float radius = 1.2;
uniform float fade = 0.0;
void fragment() {
	vec2 size = 1.0 / SCREEN_PIXEL_SIZE;
	vec2 p = (FRAGCOORD.xy - size * 0.5) / size.y;
	COLOR = vec4(0.0, 0.0, 0.0, mix(step(radius, length(p)), 1.0 - radius / 1.2, fade));
}
"""
	var material := ShaderMaterial.new()
	material.shader = shader
	# Con "riduci i lampi" (§10.2) niente cerchio: lo schermo si scurisce e torna, piano.
	material.set_shader_parameter("fade", 1.0 if Settings.get_value("reduce_flashes") else 0.0)
	_iris.material = material
	layer.add_child(_iris)
	_set_iris(IRIS_OPEN)


func _iris_seconds() -> float:
	return FADE_SECONDS if Settings.get_value("reduce_flashes") else IRIS_SECONDS


func _set_iris(radius: float) -> void:
	(_iris.material as ShaderMaterial).set_shader_parameter("radius", radius)


func _finish() -> void:
	_enter(Phase.DONE)
	_player.unlock()
	finished.emit()
