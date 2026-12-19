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


func test_an_empty_game_starts_a_new_one_and_a_saved_one_resumes() -> void:
	var old_files: SaveFiles = SaveSystem.files
	var files := SaveFiles.new("user://test_saves/main/")
	files.erase(1)
	SaveSystem.files = files
	var runner := scene_runner("res://scenes/main.tscn")
	await runner.simulate_frames(2)
	var button := runner.find_child("Slot1") as Button
	assert_object(button).is_not_null()
	assert_str(button.text).is_equal(tr("SLOT_EMPTY") % 1)
	button.pressed.emit()
	await runner.simulate_frames(3)
	assert_object(runner.find_child("City")).is_not_null()
	assert_object(runner.find_child("MainMenu")).is_null()
	assert_int(Game.run.shops.size()).is_equal(Run.STARTING_SHOPS)
	# La prima mattina è già salvata, e il menu la mostra.
	assert_bool(files.exists(1)).is_true()
	var main: Node = runner.scene()
	assert_str(main.slot_label(1)).is_equal(tr("SLOT_SAVED") % [1, 1, MoneyText.text(0)])
	files.erase(1)
	SaveSystem.files = old_files
	SaveSystem.slot = 0
	Game.run = null
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
