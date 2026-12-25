class_name ShopGrenade
extends Node3D
## La Granata risucchiatutto in un negozio (SPEC §3.8 B): il volo, dopo 1,5 s il vortice e, se
## qualcuno la sente o te l'ha vista lanciare, la **sirena**: chi se n'è accorto resta di sasso per
## 1 s e poi ti insegue, mentre in 7 s scende la saracinesca. Fuori in tempo il negozio resta aperto;
## preso, o chiuso dentro, finisci sul marciapiede e il negozio chiude per te fino a domani.
## Se non la sente nessuno, chi lavora lì resta a bocca aperta davanti agli scaffali vuoti.
## Non tocca i dati: chiede tutto al Run. Sta nell'origine del negozio.

const GRENADE_SCENE := preload("res://scenes/city/visual/grenade.tscn")
const FUSE_SECONDS := 1.5
const SIREN_SECONDS := 7.0
const SIREN_HEARD_FROM := 60.0
const STUN_SECONDS := 1.0
const GAPE_SECONDS := 3.0
## In volo per non più di tanto: cade prima di aprirsi.
const MAX_FLIGHT := 1.2
## La saracinesca scende piano fin qui, poi negli ultimi istanti cade di colpo.
const SLOW_DROP := 0.6
const SLAM_SECONDS := 0.25
## Di quanto si alza il ticchettio, dal lancio allo scatto: 0.5 è una volta e mezza più acuto.
const TICK_RISE := 0.5
## Quanto trema la vista accanto al vortice, in metri.
const SHAKE := 0.012

## Quanto manca alla fine della sirena; 0 se non suona.
var siren_left := 0.0
var vortex: Vortex
var shutter: Shutter

var _shop: Shop
var _ball: Node3D
var _path := PackedVector3Array()
var _flight := 0.0
## Da quanto è stata lanciata; negativo se non ce n'è una in giro.
var _time := -1.0
var _next_tick := 0.0
var _center := Vector3.ZERO
## Chi te l'ha vista lanciare, e chi ti insegue per la sirena.
var _saw: Array[Clerk] = []
var _chasers: Array[Clerk] = []
var _took := false
var _shaken: Camera3D
var _tick: AudioStreamPlayer3D
var _wind: AudioStreamPlayer3D
var _pop: AudioStreamPlayer3D
var _siren: AudioStreamPlayer3D


func setup(shop: Shop) -> void:
	_shop = shop
	shutter = Shutter.new()
	shutter.name = "Shutter"
	add_child(shutter)
	ShopLook.dress(shutter, shop.data.level)
	shutter.position = shop.shutter_place()
	var speaker := Node3D.new()
	speaker.name = "Sounds"
	add_child(speaker)
	_tick = Audio.speaker(speaker, "Tick", &"grenade_tick", 20.0)
	_wind = Audio.speaker(speaker, "Wind", &"grenade_wind", 40.0)
	_pop = Audio.speaker(speaker, "Pop", &"grenade_pop", 40.0)
	_siren = Audio.speaker(self, "Siren", &"siren", SIREN_HEARD_FROM)
	_siren.position.y = 2.5


## Lancia una granata lungo `path` (punti nel mondo, uno ogni `step` secondi). False, senza cambiare
## niente, se il Run dice che non si può.
func throw_along(path: PackedVector3Array, step: float, player: Player) -> bool:
	if path.is_empty() or is_busy() or not _shop.run.throw_grenade(_shop.index):
		return false
	_path = path
	_flight = clampf(step * (path.size() - 1), 0.01, MAX_FLIGHT)
	_center = path[-1]
	_center.y = _shop.ground_at(_center)
	_saw.assign(_shop.staff().filter(func(c: Clerk) -> bool: return c.sees(player)))
	_ball = GRENADE_SCENE.instantiate()
	_ball.top_level = true
	add_child(_ball)
	_ball.global_position = path[0]
	_time = 0.0
	_next_tick = 0.0
	return true


## Se una granata è in volo, sta per aprirsi, o il vortice gira ancora.
func is_busy() -> bool:
	return _time >= 0.0 or vortex != null


func siren_on() -> bool:
	return siren_left > 0.0


## Se `clerk` ti sta inseguendo per la granata.
func is_chasing(clerk: Clerk) -> bool:
	return siren_on() and _chasers.has(clerk)


## Chi, tra commessi e controllori, sentirebbe una granata aperta in `center`.
func hearers(center: Vector3) -> Array[Clerk]:
	var heard_from := Perks.grenade_heard_from(_shop.run)
	var out: Array[Clerk] = []
	for clerk in _shop.staff():
		if clerk.global_position.distance_to(center) < heard_from:
			out.append(clerk)
	return out


func _physics_process(delta: float) -> void:
	if _shop == null:
		return
	if _time >= 0.0:
		_time += delta
		_fly()
		if _time >= FUSE_SECONDS:
			_open()
	if siren_on():
		_step_siren(delta)


func _process(_delta: float) -> void:
	if vortex == null:
		return
	if vortex.time >= Vortex.SECONDS:
		_end_vortex()
	else:
		_shake()


func _fly() -> void:
	var along := minf(1.0, _time / _flight) * (_path.size() - 1)
	var i := mini(floori(along), _path.size() - 1)
	_ball.global_position = _path[i].lerp(_path[mini(i + 1, _path.size() - 1)], along - i)
	_ball.rotation = Vector3(_time * 7.0, _time * 4.0, 0)
	if _time >= _next_tick:
		# Sempre più in fretta, e sempre più acuto.
		_next_tick += lerpf(0.28, 0.06, _time / FUSE_SECONDS)
		(_tick.get_parent() as Node3D).global_position = _ball.global_position
		_tick.pitch_scale = 1.0 + TICK_RISE * minf(1.0, _time / FUSE_SECONDS)
		Audio.play(_tick)


## Si apre: il bottino è già nel Deposito, da qui si guarda.
func _open() -> void:
	_time = -1.0
	_ball.queue_free()
	_ball = null
	var run := _shop.run
	var here := run.shop_at(_shop.index)
	var pack_at := {}
	var pack_order: Array[int] = []
	for spot in _shop.data.packs:
		if here.has_pack(spot):
			pack_at[spot] = _shop.pack_place(spot)
			pack_order.append(spot)
	var box_at := {}
	var box_order: Array[int] = []
	for spot in _shop.data.boxes:
		if here.has_box(spot):
			box_at[spot] = _shop.boxes.box_center(spot)
			box_order.append(spot)
	_nearest_first(pack_order, pack_at)
	_nearest_first(box_order, box_at)
	# Prima di svuotare: chi sente la granata lo decide dove sta adesso.
	var alerted := hearers(_center)
	for clerk in _saw:
		if not alerted.has(clerk):
			alerted.append(clerk)
	var radius := Perks.grenade_radius(run)
	var taken := run.open_vortex(_shop.index, pack_order, box_order)
	_took = not taken.packs.is_empty() or not taken.boxes.is_empty()

	vortex = Vortex.new()
	vortex.name = "Vortex"
	vortex.top_level = true
	add_child(vortex)
	vortex.global_position = _center
	vortex.open(radius)
	_shop.feed_vortex(vortex, taken.packs, pack_at)
	for spot: int in taken.boxes:
		var real := _shop.boxes.box_body(spot).get_node("Mesh") as MeshInstance3D
		var from := real.global_transform
		vortex.swallow_node(real.duplicate() as Node3D, from)
	for guard in _shop.guards:
		if guard.global_position.distance_to(_center) <= radius:
			var from := guard.hat_place()
			var hat := guard.lose_hat()
			if hat != null:
				vortex.swallow_node(hat, from)
	vortex.swallow_papers(func(at: Vector3) -> bool:
		return _shop.contains(at) and absf(_shop.ground_at(at) - at.y) < 0.1)
	(_wind.get_parent() as Node3D).global_position = _center + Vector3(0, 1.2, 0)
	Audio.play(_wind)
	_shop.refresh()
	EventBus.vortex_opened.emit(_shop.index, taken.packs.size(), taken.boxes.size())
	_start_siren(alerted)


## Ordina `spots` dal più vicino al centro del vortice; `places` dice dove sta ognuno.
func _nearest_first(spots: Array[int], places: Dictionary) -> void:
	var far := {}
	for spot in spots:
		far[spot] = (places[spot] as Transform3D).origin.distance_squared_to(_center)
	spots.sort_custom(func(a: int, b: int) -> bool: return far[a] < far[b])


func _end_vortex() -> void:
	vortex.queue_free()
	vortex = null
	Audio.stop(_wind)
	Audio.play(_pop)
	_steady()
	if not _took:
		return
	for clerk in _shop.staff():
		if not is_chasing(clerk):
			clerk.gape(_center, GAPE_SECONDS)


## La vista trema un po' mentre il vortice gira, se sei lì.
func _shake() -> void:
	var player := _player()
	if not Settings.get_value("camera_shake") or player == null or player.locked or not _shop.contains(player.global_position):
		_steady()
		return
	_shaken = player.camera()
	_shaken.h_offset = randf_range(-SHAKE, SHAKE)
	_shaken.v_offset = randf_range(-SHAKE, SHAKE)


func _steady() -> void:
	if _shaken != null and is_instance_valid(_shaken):
		_shaken.h_offset = 0.0
		_shaken.v_offset = 0.0
	_shaken = null


# --- La sirena ---

func _start_siren(alerted: Array[Clerk]) -> void:
	var player := _player()
	# Se sei già fuori, o ti stanno già cacciando, non c'è più nessuno da chiudere dentro.
	if alerted.is_empty() or player == null or _shop.ejection != null \
			or not _shop.contains(player.global_position):
		return
	_shop.end_alarm(false)
	siren_left = SIREN_SECONDS
	_chasers = alerted
	for clerk in _chasers:
		clerk.startle(_center, STUN_SECONDS)
	Audio.play(_siren)
	EventBus.sound_heard.emit("CAPTION_SIREN", _siren, SIREN_HEARD_FROM)
	EventBus.siren_started.emit(_shop.index)


func _step_siren(delta: float) -> void:
	var player := _player()
	if player == null or not _shop.contains(player.global_position):
		end_siren(true)
		return
	siren_left = maxf(0.0, siren_left - delta)
	shutter.set_closed(SLOW_DROP * (1.0 - siren_left / SIREN_SECONDS))
	if siren_left > 0.0:
		return
	if player.locked and not player.picking:
		# Sei in una schermata: chiuderla a metà la romperebbe. La saracinesca aspetta che ne esci.
		siren_left = 1e-3
		return
	_catch(player, _shop.nearest_to(_chasers, player.global_position))


## Uno di quelli che ti inseguivano ti ha raggiunto.
func caught_by(clerk: Clerk) -> void:
	_catch(_player(), clerk)


## La sirena finisce: `escaped` se sei uscito in tempo. La saracinesca risale; se il negozio ha
## chiuso per te, invece, cade giù.
func end_siren(escaped: bool) -> void:
	if _chasers.is_empty():
		return
	siren_left = 0.0
	Audio.stop(_siren)
	for clerk in _chasers:
		clerk.stop_chase()
	_chasers = []
	if _shop.run.is_banned(_shop.index):
		shutter.slide(1.0, SLAM_SECONDS)
	else:
		open_shutter()
	if escaped:
		_shop.run.escape_siren(_shop.index)
	EventBus.siren_ended.emit(_shop.index, escaped)


## Rialza la saracinesca, se è scesa: la mattina dopo, o se torni dentro col Travestimento.
func open_shutter() -> void:
	if shutter.closed() > 0.0 and not shutter.is_sliding():
		shutter.slide(0.0, Shutter.RAISE_SECONDS)


## Non ce l'hai fatta: fuori, e il negozio resta chiuso per te fino a domani.
func _catch(player: Player, clerk: Clerk) -> void:
	player.cancel_steal()
	_shop.boxes.stop_picking()
	var lost := _shop.run.unpaid_boxes(_shop.index)
	_shop.run.close_for_grenade(_shop.index)
	end_siren(false)
	for carried in lost:
		_shop.boxes.fly_back(carried.spot, player, clerk)
	EventBus.closed_by_grenade.emit(_shop.index)
	_shop.throw_out(player, clerk, false)


func _player() -> Player:
	return get_tree().get_first_node_in_group(Player.GROUP) as Player
