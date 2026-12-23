extends GdUnitTestSuite
## I tavoli con chi gioca a carte in mezzo ai negozi (SPEC §3.7): ci si gira attorno, e a chi gioca si
## sfila la bustina dalla tasca dietro.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")

var _runner: GdUnitSceneRunner
var _shop: Shop
var _player: Player
var _run: Run


func after_test() -> void:
	Game.run = null


func _open(level: int) -> void:
	var root: Node3D = auto_free(Node3D.new())
	var street := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(60, 0.2, 60)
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
	_run = Run.new()
	Game.start(_run)
	_shop.setup(_run, _run.add_shop(data))
	await _physics_frames(3)


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


## Dietro al giocatore `seat`, a un passo, con lo sguardo sulla sua tasca.
func _aim_at_pocket(seat: int) -> void:
	var body := _pocket(seat)
	var target := body.global_position + Vector3(0, Shop.PACK_SIZE.y / 2.0, 0)
	var back := body.global_basis.z
	_player.global_position = Vector3(target.x, 0, target.z) + back * 1.0
	_player.rotation = Vector3(0, atan2(back.x, back.z), 0)
	(_player.get_node("Head") as Node3D).rotation.x = atan2(target.y - Player.STAND_EYES, 1.0)
	await _physics_frames(3)


func _pocket(seat: int) -> StaticBody3D:
	@warning_ignore("integer_division")
	return _shop.tables[seat / ShopData.PLAYERS_PER_TABLE].pocket_body(seat)


func _hold_interact(seconds: float) -> void:
	_runner.simulate_action_press("interact")
	await _physics_frames(int(seconds * Engine.physics_ticks_per_second))
	_runner.simulate_action_release("interact")
	await _physics_frames(2)


func _hide_clerks() -> void:
	for clerk in _shop.staff():
		clerk.process_mode = Node.PROCESS_MODE_DISABLED


func test_every_shelf_and_every_pocket_can_be_reached() -> void:
	for level in [1, 2, 3]:
		await _open(level)
		assert_int(_shop.tables.size()).is_equal(_shop.data.tables)
		var goals := PackedVector3Array()
		for spot in range(0, _shop.data.packs, ShopData.PACKS_PER_SHELF):
			goals.append(_shop.shelf_front(spot).origin)
		for seat in _shop.data.table_seats():
			goals.append(_pocket(seat).global_position + _pocket(seat).global_basis.z * 0.8)
		var bodies: Array[Vector3] = []
		for table in _shop.tables:
			bodies.append(table.global_position)
		for goal in goals:
			var way := _shop.path(_shop.door_inside(), goal)
			assert_int(way.size()).is_greater(0)
			assert_float(Vector2(way[-1].x - goal.x, way[-1].z - goal.z).length()) \
					.override_failure_message("Livello %d: %s non si raggiunge" % [level, goal]).is_less(0.35)
			for point in way:
				for at in bodies:
					# Mai dentro il quadrato del tavolo coi suoi giocatori.
					assert_float(maxf(absf(point.x - at.x), absf(point.z - at.z))) \
							.is_greater(GameTable.FOOTPRINT / 2.0)


func test_picking_a_pocket_takes_twice_a_shelf_steal() -> void:
	await _open(1)
	_hide_clerks()
	var picked := monitor_signals(EventBus, false)
	var stock := _run.shop_at(0).stock()
	await _aim_at_pocket(0)
	assert_object(_player.focused).is_not_null()
	assert_str(_player.focused.prompt_key).is_equal("PICK_POCKET")
	assert_bool(_player.focused.is_theft).is_true()
	await _hold_interact(Shop.STEAL_SECONDS + 0.2)
	assert_int(_run.pockets.size()).is_equal(0)
	await _hold_interact(Shop.STEAL_SECONDS * Perks.POCKET_FACTOR + 0.2)
	assert_int(_run.pockets.size()).is_equal(1)
	# Non è della scorta: gli scaffali restano pieni.
	assert_int(_run.shop_at(0).stock()).is_equal(stock)
	assert_int(_run.shop_at(0).seat_packs()).is_equal(3)
	assert_bool(_pocket(0).visible).is_false()
	assert_bool(_pocket(1).visible).is_true()
	await assert_signal(picked).is_emitted("pocket_picked", [0, 0])


func test_every_pocket_can_be_aimed_at() -> void:
	await _open(3)
	_hide_clerks()
	for seat in _shop.data.table_seats():
		await _aim_at_pocket(seat)
		assert_object(_player.focused).override_failure_message("Posto %d" % seat).is_not_null()
		assert_object(_player.focused.get_parent()).is_same(_pocket(seat))


## Preso con le mani in tasca: un richiamo, e la bustina resta al suo giocatore.
func test_caught_picking_a_pocket_is_a_strike() -> void:
	await _open(1)
	_hide_clerks()
	await _aim_at_pocket(0)
	_runner.simulate_action_press("interact")
	await _physics_frames(20)
	assert_bool(_shop.sees_theft(_player)).is_true()
	_shop.clerks[0].caught.emit(_shop.clerks[0])
	_runner.simulate_action_release("interact")
	await _physics_frames(2)
	assert_int(_run.shop_at(0).strikes).is_equal(1)
	assert_int(_run.pockets.size()).is_equal(0)
	assert_int(_run.shop_at(0).seat_packs()).is_equal(4)


## Nei negozi lontani, dove non si ragiona, al tavolo non c'è nessuno.
func test_nobody_plays_in_far_shops() -> void:
	await _open(1)
	_shop.set_clerks_active(false)
	assert_bool(_pocket(0).visible).is_false()
	assert_int(_pocket(0).collision_layer).is_equal(0)
	_shop.set_clerks_active(true)
	assert_bool(_pocket(0).visible).is_true()
