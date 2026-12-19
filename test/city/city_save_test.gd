extends GdUnitTestSuite
## La città e il salvataggio (SPEC §12.5): prima di salvare scrive nel Run dove sei, e
## ricaricando ti rimette lì.

const CITY := "res://scenes/city/city.tscn"


func after_test() -> void:
	Game.run = null
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func test_the_player_is_remembered_before_saving() -> void:
	var run := Run.new_game(1)
	Game.start(run)
	var runner := scene_runner(CITY)
	await _frames(2)
	var player := runner.find_child("Player") as Player
	player.global_position = Vector3(3, 0, 5)
	player.rotation.y = 0.5
	SaveSystem.about_to_save.emit()
	assert_bool(run.has_player_spot).is_true()
	assert_float(run.player_position.distance_to(Vector3(3, 0, 5))).is_less(0.01)
	assert_float(run.player_yaw).is_equal_approx(0.5, 0.001)


func test_reloading_puts_the_player_back_where_they_were() -> void:
	var run := Run.new_game(1)
	run.close_shops()
	run.arrive_home()
	# Scontrino già strappato: quello ancora da strappare ricompare (lo prova day_cycle_test).
	run.close_report()
	var spot := Vector3(20, 0, 2)
	run.remember_player(spot, 1.2)
	Game.start(run)
	var runner := scene_runner(CITY)
	await _frames(2)
	var player := runner.find_child("Player") as Player
	assert_float(Vector2(player.global_position.x, player.global_position.z).distance_to(Vector2(20, 2))).is_less(0.2)
	assert_float(player.rotation.y).is_equal_approx(1.2, 0.001)
	# La sera ritrovata non è una sera che comincia: niente rientro forzato a casa.
	assert_bool(player.locked).is_false()
