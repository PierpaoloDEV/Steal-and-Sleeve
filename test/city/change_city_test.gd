extends GdUnitTestSuite
## Il cambio città nella scena (SPEC §3.1, §9.8): dal Rogito o dall'agente di sera, il salvataggio a
## "Parti", il viaggio, e le città coi loro temi: obiettivo raggiungibile a piedi, luce, Statua.

const CITY := "res://scenes/city/city.tscn"
const MAIN := "res://scenes/main.tscn"
const SAVES := "user://test_change_city/"

var _city: City
var _player: Player


func after_test() -> void:
	SaveSystem.slot = 0
	SaveSystem.files = SaveFiles.new()
	Game.run = null
	Game.paused = false


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


## Una sera in cui l'obiettivo di `run` è appena stato comprato.
static func _buy(run: Run) -> Run:
	run.phase = Run.Phase.EVENING
	run.close_report()
	run.money = run.villa_price()
	run.buy_villa()
	return run


## La prima mattina della città numero `city`, con la Statua comprata `statue` volte.
static func _morning(city: int, statue := 0) -> Run:
	var run := Run.new_game(81)
	run.first_day = null
	for i in city - 1:
		run = run.next_city(CityChange.new(_buy(run)))
	if statue > 0:
		run.prestige.bonuses[PrestigeBonuses.STATUE_ID] = statue
	return run


func _load(run: Run) -> void:
	Game.start(run)
	var runner := scene_runner(CITY)
	_city = runner.scene() as City
	_player = runner.find_child("Player") as Player
	await _frames(3)


func test_from_the_deed_and_back() -> void:
	await _load(_buy(_morning(1)))
	_city.deed_sheet.press()
	_city.deed_sheet.change_city_asked.emit()
	assert_bool(_city.change_sheet.visible).is_true()
	assert_bool(_city.deed_sheet.visible).is_false()
	assert_bool(_city.open_tablet()).is_false()
	_city.change_sheet.close()
	assert_bool(_city.deed_sheet.is_choosing()).is_true()
	assert_bool(_player.locked).is_true()
	assert_int(Game.run.city).is_equal(1)


func test_who_stayed_leaves_from_the_agent_only_in_the_evening() -> void:
	var run := _buy(_morning(1))
	run.continue_in_city()
	await _load(run)
	_city.gate.use.interacted.emit(_player)
	assert_bool(_city.change_sheet.visible).is_false()
	run.phase = Run.Phase.EVENING
	await _frames(2)
	_city.gate.use.interact(_player)
	assert_bool(_city.change_sheet.visible).is_true()
	assert_bool(_player.locked).is_true()
	_city.change_sheet.close()
	assert_bool(_player.locked).is_false()


func test_leaving_saves_the_first_morning_before_the_journey() -> void:
	SaveSystem.files = SaveFiles.new(SAVES)
	SaveSystem.files.erase(1)
	var main := scene_runner(MAIN).scene()
	main.new_game(1)
	await _frames(2)
	var old := _buy(Game.run)
	old.game_seed = 81
	SaveSystem.save_now()
	var city := main.get_child(-1) as City
	city._open_evening()
	city.deed_sheet.press()
	city.deed_sheet.change_city_asked.emit()
	city.change_sheet.change.add("suitcase")
	city.change_sheet.turn_to(CityChangeSheet.Page.SUMMARY)
	assert_int(SaveSystem.files.read(1).run.city).is_equal(1)
	city.change_sheet.next()
	await get_tree().process_frame
	# Chi chiude durante il viaggio riprende da qui.
	var saved: Run = SaveSystem.files.read(1).run
	assert_int(saved.city).is_equal(2)
	assert_int(saved.day).is_equal(1)
	assert_int(saved.phase).is_equal(Run.Phase.DAY)
	assert_int(saved.money).is_equal(1_000_00)
	assert_bool(saved.has_player_spot).is_false()
	var map := main.get_node("Journey") as JourneyMap
	assert_bool(Game.paused).is_true()
	var ticks := Game.run.ticks_left
	map.skip()
	await _frames(3)
	assert_bool(Game.paused).is_false()
	assert_int(Game.run.ticks_left).is_greater(ticks - 20)
	var next := main.get_child(-1) as City
	assert_int(next.run.city).is_equal(2)
	assert_str(next.theme.id).is_equal("sea")
	assert_int(get_tree().get_nodes_in_group(Player.GROUP).size()).is_equal(1)
	assert_bool(next.your_shop.contains(next._find_player().global_position)).is_true()
	assert_int(next.your_shop.trophy_shelf.frames.size()).is_equal(1)
	SaveSystem.slot = 0
	SaveSystem.files.erase(1)


func test_each_theme_has_its_goal_and_you_can_walk_to_the_cards() -> void:
	for city: int in [2, 3, 4]:
		var id: String = CityTheme.IDS[city - 1]
		await _load(_morning(city))
		assert_str(_city.theme.id).is_equal(id)
		var hill := _city.get_node("Scenery/Hill") as Node3D
		assert_str(hill.scene_file_path).is_equal(_city.theme.goal)
		assert_object(_city.lighting.street_day).is_same(_city.theme.day)
		assert_vector((_city.get_node("Scenery/Edges/Gate") as Node3D).global_position).is_equal(City.gate_position())
		assert_str((_city.get_node("Scenery/Edges/Gate/Thermometer/Price") as Label3D).text) \
				.is_equal(Tablet.compact_money(_city.run.villa_price()))
		# Un corpo come quello del giocatore va dritto dal cancello fino alle carte.
		var walker := CharacterBody3D.new()
		var shape := CollisionShape3D.new()
		var capsule := CapsuleShape3D.new()
		capsule.radius = 0.35
		capsule.height = 1.8
		shape.shape = capsule
		shape.position.y = 0.9
		walker.add_child(shape)
		_city.add_child(walker)
		walker.global_position = hill.get_node("Party/EntrySpot").global_position + Vector3.UP * 0.2
		# Appena dentro un passo di fisica: `move_and_slide` usa il suo delta.
		await get_tree().physics_frame
		var steps := 0
		while steps < 1200 and not _city.finale.is_in_pool(walker.global_position):
			walker.velocity = Vector3(4.0, walker.velocity.y - 0.16 if not walker.is_on_floor() else -0.5, 0)
			walker.move_and_slide()
			steps += 1
		assert_bool(_city.finale.is_in_pool(walker.global_position)) \
				.override_failure_message("%s: fermo a %s" % [id, walker.global_position]).is_true()
		_city.queue_free()
		await _frames(1)


func test_the_party_runs_in_every_theme() -> void:
	for city: int in [2, 3, 4]:
		await _load(_buy(_morning(city)))
		var run := _city.run
		_city.deed_sheet.close()
		_city.finale.clear()
		_city.finale.set_process(false)
		run.deeds.pop_back()
		_player.global_position = City.gate_position() + Vector3(-4, 0, 3)
		run.money = run.villa_price()
		_city.gate.buy_asked.emit()
		_player.unlock()
		_city.gate.buy_asked.emit()
		_city.confirm.answer(true)
		for i in 400:
			if _city.finale.stage == VillaFinale.Stage.CLIMB:
				break
			_city.finale.advance(0.05)
		assert_int(_city.finale.stage).is_equal(VillaFinale.Stage.CLIMB)
		var pool := _city.get_node("Scenery/Hill/Garden")
		_player.global_position = ((pool.get_node("PoolMin") as Node3D).global_position
				+ (pool.get_node("PoolMax") as Node3D).global_position) / 2.0
		_city.finale.advance(0.05)
		assert_int(_city.finale.stage).is_equal(VillaFinale.Stage.DIVE)
		_city.queue_free()
		await _frames(1)


func test_the_statue_goes_from_the_shop_to_the_street() -> void:
	for row: Array in [[0, Prestige.StatuePlace.NONE], [3, Prestige.StatuePlace.SHOP],
			[7, Prestige.StatuePlace.SIDEWALK], [8, Prestige.StatuePlace.MONUMENT], [200, Prestige.StatuePlace.MONUMENT]]:
		await _load(_morning(1, row[0]))
		var statue := _city.statue
		assert_int(statue.place).is_equal(row[1])
		assert_bool(_city.has_node("Scenery/WestSquare/Waiting")).is_equal(row[1] != Prestige.StatuePlace.MONUMENT)
		if row[0] > 0:
			assert_float(statue.figure.global_transform.basis.get_scale().y).is_equal_approx(row[0] * 0.5, 0.01)
			var at := statue.figure.global_position
			assert_bool(_city.your_shop.contains(at)).is_equal(row[1] == Prestige.StatuePlace.SHOP)
			if row[1] == Prestige.StatuePlace.MONUMENT:
				# In mezzo alla piazzetta all'inizio della strada, al posto del piedistallo vuoto.
				var middle := City.WEST_SQUARE.get_center()
				assert_vector(Vector3(at.x, 0, at.z)).is_equal_approx(Vector3(middle.x, 0, middle.y), Vector3.ONE * 0.1)
				# Anche alta cento metri lascia passare attorno.
				var base := statue.get_node("Base/Pedestal/Body/Shape") as CollisionShape3D
				assert_float((base.shape as BoxShape3D).size.z).is_less(City.STREET_HALF * 2.0 - 4.0)
		_city.queue_free()
		await _frames(1)
