extends GdUnitTestSuite
## La stanza segreta nel negozio (SPEC §3.10): la leva sembra una bustina, il passaggio si apre e ci si
## entra, chi ti vede ti ferma, e a ogni livello il varco è pulito e la stanza sta dietro al negozio.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _run: Run
var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)
	Game.run = null


## Un negozio di livello `level` con la stanza segreta, e il giocatore fuori dalla porta.
func _open(level := 2, found_open := false, note_room := -1) -> void:
	var data := ShopData.for_level(level)
	_run = Run.new()
	# `note_room`: 1 col biglietto del casinò, 0 senza, -1 come capita.
	while _run.secret_shops()[0] != 0 or (note_room >= 0 and (_run.password_shop() == 0) != (note_room == 1)):
		_run.game_seed += 1
	var root: Node3D = auto_free(Node3D.new())
	_shop = SHOP_SCENE.instantiate()
	root.add_child(_shop)
	_player = PLAYER_SCENE.instantiate()
	_player.position = Vector3(0, 0, data.size.y / 2.0 - 1.0)
	root.add_child(_player)
	_runner = scene_runner(root)
	Game.start(_run)
	_run.add_shop(data)
	_run.shops[0].secret_open = found_open
	_run.shops[0].secret_found = found_open
	_shop.setup(_run, 0)
	_shop.set_clerks_active(false)
	await _frames(3)


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _settle() -> void:
	await _frames(3)
	await _runner.simulate_frames(2)
	await _frames(2)


## Davanti alla leva, con lo sguardo su di lei.
func _look_at_lever() -> void:
	var target := (_shop.secret.lever_body().get_node("Mesh") as Node3D).global_position
	_player.global_position = Vector3(target.x, 0, target.z + 1.0)
	_player.velocity = Vector3.ZERO
	_player.rotation = Vector3.ZERO
	(_player.get_node("Head") as Node3D).rotation.x = atan2(target.y - Player.STAND_EYES, 1.0)
	await _settle()


func _prompt() -> String:
	return (_runner.find_child("InteractionPrompt") as InteractionPrompt).shown_text()


func _hold(seconds: float) -> void:
	_runner.simulate_action_press("interact")
	await _frames(int(seconds * Engine.physics_ticks_per_second))
	_runner.simulate_action_release("interact")
	await _settle()


## Aspetta che lo scaffale abbia finito di muoversi.
func _wait_shelf() -> void:
	for i in 300:
		if not _shop.secret.is_moving():
			break
		await get_tree().process_frame
	await _frames(2)


func test_the_lever_looks_like_any_other_pack() -> void:
	await _open()
	var pack := _shop.pack_body(_shop.secret.shelf * ShopData.PACKS_PER_SHELF)
	var real := pack.get_node("Interactable") as Interactable
	var lever := _shop.secret.lever_body().get_node("Interactable") as Interactable
	assert_str(lever.prompt_text()).is_equal(real.prompt_text())
	assert_float(lever.hold_seconds).is_equal(real.hold_seconds)
	assert_bool(lever.is_theft).is_true()
	await _look_at_lever()
	assert_str(_prompt()).contains("Ruba")


func test_holding_e_opens_the_passage_and_you_can_walk_in() -> void:
	await _open()
	await _look_at_lever()
	await _hold(Perks.steal_seconds(_run) + 0.3)
	assert_bool(_run.shops[0].secret_open).is_true()
	assert_int(_run.pockets.size()).is_equal(0)
	await _wait_shelf()
	# Dritto nel varco, camminando.
	var room := _shop.to_global(_shop.secret.way_in()[1])
	for i in 120:
		var left := room - _player.global_position
		left.y = 0.0
		if left.length() < 0.1:
			break
		_player.move_and_collide(left.limit_length(0.05))
	assert_float(Vector2(_player.global_position.x - room.x, _player.global_position.z - room.z).length()) \
			.is_less(0.15)
	assert_bool(_shop.contains(_player.global_position)).is_true()


func test_the_packs_follow_the_shelf() -> void:
	await _open()
	var spot := _shop.secret.shelf * ShopData.PACKS_PER_SHELF
	var before := _shop.pack_place(spot).origin
	_run.open_secret(0)
	_shop.refresh()
	await _wait_shelf()
	assert_vector(_shop.pack_place(spot).origin - before) \
			.is_equal_approx(SecretRoom.PUSH + SecretRoom.SLIDE, Vector3.ONE * 0.01)


func test_getting_caught_leaves_it_shut() -> void:
	await _open()
	await _look_at_lever()
	_runner.simulate_action_press("interact")
	await _frames(5)
	assert_bool(_player.is_stealing()).is_true()
	assert_bool(_shop.sees_theft(_player)).is_true()
	_shop.clerks[0].brain.catch_now()
	await _frames(3)
	_runner.simulate_action_release("interact")
	await _settle()
	assert_int(_run.shops[0].strikes).is_equal(1)
	assert_bool(_run.shops[0].secret_open).is_false()
	assert_bool(_run.shops[0].secret_found).is_false()


func test_clerks_can_reach_you_inside_and_take_you_out() -> void:
	await _open(2, true)
	var inside := _shop.to_global(_shop.secret.way_in()[1] + Vector3(0, 0, -0.3))
	var way := _shop.path(_shop.door_inside(), inside)
	assert_vector(way[-1]).is_equal_approx(inside, Vector3.ONE * 0.01)
	var out := _shop.path(inside, _shop.door_inside())
	assert_float(out[-1].distance_to(_shop.door_inside())).is_less(0.6)


func test_once_found_the_lever_says_what_it_does() -> void:
	await _open(2, true)
	_run.begin_day()
	_shop.refresh()
	var lever := _shop.secret.lever_body().get_node("Interactable") as Interactable
	assert_bool(lever.enabled).is_true()
	assert_str(lever.verb()).is_equal("Apri il passaggio")


func test_the_shut_shelf_stops_sight_and_steps() -> void:
	for level in range(2, 7):
		await _open(level)
		var space := _shop.get_world_3d().direct_space_state
		for height: float in [0.05, 0.5, 1.0, 1.6, 1.9]:
			for x: float in [-0.6, -0.3, 0.0, 0.3, 0.6]:
				var at := _shop.secret.position + Vector3(x, height, 0)
				var ray := PhysicsRayQueryParameters3D.create(_shop.to_global(at + Vector3(0, 0, 1.0)),
						_shop.to_global(at + Vector3(0, 0, -1.0)), VisionCone.SIGHT_MASK)
				assert_dict(space.intersect_ray(ray)).override_failure_message(
						"livello %d: si vede attraverso a %s" % [level, at]).is_not_empty()
		_shop.get_parent().remove_child(_shop)
		_shop.free()


func test_at_every_level_nothing_hangs_in_the_doorway() -> void:
	for level in range(2, 7):
		await _open(level, true)
		var at := _shop.secret.position
		var kit := _shop.interior().get_node("Model/Kit") as MeshInstance3D
		var inside := 0
		var door := AABB(at + Vector3(-SecretRoom.HALF_DOOR, 0, -0.2),
				Vector3(SecretRoom.HALF_DOOR * 2.0, SecretRoom.DOOR_HEIGHT, 0.3)).grow(-0.005)
		for point in kit.mesh.get_faces():
			inside += int(door.has_point(point))
		assert_int(inside).override_failure_message("livello %d" % level).is_equal(0)
		# La stanza sta dietro al negozio senza uscire dai suoi lati, e dentro al lotto.
		var half := _shop.data.size / 2.0
		assert_float(at.x + SecretRoom.INSIDE.position.x - 0.1).is_greater_equal(-half.x)
		assert_float(at.x + SecretRoom.INSIDE.end.x + 0.1).is_less_equal(half.x)
		assert_float(_shop.data.size.y - SecretRoom.INSIDE.position.y + 0.1).is_less_equal(City.LOT_DEPTH)
		_shop.get_parent().remove_child(_shop)
		_shop.free()


func test_cutting_a_mesh_loses_nothing() -> void:
	var board := BoxMesh.new()
	board.size = Vector3(4, 1, 0.1)
	var parts := MeshCutter.split(board, AABB(Vector3(-0.5, -1, -1), Vector3(1, 2, 2)))
	assert_float(_front_area(parts[0])).is_equal_approx(3.0, 0.001)
	assert_float(_front_area(parts[1])).is_equal_approx(1.0, 0.001)


## Quanto è grande la faccia davanti, a z 0,05.
func _front_area(mesh: Mesh) -> float:
	var area := 0.0
	var faces := mesh.get_faces()
	for i in range(0, faces.size(), 3):
		if absf(faces[i].z - 0.05) < 1e-4 and absf(faces[i + 1].z - 0.05) < 1e-4 and absf(faces[i + 2].z - 0.05) < 1e-4:
			area += (faces[i + 1] - faces[i]).cross(faces[i + 2] - faces[i]).length() / 2.0
	return area


func test_an_emptied_shop_still_has_the_lever() -> void:
	await _open()
	for spot in _run.shops[0].filled_spots():
		_run.shops[0].take(spot)
	_shop.refresh()
	assert_int(_shop.visible_packs()).is_equal(0)
	var lever := _shop.secret.lever_body()
	assert_bool(lever.is_visible_in_tree()).is_true()
	assert_bool((lever.get_node("Interactable") as Interactable).enabled).is_true()


func test_closing_time_does_not_trap_you_inside() -> void:
	await _open(2, true)
	_player.global_position = _shop.to_global(_shop.secret.way_in()[1])
	await _settle()
	_run.phase = Run.Phase.CLOSING
	await _settle()
	assert_bool(_run.shops[0].secret_open).is_true()
	assert_bool(_shop.is_door_closed()).is_false()
	assert_bool((_shop.secret.find_child("Room", true, false) as Node3D).visible).is_true()


# --- La teca con la Leggendaria unica (§7.5) ---


## Nella stanza, davanti alla teca e con lo sguardo sulla carta.
func _look_at_case() -> void:
	var target := _shop.secret.case_body().global_position
	_player.global_position = Vector3(target.x, 0, target.z + 0.95)
	_player.velocity = Vector3.ZERO
	_player.rotation = Vector3.ZERO
	(_player.get_node("Head") as Node3D).rotation.x = atan2(target.y - Player.STAND_EYES, 0.95)
	await _settle()


func _card_in_case() -> Node3D:
	return _shop.secret.find_child("Card", true, false) as Node3D


func test_holding_e_to_the_end_takes_the_card() -> void:
	await _open(2, true)
	await _look_at_case()
	assert_str(_prompt()).contains("Ruba la carta dalla teca")
	assert_bool(_card_in_case().visible).is_true()
	await _hold(Perks.unique_seconds(_run) + 0.3)
	assert_int(_run.pocket_cards.size()).is_equal(1)
	assert_bool(_run.pocket_cards[0].is_unique()).is_true()
	assert_bool(_card_in_case().visible).is_false()
	assert_object(_shop.alarm_clerk).is_null()
	assert_str(_prompt()).not_contains("teca")


func test_letting_go_halfway_rings_the_alarm_and_leaves_the_card() -> void:
	await _open(2, true)
	await _look_at_case()
	await _hold(Perks.unique_seconds(_run) / 2.0)
	assert_object(_shop.alarm_clerk).is_not_null()
	assert_int(_run.pocket_cards.size()).is_equal(0)
	assert_object(_run.unique_in_case(0)).is_not_null()
	_shop.end_alarm(false)
	await _hold(Perks.unique_seconds(_run) + 0.3)
	assert_int(_run.pocket_cards.size()).is_equal(1)


func test_looking_away_halfway_rings_it_too() -> void:
	await _open(2, true)
	await _look_at_case()
	_runner.simulate_action_press("interact")
	await _frames(20)
	_player.rotation.y = PI
	await _settle()
	assert_object(_shop.alarm_clerk).is_not_null()
	_runner.simulate_action_release("interact")


func test_an_interrupted_lever_rings_nothing() -> void:
	await _open()
	await _look_at_lever()
	await _hold(0.2)
	assert_object(_shop.alarm_clerk).is_null()
	assert_bool(_run.shops[0].secret_open).is_false()


## Il biglietto del casinò (§3.11): in una stanza sola per città, si legge con E e non è un furto.
func test_the_note_with_the_password_is_read_not_stolen() -> void:
	await _open(2, true, 1)
	var note := _shop.secret.note_body()
	var read := note.get_node("Interactable") as Interactable
	assert_bool(note.visible).is_true()
	assert_bool(read.enabled).is_true()
	assert_bool(read.is_theft).is_false()
	assert_str(_shop.secret.note_text()).contains(tr("COMICS_STREET")).contains(tr("CASINO_PASSWORD"))
	read.interact(_player)
	assert_bool(_run.casino_password).is_true()
	assert_bool(read.enabled).is_false()
	# Resta appeso, per chi se la dimentica.
	assert_bool(note.visible).is_true()


func test_the_other_rooms_have_no_note() -> void:
	await _open(2, true, 0)
	assert_bool(_shop.secret.note_body().visible).is_false()
	assert_bool((_shop.secret.note_body().get_node("Interactable") as Interactable).enabled).is_false()
