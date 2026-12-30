extends GdUnitTestSuite
## Il tablet appeso nel retrobottega (SPEC §9.0): di giorno si legge solo dal gancio, e Tab dice dov'è;
## la sera Tab lo apre ovunque e il gancio è vuoto. Non copre niente di quello che ha intorno.

var _city: City
var _run: Run
var _runner: GdUnitSceneRunner
var _player: Player


func _load(evening: bool, level := 1) -> void:
	TranslationServer.set_locale("it")
	_run = Run.new_game(252)
	_run.money = 1_000_00
	_run.backroom_level = level
	if evening:
		_run.close_shops()
		_run.arrive_home()
		_run.close_report()
	Game.start(_run)
	_runner = scene_runner("res://scenes/city/city.tscn")
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	await _frames(2)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _hook() -> WallTablet:
	return _city.your_shop.wall_tablet


func _use() -> Interactable:
	return _hook().get_node("Visual/Board/Interactable") as Interactable


func _press_tab() -> void:
	_runner.simulate_action_pressed("tablet")
	await _frames(1)


## A terra nel retrobottega, davanti al gancio.
func _stand_in_front() -> void:
	_player.global_position = _hook().to_global(Vector3(0, -1.5, 1.4))


func test_by_day_tab_says_where_it_is() -> void:
	await _load(false)
	await _press_tab()
	assert_bool(_city.tablet.visible).is_false()
	assert_str(_city.set_notice.shown_text()).is_equal("Il tablet è appeso nel retrobottega: si compra la sera")
	# Insistendo non si accodano altri avvisi uguali.
	await _press_tab()
	_city.set_notice._process(PostItNotice.SECONDS + 0.1)
	assert_str(_city.set_notice.shown_text()).is_empty()


func test_by_day_it_is_read_from_the_wall_without_buying() -> void:
	await _load(false)
	_stand_in_front()
	await _frames(1)
	assert_bool(_hook().is_hung()).is_true()
	assert_bool(_use().enabled).is_true()
	_use().interact(_player)
	await _frames(1)
	assert_bool(_city.tablet.visible).is_true()
	assert_bool(_hook().is_hung()).is_false()
	assert_str(_city.tablet.day_notice()).is_equal("Di giorno si guarda soltanto: si compra la sera")
	_city.tablet.set_tab(Tablet.Tab.UPGRADES)
	assert_bool(_city.tablet.shows("jacket")).is_true()
	assert_bool(_city.tablet.can_press("jacket")).is_false()
	assert_bool(_city.tablet.buy("jacket")).is_false()
	_city.tablet.close()
	await _frames(1)
	assert_bool(_hook().is_hung()).is_true()


func test_by_day_it_goes_back_on_the_hook_when_you_walk_away() -> void:
	await _load(false)
	_stand_in_front()
	_use().interact(_player)
	await _frames(1)
	assert_bool(_city.tablet.visible).is_true()
	_player.global_position = _hook().to_global(Vector3(0, -1.5, 1.4 + WallTablet.READ_DISTANCE))
	await _frames(1)
	assert_bool(_city.tablet.visible).is_false()
	assert_bool(_hook().is_hung()).is_true()


func test_in_the_evening_the_hook_is_empty_and_tab_works_anywhere() -> void:
	await _load(true)
	assert_bool(_hook().is_hung()).is_false()
	assert_bool(_use().enabled).is_false()
	assert_bool((_hook().get_node("Visual/Tablet") as Node3D).visible).is_false()
	_player.global_position = _city.your_shop.to_global(Vector3(0, 0.1, 3))
	await _press_tab()
	assert_bool(_city.tablet.visible).is_true()
	await _frames(2)
	assert_bool(_city.tablet.visible).is_true()
	assert_bool(_city.tablet.buy("jacket")).is_true()
	_city.tablet.close()


## A ogni livello del retrobottega la tavoletta sta sul muro e non tocca Bacheca, album, trofei e traguardi.
func test_it_covers_nothing_at_any_level() -> void:
	for level in Backroom.SCENE_LEVELS:
		await _load(false, level)
		var shop := _city.your_shop
		assert_bool(shop.contains(_hook().to_global(Vector3(0, 0, 0.1)))).is_true()
		var own := _bounds(_hook())
		for other: Node3D in [shop.pin_board, shop.lectern, shop.trophy_shelf, shop.achievements_board]:
			assert_bool(own.intersects(_bounds(other))) \
					.override_failure_message("livello %d: tocca %s" % [level, other.name]).is_false()


func _bounds(root: Node3D) -> AABB:
	var out := AABB()
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if not mesh.is_visible_in_tree():
			continue
		var box := mesh.global_transform * mesh.get_aabb()
		out = box if out.size == Vector3.ZERO else out.merge(box)
	return out


## Dal posto di chi sta davanti al banco da lavoro lo si mira e lo si prende con la mano.
func test_the_player_reaches_it_over_the_workbench() -> void:
	await _load(false)
	_player.global_position = _hook().to_global(Vector3(0.1, -1.5, 1.4))
	_player.face(_hook().global_position)
	var camera := _player.get_viewport().get_camera_3d()
	camera.look_at(_hook().global_position)
	await _frames(3)
	assert_object(_player.focused).is_same(_use())
