extends GdUnitTestSuite
## Il negozio di livello 1 costruito dai dati e il furto a mano (SPEC §3.5 B, §3.7):
## si mira una bustina, si tiene premuto E per 0,8 s e la bustina passa in tasca.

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


## A un metro dallo scaffale, con lo sguardo sulla bustina.
func _aim_at(spot: int) -> void:
	var pack := _shop.pack_body(spot).global_position + Vector3(0, Shop.PACK_SIZE.y / 2.0, 0)
	_player.global_position = Vector3(pack.x, 0, pack.z + 1.0)
	_player.rotation = Vector3.ZERO
	var head := _player.get_node("Head") as Node3D
	head.rotation.x = atan2(pack.y - Player.STAND_EYES, 1.0)
	await _physics_frames(3)


func _hold_interact(seconds: float) -> void:
	_runner.simulate_action_press("interact")
	await _physics_frames(int(seconds * Engine.physics_ticks_per_second))
	_runner.simulate_action_release("interact")
	await _physics_frames(2)


func _prompt() -> InteractionPrompt:
	return _runner.find_child("InteractionPrompt") as InteractionPrompt


func _pockets_hud() -> PocketsHud:
	return _runner.find_child("PocketsHud") as PocketsHud


func test_shop_is_built_from_its_data() -> void:
	var data: ShopData = _run().shops[_shop.index].data
	assert_int(_shop.visible_packs()).is_equal(data.packs)
	# Cinque scaffali affiancati: un mobile lungo coi piccoli ai lati.
	assert_int(_shop.get_node("Shelves").get_child_count()).is_equal(3)
	var floor_mesh := (_shop.get_node("Interior/Floor").get_child(0) as MeshInstance3D).mesh as BoxMesh
	assert_that(Vector2(floor_mesh.size.x, floor_mesh.size.z)).is_equal(data.size)


func test_shelves_stay_inside_the_shop() -> void:
	for size in [Vector2(8, 8), Vector2(10, 10)]:
		var spots := Shop.shelf_transforms(size, 10)
		assert_int(spots.size()).is_equal(10)
		for t in spots:
			assert_float(absf(t.origin.x)).is_less(size.x / 2.0)
			assert_float(absf(t.origin.z)).is_less(size.y / 2.0)
		for i in spots.size():
			for j in range(i + 1, spots.size()):
				assert_float(spots[i].origin.distance_to(spots[j].origin)).is_greater(0.39)


func test_aiming_a_pack_shows_steal() -> void:
	await _aim_at(SPOT)
	assert_str(_prompt().shown_text()).is_equal("[E] Ruba")


func test_holding_e_steals_the_pack() -> void:
	# false: EventBus è un autoload, il test non deve liberarlo alla fine.
	var stolen := monitor_signals(EventBus, false)
	await _aim_at(SPOT)
	await _hold_interact(Shop.STEAL_SECONDS + 0.1)
	assert_int(_run().pockets.size()).is_equal(1)
	assert_int(_run().shops[_shop.index].stock()).is_equal(39)
	assert_bool(_shop.pack_body(SPOT).visible).is_false()
	assert_int(_shop.visible_packs()).is_equal(39)
	assert_int(_pockets_hud().shown_filled()).is_equal(1)
	await assert_signal(stolen).is_emitted("pack_stolen", [_shop.index, SPOT])


func test_releasing_early_does_nothing() -> void:
	await _aim_at(SPOT)
	_runner.simulate_action_press("interact")
	await _physics_frames(30)
	assert_float(_prompt().shown_progress()).is_between(0.3, 0.9)
	_runner.simulate_action_release("interact")
	await _physics_frames(2)
	assert_float(_prompt().shown_progress()).is_equal(0.0)
	assert_int(_run().pockets.size()).is_equal(0)
	assert_int(_run().shops[_shop.index].stock()).is_equal(40)
	assert_bool(_shop.pack_body(SPOT).visible).is_true()


func test_full_pockets_stop_stealing() -> void:
	for spot in 4:
		_run().steal_pack(_shop.index, spot)
	# HUD e scaffali leggono il Run a ogni fotogramma disegnato.
	await _runner.simulate_frames(2)
	assert_bool(_pockets_hud().shows_full()).is_true()
	assert_int(_pockets_hud().shown_filled()).is_equal(4)
	await _aim_at(SPOT)
	assert_str(_prompt().shown_text()).is_empty()
	await _hold_interact(Shop.STEAL_SECONDS + 0.2)
	assert_int(_run().pockets.size()).is_equal(4)
	assert_int(_run().shops[_shop.index].stock()).is_equal(36)
	assert_bool(_shop.pack_body(SPOT).visible).is_true()


func test_sweeping_onto_a_pack_with_the_key_down_does_not_steal() -> void:
	_runner.simulate_action_press("interact")
	await _physics_frames(2)
	await _aim_at(SPOT)
	await _physics_frames(int(1.2 * Engine.physics_ticks_per_second))
	assert_float(_prompt().shown_progress()).is_equal(0.0)
	assert_int(_run().pockets.size()).is_equal(0)
	_runner.simulate_action_release("interact")
	await _physics_frames(2)
	await _hold_interact(Shop.STEAL_SECONDS + 0.1)
	assert_int(_run().pockets.size()).is_equal(1)


func test_shelves_follow_the_stock_in_the_run() -> void:
	_run().steal_pack(_shop.index, SPOT)
	await _runner.simulate_frames(2)
	assert_bool(_shop.pack_body(SPOT).visible).is_false()
	assert_int(_shop.visible_packs()).is_equal(39)


## Da un metro, in piedi, si mira ogni ripiano: quello di sopra non copre le bustine.
func test_every_row_can_be_aimed_at_standing() -> void:
	for spot in range(SPOT - 2, SPOT + 6):
		await _aim_at(spot)
		assert_object(_player.focused).override_failure_message("Posto %d" % spot).is_not_null()
		assert_object(_player.focused.get_parent()).is_same(_shop.pack_body(spot))
