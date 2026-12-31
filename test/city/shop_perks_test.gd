extends GdUnitTestSuite
## I potenziamenti del giocatore nel negozio di livello 1 (SPEC §9.1): Mani veloci accorciano la
## barra, i Guanti calamita rubano da lontano, la Monetina fa girare il commesso, gli Occhiali
## disegnano i coni a terra, il Travestimento riapre la porta, il Radar legge la bustina mirata,
## il Carrello paga tutto insieme e il bancone apre Tutto lo scaffale.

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


func _clerk() -> Clerk:
	return _shop.clerks[0]


## Aspetta che la mira legga lo stato di adesso. Il negozio si rimette in pari col Run a ogni fotogramma
## disegnato, la mira lo rilegge al passo di fisica dopo: quindi prima i fotogrammi, poi i passi. Al
## contrario, sul PC carico i passi cadono tutti prima del fotogramma e il foglietto resta quello vecchio.
## Due per tipo, perché il segnale arriva prima che i nodi facciano il loro giro.
func _settle_aim() -> void:
	await _physics_frames(3)
	await _runner.simulate_frames(2)
	await _physics_frames(2)


## A `distance` metri dallo scaffale, con lo sguardo sulla bustina.
func _aim_at(spot: int, distance := 1.0) -> void:
	var pack := _shop.pack_body(spot).global_position + Vector3(0, Shop.PACK_SIZE.y / 2.0, 0)
	_player.global_position = Vector3(pack.x, 0, pack.z + distance)
	_player.rotation = Vector3.ZERO
	var head := _player.get_node("Head") as Node3D
	head.rotation.x = atan2(pack.y - Player.STAND_EYES, distance)
	await _settle_aim()


func _hold_interact(seconds: float) -> void:
	_runner.simulate_action_press("interact")
	await _physics_frames(int(seconds * Engine.physics_ticks_per_second))
	_runner.simulate_action_release("interact")
	await _physics_frames(2)


func _press(action: String) -> void:
	_runner.simulate_action_press(action)
	await _physics_frames(2)
	_runner.simulate_action_release(action)
	await _physics_frames(2)
	await _runner.simulate_frames(2)


func _prompt() -> InteractionPrompt:
	return _runner.find_child("InteractionPrompt") as InteractionPrompt


## Dal lato dei clienti, a un metro dal bancone.
func _aim_at_counter() -> void:
	var counter := _shop.counter_body().global_position
	var near_side := counter - Vector3(0, 0, Shop.COUNTER_SIZE.z / 2.0)
	var target := Vector3(counter.x, Shop.COUNTER_SIZE.y - 0.15, near_side.z)
	_player.global_position = Vector3(target.x, 0, target.z - 1.0)
	_player.rotation = Vector3(0, PI, 0)
	var head := _player.get_node("Head") as Node3D
	head.rotation.x = atan2(target.y - Player.STAND_EYES, 1.0)
	await _settle_aim()


# --- Mani veloci, Scarpe ---

func test_quick_hands_shorten_the_steal_bar() -> void:
	_shop.set_clerks_active(false)
	await _aim_at(SPOT)
	await _hold_interact(0.45)
	assert_int(_run().pockets.size()).is_equal(0)
	_run().upgrades["quick_hands"] = 5
	await _runner.simulate_frames(2)
	await _aim_at(SPOT + 1)
	await _hold_interact(0.45)
	assert_int(_run().pockets.size()).is_equal(1)


func test_shoes_make_you_faster() -> void:
	assert_float(_player.current_speed()).is_equal(Player.WALK_SPEED)
	_run().upgrades["shoes"] = 2
	assert_float(_player.current_speed()).is_equal_approx(Player.WALK_SPEED * 1.3, 1e-4)


# --- Guanti calamita ---

func test_out_of_reach_nothing_without_gloves() -> void:
	await _aim_at(SPOT, 3.5)
	assert_str(_prompt().shown_text()).is_empty()


func test_magnet_gloves_steal_from_afar() -> void:
	# In mezzo al negozio il commesso potrebbe vederti: qui conta solo la distanza.
	_shop.set_clerks_active(false)
	_run().upgrades["magnet_gloves"] = 2
	await _aim_at(SPOT, 3.5)
	assert_str(_prompt().shown_text()).is_equal("[E] Ruba")
	await _hold_interact(Shop.STEAL_SECONDS + 0.1)
	assert_int(_run().pockets.size()).is_equal(1)
	assert_bool(_run().shops[_shop.index].has_pack(SPOT)).is_false()


func test_from_afar_you_cannot_grab_to_buy() -> void:
	_run().upgrades["magnet_gloves"] = 2
	await _aim_at(SPOT, 3.5)
	await _press("grab")
	assert_object(_run().held).is_null()


# --- Monetina ---

func test_a_coin_makes_the_clerk_look_at_the_noise() -> void:
	_run().supplies["coin"] = 1
	await _aim_at(SPOT)
	var landing := _player.throw_coin()
	assert_bool(landing.is_finite()).is_true()
	assert_int(_run().supply("coin")).is_equal(0)
	await _physics_frames(int((Player.COIN_FLIGHT + 0.1) * Engine.physics_ticks_per_second))
	assert_bool(_clerk().is_distracted_by_noise()).is_true()
	await _physics_frames(int(Clerk.NOISE_SECONDS * Engine.physics_ticks_per_second) + 5)
	assert_bool(_clerk().is_distracted_by_noise()).is_false()


func test_without_coins_nothing_flies() -> void:
	await _aim_at(SPOT)
	assert_bool(_player.throw_coin().is_finite()).is_false()


# --- Occhiali ---

func test_without_glasses_the_cone_is_invisible() -> void:
	assert_bool(_player.toggle_glasses()).is_false()
	await _physics_frames(3)
	assert_bool(_clerk().cone_view.visible).is_false()


func test_glasses_draw_the_direct_cone_then_the_periphery() -> void:
	_run().upgrades["special_glasses"] = 1
	assert_bool(_player.toggle_glasses()).is_true()
	await _physics_frames(3)
	assert_bool(_clerk().cone_view.visible).is_true()
	var direct_only := _clerk().cone_view.triangle_count()
	assert_int(direct_only).is_greater(0)
	_run().upgrades["special_glasses"] = 2
	await _physics_frames(3)
	assert_int(_clerk().cone_view.triangle_count()).is_greater(direct_only)
	# V li rispegne.
	_player.toggle_glasses()
	await _physics_frames(3)
	assert_bool(_clerk().cone_view.visible).is_false()


# --- Travestimento ---

func test_a_disguise_opens_the_door_again() -> void:
	_run().supplies["disguise"] = 1
	for i in 3:
		_run().catch_red_handed(_shop.index)
	_player.global_position = _shop.sidewalk()
	await _physics_frames(3)
	await _runner.simulate_frames(2)
	assert_bool(_shop.is_door_closed()).is_true()
	var disguise := _shop.get_node("Facade/Door/Panel/Disguise") as Interactable
	assert_bool(disguise.enabled).is_true()
	disguise.interact(_player)
	await _runner.simulate_frames(2)
	assert_bool(_run().is_banned(_shop.index)).is_false()
	assert_bool(_shop.is_door_closed()).is_false()
	assert_int(_run().supply("disguise")).is_equal(0)


func test_without_a_disguise_the_door_offers_nothing() -> void:
	for i in 3:
		_run().catch_red_handed(_shop.index)
	_player.global_position = _shop.sidewalk()
	await _physics_frames(3)
	await _runner.simulate_frames(2)
	assert_bool((_shop.get_node("Facade/Door/Panel/Disguise") as Interactable).enabled).is_false()


# --- Radar ---

func test_radar_3_reads_the_aimed_pack_in_the_shop() -> void:
	_run().upgrades["rare_radar"] = 2
	await _aim_at(SPOT)
	assert_str(_prompt().shown_text()).is_equal("[E] Ruba")
	_run().upgrades["rare_radar"] = 3
	await _aim_at(SPOT + 1)
	assert_str(_prompt().shown_text()).contains("Carta di valore:")


func test_radar_4_names_the_best_pack_of_the_shelf() -> void:
	_run().upgrades["rare_radar"] = 4
	var first := SPOT - SPOT % ShopData.PACKS_PER_SHELF
	var bests := 0
	for spot in range(first, first + ShopData.PACKS_PER_SHELF):
		if _shop.radar_note(spot).contains("la migliore dello scaffale"):
			bests += 1
	assert_int(bests).is_equal(1)


# --- Carrello e bancone ---

func test_the_cart_pays_everything_at_once() -> void:
	_run().upgrades["shopping_cart"] = 1
	_run().money = 100_00
	await _aim_at(SPOT)
	await _press("grab")
	await _aim_at(SPOT + 1)
	await _press("grab")
	assert_int(_run().held_items.size()).is_equal(2)
	await _aim_at_counter()
	assert_str(_prompt().shown_text()).is_equal("[E] Paga 8 €")
	await _press("interact")
	assert_int(_run().pockets.size()).is_equal(2)
	assert_int(_run().money).is_equal(92_00)


func test_with_whole_shelf_the_counter_opens_its_screen() -> void:
	_run().upgrades["whole_shelf"] = 1
	var asked := monitor_signals(_shop, false)
	await _aim_at_counter()
	assert_str(_prompt().shown_text()).is_equal("[E] Tutto lo scaffale")
	await _press("interact")
	await assert_signal(asked).is_emitted("whole_shelf_asked", [_shop.index])


func test_without_whole_shelf_the_empty_counter_says_nothing() -> void:
	await _aim_at_counter()
	assert_str(_prompt().shown_text()).is_empty()
