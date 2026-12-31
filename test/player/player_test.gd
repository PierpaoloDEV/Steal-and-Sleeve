extends GdUnitTestSuite
## Il giocatore nella stanza grigia: movimento dalle azioni dell'Input Map, raggio dalla
## camera, prompt sul foglietto e interazione col cubo.

const ROOM := "res://scenes/sandbox/grey_room.tscn"

var _runner: GdUnitSceneRunner
var _player: Player
var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_runner = scene_runner(ROOM)
	_player = _runner.find_child("Player") as Player
	await _physics_frames(10)


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _horizontal_speed() -> float:
	return Vector2(_player.velocity.x, _player.velocity.z).length()


## Davanti al cubo, con lo sguardo in giù quanto basta a mirarlo.
func _aim_at_cube() -> void:
	_player.global_position = Vector3(0, 0, -0.6)
	_player.look(Vector2(0, 0.75 / _player.mouse_sensitivity))
	await _physics_frames(3)


func _prompt() -> InteractionPrompt:
	return _runner.find_child("InteractionPrompt") as InteractionPrompt


func test_aiming_the_cube_shows_the_prompt() -> void:
	assert_str(_prompt().shown_text()).is_empty()
	await _aim_at_cube()
	assert_object(_player.focused).is_not_null()
	assert_str(_prompt().shown_text()).is_equal("[E] Interagisci")
	assert_bool(_runner.find_child("Note").visible).is_true()


func test_looking_away_hides_the_prompt() -> void:
	await _aim_at_cube()
	_player.look(Vector2(PI / _player.mouse_sensitivity, 0))
	await _physics_frames(3)
	assert_object(_player.focused).is_null()
	assert_str(_prompt().shown_text()).is_empty()


func test_interact_changes_the_cube() -> void:
	var cube := _runner.find_child("Cube")
	var before: Color = cube.color()
	await _aim_at_cube()
	_runner.simulate_action_press("interact")
	await _physics_frames(2)
	_runner.simulate_action_release("interact")
	assert_int(cube.uses).is_equal(1)
	assert_that(cube.color()).is_not_equal(before)


## Un pannello chiuso con E ridà i comandi mentre il tasto è ancora giù (#268).
func test_the_press_that_gives_the_controls_back_is_not_used_again() -> void:
	var cube := _runner.find_child("Cube")
	await _aim_at_cube()
	_player.lock()
	_runner.simulate_action_press("interact")
	_player.unlock()
	await _physics_frames(5)
	assert_int(cube.uses).is_equal(0)
	_runner.simulate_action_release("interact")
	await _physics_frames(2)
	_runner.simulate_action_press("interact")
	await _physics_frames(2)
	_runner.simulate_action_release("interact")
	assert_int(cube.uses).is_equal(1)


func test_interact_without_aim_does_nothing() -> void:
	_runner.simulate_action_press("interact")
	await _physics_frames(2)
	_runner.simulate_action_release("interact")
	assert_int(_runner.find_child("Cube").uses).is_equal(0)


func test_walk_and_sprint() -> void:
	# Lontano dal cubo: davanti ci sono 11 m liberi fino al muro.
	_player.global_position = Vector3(-3, 0, 5)
	_runner.simulate_action_press("move_forward")
	await _physics_frames(20)
	assert_float(_horizontal_speed()).is_equal_approx(Player.WALK_SPEED, 0.01)
	_runner.simulate_action_press("sprint")
	await _physics_frames(20)
	assert_bool(_player.is_sprinting).is_true()
	assert_float(_horizontal_speed()).is_equal_approx(Player.SPRINT_SPEED, 0.01)
	assert_float(_player.global_position.z).is_less(3.0)
	_runner.simulate_action_release("sprint")
	_runner.simulate_action_release("move_forward")


func test_sprint_never_runs_out() -> void:
	_runner.simulate_action_press("move_forward")
	_runner.simulate_action_press("sprint")
	for second in 6:
		# Sempre da capo, così non arriva al muro.
		_player.global_position = Vector3(-3, 0, 5)
		await _physics_frames(60)
		assert_bool(_player.is_sprinting).is_true()
		assert_float(_horizontal_speed()).is_equal_approx(Player.SPRINT_SPEED, 0.01)
	_runner.simulate_action_release("sprint")
	_runner.simulate_action_release("move_forward")


func test_jump_leaves_the_floor() -> void:
	_runner.simulate_action_press("jump")
	await _physics_frames(5)
	_runner.simulate_action_release("jump")
	assert_float(_player.global_position.y).is_greater(0.1)


func test_crouch_halves_speed_and_blocks_sprint_and_jump() -> void:
	_runner.simulate_action_press("crouch")
	_runner.simulate_action_press("move_forward")
	_runner.simulate_action_press("sprint")
	_runner.simulate_action_press("jump")
	await _physics_frames(20)
	assert_bool(_player.is_crouching).is_true()
	assert_bool(_player.is_sprinting).is_false()
	assert_float(_horizontal_speed()).is_equal_approx(Player.WALK_SPEED * 0.5, 0.01)
	assert_float(_player.global_position.y).is_less(0.05)
	for action in ["crouch", "move_forward", "sprint", "jump"]:
		_runner.simulate_action_release(action)


func test_stays_crouched_under_a_low_shelf() -> void:
	_runner.simulate_action_press("crouch")
	await _physics_frames(2)
	_player.global_position = Vector3(3.5, 0, 3.5)
	await _physics_frames(2)
	_runner.simulate_action_release("crouch")
	await _physics_frames(5)
	assert_bool(_player.is_crouching).is_true()
	_player.global_position = Vector3(0, 0, 3.5)
	await _physics_frames(5)
	assert_bool(_player.is_crouching).is_false()
