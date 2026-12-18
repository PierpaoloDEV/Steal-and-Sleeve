extends GdUnitTestSuite
## La scena di avvio carica il menu e gli autoload ci sono tutti.


func test_main_scene_loads_menu() -> void:
	var runner := scene_runner("res://scenes/main.tscn")
	await runner.simulate_frames(2)
	assert_object(runner.find_child("MainMenu")).is_not_null()


func test_autoloads_exist() -> void:
	for name in ["Game", "SaveSystem", "EventBus", "Settings", "CardArt"]:
		assert_object(get_tree().root.get_node_or_null(name)).override_failure_message(name).is_not_null()


func test_game_advances_run_with_real_time() -> void:
	var game: Node = get_tree().root.get_node("Game")
	var run := Run.new()
	game.start(run)
	game._process(1.0)
	assert_int(run.tick_count).is_equal(10)
	game.paused = true
	game._process(1.0)
	assert_int(run.tick_count).is_equal(10)
	game.paused = false
	game.run = null
