extends GdUnitTestSuite
## Il primo giorno in città (SPEC §2.2): si comincia davanti alla Bacheca, il Foglietto si
## stacca e va in mano, le cinque cose si cancellano ascoltando i fatti dell'EventBus, J lo
## abbassa e lo riprende, e finite tutte torna appeso.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run


func _load(run: Run) -> void:
	_run = run
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	await _frames(3)


func after_test() -> void:
	Game.run = null
	TranslationServer.set_locale("it")


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _wait_note_in_hand() -> void:
	await await_millis(int((PinBoard.TAKE_SECONDS + TodoNote.SLIDE_SECONDS) * 1000) + 300)


func _press_note() -> void:
	var press := InputEventAction.new()
	press.action = "note"
	press.pressed = true
	Input.parse_input_event(press)
	await _frames(1)
	var release := InputEventAction.new()
	release.action = "note"
	Input.parse_input_event(release)
	await _frames(1)


func test_a_new_game_starts_in_the_backroom_in_front_of_the_board() -> void:
	await _load(Run.new_game(5))
	var board := _city.your_shop.pin_board
	assert_bool(_city.your_shop.contains(_player.global_position)).is_true()
	var flat := Vector2(_player.global_position.x, _player.global_position.z)
	var spot := Vector2(board.front_spot().x, board.front_spot().z)
	assert_float(flat.distance_to(spot)).is_less(0.3)
	# Il banco sta tra il giocatore e la Bacheca, e la Bacheca è sopra il banco.
	var bench := _city.your_shop.workbench.global_position
	assert_float(Vector2(bench.x, bench.z).distance_to(Vector2(board.global_position.x,
			board.global_position.z))).is_less(0.6)
	assert_float(board.global_position.y).is_greater(1.2)
	assert_bool(_player.locked).is_false()


func test_the_note_flies_from_the_board_into_the_hand() -> void:
	await _load(Run.new_game(5))
	assert_bool(_run.first_day.note_taken).is_true()
	await _wait_note_in_hand()
	assert_bool(_city.todo_note.in_hand()).is_true()
	assert_bool(_city.your_shop.pin_board.note.visible).is_false()
	assert_str(_city.todo_note.line_text(FirstDay.Task.STEAL)).is_equal("Ruba una bustina  [E]")
	assert_str(_city.todo_note.line_text(FirstDay.Task.UPGRADE)) \
			.is_equal("Compra il primo potenziamento  [Tab]")


func test_the_day_clock_does_not_move_until_the_chute() -> void:
	await _load(Run.new_game(5))
	await await_millis(500)
	assert_int(_run.ticks_left).is_equal(_run.day_ticks)


func test_facts_on_the_event_bus_cross_out_the_tasks() -> void:
	await _load(Run.new_game(5))
	await _wait_note_in_hand()
	var note := _city.todo_note
	EventBus.pack_stolen.emit(0, 0)
	EventBus.pack_bought.emit(0, 1)
	assert_bool(note.is_crossed(FirstDay.Task.STEAL)).is_true()
	assert_bool(note.is_crossed(FirstDay.Task.CHUTE)).is_false()
	EventBus.pockets_emptied.emit(2)
	EventBus.packs_opened.emit(1)
	EventBus.vehicle_sold.emit(500)
	assert_array(_run.first_day.done).contains_exactly([true, true, true, true, false])
	assert_bool(note.in_hand()).is_true()


func test_j_lowers_and_raises_the_note() -> void:
	await _load(Run.new_game(5))
	await _wait_note_in_hand()
	var note := _city.todo_note
	await _press_note()
	assert_bool(note.lowered).is_true()
	assert_bool(note.in_hand()).is_true()
	await _press_note()
	assert_bool(note.lowered).is_false()


func test_the_note_shows_the_key_that_moves_it() -> void:
	await _load(Run.new_game(5))
	await _wait_note_in_hand()
	var note := _city.todo_note
	assert_str(note._hint.text).is_equal("Abbassa  [J]")
	await _press_note()
	await await_millis(int(TodoNote.SLIDE_SECONDS * 1000) + 200)
	assert_str(note._hint.text).is_equal("Riprendi  [J]")
	# Abbassato, la scritta sta tutta nel bordo che resta in vista.
	assert_float((note._hint.get_global_transform() * Rect2(Vector2.ZERO, note._hint.size)).end.y) \
			.is_less(note.get_global_rect().end.y)
	TranslationServer.set_locale("en")
	await _frames(1)
	assert_str(note._hint.text).is_equal("Pick up  [J]")


func test_after_the_five_tasks_the_note_goes_back_on_the_board() -> void:
	await _load(Run.new_game(5))
	await _wait_note_in_hand()
	var note := _city.todo_note
	var finished := [false]
	note.finished.connect(func() -> void: finished[0] = true)
	EventBus.pack_stolen.emit(0, 0)
	EventBus.pockets_emptied.emit(1)
	EventBus.packs_opened.emit(1)
	EventBus.vehicle_sold.emit(500)
	EventBus.upgrade_bought.emit("jacket", 1)
	await await_millis(int((TodoNote.LAST_PAUSE + TodoNote.SLIDE_SECONDS) * 1000) + 300)
	assert_bool(finished[0]).is_true()
	assert_bool(note.visible).is_false()
	assert_bool(_city.your_shop.pin_board.note.visible).is_true()
	# J non serve più.
	assert_bool(note.toggle()).is_false()


func test_a_reloaded_game_has_the_note_already_in_hand() -> void:
	var run := Run.new_game(5)
	run.first_day.note_taken = true
	run.cross_out(FirstDay.Task.STEAL)
	run.remember_player(Vector3(0, 0, 11), 0.0)
	await _load(run)
	assert_bool(_city.todo_note.in_hand()).is_true()
	assert_bool(_city.todo_note.is_crossed(FirstDay.Task.STEAL)).is_true()
	assert_bool(_city.your_shop.pin_board.note.visible).is_false()


func test_after_the_city_change_there_is_no_note() -> void:
	var run := Run.new_game(5)
	run.city = 2
	await _load(run)
	await _wait_note_in_hand()
	assert_bool(_city.todo_note.visible).is_false()
	assert_bool(_city.your_shop.pin_board.note.visible).is_false()
	EventBus.pack_stolen.emit(0, 0)
	assert_bool(_run.first_day.done[FirstDay.Task.STEAL]).is_false()
