extends GdUnitTestSuite
## Il casinò nascosto nella città (SPEC §3.11): il vicolo si raggiunge, la porta si apre solo con la parola
## d'ordine e solo di sera, si scende a piedi col mazzetto in mano, e dalla strada non si disegna niente.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _run: Run
var _player: Player
var _casino: Casino


func after_test() -> void:
	Game.run = null


## La sera (o il giorno) con la Via delle fumetterie aperta; `at` è dove si era salvato.
func _load(password: bool, evening := true, at := Vector3.INF) -> void:
	_run = Run.new_game(80)
	_run.first_day = null
	_run.cross_street_days[Run.CrossStreets.COMICS] = 1
	_run.casino_password = password
	_run.bundle = [Card.new(CardSets.for_level(1)[0], 3)]
	if evening:
		_run.close_shops()
		_run.arrive_home()
		_run.report = null
	if at != Vector3.INF:
		_run.remember_player(at, 0.0)
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_player.set_physics_process(false)
	_casino = _city.casino()
	await _frames(3)


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _go(at: Vector3) -> void:
	_player.global_position = at
	await _frames(2)


## Bussa e ascolta fino in fondo: tutte le battute.
func _knock() -> Array[String]:
	var heard: Array[String] = []
	_casino.knock.interact(_player)
	for i in 2000:
		if not _casino.is_talking():
			break
		if heard.is_empty() or heard[-1] != _casino.said():
			heard.append(_casino.said())
		await get_tree().process_frame
	await _frames(2)
	return heard


func _room() -> Node3D:
	return _casino.find_child("Room", true, false) as Node3D


## Cammina con la fisica vera fino a `to`, guardandolo; vero se ci arriva.
func _walk(to: Vector3, seconds := 12.0) -> bool:
	_player.set_physics_process(true)
	_runner.simulate_action_press("move_forward")
	var there := false
	for i in int(seconds * Engine.physics_ticks_per_second):
		var left := to - _player.global_position
		if Vector2(left.x, left.z).length() < 0.4:
			there = true
			break
		_player.rotation.y = atan2(-left.x, -left.z)
		await get_tree().physics_frame
	_runner.simulate_action_release("move_forward")
	await _frames(2)
	_player.set_physics_process(false)
	return there


func test_without_the_password_the_door_stays_shut() -> void:
	await _load(false)
	await _go(Casino.DOOR + Vector3(0, 0, 1.5))
	assert_bool(_casino.knock.enabled).is_true()
	assert_array(await _knock()).contains_exactly([tr("CASINO_ASK"), "…", tr("CASINO_GO_AWAY")])
	assert_bool(_casino.is_open()).is_false()
	assert_bool(_room().visible).is_false()
	assert_bool(_casino.knock.enabled).is_true()


func test_by_day_it_is_shut_even_with_the_password() -> void:
	await _load(true, false)
	await _go(Casino.DOOR + Vector3(0, 0, 1.5))
	assert_array(await _knock()).contains_exactly([tr("CASINO_SHUT")])
	assert_bool(_casino.is_open()).is_false()


func test_with_the_password_you_walk_in_from_the_street_with_your_bundle() -> void:
	await _load(true)
	await _go(Vector3(62, 0.1, -112))
	# Attorno all'edicola, nel vicolo, fino alla porta.
	assert_bool(await _walk(Vector3(64.2, 0, -120.4))).is_true()
	assert_bool(await _walk(Vector3(65.6, 0, -122.5))).is_true()
	assert_bool(await _walk(Casino.DOOR + Vector3(-0.2, 0, 1.0))).is_true()
	assert_bool(_city.is_on_street(_player.global_position)).is_true()
	assert_array(await _knock()).contains_exactly(
			[tr("CASINO_ASK"), "«%s»" % tr("CASINO_PASSWORD"), tr("CASINO_WELCOME")])
	assert_bool(_casino.is_open()).is_true()
	# Giù per le scale, fino ai posti dei due tavoli, e di nuovo fuori.
	var foot := Casino.DOOR + Vector3(0, 0, -9.0)
	assert_bool(await _walk(foot)).is_true()
	for table: String in ["Roulette", "Blackjack"]:
		# Davanti al tavolo, dove sta chi gioca.
		var spot := _casino.table_spot(table) * Vector3(0, 0, 1.0)
		assert_bool(await _walk(spot)).is_true()
		assert_float(_player.global_position.y).is_equal_approx(spot.y, 0.15)
		assert_bool(_casino.contains(_player.global_position)).is_true()
		assert_bool(_city.is_on_street(_player.global_position)).is_false()
		assert_int(City.street_at(_player.global_position)).is_equal(Run.CrossStreets.COMICS)
		assert_bool(Rect2(Vector2.ZERO, Minimap.CARD).has_point(_city.minimap.get_node("Arrow").position)).is_true()
		assert_bool(await _walk(foot)).is_true()
	assert_int(_run.bundle.size()).is_equal(1)
	assert_int(_city.lighting.place).is_equal(CityLighting.Place.SHOP)
	assert_bool(await _walk(Casino.DOOR + Vector3(-0.2, 0, 1.5))).is_true()
	assert_float(_player.global_position.y).is_equal_approx(0.0, 0.15)


func test_it_shuts_behind_you_and_costs_nothing_from_the_street() -> void:
	await _load(true)
	await _go(Casino.DOOR + Vector3(0, 0, 1.5))
	await _knock()
	assert_bool(_room().visible).is_true()
	await _go(Vector3(62, 0, -100))
	await get_tree().create_timer(Casino.SWING_SECONDS + 0.3).timeout
	assert_bool(_casino.is_open()).is_false()
	assert_bool(_room().visible).is_false()


func test_a_save_made_inside_finds_the_door_open() -> void:
	var inside := Casino.DOOR + Vector3(0, -3.7, -10.0)
	await _load(true, true, inside)
	assert_bool(_casino.is_open()).is_true()
	assert_bool(_room().is_visible_in_tree()).is_true()
	assert_float(_player.global_position.distance_to(inside)).is_less(0.3)


func test_the_gallery_has_none() -> void:
	await _load(false)
	assert_object(_city.cross_streets[Run.CrossStreets.GALLERY].casino).is_null()
