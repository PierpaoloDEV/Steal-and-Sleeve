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
	for slot in range(1, SaveFiles.SLOT_COUNT + 1):
		files.erase(slot)
	SaveSystem.files = files
	var runner := scene_runner("res://scenes/main.tscn")
	await runner.simulate_frames(2)
	var card := runner.find_child("Slot1")
	assert_object(card).is_not_null()
	assert_str((card.find_child("CardTitle", true, false) as Label).text).is_equal(tr("SLOT_EMPTY") % 1)
	(card.find_child("New", true, false) as Button).pressed.emit()
	await runner.simulate_frames(3)
	assert_object(runner.find_child("City")).is_not_null()
	assert_object(runner.find_child("MainMenu")).is_null()
	assert_int(Game.run.shops.size()).is_equal(Run.STARTING_SHOPS)
	# La prima mattina è già salvata.
	assert_bool(files.exists(1)).is_true()
	# Dalla pausa si torna al menu, che ora mostra la partita salvata.
	var main: Node = runner.scene()
	main.back_to_menu()
	await runner.simulate_frames(3)
	assert_object(Game.run).is_null()
	card = runner.find_child("Slot1")
	assert_str((card.find_child("CardTitle", true, false) as Label).text) \
			.is_equal(tr("SLOT_TITLE") % [1, 1, 1])
	(card.find_child("Play", true, false) as Button).pressed.emit()
	await runner.simulate_frames(3)
	assert_object(runner.find_child("City")).is_not_null()
	assert_int(Game.run.day).is_equal(1)
	main.back_to_menu()
	await runner.simulate_frames(2)
	files.erase(1)
	SaveSystem.files = old_files
	SaveSystem.slot = 0
	Game.run = null
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
