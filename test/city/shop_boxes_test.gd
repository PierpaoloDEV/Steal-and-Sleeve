extends GdUnitTestSuite
## Vetrinetta, chiave e box nel negozio di livello 2 (SPEC §3.6): si ruba la chiave, si apre il
## vetro, il box si vede in mano e rallenta; chi lo vede non pagato dà un richiamo e il box torna.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
const LEVEL_2 := "res://data/shops/shop_level_2.tres"

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _run: Run
var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	var data: ShopData = load(LEVEL_2)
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
	_run = Run.new()
	Game.start(_run)
	_shop.setup(_run, _run.add_shop(data))
	# Il Girovago non c'entra, tranne dove serve.
	_shop.set_clerks_active(false)
	await _frames(3)


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


## Aspetta che la mira legga lo stato di adesso. Il negozio si rimette in pari col Run a ogni fotogramma
## disegnato, la mira lo rilegge al passo di fisica dopo: quindi prima i fotogrammi, poi i passi. Al
## contrario, sul PC carico i passi cadono tutti prima del fotogramma e il foglietto resta quello vecchio.
## Due per tipo, perché il segnale arriva prima che i nodi facciano il loro giro.
func _settle_aim() -> void:
	await _frames(3)
	await _runner.simulate_frames(2)
	await _frames(2)


## Davanti a `target`, a `distance` metri verso `side`, con lo sguardo su di esso.
func _look_at(target: Vector3, side: Vector3, distance := 1.0) -> void:
	_player.global_position = Vector3(target.x, 0, target.z) + side * distance
	_player.velocity = Vector3.ZERO
	_player.rotation = Vector3(0, atan2(side.x, side.z), 0)
	(_player.get_node("Head") as Node3D).rotation.x = atan2(target.y - Player.STAND_EYES, distance)
	await _settle_aim()


func _hold(seconds: float) -> void:
	_runner.simulate_action_press("interact")
	await _frames(int(seconds * Engine.physics_ticks_per_second))
	_runner.simulate_action_release("interact")
	await _frames(2)
	await _runner.simulate_frames(2)


func _press(action: String) -> void:
	_runner.simulate_action_press(action)
	await _frames(2)
	_runner.simulate_action_release(action)
	await _frames(2)
	await _runner.simulate_frames(2)


func _prompt() -> String:
	return (_runner.find_child("InteractionPrompt") as InteractionPrompt).shown_text()


func _held() -> HeldBox:
	return _runner.find_child("HeldBox") as HeldBox


func _aim_at_door() -> void:
	var cabinet := Shop.cabinet_transforms(_shop.data)[0]
	await _look_at(_shop.global_transform * (cabinet * Vector3(0, 1.1, 0.19)), cabinet.basis.z)


func _aim_at_box() -> void:
	await _look_at(_shop.boxes.box_body(0).global_position + Vector3(0, 0.14, 0),
			Shop.cabinet_transforms(_shop.data)[0].basis.z)


func _open_with_key() -> void:
	_run.take_key(0, _run.shops[0].key_spot())
	_run.unlock_cabinet(0)
	await _runner.simulate_frames(2)


func test_every_hiding_place_gives_the_key() -> void:
	for wanted in _shop.data.key_spots.size():
		var day := 0
		while _run.shops[0].key_spot() != wanted:
			day += 1
			_run.shops[0].restock(day)
		_run.put_back_key()
		await _runner.simulate_frames(2)
		var key := _shop.boxes.key_body()
		assert_bool(key.visible).is_true()
		var spot := _shop.data.key_spots[wanted]
		# Davanti all'oggetto; per la cassa, dal lato del commesso.
		var side := spot.transform().basis.z
		if spot.name_key == "KEY_SPOT_REGISTER":
			side = Vector3(1, 0, -0.6).normalized()
		await _look_at(key.global_position, side, 1.2)
		assert_str(_prompt()).override_failure_message(spot.name_key).is_equal("[E] Ruba la chiave")
		await _hold(Perks.steal_seconds(_run) + 0.1)
		assert_int(_run.key_shop).override_failure_message("troppo in fretta").is_equal(-1)
		await _hold(Perks.key_seconds(_run) + 0.2)
		assert_int(_run.key_shop).override_failure_message(spot.name_key).is_equal(0)
		assert_bool(key.visible).is_false()
		assert_bool(_held().shows_key()).is_true()


func test_the_glass_stays_shut_without_the_key() -> void:
	await _aim_at_door()
	assert_str(_prompt()).is_equal("[E] Chiusa: serve la chiave")
	await _press("interact")
	assert_bool(_run.shops[0].cabinet_open).is_false()
	await _aim_at_box()
	assert_str(_prompt()).is_equal("[E] Chiusa: serve la chiave")


func test_key_then_box_in_hand_slows_and_f_puts_it_back() -> void:
	var events := monitor_signals(EventBus, false)
	_run.take_key(0, _run.shops[0].key_spot())
	await _aim_at_door()
	assert_str(_prompt()).is_equal("[E] Apri la vetrinetta")
	await _press("interact")
	assert_bool(_run.shops[0].cabinet_open).is_true()
	var fast := _player.current_speed()
	await _aim_at_box()
	assert_str(_prompt()).is_equal("[E] Prendi il box")
	await _hold(Perks.steal_seconds(_run) + 0.2)
	assert_int(_run.boxes.size()).is_equal(1)
	await assert_signal(events).is_emitted("box_taken", [0, 0])
	assert_bool(_shop.boxes.box_body(0).visible).is_false()
	assert_bool(_held().shows_box()).is_true()
	assert_float(_player.current_speed()).is_equal_approx(fast * 0.6, 0.01)
	await _press("grab")
	assert_array(_run.boxes).is_empty()
	assert_bool(_shop.boxes.box_body(0).visible).is_true()
	assert_bool(_held().visible).is_false()


## Il giocatore resta davanti agli occhi del commesso che gira, al massimo per `seconds`: si ferma
## al primo richiamo, o dopo un secondo e mezzo in vista. Restituisce per quanti fotogrammi è stato nel cono diretto.
func _stay_in_sight(seconds: float) -> int:
	var clerk := _shop.clerks[0]
	_shop.set_clerks_active(true)
	var seen := 0
	for i in int(seconds * Engine.physics_ticks_per_second):
		var ahead := -clerk.cone.global_basis.z
		ahead.y = 0.0
		_player.global_position = clerk.global_position + ahead.normalized() * 1.2
		_player.global_position.y = 0.0
		await _frames(1)
		if clerk.cone.zone_of(_player.eyes(), [_player.get_rid()] as Array[RID]) == VisionCone.Zone.DIRECT:
			seen += 1
		if _run.shops[0].strikes > 0 or seen >= 90:
			break
	return seen


func test_seen_with_an_unpaid_box_is_red_handed_and_it_goes_back() -> void:
	await _open_with_key()
	_run.take_box(0, 0)
	await _stay_in_sight(20.0)
	assert_int(_run.shops[0].strikes).is_equal(1)
	assert_array(_run.boxes).is_empty()
	assert_bool(_run.shops[0].has_box(0)).is_true()
	await _frames(int((Shop.FLY_TO_CLERK + Shop.FLY_TO_SHELF + 0.3) * Engine.physics_ticks_per_second))
	await _runner.simulate_frames(2)
	assert_bool(_shop.boxes.box_body(0).visible).is_true()


func test_a_paid_or_hidden_box_is_not_a_problem() -> void:
	await _open_with_key()
	_run.take_box(0, 0)
	_run.boxes[0].box.paid = true
	assert_int(await _stay_in_sight(20.0)).is_equal(90)
	assert_int(_run.shops[0].strikes).is_equal(0)
	_run.boxes[0].box.paid = false
	_run.upgrades["duffel_bag"] = 1
	assert_int(await _stay_in_sight(20.0)).is_equal(90)
	assert_int(_run.shops[0].strikes).is_equal(0)
	assert_bool(_held().visible).is_false()


func _aim_at_counter() -> void:
	var counter := _shop.counter_body().global_position
	await _look_at(Vector3(counter.x + 0.3, Shop.COUNTER_SIZE.y - 0.15,
			counter.z - Shop.COUNTER_SIZE.z / 2.0), Vector3(0, 0, -1))


func test_buying_a_box_from_the_clerk() -> void:
	await _aim_at_counter()
	assert_str(_prompt()).is_empty()
	_run.money = 150_00
	await _runner.simulate_frames(2)
	await _frames(2)
	assert_str(_prompt()).is_equal("[E] Compra un box (100 €)")
	await _press("interact")
	assert_array(_run.boxes).is_empty()
	await _hold(Shop.ASK_BOX_SECONDS + 0.2)
	assert_int(_run.money).is_equal(50_00)
	assert_bool(_run.boxes[0].box.paid).is_true()
	assert_bool(_held().shows_box()).is_true()


func test_paying_the_box_you_carry() -> void:
	await _open_with_key()
	_run.take_box(0, 0)
	_run.money = 100_00
	await _aim_at_counter()
	assert_str(_prompt()).is_equal("[E] Paga 100 €")
	await _press("interact")
	assert_bool(_run.boxes[0].box.paid).is_true()
	assert_int(_run.money).is_equal(0)


func test_picking_the_lock_is_seen_noisy_and_opens() -> void:
	_run.upgrades["lockpick"] = 1
	await _aim_at_door()
	assert_str(_prompt()).is_equal("[E] Scassina")
	await _press("interact")
	var panel := _shop.boxes.picking
	assert_object(panel).is_not_null()
	assert_bool(_player.locked).is_true()
	assert_bool(_player.is_stealing()).is_true()
	var heard: Array[float] = []
	panel.noise.connect(func(from: float) -> void: heard.append(from))
	panel.game.tip = panel.game.zone - 1.0
	panel.strike()
	for pin in LockpickGame.PINS:
		panel.game.tip = panel.game.zone + 0.01
		panel.strike()
	assert_array(heard).contains_exactly([12.0, 4.0, 4.0, 4.0])
	assert_bool(_run.shops[0].cabinet_open).is_true()
	assert_bool(_player.locked).is_false()
	assert_bool(_player.is_stealing()).is_false()


func test_moving_gives_up_on_the_lock() -> void:
	_run.upgrades["lockpick"] = 1
	await _aim_at_door()
	await _press("interact")
	await _press("move_back")
	assert_object(_shop.boxes.picking).is_null()
	assert_bool(_player.locked).is_false()
	assert_bool(_run.shops[0].cabinet_open).is_false()


func test_the_clerk_can_walk_to_every_stop_around_the_new_furniture() -> void:
	for stop in _shop.patrol_stops():
		var way := _shop.path(_shop.clerk_post().origin, stop.origin)
		assert_int(way.size()).is_greater(0)
		assert_float(way[-1].distance_to(stop.origin)).is_less(0.6)
