extends GdUnitTestSuite
## Lo scaffale piccolo importato da Blender, piazzato in una stanza di prova:
## il giocatore che ci cammina contro si ferma davanti.

const ROOM := "res://scenes/sandbox/shelf_room.tscn"

var _runner: GdUnitSceneRunner
var _player: Player
var _shelf: Node3D


func before_test() -> void:
	_runner = scene_runner(ROOM)
	_player = _runner.find_child("Player") as Player
	_shelf = _runner.find_child("ShelfSmall") as Node3D
	await _physics_frames(10)


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func test_player_bumps_into_the_shelf() -> void:
	var start_z := _player.global_position.z
	# Il fronte dello scaffale (+Z) guarda il giocatore: profondo 0,4 m, quindi è a +0,2.
	var shelf_front := _shelf.global_position.z + 0.2
	_runner.simulate_action_press("move_forward")
	await _physics_frames(120)
	_runner.simulate_action_release("move_forward")
	assert_float(_player.global_position.z).is_less(start_z - 1.0)
	assert_float(_player.global_position.z).is_greater(shelf_front + 0.3)
