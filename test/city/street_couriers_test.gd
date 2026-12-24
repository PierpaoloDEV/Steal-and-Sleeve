extends GdUnitTestSuite
## Corriere e droni per strada (SPEC §9.5.1): i droni ti seguono, bici e motorino si parcheggiano, aspettano fuori dalle porte senza mai
## entrare, prendono il carico con [E] solo per strada e tornano in tempo. Il tempo lo fa scorrere il test.

const CITY := "res://scenes/city/city.tscn"
const STEP := 1.0 / 30.0
const STREET := Vector3(20, 0, 0)

var _run: Run
var _city: City
var _player: Player
var _taken: Array[int] = []


func before_test() -> void:
	_player = null
	_taken.clear()
	EventBus.load_collected.connect(_on_taken)


func after_test() -> void:
	EventBus.load_collected.disconnect(_on_taken)
	Game.run = null
	Game.paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _on_taken(count: int) -> void:
	_taken.append(count)


func _open(tier: int) -> void:
	# Aprendone un'altra nello stesso test, il giocatore della città di prima non conta più.
	if _player != null:
		_player.remove_from_group(Player.GROUP)
	_run = Run.new_game(1)
	_run.first_day = null
	_run.upgrades = {"courier": tier}
	_run.begin_day()
	# Il tempo del Run lo fa scorrere `_pass`.
	Game.paused = true
	Game.start(_run)
	var runner := scene_runner(CITY)
	await get_tree().process_frame
	_city = runner.scene() as City
	_player = runner.find_child("Player") as Player
	_player.set_physics_process(false)
	_city.couriers.set_physics_process(false)


func _pass(seconds: float) -> void:
	for i in roundi(seconds / STEP):
		if i % 3 == 0:
			_run.advance_tick()
		_city.couriers.advance(STEP)


## Mira il corriere `i` come farebbe chi gioca, e preme E.
func _aim_and_use(i: int) -> void:
	var target := _city.couriers.actors[i].use.get_parent().get_child(0) as Node3D
	_player.face(target.global_position)
	await get_tree().physics_frame
	await get_tree().physics_frame
	_player._update_focus()
	assert_object(_player.focused).is_same(_city.couriers.actors[i].use)
	_player.focused.interact(_player)


func _inside() -> Vector3:
	return _city.shops[0].door_inside()


func _flat(from: Vector3, to: Vector3) -> float:
	return Vector2(from.x - to.x, from.z - to.z).length()


func test_they_wait_outside_the_door_and_never_go_in() -> void:
	for tier in [1, 2, 3, 4, 5]:
		await _open(tier)
		_player.global_position = STREET
		_pass(3.0)
		assert_int(_city.couriers.actors.size()).is_equal(Perks.couriers(_run))
		_player.global_position = _inside()
		_run.steal_pack(0, 0)
		for i in 60:
			_pass(0.1)
			for actor in _city.couriers.actors:
				for shop in _city.shops:
					assert_bool(shop.contains(actor.global_position)).is_false()
		for actor in _city.couriers.actors:
			assert_float(_flat(actor.global_position, _city.shops[0].sidewalk())).is_less(4.0)
		# Dentro non prendono niente.
		assert_int(_run.pockets.size()).is_equal(1)
		assert_array(_taken).is_empty()


func test_outside_e_hands_over_the_load() -> void:
	await _open(1)
	_player.global_position = _inside()
	_run.steal_pack(0, 0)
	_run.steal_pack(0, 1)
	_pass(8.0)
	assert_bool(_city.couriers.actors[0].use.enabled).is_false()
	_player.global_position = _city.shops[0].sidewalk()
	_pass(1.0)
	# Da solo non prende niente.
	assert_int(_run.pockets.size()).is_equal(2)
	await _aim_and_use(0)
	_pass(0.2)
	assert_array(_taken).is_equal([2])
	assert_int(_run.pockets.size()).is_equal(0)
	assert_int(_run.deposit.size()).is_equal(2)
	var actor := _city.couriers.actors[0]
	assert_bool(actor.shows_cargo()).is_true()
	# Va allo Scivolo, sparisce dentro e torna in tempo.
	_pass(37.0)
	assert_bool(actor.visible).is_false()
	_pass(37.0)
	assert_bool(actor.visible).is_true()
	assert_bool(actor.is_travelling()).is_true()
	assert_bool(actor.shows_cargo()).is_false()
	assert_float(_flat(actor.global_position, _player.global_position)).is_less(10.0)
	_pass(1.0)
	assert_bool(actor.is_travelling()).is_false()


func test_drones_climb_over_the_street_and_come_back_from_the_far_end() -> void:
	await _open(5)
	_player.global_position = Vector3(100, 0, 0)
	_pass(1.0)
	_run.pockets.append(_run.shops[0].take(0))
	_pass(0.1)
	await _aim_and_use(0)
	var highest := 0.0
	for i in 95:
		_pass(0.1)
		highest = maxf(highest, _city.couriers.actors[0].global_position.y)
	assert_float(highest).is_equal_approx(StreetCourier.CRUISE, 0.01)
	_pass(1.0)
	assert_int(_run.couriers.next_free()).is_equal(0)
	assert_float(_flat(_city.couriers.actors[0].global_position, _player.global_position)).is_less(4.0)


func test_drones_keep_up_with_you() -> void:
	await _open(3)
	_player.global_position = STREET
	_pass(1.0)
	for i in 100:
		_player.global_position.x += 7.0 * 0.05
		_pass(0.1)
		assert_float(_flat(_city.couriers.actors[0].global_position, _player.global_position)) \
				.is_between(1.0, 6.5)


## Nella piazzetta all'inizio della strada ti seguono, girando attorno alla Statua.
func test_drones_follow_you_into_the_west_square() -> void:
	await _open(3)
	var middle := City.WEST_SQUARE.get_center()
	for spot: Vector3 in [Vector3(middle.x + 3.0, 0, 0), Vector3(City.WEST_SQUARE.position.x + 1.0, 0, 12.0)]:
		_player.global_position = spot
		_pass(20.0)
		for actor in _city.couriers.actors:
			var at := actor.global_position
			assert_float(_flat(at, spot)).is_less(4.0)
			assert_bool(City.on_west_square(at)).is_true()
			assert_float(_flat(at, Vector3(middle.x, 0, middle.y))).is_greater(2.5)


func test_bike_and_scooter_park_where_you_went_in_last() -> void:
	for tier in [1, 2]:
		await _open(tier)
		var actor := _city.couriers.actors[0]
		var parked := actor.global_position
		assert_float(_flat(parked, City.YOUR_DOOR)).is_less(3.0)
		# Per strada non ti segue.
		_player.global_position = STREET
		_pass(4.0)
		assert_float(_flat(actor.global_position, parked)).is_less(0.01)
		for i in [0, 1]:
			_player.global_position = _city.shops[i].door_inside()
			_pass(0.1)
			# Ci va pedalando, non ci compare.
			assert_float(_flat(actor.global_position, _city.shops[i].sidewalk())).is_greater(10.0)
			_pass(10.0)
			assert_float(_flat(actor.global_position, _city.shops[i].sidewalk())).is_less(3.0)
			# Uscito, resta lì.
			var there := actor.global_position
			_player.global_position = STREET
			_pass(1.0)
			assert_float(_flat(actor.global_position, there)).is_less(0.01)
		_player.global_position = _city.your_shop.home_spot()
		_pass(12.0)
		assert_float(_flat(actor.global_position, parked)).is_less(0.01)


func test_back_from_a_trip_it_never_jumps_even_if_you_change_shop() -> void:
	await _open(1)
	_player.global_position = _inside()
	_pass(8.0)
	_player.global_position = _city.shops[0].sidewalk()
	_run.pockets.append(_run.shops[0].take(0))
	_pass(0.1)
	await _aim_and_use(0)
	var actor := _city.couriers.actors[0]
	_pass(73.0)
	assert_bool(actor.visible).is_true()
	_player.global_position = _city.shops[1].door_inside()
	var last := actor.global_position
	for i in 100:
		_pass(0.1)
		assert_float(_flat(actor.global_position, last)).is_less(1.0)
		last = actor.global_position
	assert_float(_flat(last, _city.shops[1].sidewalk())).is_less(3.0)


func test_drones_are_silent() -> void:
	for tier in [3, 5]:
		await _open(tier)
		_pass(0.1)
		assert_array(_city.couriers.find_children("*", "AudioStreamPlayer3D", true, false)).is_empty()


func test_in_the_evening_nobody_is_there_and_a_new_tier_comes_in_the_morning() -> void:
	await _open(1)
	_pass(0.1)
	assert_int(_city.couriers.actors.size()).is_equal(1)
	_run.close_shops()
	_run.arrive_home()
	_pass(0.1)
	assert_int(_city.couriers.actors.size()).is_equal(0)
	_run.upgrades["courier"] = 4
	_run.open_shop()
	_pass(0.1)
	assert_int(_city.couriers.actors.size()).is_equal(2)
	assert_bool(_city.couriers.actors[0].flies()).is_true()


func test_the_rider_reaches_pedals_and_handlebar() -> void:
	for tier in [1, 2]:
		await _open(tier)
		_pass(0.1)
		await get_tree().process_frame
		await get_tree().process_frame
		var model := _city.couriers.actors[0].model
		var skeleton := model.find_child("Skeleton3D", true, false) as Skeleton3D
		var pose := model.find_child("RiderPose", true, false) as RiderPose
		var seen := {}
		pose.modification_processed.connect(func() -> void:
			for bone: String in ["hand_l", "hand_r", "foot_l", "foot_r"]:
				seen[bone] = skeleton.global_transform \
						* skeleton.get_bone_global_pose(skeleton.find_bone(bone)).origin)
		await get_tree().process_frame
		await get_tree().process_frame
		assert_int(seen.size()).is_equal(4)
		for i in 2:
			var side: String = ["l", "r"][i]
			assert_float(seen["hand_" + side].distance_to(pose.hands[i].global_position)).is_less(0.08)
			assert_float(seen["foot_" + side].distance_to(
					pose.feet[i].global_position + Vector3.UP * RiderPose.ANKLE)).is_less(0.08)


func test_every_drone_of_a_big_swarm_is_within_reach_and_none_blocks_you() -> void:
	await _open(8)
	_player.global_position = STREET
	_pass(3.0)
	assert_int(_city.couriers.actors.size()).is_equal(6)
	for i in 6:
		_run.pockets.append(_run.shops[0].take(i))
		_pass(0.1)
		await _aim_and_use(i)
	assert_array(_taken).is_equal([1, 1, 1, 1, 1, 1])
	assert_int(_player.collision_mask & Shop.PACK_LAYER).is_equal(0)


func test_the_prompt_goes_away_with_a_courier_you_were_aiming_at() -> void:
	await _open(3)
	_player.global_position = STREET
	_pass(3.0)
	_run.pockets.append(_run.shops[0].take(0))
	_pass(0.1)
	await _aim_and_use(0)
	_run.close_shops()
	_run.arrive_home()
	_pass(0.1)
	await get_tree().physics_frame
	await get_tree().physics_frame
	var seen := []
	_player.focus_changed.connect(func(i: Interactable) -> void: seen.append(i))
	_player._update_focus()
	assert_object(_player.focused).is_null()
	assert_array(seen).is_equal([null])
