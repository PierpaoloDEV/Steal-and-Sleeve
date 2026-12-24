extends GdUnitTestSuite
## Il commesso Distratto nel negozio di livello 1 (SPEC §4): sta dietro il bancone, trova la
## strada tra gli scaffali, e se ti coglie a rubare la bustina torna sullo scaffale e il
## negozio prende un richiamo, che l'HUD mostra come "1 su 3". Gli specchi sono sopra gli
## scaffali.

const ROOM := "res://scenes/sandbox/shop_room.tscn"
## Una bustina sul ripiano a 0,9 m dello scaffale centrale.
const SPOT := 2 * ShopData.PACKS_PER_SHELF + 2

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _previous_locale := ""
var _caught: Array = []


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_caught.clear()
	EventBus.caught_red_handed.connect(_on_caught)
	_runner = scene_runner(ROOM)
	_player = _runner.find_child("Player") as Player
	_shop = _runner.find_child("Shop") as Shop
	await _physics_frames(5)


func after_test() -> void:
	EventBus.caught_red_handed.disconnect(_on_caught)
	TranslationServer.set_locale(_previous_locale)
	Game.run = null


func _on_caught(shop: int, strikes: int) -> void:
	_caught.append([shop, strikes])


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _run() -> Run:
	return Game.run


func _clerk() -> Clerk:
	return _shop.clerks[0]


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


func test_level_one_has_one_distracted_clerk_at_the_counter() -> void:
	assert_int(_shop.clerks.size()).is_equal(1)
	var post := _shop.to_global(_shop.clerk_post().origin)
	assert_float(_clerk().global_position.distance_to(post)).is_less(0.01)
	assert_bool(_clerk().is_at_post()).is_true()
	# Tra il bancone e la vetrina, rivolto verso il negozio.
	var counter := _shop.counter_body().global_position
	assert_float(_clerk().global_position.z).is_greater(counter.z)
	assert_float(_clerk().global_position.z).is_less(_shop.to_global(Vector3(0, 0, 4)).z)


func test_paths_go_around_shelves_and_counter() -> void:
	var from := _clerk().global_position
	var to := _shop.to_global(Vector3(2.8, 0, -2.6))
	var points := _shop.path(from, to)
	assert_int(points.size()).is_greater(3)
	assert_float(points[points.size() - 1].distance_to(to)).is_less(0.01)
	var counter := _shop.to_local(_shop.counter_body().global_position)
	var previous := from
	for p in points:
		var local := _shop.to_local(p)
		assert_bool(_shop.contains(p)).is_true()
		# Mai dentro il bancone né dentro gli scaffali lungo il muro di fondo.
		var in_counter := absf(local.x - counter.x) < Shop.COUNTER_SIZE.x / 2.0 \
				and absf(local.z - counter.z) < Shop.COUNTER_SIZE.z / 2.0
		assert_bool(in_counter).is_false()
		assert_float(local.z).is_greater(-4.0 + Shop.SHELF_DEPTH + 0.2)
		# Passi corti: niente salti attraverso gli ostacoli.
		assert_float(previous.distance_to(p)).is_less(Shop.PATH_CELL * 2.0)
		previous = p


func test_stealing_while_he_is_on_the_phone_goes_unnoticed() -> void:
	await _aim_at(SPOT)
	await _hold_interact(Shop.STEAL_SECONDS + 0.1)
	assert_int(_run().pockets.size()).is_equal(1)
	assert_int(_run().shops[_shop.index].strikes).is_equal(0)
	assert_int(_clerk().brain.state).is_equal(ClerkBrain.State.CALM)
	# Al telefono, tranquillo, col telefono in mano.
	var look := _clerk().get_node("Visual") as CharacterModel
	assert_int(look.motion).is_equal(CharacterModel.Motion.PHONE)
	assert_int(look.mood).is_equal(CharacterModel.Mood.CALM)


func test_caught_red_handed_the_pack_goes_back_and_the_shop_gets_a_strike() -> void:
	await _aim_at(SPOT)
	# Il commesso è venuto a controllare ed è lì accanto, che ti guarda.
	var clerk := _clerk()
	clerk.global_position = _player.global_position + Vector3(-1.5, 0, 0.6)
	clerk.brain.investigate()
	await _physics_frames(30)
	assert_int(clerk.brain.state).is_equal(ClerkBrain.State.INVESTIGATING)
	assert_bool(clerk.brain.is_watching()).is_true()
	var look := clerk.get_node("Visual") as CharacterModel
	assert_int(look.mood).is_equal(CharacterModel.Mood.SUSPICIOUS)

	await _hold_interact(Shop.STEAL_SECONDS + 0.1)
	assert_int(_run().shops[_shop.index].strikes).is_equal(1)
	assert_array(_caught).contains_exactly([[_shop.index, 1]])
	assert_int(_run().pockets.size()).is_equal(0)
	assert_bool(_run().shops[_shop.index].has_pack(SPOT)).is_true()
	assert_int(_run().shops[_shop.index].stock()).is_equal(40)
	assert_str(clerk.mark_text()).is_equal("!")
	assert_str(clerk.bubble_text()).is_equal("EHI!")
	var voice := clerk.get_node("Voice") as AudioStreamPlayer3D
	assert_str(voice.get_meta(Audio.META)).is_equal("voice_ehi")
	assert_float(voice.pitch_scale).is_equal(Babble.DISTRACTED)
	# La faccia arrabbiata arriva in un attimo, non di colpo.
	assert_int(look.mood).is_equal(CharacterModel.Mood.ANGRY)
	await _physics_frames(int(CharacterModel.EXPRESSION_SECONDS * Engine.physics_ticks_per_second) + 10)
	assert_float(look.expression_now()).is_equal_approx(2.0, 0.01)
	var hud := _runner.find_child("StrikesHud") as StrikesHud
	await _physics_frames(2)
	assert_str(hud.shown_text()).is_equal("1 su 3")


func test_after_a_catch_the_key_must_be_pressed_again() -> void:
	await _aim_at(SPOT)
	var clerk := _clerk()
	clerk.global_position = _player.global_position + Vector3(-1.5, 0, 0.6)
	clerk.brain.investigate()
	await _physics_frames(30)
	# Tenendo premuto il tasto dopo il flagrante la barra non riparte.
	await _hold_interact(2.5)
	assert_int(_run().shops[_shop.index].strikes).is_equal(1)
	assert_int(_run().pockets.size()).is_equal(0)


func test_the_strikes_note_shows_only_inside_the_shop() -> void:
	var hud := _runner.find_child("StrikesHud") as StrikesHud
	assert_str(hud.shown_text()).is_equal("")
	await _aim_at(SPOT)
	await _physics_frames(2)
	assert_str(hud.shown_text()).is_equal("0 su 3")
	_player.global_position = _shop.to_global(Vector3(0, 0, 7))
	await _physics_frames(3)
	assert_str(hud.shown_text()).is_equal("")


func test_mirrors_hang_above_the_shelves_facing_the_aisle() -> void:
	var shelves := Shop.shelf_transforms(Vector2(8, 8), 5)
	var mirrors := Shop.mirror_transforms(shelves)
	assert_int(mirrors.size()).is_equal(2)
	for m in mirrors:
		assert_float(m.origin.y).is_greater(1.8)
		var facing := m.basis.z
		assert_float(facing.y).is_less(0.0) # inclinato verso il basso
		assert_float(facing.z).is_greater(0.5) # verso il negozio, dal muro di fondo
	assert_int(_shop.get_node("Mirrors").get_child_count()).is_equal(2)
