extends GdUnitTestSuite
## Le Polaroid sulla Bacheca del tuo negozio (SPEC §2.3): appese la sera se scattate di giorno,
## col lampo se scattate di sera, e il primo piano con E.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _board: PinBoard
var _run: Run


func before_test() -> void:
	_run = Run.new_game(7)
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_board = _city.your_shop.pin_board
	await _frames(3)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _go_home() -> void:
	_run.close_shops()
	_run.arrive_home()
	_run.close_report()
	await _frames(3)


func _use() -> Interactable:
	return _board.find_child("Interactable", true, false)


func test_photos_of_the_day_are_hung_in_the_evening_without_a_flash() -> void:
	_run.steal_pack(0, 0)
	await _frames(3)
	var photo := _run.polaroids.photos[0]
	assert_object(_board.print_of(photo)).is_null()
	assert_bool(_use().enabled).is_false()
	await _go_home()
	assert_object(_board.print_of(photo)).is_not_null()
	assert_str((_board.print_of(photo).get_node("Caption") as Label3D).text).is_equal(photo.caption())
	assert_float(_board.developed(photo)).is_equal(1.0)
	assert_bool(_board.is_flashing()).is_false()
	assert_bool(_use().enabled).is_true()


func test_photos_of_the_evening_flash_and_develop() -> void:
	await _go_home()
	_run.polaroids.offer(Polaroid.new(Polaroid.Moment.BACKROOM))
	var photo := _run.polaroids.shoot(_run.day, _run.city, true)
	# Il banco gira ancora le carte: la foto aspetta.
	var hold := _board.hold
	_board.hold = func() -> bool: return true
	await _frames(3)
	assert_object(_board.print_of(photo)).is_null()
	_board.hold = hold
	await _frames(2)
	assert_object(_board.print_of(photo)).is_not_null()
	assert_bool(_board.is_flashing()).is_true()
	assert_float(_board.developed(photo)).is_between(0.0, 0.5)
	_board._develop(PinBoard.DEVELOP_SECONDS)
	assert_float(_board.developed(photo)).is_equal(1.0)


func test_reduce_flashes_dims_the_flash() -> void:
	var before: bool = Settings.get_value("reduce_flashes")
	var energy: Array[float] = []
	for reduced: bool in [false, true]:
		Settings.values.set_value("reduce_flashes", reduced)
		_board._snap([])
		energy.append((_board.get_node("Flash") as OmniLight3D).light_energy)
	Settings.values.set_value("reduce_flashes", before)
	assert_float(energy[1]).is_less(energy[0] * 0.2)


func test_the_board_opens_only_in_the_evening_and_locks_the_player() -> void:
	_run.steal_pack(0, 0)
	_board.open_for(_player)
	assert_bool(_board.is_open()).is_false()
	await _go_home()
	_use().interacted.emit(_player)
	assert_bool(_board.is_open()).is_true()
	assert_bool(_player.locked).is_true()
	_board.panel.close()
	assert_bool(_player.locked).is_false()


func test_an_empty_board_has_nothing_to_look_at() -> void:
	await _go_home()
	assert_bool(_use().enabled).is_false()


func test_a_photo_put_in_the_box_peeks_out_of_it() -> void:
	_run.steal_pack(0, 0)
	await _go_home()
	var photo := _run.polaroids.photos[0]
	var hung := _board.print_of(photo).global_position
	_run.polaroids.move(photo, Polaroid.IN_BOX)
	await _frames(2)
	assert_float(_board.print_of(photo).global_position.distance_to(hung)).is_greater(0.5)
