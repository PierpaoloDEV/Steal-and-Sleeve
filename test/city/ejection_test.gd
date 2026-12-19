extends GdUnitTestSuite
## La cacciata dal negozio di livello 1 (SPEC §4.2 (5)): al terzo richiamo il commesso ti porta
## fuori, la porta si chiude col cartello "CHIUSO" e non si rientra fino al giorno dopo.
## La prima cacciata della giornata è accompagnata, le altre sono lampo. Le tasche restano tue.

const ROOM := "res://scenes/sandbox/shop_room.tscn"
## Una bustina sul ripiano a 0,9 m dello scaffale centrale.
const SPOT := 2 * ShopData.PACKS_PER_SHELF + 2

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _previous_locale := ""
var _ejected: Array = []
var _ejected_frame := 0


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_ejected.clear()
	EventBus.ejected.connect(_on_ejected)
	_runner = scene_runner(ROOM)
	_player = _runner.find_child("Player") as Player
	_shop = _runner.find_child("Shop") as Shop
	await _physics_frames(5)


func after_test() -> void:
	EventBus.ejected.disconnect(_on_ejected)
	TranslationServer.set_locale(_previous_locale)
	Game.run = null


func _on_ejected(shop: int, escorted: bool) -> void:
	_ejected.append([shop, escorted])
	_ejected_frame = Engine.get_physics_frames()


func _physics_frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


func _seconds(seconds: float) -> void:
	await _physics_frames(int(seconds * Engine.physics_ticks_per_second))


func _run() -> Run:
	return Game.run


func _clerk() -> Clerk:
	return _shop.clerks[0]


## Due richiami già presi, una bustina in tasca, e il commesso accanto che ti guarda mentre
## rubi: il terzo flagrante.
func _third_strike() -> void:
	_run().steal_pack(_shop.index, 0)
	_run().catch_red_handed(_shop.index)
	_run().catch_red_handed(_shop.index)
	var pack := _shop.pack_body(SPOT).global_position + Vector3(0, Shop.PACK_SIZE.y / 2.0, 0)
	_player.global_position = Vector3(pack.x, 0, pack.z + 1.0)
	_player.rotation = Vector3.ZERO
	var head := _player.get_node("Head") as Node3D
	head.rotation.x = atan2(pack.y - Player.STAND_EYES, 1.0)
	await _physics_frames(3)
	var clerk := _clerk()
	clerk.global_position = _player.global_position + Vector3(-1.5, 0, 0.6)
	clerk.brain.investigate()
	await _physics_frames(30)
	_runner.simulate_action_press("interact")
	await _seconds(Shop.STEAL_SECONDS + 0.1)
	_runner.simulate_action_release("interact")
	await _physics_frames(2)


## Aspetta la fine della scena, al massimo `limit` secondi; restituisce quanto è durata.
func _until_done(limit: float) -> float:
	var frames := 0
	while _shop.ejection != null and frames < limit * Engine.physics_ticks_per_second:
		await get_tree().physics_frame
		frames += 1
	return float(frames) / Engine.physics_ticks_per_second


func test_the_first_ejection_of_the_day_walks_you_out() -> void:
	await _third_strike()
	assert_bool(_run().is_banned(_shop.index)).is_true()
	assert_array(_ejected).contains_exactly([[_shop.index, true]])
	assert_object(_shop.ejection).is_not_null()
	assert_bool(_shop.ejection.escorted).is_true()
	assert_bool(_player.locked).is_true()

	var took := await _until_done(20.0)
	assert_object(_shop.ejection).is_null()
	assert_float(took).is_greater(2.0)
	assert_bool(_shop.contains(_player.global_position)).is_false()
	assert_float(_player.global_position.distance_to(_shop.sidewalk())).is_less(0.2)
	assert_bool(_player.locked).is_false()
	assert_bool(_shop.is_door_closed()).is_true()
	assert_bool((_shop.get_node("Facade/Door/Panel/ClosedSign") as Node3D).visible).is_true()
	# Le bustine in tasca restano tue.
	assert_int(_run().pockets.size()).is_equal(1)
	# Il commesso torna al suo posto da solo, tranquillo.
	assert_bool(_clerk().escorting).is_false()
	assert_int(_clerk().brain.state).is_equal(ClerkBrain.State.CALM)
	await _seconds(8.0)
	assert_bool(_clerk().is_at_post()).is_true()


func test_while_walked_out_you_stay_in_front_of_the_clerk() -> void:
	await _third_strike()
	var closest := 99.0
	var farthest := 0.0
	var grabbed := false
	while _shop.ejection != null and _shop.ejection.phase != Ejection.Phase.STEP_BACK:
		await get_tree().physics_frame
		if _shop.ejection != null and _shop.ejection.phase == Ejection.Phase.DRAG:
			var d := _player.global_position - _clerk().global_position
			d.y = 0.0
			closest = minf(closest, d.length())
			farthest = maxf(farthest, d.length())
			var look := _clerk().get_node("Visual") as CharacterModel
			grabbed = grabbed or look.motion == CharacterModel.Motion.GRAB
	assert_float(closest).is_greater(Ejection.COLLAR_DISTANCE - 0.1)
	assert_float(farthest).is_less(Ejection.COLLAR_DISTANCE + 0.1)
	# Ti tiene per il colletto, arrabbiato.
	assert_bool(grabbed).is_true()


func test_the_door_stays_shut_for_you() -> void:
	await _third_strike()
	await _until_done(20.0)
	# Dal marciapiede verso la porta: il battente chiuso ti ferma.
	var into := _shop.door_inside() - _player.global_position
	into.y = 0.0
	assert_bool(_player.test_move(_player.global_transform, into)).is_true()


func test_later_ejections_are_a_quick_flash() -> void:
	# Già cacciato da un altro negozio oggi.
	_run().ejections_today = 1
	await _third_strike()
	assert_array(_ejected).contains_exactly([[_shop.index, false]])
	assert_bool(_shop.ejection.escorted).is_false()
	assert_str(_clerk().bubble_text()).is_equal("FUORI!")
	# Al buio sei già fuori, seduto sul marciapiede.
	while _shop.ejection.phase != Ejection.Phase.DARK:
		await get_tree().physics_frame
	assert_float(_shop.ejection.iris_radius()).is_less(0.01)
	assert_bool(_shop.contains(_player.global_position)).is_false()
	assert_bool(_player.is_crouching).is_true()
	assert_bool(_clerk().is_at_post()).is_true()

	await _until_done(5.0)
	var took := float(Engine.get_physics_frames() - _ejected_frame) / Engine.physics_ticks_per_second
	assert_float(took).is_between(1.5, 2.5)
	assert_float(_player.global_position.distance_to(_shop.sidewalk())).is_less(0.2)
	assert_bool(_player.locked).is_false()
	assert_bool(_shop.is_door_closed()).is_true()
	assert_int(_run().pockets.size()).is_equal(1)


func test_a_new_day_opens_the_door_again() -> void:
	await _third_strike()
	await _until_done(20.0)
	_run().begin_day()
	await _physics_frames(2)
	assert_bool(_shop.is_door_closed()).is_false()
	assert_bool((_shop.get_node("Facade/Door/Panel/ClosedSign") as Node3D).visible).is_false()
	assert_bool(_run().can_steal(_shop.index, SPOT)).is_true()


func test_the_closed_sign_reads_closed() -> void:
	var words := _shop.get_node("Facade/Door/Panel/ClosedSign/Words") as Label3D
	assert_str(tr(words.text)).is_equal("CHIUSO")
