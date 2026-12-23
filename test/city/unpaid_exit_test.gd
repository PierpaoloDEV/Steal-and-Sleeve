extends GdUnitTestSuite
## Uscire dal negozio di livello 1 con una bustina in mano non pagata (SPEC §3.5 A, §4.3): se un
## commesso ti vede passare la porta è flagrante e la bustina torna sullo scaffale; se nessuno ti
## vede resta in mano.

const ROOM := "res://scenes/sandbox/shop_room.tscn"
const SPOT := 2 * ShopData.PACKS_PER_SHELF + 2

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _caught: Array = []


func before_test() -> void:
	_caught.clear()
	EventBus.caught_red_handed.connect(_on_caught)
	_runner = scene_runner(ROOM)
	_player = _runner.find_child("Player") as Player
	_shop = _runner.find_child("Shop") as Shop
	await _physics_frames(5)


func after_test() -> void:
	EventBus.caught_red_handed.disconnect(_on_caught)
	Game.run = null


func _on_caught(shop: int, strikes: int) -> void:
	_caught.append([shop, strikes])


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _run() -> Run:
	return Game.run


## Dietro il bancone, al suo posto, rivolto verso la porta o dalla parte opposta.
func _turn_clerk(to_door: bool) -> void:
	var clerk := _shop.clerks[0]
	var to := _shop.door_inside() - clerk.global_position
	var yaw := Clerk._yaw_of(to if to_door else -to)
	clerk.set_physics_process(false)
	clerk.look_down = 0.0
	clerk.head_yaw = yaw
	clerk.body_yaw = yaw
	clerk._animate(0.0)


## Dalla porta al marciapiede a piedi, un passo per volta.
func _walk_out() -> void:
	var from := _shop.door_inside()
	var to := _shop.sidewalk()
	_player.global_position = from
	await _physics_frames(3)
	await _runner.simulate_frames(2)
	for i in range(1, 31):
		if _shop.ejection != null:
			return
		_player.global_position = from.lerp(to, i / 30.0)
		await _physics_frames(1)
	await _runner.simulate_frames(2)


func test_seen_leaving_with_an_unpaid_pack_is_red_handed() -> void:
	_run().steal_pack(_shop.index, 0)
	_run().grab_pack(_shop.index, SPOT)
	_turn_clerk(true)
	await _walk_out()
	assert_array(_caught).contains_exactly([[_shop.index, 1]])
	assert_object(_run().held).is_null()
	assert_bool(_run().shops[_shop.index].has_pack(SPOT)).is_true()
	assert_int(_run().pockets.size()).is_equal(1)
	assert_int(_shop.clerks[0].brain.state).is_equal(ClerkBrain.State.CAUGHT)
	assert_str(_shop.clerks[0].bubble_text()).is_equal(tr(Clerk.HEY))
	assert_object(_shop.find_child("FlyingPack", true, false)).is_not_null()


func test_unseen_the_pack_stays_in_hand() -> void:
	_run().grab_pack(_shop.index, SPOT)
	_turn_clerk(false)
	await _walk_out()
	assert_bool(_shop.contains(_player.global_position)).is_false()
	assert_array(_caught).is_empty()
	assert_object(_run().held).is_not_null()
	assert_int(_run().shops[_shop.index].strikes).is_equal(0)


func test_a_paid_pack_walks_out_in_plain_sight() -> void:
	_run().money = 1000
	_run().grab_pack(_shop.index, SPOT)
	assert_bool(_run().pay_held(_shop.index)).is_true()
	_turn_clerk(true)
	await _walk_out()
	assert_array(_caught).is_empty()
	assert_int(_run().pockets.size()).is_equal(1)


func test_carrying_the_pack_around_inside_is_fine() -> void:
	_run().grab_pack(_shop.index, SPOT)
	_turn_clerk(true)
	_player.global_position = _shop.door_inside()
	await _physics_frames(60)
	assert_array(_caught).is_empty()
	assert_object(_run().held).is_not_null()


func test_the_third_strike_on_the_doorstep_is_the_quick_ejection() -> void:
	_run().catch_red_handed(_shop.index)
	_run().catch_red_handed(_shop.index)
	_run().grab_pack(_shop.index, SPOT)
	_turn_clerk(true)
	await _walk_out()
	assert_bool(_run().is_banned(_shop.index)).is_true()
	assert_object(_shop.ejection).is_not_null()
	assert_bool(_shop.ejection.escorted).is_false()
	var frames := 0
	while _shop.ejection != null and frames < 600:
		await get_tree().physics_frame
		frames += 1
	assert_object(_shop.ejection).is_null()
	assert_bool(_player.locked).is_false()
	assert_bool(_shop.is_door_closed()).is_true()
	assert_bool(_shop.contains(_player.global_position)).is_false()
