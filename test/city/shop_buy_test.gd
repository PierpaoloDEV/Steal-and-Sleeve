extends GdUnitTestSuite
## Comprare nel negozio di livello 1 (SPEC §3.5 A): F afferra la bustina senza dirlo a schermo,
## la bustina si vede in mano e al bancone "[E] Paga" la mette in tasca come comprata.

const ROOM := "res://scenes/sandbox/shop_room.tscn"
## Una bustina sul ripiano a 0,9 m dello scaffale centrale.
const SPOT := 2 * ShopData.PACKS_PER_SHELF + 2

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_runner = scene_runner(ROOM)
	_player = _runner.find_child("Player") as Player
	_shop = _runner.find_child("Shop") as Shop
	await _physics_frames(5)


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)
	Game.run = null


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _run() -> Run:
	return Game.run


## A un metro dal punto `target`, con lo sguardo su di esso: verso il fondo del negozio se
## `facing_back`, altrimenti verso la porta.
func _look_at(target: Vector3, facing_back: bool) -> void:
	var step := 1.0 if facing_back else -1.0
	_player.global_position = Vector3(target.x, 0, target.z + step)
	_player.rotation = Vector3(0, 0 if facing_back else PI, 0)
	var head := _player.get_node("Head") as Node3D
	head.rotation.x = atan2(target.y - Player.STAND_EYES, 1.0)
	await _physics_frames(3)


func _aim_at_pack(spot: int) -> void:
	await _look_at(_shop.pack_body(spot).global_position + Vector3(0, Shop.PACK_SIZE.y / 2.0, 0), true)


## Dal lato dei clienti, a un metro dal bancone.
func _aim_at_counter() -> void:
	var counter := _shop.counter_body().global_position
	var near_side := counter - Vector3(0, 0, Shop.COUNTER_SIZE.z / 2.0)
	await _look_at(Vector3(counter.x, Shop.COUNTER_SIZE.y - 0.15, near_side.z), false)


func _press(action: String) -> void:
	_runner.simulate_action_press(action)
	await _physics_frames(2)
	_runner.simulate_action_release(action)
	await _physics_frames(2)
	# Scaffali e bancone leggono il Run a ogni fotogramma disegnato.
	await _runner.simulate_frames(2)


func _prompt() -> InteractionPrompt:
	return _runner.find_child("InteractionPrompt") as InteractionPrompt


func _held_pack() -> HeldPack:
	return _runner.find_child("HeldPack") as HeldPack


func test_aiming_a_pack_never_mentions_grabbing() -> void:
	await _aim_at_pack(SPOT)
	assert_str(_prompt().shown_text()).is_equal("[E] Ruba")


func test_f_grabs_the_pack_into_the_hand() -> void:
	await _aim_at_pack(SPOT)
	await _press("grab")
	assert_object(_run().held).is_not_null()
	assert_int(_run().held_spot).is_equal(SPOT)
	assert_bool(_shop.pack_body(SPOT).visible).is_false()
	assert_bool(_held_pack().visible).is_true()
	assert_int(_run().pockets.size()).is_equal(0)


func test_with_a_pack_in_hand_the_shelves_are_off_limits() -> void:
	await _aim_at_pack(SPOT)
	await _press("grab")
	await _aim_at_pack(SPOT + 1)
	assert_str(_prompt().shown_text()).is_empty()


func test_f_again_puts_the_pack_back() -> void:
	await _aim_at_pack(SPOT)
	await _press("grab")
	await _press("grab")
	assert_object(_run().held).is_null()
	assert_bool(_shop.pack_body(SPOT).visible).is_true()
	assert_bool(_held_pack().visible).is_false()
	assert_int(_run().shops[_shop.index].stock()).is_equal(40)


func test_the_counter_is_silent_with_empty_hands() -> void:
	await _aim_at_counter()
	assert_str(_prompt().shown_text()).is_empty()


func test_paying_at_the_counter_puts_a_bought_pack_in_the_pockets() -> void:
	var events := monitor_signals(EventBus, false)
	_run().money = 1000
	await _aim_at_pack(SPOT)
	await _press("grab")
	await _aim_at_counter()
	assert_str(_prompt().shown_text()).is_equal("[E] Paga 4 €")
	await _press("interact")
	assert_int(_run().money).is_equal(600)
	assert_int(_run().pockets.size()).is_equal(1)
	assert_bool(_run().pockets[0].paid).is_true()
	assert_object(_run().held).is_null()
	assert_bool(_held_pack().visible).is_false()
	assert_str(_prompt().shown_text()).is_empty()
	await assert_signal(events).is_emitted("pack_bought", [_shop.index, SPOT])
	await assert_signal(events).wait_until(50).is_not_emitted("pack_stolen")


func test_without_money_the_counter_refuses() -> void:
	_run().money = 0
	await _aim_at_pack(SPOT)
	await _press("grab")
	await _aim_at_counter()
	assert_str(_prompt().shown_text()).is_equal("[E] Paga 4 € (hai solo 0 €)")
	await _press("interact")
	assert_int(_run().money).is_equal(0)
	assert_int(_run().pockets.size()).is_equal(0)
	assert_object(_run().held).is_not_null()
