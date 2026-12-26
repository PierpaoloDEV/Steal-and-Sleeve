extends GdUnitTestSuite
## Controllori, telecamere e allarme nel negozio (SPEC §4.4), e il Megastore a due piani.
## Il tempo del negozio lo fa scorrere il test, passo per passo: chi sorveglia è fermo tra un
## passo e l'altro, così minuti di giro si provano in un attimo.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
const STEP := 1.0 / 60.0

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop


func after_test() -> void:
	Game.run = null


func _open(level: int) -> void:
	var root: Node3D = auto_free(Node3D.new())
	var street := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(60, 0.2, 80)
	shape.shape = box
	shape.position.y = -0.1
	street.add_child(shape)
	root.add_child(street)
	_shop = SHOP_SCENE.instantiate()
	root.add_child(_shop)
	_player = PLAYER_SCENE.instantiate()
	var data := ShopData.for_level(level)
	_player.position = Vector3(0, 0, data.size.y / 2.0 + 4.0)
	root.add_child(_player)
	_runner = scene_runner(root)
	var run := Run.new()
	Game.start(run)
	_shop.setup(run, run.add_shop(data))
	_shop.set_physics_process(false)
	for watcher: Node in _watchers():
		watcher.set_physics_process(false)
	await _frames(3)


func _watchers() -> Array[Node]:
	var out: Array[Node] = []
	out.append_array(_shop.staff())
	out.append_array(_shop.cameras)
	return out


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


## Fa passare `seconds` per `who` e per il negozio; smette prima se `until` diventa vero.
func _pass(seconds: float, who: Array, until := Callable()) -> bool:
	for i in roundi(seconds / STEP):
		for watcher: Node in who:
			watcher._physics_process(STEP)
		_shop._physics_process(STEP)
		if until.is_valid() and until.call():
			return true
	return false


func _strikes() -> int:
	return Game.run.shops[_shop.index].strikes


## Mette il giocatore fermo in `at`, che ruba o no.
func _put_player(at: Vector3, stealing: bool) -> void:
	_player.set_physics_process(false)
	_player.global_position = at
	_player.picking = stealing
	await _frames(1)


## Un posto libero davanti alla telecamera `camera`, al centro di quello che riprende.
func _in_front_of(camera: SecurityCamera, distance := 3.5) -> Vector3:
	camera.eye.time = CameraEye.TURN_SECONDS / 2.0
	camera._turn()
	return camera.global_position + camera.cone.forward() * distance


func test_every_level_has_the_watchers_of_the_table() -> void:
	var guards := [0, 0, 1, 1, 2, 3]
	var cameras := [0, 0, 0, 2, 3, 6]
	for level in ShopData.LEVELS:
		var data := ShopData.for_level(level)
		assert_int(data.guards).is_equal(guards[level - 1]).is_equal(ShopData.GUARDS_BY_LEVEL.get(level, 0))
		assert_int(data.cameras).is_equal(cameras[level - 1]).is_equal(ShopData.CAMERAS_BY_LEVEL.get(level, 0))
		await _open(level)
		assert_int(_shop.clerks.size()).is_equal(ShopData.CLERKS_BY_LEVEL[level].size())
		assert_int(_shop.guards.size()).is_equal(data.guards)
		assert_int(_shop.cameras.size()).is_equal(data.cameras)
		assert_int(_shop.visible_packs()).is_equal(data.packs)


# --- Il controllore ---

func test_the_guard_sees_farther_narrower_and_sooner() -> void:
	await _open(3)
	var guard := _shop.guards[0]
	assert_float(guard.cone.direct_angle).is_equal(50.0)
	assert_float(guard.cone.direct_range).is_equal(8.0)
	assert_float(guard.cone.periphery_angle).is_equal(140.0)
	# Di fianco ai tavoli, che in mezzo fermano la vista.
	guard.global_position = _shop.to_global(Vector3(3, 0, -4))
	guard.head_yaw = PI
	guard.body_yaw = PI
	guard.tour = GuardRound.new(PackedVector3Array([_shop.to_global(Vector3(3, 0, 4))]))
	# A 7 m un commesso ti vedrebbe solo con la coda dell'occhio.
	await _put_player(_shop.to_global(Vector3(3, 0, 3)), true)
	guard._animate(0.0)
	_pass(0.25, [guard])
	assert_int(_strikes()).is_equal(0)
	assert_bool(guard.brain.is_alarmed()).is_true()
	_pass(0.1, [guard])
	assert_int(_strikes()).is_equal(1)
	# Durante la scena nessun altro dà richiami.
	_shop.clerks[0].caught.emit(_shop.clerks[0])
	assert_int(_strikes()).is_equal(1)


func test_the_guard_walks_all_his_round_at_his_pace() -> void:
	await _open(5)
	var guard := _shop.guards[0]
	var reached := {}
	var walked := 0.0
	var walking := 0.0
	for i in roundi(150.0 / STEP):
		var before := guard.global_position
		guard._physics_process(STEP)
		var moved := guard.global_position.distance_to(before)
		if moved > 0.0:
			walked += moved
			walking += STEP
		if guard.tour.step == GuardRound.Step.LOOK:
			reached[guard.tour.target] = true
			assert_float(guard.look_down).is_equal(0.0)
			assert_float(guard.global_position.distance_to(guard.tour.goal())).is_less(0.2)
	assert_int(reached.size()).is_equal(guard.tour.stops.size())
	assert_float(walked / walking).is_equal_approx(GuardRound.SPEED, 0.06)


func test_the_round_changes_every_morning_and_lasts_the_day() -> void:
	await _open(4)
	var guard := _shop.guards[0]
	var first := guard.tour.stops
	assert_array(Array(_shop.guard_stops(0, Game.run.shops[0].stock_seed))).is_equal(Array(first))
	_shop._sync()
	assert_array(Array(guard.tour.stops)).is_equal(Array(first))
	var tours := {}
	for morning in 12:
		Game.run.shops[0].restock(1000 + morning)
		_shop._sync()
		tours[guard.tour.stops] = true
		assert_vector(guard.global_position).is_equal_approx(guard.tour.stops[0], Vector3.ONE * 0.01)
	assert_int(tours.size()).is_greater(8)


func test_a_suspicious_clerk_warns_the_guard() -> void:
	await _open(3)
	var guard := _shop.guards[0]
	var clerk := _shop.clerks[0]
	var spot := _shop.to_global(Vector3(2, 0, 2))
	clerk.brain.last_seen = spot
	clerk.brain.became_suspicious.emit()
	assert_bool(guard.tour.is_detouring()).is_true()
	assert_vector(guard.tour.goal()).is_equal(spot)
	assert_float(guard.brain.suspicion).is_equal(0.0)
	assert_bool(_pass(30.0, [guard], func() -> bool:
		return guard.global_position.distance_to(spot) < 0.3)).is_true()
	assert_bool(_pass(5.0, [guard], func() -> bool: return not guard.tour.is_detouring())).is_true()


# --- Le telecamere e l'allarme ---

func test_a_camera_sees_nine_meters_with_a_blind_spot_below() -> void:
	await _open(4)
	var camera := _shop.cameras[0]
	for at: Array in [[3.5, true], [1.0, false], [9.5, false]]:
		await _put_player(_in_front_of(camera, at[0]), false)
		assert_bool(camera.sees(_player)).override_failure_message("a %s m" % at[0]).is_equal(at[1])
	# Un commesso in mezzo, o fermo lì sotto, non la copre: guarda dal soffitto.
	await _put_player(_in_front_of(camera), false)
	for distance: float in [0.3, 2.0]:
		_shop.clerks[0].global_position = _in_front_of(camera, distance)
		await _frames(2)
		assert_bool(camera.sees(_player)).is_true()
	# Dietro uno scaffale non ti vede.
	var shelf := _shop.to_global(_shop._shelves[-1].origin)
	camera.global_position = shelf + Vector3(0, 0, -2.5)
	camera.look_at(shelf)
	camera.eye.time = CameraEye.TURN_SECONDS / 2.0
	camera._turn()
	await _put_player(shelf + Vector3(0, 0, 2.0), false)
	assert_bool(camera.sees(_player)).is_false()


func test_stopping_while_the_light_blinks_is_free() -> void:
	await _open(4)
	var camera := _shop.cameras[0]
	await _put_player(_in_front_of(camera), true)
	_pass(0.6, [camera])
	assert_bool(camera.eye.is_warning()).is_true()
	_player.picking = false
	_pass(1.0, [camera])
	assert_object(_shop.alarm_clerk).is_null()
	assert_int(_strikes()).is_equal(0)


func test_the_alarm_sends_the_nearest_clerk_who_gives_one_strike() -> void:
	await _open(4)
	var events := monitor_signals(EventBus, false)
	Game.run.steal_pack(0, 0)
	var camera := _shop.cameras[0]
	await _put_player(_in_front_of(camera), true)
	assert_bool(_pass(1.0, [camera], func() -> bool: return _shop.alarm_clerk != null)).is_true()
	await assert_signal(events).is_emitted("alarm_started", [0])
	var runner := _shop.alarm_clerk
	assert_object(runner).is_same(_shop.nearest_to(_shop.clerks, _player.global_position))
	assert_int(_strikes()).is_equal(0)
	# Un allarme alla volta.
	assert_bool(_shop.start_alarm(_shop.cameras[1])).is_false()
	_player.picking = false
	assert_bool(_pass(15.0, [runner, camera], func() -> bool: return _shop.alarm_clerk == null)).is_true()
	await assert_signal(events).is_emitted("alarm_ended", [0, true])
	assert_int(_strikes()).is_equal(1)
	assert_int(Game.run.pockets.size()).is_equal(1)
	_pass(5.0, [runner, camera])
	assert_int(_strikes()).is_equal(1)
	assert_bool(runner.chasing).is_false()


func test_the_running_clerk_is_faster_than_slippers_not_than_running_shoes() -> void:
	await _open(4)
	var clerk := _shop.clerks[0]
	await _put_player(_shop.to_global(Vector3(0, 0, -7.5)), false)
	_shop.start_alarm(_shop.cameras[0])
	clerk = _shop.alarm_clerk
	clerk.global_position = _shop.to_global(Vector3(0, 0, 6.0))
	var before := clerk.global_position
	_pass(1.0, [clerk])
	assert_float(before.distance_to(clerk.global_position)).is_between(7.0, Clerk.CHASE_SPEED + 0.05)
	assert_float(Clerk.CHASE_SPEED).is_greater(Player.SPRINT_SPEED)
	Game.run.upgrades["shoes"] = 1
	assert_float(Clerk.CHASE_SPEED).is_less(Player.SPRINT_SPEED * Perks.speed_factor(Game.run))


func test_leaving_the_shop_ends_the_alarm_for_free() -> void:
	await _open(4)
	await _put_player(_shop.to_global(Vector3(0, 0, -7.5)), false)
	assert_bool(_shop.start_alarm(_shop.cameras[0])).is_true()
	var runner := _shop.alarm_clerk
	_pass(0.2, [runner])
	await _put_player(_shop.sidewalk(), false)
	_pass(0.1, [runner])
	assert_object(_shop.alarm_clerk).is_null()
	assert_bool(runner.chasing).is_false()
	await _put_player(_shop.door_inside(), false)
	_pass(0.5, [runner])
	assert_int(_strikes()).is_equal(0)
	assert_bool(Game.run.is_banned(0)).is_false()


func test_a_stolen_box_in_hand_trips_the_camera_and_goes_back() -> void:
	await _open(4)
	var shop := Game.run.shops[0]
	shop.cabinet_open = true
	assert_bool(Game.run.take_box(0, 0)).is_true()
	var camera := _shop.cameras[0]
	await _put_player(_in_front_of(camera), false)
	assert_bool(_pass(1.0, [camera], func() -> bool: return _shop.alarm_clerk != null)).is_true()
	_pass(15.0, [_shop.alarm_clerk], func() -> bool: return _shop.alarm_clerk == null)
	assert_int(_strikes()).is_equal(1)
	assert_bool(shop.has_box(0)).is_true()


# --- Gli Occhiali ---

func test_only_the_third_glasses_show_guards_and_cameras() -> void:
	await _open(4)
	await _put_player(_shop.to_global(Vector3(0, 0, 0)), false)
	_player.glasses_on = true
	for level in [2, 3]:
		Game.run.upgrades["special_glasses"] = level
		_pass(STEP, _watchers())
		assert_bool(_shop.clerks[0].cone_view.visible).is_true()
		assert_bool(_shop.guards[0].cone_view.visible).is_equal(level == 3)
		assert_bool(_shop.cameras[0].cone_view.visible).is_equal(level == 3)
	assert_int(_shop.cameras[0].cone_view.triangle_count()).is_greater(10)


# --- Il Megastore ---

func test_the_megastore_has_half_its_shelves_and_watchers_upstairs() -> void:
	await _open(6)
	var up := func(p: Vector3) -> bool: return p.y > 3.0
	assert_int(_shop._shelves.filter(func(t: Transform3D) -> bool: return up.call(t.origin)).size()).is_equal(100)
	assert_int(_shop.cameras.filter(func(c: SecurityCamera) -> bool: return up.call(c.global_position)).size()).is_equal(3)
	assert_int(_shop.clerks.filter(func(c: Clerk) -> bool: return up.call(c.global_position)).size()).is_equal(1)
	# Un controllore per piano, il terzo su e giù.
	var floors: Array = []
	for guard in _shop.guards:
		var here := {}
		for stop in guard.tour.stops:
			here[_shop._floor_of(stop)] = true
		floors.append(here.keys())
	assert_array(floors).is_equal([[0], [1], [0, 1]])


func test_you_walk_up_the_stairs() -> void:
	await _open(6)
	_player.global_position = _shop.to_global(Vector3(0, 0, 4))
	_player.rotation.y = 0.0
	_runner.simulate_action_press("move_forward")
	await _frames(150)
	_runner.simulate_action_release("move_forward")
	assert_float(_player.global_position.y).is_equal_approx(Shop.FLOOR_HEIGHT, 0.1)
	assert_bool(_shop.contains(_player.global_position)).is_true()


func test_the_third_guard_goes_up_and_down() -> void:
	await _open(6)
	var guard := _shop.guards[2]
	var floors := {}
	for i in roundi(240.0 / STEP):
		guard._physics_process(STEP)
		var at := guard.global_position
		assert_float(at.y).is_equal_approx(_shop.ground_at(at), 0.05)
		if not _shop._on_stairs(at):
			floors[_shop._floor_of(at)] = true
	assert_int(floors.size()).is_equal(2)


func test_the_alarm_reaches_you_upstairs_and_the_floor_blocks_the_view() -> void:
	await _open(6)
	var above := _shop.to_global(Vector3(0, Shop.FLOOR_HEIGHT, 13))
	await _put_player(above, true)
	# Sotto di te, al piano terra: il pavimento in mezzo.
	var guard := _shop.guards[0]
	guard.global_position = _shop.to_global(Vector3(0, 0, 14))
	guard.tour = GuardRound.new(PackedVector3Array([_shop.to_global(Vector3(0, 0, 10))]))
	_pass(1.0, [guard])
	assert_int(_strikes()).is_equal(0)
	assert_float(guard.brain.suspicion).is_equal(0.0)
	_player.picking = false
	var runner := _shop.clerks[0]
	assert_bool(_shop.start_alarm(_shop.cameras[5])).is_true()
	_shop.alarm_clerk.stop_chase()
	_shop.alarm_clerk = runner
	runner.start_chase()
	assert_bool(_pass(20.0, [runner], func() -> bool: return _shop.alarm_clerk == null)).is_true()
	assert_int(_strikes()).is_equal(1)
	assert_float(runner.global_position.y).is_equal_approx(Shop.FLOOR_HEIGHT, 0.05)


func test_you_are_walked_out_from_upstairs() -> void:
	await _open(6)
	await _put_player(_shop.to_global(Vector3(0, Shop.FLOOR_HEIGHT, -5)), false)
	for i in 3:
		_shop._catch_left = 0.0
		_shop.guards[1].caught.emit(_shop.guards[1])
	assert_object(_shop.ejection).is_not_null()
	var scene := _shop.ejection
	scene.set_physics_process(false)
	var seconds := 0.0
	while scene.phase != Ejection.Phase.DONE and seconds < 30.0:
		scene._physics_process(STEP)
		seconds += STEP
	assert_float(seconds).is_less(20.0)
	assert_float(_player.global_position.distance_to(_shop.sidewalk())).is_less(0.1)
