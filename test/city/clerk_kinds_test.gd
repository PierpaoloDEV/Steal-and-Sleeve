extends GdUnitTestSuite
## I caratteri dei commessi nel negozio (SPEC §4.4): il Girovago di livello 2 fa il suo giro
## tra gli scaffali a 1,25 m/s e si sente dai passi; il Curioso al bancone si insospettisce se
## vai accovacciato; con più commessi i richiami sono del negozio e conta solo chi ti becca per
## primo.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
const LEVEL_2 := "res://data/shops/shop_level_2.tres"

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop


func after_test() -> void:
	Game.run = null


## Un negozio coi dati `data` su una strada, e il giocatore fuori dalla porta.
func _open(data: ShopData) -> void:
	var root: Node3D = auto_free(Node3D.new())
	var street := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(40, 0.2, 40)
	shape.shape = box
	shape.position.y = -0.1
	street.add_child(shape)
	root.add_child(street)
	_shop = SHOP_SCENE.instantiate()
	root.add_child(_shop)
	_player = PLAYER_SCENE.instantiate()
	_player.position = Vector3(0, 0, data.size.y / 2.0 + 4.0)
	root.add_child(_player)
	_runner = scene_runner(root)
	var run := Run.new()
	Game.start(run)
	_shop.setup(run, run.add_shop(data))
	await _physics_frames(3)


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _seconds(seconds: float) -> void:
	await _physics_frames(int(seconds * Engine.physics_ticks_per_second))


func _data(kinds: Array[ShopData.ClerkKind]) -> ShopData:
	var data: ShopData = load("res://data/shops/shop_level_1.tres").duplicate()
	data.clerks = kinds
	return data


func test_level_two_has_a_wanderer_among_the_shelves() -> void:
	await _open(load(LEVEL_2))
	assert_int(_shop.clerks.size()).is_equal(1)
	assert_float((_shop.clerks[0].get_node("Voice") as AudioStreamPlayer3D).pitch_scale) \
			.is_equal_approx(Babble.WANDERER, 0.001)
	var clerk := _shop.clerks[0]
	assert_int(clerk.kind).is_equal(ShopData.ClerkKind.WANDERER)
	assert_object(clerk.patrol).is_not_null()
	assert_int(clerk.patrol.stops.size()).is_equal(_shop.data.shelf_count())
	assert_float(clerk.global_position.distance_to(clerk.patrol.stops[0].origin)).is_less(0.01)


func test_the_wanderer_walks_his_round_at_his_pace() -> void:
	await _open(load(LEVEL_2))
	var clerk := _shop.clerks[0]
	# Dado fisso: a caso può tornare indietro così spesso da non vedere quattro scaffali in 30 s.
	var dice := RandomNumberGenerator.new()
	dice.seed = 49
	clerk.patrol = WandererPatrol.new(clerk.patrol.stops, 0, dice)
	var steps := [0]
	clerk.stepped.connect(func() -> void: steps[0] += 1)
	var walked := 0.0
	var walking_time := 0.0
	var tidied := 0
	var reached: Array[int] = []
	var previous := clerk.global_position
	for i in 30 * Engine.physics_ticks_per_second:
		await get_tree().physics_frame
		var moved := clerk.global_position - previous
		moved.y = 0.0
		previous = clerk.global_position
		if clerk.patrol.step == WandererPatrol.Step.WALK and moved.length() > 0.0:
			walked += moved.length()
			walking_time += 1.0 / Engine.physics_ticks_per_second
		elif clerk.patrol.step == WandererPatrol.Step.TIDY:
			tidied += 1
			if not reached.has(clerk.patrol.target):
				reached.append(clerk.patrol.target)
	assert_float(walked / walking_time).is_equal_approx(WandererPatrol.SPEED, 0.05)
	assert_int(reached.size()).is_greater(3)
	assert_int(tidied).is_greater(2 * Engine.physics_ticks_per_second)
	# I passi: uno ogni ~0,75 m.
	assert_int(steps[0]).is_greater(int(walked))
	# Sempre nelle corsie, mai dentro gli scaffali.
	assert_bool(_shop.contains(clerk.global_position)).is_true()


## Il corpo che ti ferma, e che copre la vista agli altri, sta dove sta il commesso.
func test_the_body_follows_the_clerk() -> void:
	await _open(load(LEVEL_2))
	var clerk := _shop.clerks[0]
	await _seconds(1.5)
	var body := clerk.get_node("Body") as PhysicsBody3D
	var at := PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM) as Transform3D
	assert_float(at.origin.distance_to(clerk.global_position)).is_less(0.1)


func test_the_wanderer_tidies_facing_the_shelf() -> void:
	await _open(load(LEVEL_2))
	var clerk := _shop.clerks[0]
	while clerk.patrol.step != WandererPatrol.Step.TIDY:
		await get_tree().physics_frame
	await _seconds(1.0)
	var stop := clerk.patrol.stops[clerk.patrol.target]
	assert_float(clerk.global_position.distance_to(stop.origin)).is_less(0.3)
	assert_float(absf(angle_difference(clerk.head_yaw, stop.basis.get_euler().y))).is_less(0.1)
	assert_float(clerk.look_down).is_greater(0.2)


func test_the_curious_one_minds_you_crouching() -> void:
	await _open(_data([ShopData.ClerkKind.CURIOUS]))
	var clerk := _shop.clerks[0]
	assert_object(clerk.routine).is_instanceof(CuriousRoutine)
	# In piedi in mezzo al negozio, davanti al bancone: niente di strano.
	_player.global_position = clerk.global_position + Vector3(0, 0, -3.5)
	await _seconds(2.0)
	assert_float(clerk.brain.suspicion).is_equal(0.0)
	_runner.simulate_action_press("crouch")
	await _seconds(2.0)
	_runner.simulate_action_release("crouch")
	assert_bool(_player.is_crouching).is_true()
	assert_float(clerk.brain.suspicion).is_greater(30.0)


func test_counter_clerks_stand_side_by_side() -> void:
	await _open(_data([ShopData.ClerkKind.CURIOUS, ShopData.ClerkKind.DISTRACTED]))
	assert_int(_shop.clerks.size()).is_equal(2)
	var a := _shop.clerks[0].global_position
	var b := _shop.clerks[1].global_position
	assert_float(a.distance_to(b)).is_equal_approx(Shop.COUNTER_CLERK_SPACING, 0.01)
	assert_bool(_shop.clerks[0].is_at_post()).is_true()
	assert_bool(_shop.clerks[1].is_at_post()).is_true()


func test_two_clerks_catching_you_give_one_strike() -> void:
	await _open(_data([ShopData.ClerkKind.DISTRACTED, ShopData.ClerkKind.WANDERER]))
	_player.global_position = _shop.global_position
	await _physics_frames(2)
	_shop.clerks[0].caught.emit(_shop.clerks[0])
	_shop.clerks[1].caught.emit(_shop.clerks[1])
	assert_int(Game.run.shops[_shop.index].strikes).is_equal(1)
	# Finita la scena del flagrante, il prossimo conta di nuovo.
	await _seconds(ClerkBrain.CAUGHT_SECONDS + 0.1)
	_shop.clerks[1].caught.emit(_shop.clerks[1])
	assert_int(Game.run.shops[_shop.index].strikes).is_equal(2)


func test_wanderers_start_apart() -> void:
	var data := _data([ShopData.ClerkKind.WANDERER, ShopData.ClerkKind.WANDERER])
	await _open(data)
	assert_int(_shop.clerks[0].patrol.target).is_not_equal(_shop.clerks[1].patrol.target)
