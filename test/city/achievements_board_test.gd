extends GdUnitTestSuite
## La Lavagnetta dei traguardi nel tuo negozio (SPEC §2.4): si guarda di giorno e di sera, il
## gessetto colorato, il post-it ovunque tu sia, e i fatti che vede solo il negozio.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _board: AchievementsBoard
var _run: Run


func before_test() -> void:
	_run = Run.new_game(84)
	_run.first_day = null
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_board = _city.your_shop.achievements_board
	await _frames(3)


func after_test() -> void:
	for action: String in ["interact", "ui_cancel"]:
		_runner.simulate_action_release(action)
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func test_it_opens_by_day_and_gives_the_player_back() -> void:
	var own := _player.get_viewport().get_camera_3d()
	(_board.find_child("Interactable", true, false) as Interactable).interact(_player)
	assert_bool(_board.is_open()).is_true()
	assert_bool(_player.locked).is_true()
	assert_object(_player.get_viewport().get_camera_3d()).is_not_same(own)
	_board.close()
	assert_bool(_player.locked).is_false()
	assert_object(_player.get_viewport().get_camera_3d()).is_same(own)


## In piedi davanti alla Lavagnetta, con lo sguardo sopra.
func _aim_at_board() -> void:
	var spot := _board.to_global(Vector3(0, 0, 1.2))
	_player.global_position = Vector3(spot.x, _city.your_shop.global_position.y, spot.z)
	_player.face(_board.global_position)
	await _frames(3)


func test_the_key_that_closes_it_does_not_open_it_again() -> void:
	await _aim_at_board()
	_runner.simulate_action_press("interact")
	await _frames(3)
	assert_bool(_board.is_open()).is_true()
	_runner.simulate_action_release("interact")
	await _frames(3)
	# Tenuta premuta, la chiude e basta.
	_runner.simulate_action_press("interact")
	await _frames(10)
	assert_bool(_board.is_open()).is_false()
	_runner.simulate_action_release("interact")
	await _frames(3)
	assert_bool(_board.is_open()).is_false()
	_runner.simulate_action_press("interact")
	await _frames(3)
	assert_bool(_board.is_open()).is_true()


## Un tocco così breve che E è già su quando il giocatore torna a leggerla.
func test_a_quick_tap_closes_it_and_it_stays_closed() -> void:
	await _aim_at_board()
	_board.open_for(_player)
	await _frames(3)
	_runner.simulate_action_press("interact")
	_runner.simulate_action_release("interact")
	await _frames(5)
	assert_bool(_board.is_open()).is_false()
	_runner.simulate_action_press("interact")
	await _frames(3)
	assert_bool(_board.is_open()).is_true()


func test_esc_closes_it_and_the_next_press_opens_it() -> void:
	await _aim_at_board()
	_board.open_for(_player)
	await _frames(3)
	_runner.simulate_action_press("ui_cancel")
	await _frames(3)
	assert_bool(_board.is_open()).is_false()
	assert_bool(_player.locked).is_false()
	_runner.simulate_action_press("interact")
	await _frames(3)
	assert_bool(_board.is_open()).is_true()


func test_an_unlock_is_announced_and_written_in_coloured_chalk() -> void:
	_run.achievements.unlock(Achievements.HONEST)
	await _frames(2)
	assert_str(_city.achievement_notice.shown_text()).contains(Achievements.title(Achievements.HONEST))
	assert_str(_board.row_text(0)).contains(Achievements.title(Achievements.HONEST))
	assert_str(_board.row_text(1)).is_equal("???")
	assert_that(_board._row(0).modulate).is_equal(AchievementsPanel.FRESH_CHALK)
	_board.open_for(_player)
	_board.close()
	await _frames(2)
	assert_that(_board._row(0).modulate).is_equal(AchievementsPanel.CHALK)


## Chiudono i negozi mentre la guardi: si mette via, e la sera comincia da libero.
func test_closing_time_puts_it_away() -> void:
	_player.global_position = _board.global_position + Vector3(0, -1.0, 1.0)
	_board.open_for(_player)
	_run.close_shops()
	await _frames(3)
	assert_bool(_board.is_open()).is_false()
	assert_bool(_run.is_evening()).is_true()
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_false()


func test_it_does_not_overlap_the_displays_or_the_trophies() -> void:
	var building := _city.your_shop.get_node("Building")
	var x := (building.get_node("AchievementsSpot") as Node3D).position.x
	var trophies := (building.get_node("TrophySpot") as Node3D).position.x
	# Mezza lavagnetta (0,41) più mezzo ripiano (1,15) o mezzo espositore (0,6).
	assert_float(trophies - x).is_greater(0.41 + 1.15)
	for i in 12:
		var display := (building.get_node("DisplaySpot%d" % i) as Node3D).position
		if display.z < -7.5:
			assert_float(absf(display.x - x)).override_failure_message(str(i)).is_greater(0.41 + 0.6)


func test_letting_go_in_the_grace_is_a_close_call() -> void:
	var clerk := _city.shops[0].clerks[0]
	clerk.brain.got_away.emit()
	assert_bool(_run.achievements.has(Achievements.CLOSE_CALL)).is_true()


func test_a_close_call_does_not_count_if_another_clerk_got_you() -> void:
	var shop := _city.shops[0]
	shop._catch_left = 1.0
	shop.clerks[0].brain.got_away.emit()
	assert_bool(_run.achievements.has(Achievements.CLOSE_CALL)).is_false()


func test_a_whole_shelf_must_go_in_one_sweep() -> void:
	_run.upgrades["vacuum"] = 1
	var shop := _city.shops[0]
	assert_bool(Perks.has_vacuum(_run)).is_true()
	_run.pocket_slots = 100
	shop.start_sweep()
	for spot in 7:
		assert_bool(shop._suck_pack(spot, _player)).is_true()
	# Spento e riacceso: la passata ricomincia.
	shop.start_sweep()
	shop._suck_pack(7, _player)
	assert_bool(_run.achievements.has(Achievements.SPRING_CLEANING)).is_false()
	for spot in range(8, 16):
		shop._suck_pack(spot, _player)
	assert_bool(_run.achievements.has(Achievements.SPRING_CLEANING)).is_true()
