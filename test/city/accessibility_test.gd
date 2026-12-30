extends GdUnitTestSuite
## Le opzioni di accessibilità dentro il negozio (SPEC §10.2): premi una volta e la grazia, i
## sottotitoli, il mirino e l'oscillazione della testa.

const ROOM := "res://scenes/sandbox/shop_room.tscn"
const SPOT := 2 * ShopData.PACKS_PER_SHELF + 2
const PATH := "user://test_settings/accessibility.cfg"
const TOUCHED: Array[String] = ["once_steal", "once_sprint", "once_crouch", "once_vacuum",
		"sound_captions", "voice_captions", "crosshair_always", "head_bob"]

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _caught := []
var _old_path := ""
var _old_locale := ""


func before_test() -> void:
	_old_path = Settings.path
	_old_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	Settings.path = PATH
	_caught.clear()
	EventBus.caught_red_handed.connect(_on_caught)
	_runner = scene_runner(ROOM)
	_player = _runner.find_child("Player") as Player
	_shop = _runner.find_child("Shop") as Shop
	await _frames(5)


func after_test() -> void:
	EventBus.caught_red_handed.disconnect(_on_caught)
	for key in TOUCHED:
		Settings.set_value(key, GameSettings.FIELDS[key].default)
	for action in ["interact", "sprint", "crouch", "move_forward"]:
		Input.action_release(action)
	Settings.path = _old_path
	TranslationServer.set_locale(_old_locale)
	Game.run = null


func _on_caught(shop: int, strikes: int) -> void:
	_caught.append([shop, strikes])


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _seconds(seconds: float) -> void:
	await _frames(int(seconds * Engine.physics_ticks_per_second))


func _aim_at(spot: int) -> void:
	var pack := _shop.pack_body(spot).global_position + Vector3(0, Shop.PACK_SIZE.y / 2.0, 0)
	_player.global_position = Vector3(pack.x, 0, pack.z + 1.0)
	_player.rotation = Vector3.ZERO
	(_player.get_node("Head") as Node3D).rotation.x = atan2(pack.y - Player.STAND_EYES, 1.0)
	await _frames(3)


## Un tocco: giù e su.
func _tap(action: String) -> void:
	Input.action_press(action)
	await _frames(2)
	Input.action_release(action)
	await _frames(2)


func _captions() -> CaptionsHud:
	return _player.find_child("CaptionsHud", true, false) as CaptionsHud


func test_one_press_steals_the_pack() -> void:
	Settings.set_value("once_steal", true)
	await _aim_at(SPOT)
	await _tap("interact")
	await _seconds(1.0)
	assert_int(Game.run.pockets.size()).is_equal(1)


func test_a_second_press_stops_the_theft() -> void:
	Settings.set_value("once_steal", true)
	await _aim_at(SPOT)
	await _tap("interact")
	await _seconds(0.2)
	assert_float(_player.hold.fraction(1.0)).is_greater(0.0)
	await _tap("interact")
	assert_float(_player.hold.fraction(1.0)).is_equal(0.0)
	await _seconds(1.0)
	assert_int(Game.run.pockets.size()).is_equal(0)


func test_without_the_option_a_tap_steals_nothing() -> void:
	await _aim_at(SPOT)
	await _tap("interact")
	await _seconds(1.0)
	assert_int(Game.run.pockets.size()).is_equal(0)


## Il commesso davanti a te che ti guarda mentre rubi: "Ah!", poi `press_again` entro la grazia.
func _steal_seen(press_again: bool) -> void:
	Settings.set_value("once_steal", true)
	Settings.set_value("sound_captions", true)
	await _aim_at(SPOT)
	var clerk := _shop.clerks[0]
	clerk.set_physics_process(false)
	var gasps := []
	clerk.brain.gasped.connect(func() -> void: gasps.append(true))
	Input.action_press("interact")
	await _frames(2)
	Input.action_release("interact")
	# La barra corre da sola: il commesso, che la vede nel cono diretto, avanza coi passi veri.
	for i in 12:
		clerk.brain.update(1.0 / 60.0, VisionCone.Zone.DIRECT, _player.hold.fraction(1.0) > 0.0, true, _player.global_position, true)
		await _frames(1)
	assert_array(gasps).has_size(1)
	if press_again:
		await _tap("interact")
	for i in 40:
		clerk.brain.update(1.0 / 60.0, VisionCone.Zone.DIRECT, _player.hold.fraction(1.0) > 0.0, true, _player.global_position, true)
		await _frames(1)


func test_pressing_again_within_the_grace_saves_you() -> void:
	await _steal_seen(true)
	assert_array(_caught).is_empty()


func test_going_on_past_the_grace_gets_you_caught() -> void:
	await _steal_seen(false)
	assert_array(_caught).has_size(1)


func test_one_press_crouches_and_another_stands_up() -> void:
	Settings.set_value("once_crouch", true)
	await _tap("crouch")
	await _frames(5)
	assert_bool(_player.is_crouching).is_true()
	await _tap("crouch")
	await _frames(5)
	assert_bool(_player.is_crouching).is_false()


func test_one_press_sprints_until_you_stop() -> void:
	Settings.set_value("once_sprint", true)
	Input.action_press("move_forward")
	await _tap("sprint")
	assert_bool(_player.is_sprinting).is_true()
	Input.action_release("move_forward")
	await _frames(3)
	Input.action_press("move_forward")
	await _frames(3)
	assert_bool(_player.is_sprinting).is_false()


func test_captions_say_what_and_where() -> void:
	Settings.set_value("sound_captions", true)
	var source: Node3D = auto_free(Node3D.new())
	add_child(source)
	source.global_position = _player.eyes() - _player.camera().global_basis.x * 3.0
	EventBus.sound_heard.emit("CAPTION_KEYS", source, 16.0)
	await get_tree().process_frame
	await get_tree().process_frame
	assert_str(_captions().shown_text()).contains("◀ chiavi")


func test_captions_are_silent_when_off_or_too_far() -> void:
	var source: Node3D = auto_free(Node3D.new())
	add_child(source)
	source.global_position = _player.eyes() + Vector3(5, 0, 0)
	EventBus.sound_heard.emit("CAPTION_KEYS", source, 16.0)
	await get_tree().process_frame
	await get_tree().process_frame
	assert_str(_captions().shown_text()).not_contains("chiavi")
	Settings.set_value("sound_captions", true)
	source.global_position += Vector3(40, 0, 0)
	EventBus.sound_heard.emit("CAPTION_KEYS", source, 16.0)
	await get_tree().process_frame
	await get_tree().process_frame
	assert_str(_captions().shown_text()).not_contains("chiavi")


func test_voices_have_their_own_option() -> void:
	Settings.set_value("sound_captions", true)
	var source: Node3D = auto_free(Node3D.new())
	add_child(source)
	source.global_position = _player.eyes()
	EventBus.voice_heard.emit("CAPTION_CLERK", "Mh?", source, 14.0)
	await get_tree().process_frame
	await get_tree().process_frame
	assert_str(_captions().shown_text()).not_contains("Mh?")
	Settings.set_value("voice_captions", true)
	await get_tree().process_frame
	await get_tree().process_frame
	assert_str(_captions().shown_text()).contains("Commesso: Mh?")


func test_the_arrow_points_at_the_sound() -> void:
	var view := Transform3D.IDENTITY
	assert_str(CaptionsHud.direction(view, Vector3(0, 0, -5))).is_equal(CaptionsHud.FRONT)
	assert_str(CaptionsHud.direction(view, Vector3(5, 0, 0))).is_equal(CaptionsHud.RIGHT)
	assert_str(CaptionsHud.direction(view, Vector3(-5, 3, 0))).is_equal(CaptionsHud.LEFT)
	assert_str(CaptionsHud.direction(view, Vector3(1, 0, 5))).is_equal(CaptionsHud.BEHIND)
	# Girandosi a destra, quello che era a destra è davanti.
	assert_str(CaptionsHud.direction(view.rotated(Vector3.UP, -PI / 2.0), Vector3(5, 0, 0))) \
			.is_equal(CaptionsHud.FRONT)


func test_the_crosshair_can_show_only_on_things() -> void:
	var dot := _runner.find_child("InteractionPrompt") as InteractionPrompt
	assert_bool(dot.crosshair_shown()).is_true()
	Settings.set_value("crosshair_always", false)
	(_player.get_node("Head") as Node3D).rotation.x = 1.2
	await _frames(3)
	assert_bool(dot.crosshair_shown()).is_false()
	await _aim_at(SPOT)
	assert_bool(dot.crosshair_shown()).is_true()


func test_the_head_bobs_only_if_you_want() -> void:
	for wanted: bool in [true, false]:
		Settings.set_value("head_bob", wanted)
		# Lontano dal tavolo dei giocatori, che sta al centro.
		_player.global_position = Vector3(2.5, 0, 1)
		Input.action_press("move_forward")
		var moved := 0.0
		for i in 30:
			await _frames(1)
			# Solo in verticale: di lato la camera si sposta anche per scorrere fluida (`SmoothMotion`).
			moved = maxf(moved, absf(_player.camera().position.y))
		Input.action_release("move_forward")
		if wanted:
			assert_float(moved).is_greater(0.005)
			await _frames(30)
		else:
			assert_float(moved).is_equal_approx(0.0, 0.0001)
