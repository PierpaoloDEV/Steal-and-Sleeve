extends GdUnitTestSuite
## La villa in città (SPEC §2.1, §3.1, §12.5): il termometro, l'agente che vende solo di sera, la
## festa fino al tuffo o saltata, il Rogito coi due post-it, il rientro a metà, la mattina dopo.

const CITY := "res://scenes/city/city.tscn"

var _city: City
var _player: Player
var _run: Run


func after_test() -> void:
	Input.action_release("jump")
	Game.run = null
	TranslationServer.set_locale("it")


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


## La sera del giorno 98, resoconto già letto.
func _evening(money: int) -> Run:
	var run := Run.new_game(81)
	run.first_day = null
	run.day = 98
	run.close_shops()
	run.arrive_home()
	run.close_auction()
	run.close_report()
	run.money = money
	return run


func _load(run: Run) -> void:
	_run = run
	Game.start(run)
	var runner := scene_runner(CITY)
	_city = runner.scene() as City
	_player = runner.find_child("Player") as Player
	# Il tempo della festa lo fa andare il test.
	_city.finale.set_process(false)
	await _frames(3)


func _buy() -> void:
	_player.global_position = City.gate_position() + Vector3(-4, 0, 3)
	_city.gate.use.interact(_player)
	_city.confirm.answer(true)


func _advance_to(stage: VillaFinale.Stage) -> void:
	for i in 400:
		if _city.finale.stage == stage:
			return
		_city.finale.advance(0.05)
	fail("la festa non arriva alla fase %d" % stage)


func test_the_thermometer_shows_the_same_percentage_as_the_tablet() -> void:
	await _load(_evening(roundi(Balance.shared().villa_price * 0.1234)))
	assert_str(_city.gate.shown_percent()).is_equal("12,3%").is_equal(Tablet.villa_percent(_run))
	var fill := _city.get_node("Scenery/Edges/Gate/Thermometer/Fill") as Node3D
	assert_float(fill.scale.y).is_equal_approx(0.1234, 0.001)
	assert_bool(_city.gate.is_open()).is_false()


func test_by_day_the_agent_mumbles_and_points_at_the_sign() -> void:
	var run := Run.new_game(81)
	run.first_day = null
	run.money = Balance.shared().villa_price
	await _load(run)
	var sign := _city.get_node("Scenery/Edges/Gate/EveningSign") as Node3D
	assert_bool(sign.visible).is_true()
	_city.gate.use.interact(_player)
	assert_str(_city.gate.said()).is_equal(VillaGate.MUMBLE)
	assert_bool(_city.gate._voice.playing).is_true()
	assert_str(_city.gate._voice.bus).is_equal("Voices")
	assert_bool(_city.confirm.visible).is_false()
	assert_bool(run.owns_villa()).is_false()


func test_without_the_money_the_agent_says_how_much_is_missing() -> void:
	await _load(_evening(Balance.shared().villa_price - 100_00))
	assert_bool((_city.get_node("Scenery/Edges/Gate/EveningSign") as Node3D).visible).is_false()
	_city.gate.use.interact(_player)
	assert_str(_city.gate.said()).contains(MoneyText.text(100_00))
	assert_bool(_city.confirm.visible).is_false()


func test_the_villa_is_bought_only_after_confirming_the_price() -> void:
	await _load(_evening(Balance.shared().villa_price))
	_city.gate.use.interact(_player)
	assert_str(_city.confirm.shown_text()).contains(MoneyText.text(Balance.shared().villa_price))
	_city.confirm.answer(false)
	assert_bool(_run.owns_villa()).is_false()
	assert_bool(_player.locked).is_false()
	var bought: Array[int] = []
	var listen := func(day: int) -> void: bought.append(day)
	EventBus.villa_bought.connect(listen)
	_buy()
	EventBus.villa_bought.disconnect(listen)
	assert_array(bought).contains_exactly([98])
	assert_bool(_run.owns_villa()).is_true()
	assert_int(_run.money).is_equal(0)
	assert_bool(_city.finale.is_playing()).is_true()


func test_the_party_walks_you_in_and_ends_with_the_dive() -> void:
	await _load(_evening(Balance.shared().villa_price))
	_buy()
	_advance_to(VillaFinale.Stage.GATE)
	assert_str(_city.gate.shown_percent()).is_empty()
	_advance_to(VillaFinale.Stage.CLIMB)
	# Oltre il cancello i comandi sono tuoi, ma niente tablet.
	assert_bool(_player.locked).is_false()
	assert_float(_player.global_position.x).is_greater(City.GATE_X + 1.0)
	assert_bool(_city.open_tablet()).is_false()
	assert_int(_city.finale.cutouts.size()).is_equal(VillaFinale.CUTOUTS)
	assert_str(_city.finale.vehicle.scene_file_path).is_equal(Garage.SCENES[0].resource_path)
	# Sul bordo della piscina non è ancora un tuffo.
	assert_bool(_city.finale.is_in_pool(Vector3(167.8, 8.1, 0))).is_false()
	_player.global_position = Vector3(172, 7.7, 0)
	_city.finale.advance(0.05)
	assert_int(_city.finale.stage).is_equal(VillaFinale.Stage.DIVE)
	assert_bool(_player.locked).is_true()
	_advance_to(VillaFinale.Stage.ENDED)
	assert_bool(_city.deed_sheet.visible).is_true()
	assert_int(_city.deed_sheet.mode).is_equal(DeedSheet.Mode.FIRST)


## Il vialetto si sale davvero a piedi: mai più ripido di quello che il giocatore può salire.
func test_the_driveway_can_be_walked_up_to_the_pool() -> void:
	await _load(_evening(0))
	var driveway := _city.get_node("Scenery/Hill/Driveway") as Path3D
	assert_float(driveway.curve.get_baked_length()).is_between(35.0, 45.0)
	var space := _city.get_world_3d().direct_space_state
	for d in range(3, int(driveway.curve.get_baked_length())):
		var at := driveway.to_global(driveway.curve.sample_baked(d))
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 3, at + Vector3.DOWN * 3))
		assert_float((hit.position as Vector3).y).is_equal_approx(at.y, 0.15)
		assert_float((hit.normal as Vector3).angle_to(Vector3.UP)).is_less(deg_to_rad(35))
	# Dalla porta al giardino si attraversa la villa.
	var through := PhysicsRayQueryParameters3D.create(Vector3(143, 9.2, 0), Vector3(164, 9.2, 0))
	assert_dict(space.intersect_ray(through)).is_empty()


func test_holding_space_skips_straight_to_the_deed() -> void:
	await _load(_evening(Balance.shared().villa_price))
	_buy()
	_city.finale.advance(0.1)
	Input.action_press("jump")
	_city.finale.advance(VillaFinale.SKIP_SECONDS / 2.0)
	assert_bool(_city.finale.is_playing()).is_true()
	_city.finale.advance(VillaFinale.SKIP_SECONDS)
	assert_int(_city.finale.stage).is_equal(VillaFinale.Stage.ENDED)
	assert_bool(_city.deed_sheet.visible).is_true()


func test_the_credits_roll_by_themselves_only_the_first_time() -> void:
	await _load(_evening(Balance.shared().villa_price))
	_buy()
	_city.finale.skip()
	_city.deed_sheet.press()
	_city.deed_sheet.press()
	assert_bool(_city.credits.visible).is_true()
	assert_bool(_run.credits_seen).is_true()
	assert_bool(_city.deed_sheet.visible).is_false()
	_city.credits.advance(CreditsRoll.SECONDS)
	await _frames(1)
	assert_bool(_city.credits.visible).is_false()
	assert_bool(_city.deed_sheet.is_choosing()).is_true()


func test_leaving_during_the_party_finds_the_deed_and_the_choice_again() -> void:
	var run := _evening(Balance.shared().villa_price)
	run.buy_villa()
	await _load(Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict()))))
	assert_bool(_city.finale.is_playing()).is_false()
	assert_bool(_player.locked).is_true()
	assert_bool(_city.deed_sheet.visible).is_true()
	_city.deed_sheet.press()
	assert_bool(_city.deed_sheet.is_choosing()).is_true()


func test_continuing_wakes_you_up_at_home_with_the_villa_open() -> void:
	var run := _evening(Balance.shared().villa_price)
	run.buy_villa()
	await _load(run)
	_city.deed_sheet.press()
	_city.deed_sheet.continue_chosen.emit()
	await _frames(3)
	assert_int(run.day).is_equal(99)
	assert_int(run.phase).is_equal(Run.Phase.DAY)
	assert_bool(run.finale_pending).is_false()
	assert_bool(_player.locked).is_false()
	assert_bool(_city.your_shop.contains(_player.global_position)).is_true()
	assert_object(_player.get_viewport().get_camera_3d()).is_same(_player.camera())
	# La villa è VENDUTO, il cancello aperto, il termometro sparito; di giorno l'agente non c'è.
	assert_str((_city.get_node("Scenery/Hill/SaleSign/Words") as Label3D).text).is_equal("VILLA_SOLD")
	assert_bool(_city.gate.is_open()).is_true()
	assert_str(_city.gate.shown_percent()).is_empty()
	assert_bool(_city.gate.agent.visible).is_false()
	assert_int(_city.your_shop.trophy_shelf.frames.size()).is_equal(1)


## Lo scontrino dell'ultima giornata si legge prima di svegliarsi; uscendo prima si ritrova la scelta.
func test_continuing_with_a_report_reads_the_receipt_first() -> void:
	var run := Run.new_game(81)
	run.first_day = null
	run.close_shops()
	run.arrive_home()
	run.close_auction()
	run.money = Balance.shared().villa_price
	run.buy_villa()
	await _load(run)
	_city.deed_sheet.press()
	_city.deed_sheet.continue_chosen.emit()
	assert_bool(_city.receipt.visible).is_true()
	assert_bool(_player.locked).is_true()
	assert_bool(run.finale_pending).is_true()
	_city.receipt.press()
	_city.receipt.press()
	await await_millis(int(DayReceipt.TEAR_SECONDS * 1000) + 200)
	assert_int(run.day).is_equal(2)
	assert_bool(run.finale_pending).is_false()
	assert_bool(_player.locked).is_false()


func test_the_framed_deed_is_read_again_from_the_shelf() -> void:
	var run := _evening(Balance.shared().villa_price)
	run.buy_villa()
	run.continue_in_city()
	await _load(run)
	var shelf := _city.your_shop.trophy_shelf
	(shelf.frames[0].get_node("Interactable") as Interactable).interact(_player)
	assert_bool(_city.deed_sheet.visible).is_true()
	assert_bool(_city.deed_sheet.is_stamped()).is_true()
	assert_bool(_city.deed_sheet.is_choosing()).is_false()
	assert_bool(_player.locked).is_true()
	_city.deed_sheet.press()
	assert_bool(_city.deed_sheet.visible).is_false()
	assert_bool(_player.locked).is_false()


func test_a_full_shelf_gets_another_board() -> void:
	var run := _evening(0)
	for city in range(1, 5):
		var deed := Deed.new()
		deed.city = city
		run.deeds.append(deed)
	var shelf: TrophyShelf = auto_free(TrophyShelf.new())
	add_child(shelf)
	shelf.setup(run)
	assert_int(shelf.frames.size()).is_equal(4)
	assert_int(shelf.shelf_count()).is_equal(2)


func test_the_cutouts_are_the_people_met_in_this_run() -> void:
	var run := Run.new_game(81)
	assert_array(PartyGuests.met(run)).contains_exactly([PartyGuests.Guest.CLERK])
	run.add_shop(load("res://data/shops/shop_level_5.tres"))
	run.your_shop.level = 1
	var met := PartyGuests.met(run)
	assert_array(met).contains([PartyGuests.Guest.CURIOUS, PartyGuests.Guest.GUARD, PartyGuests.Guest.RICH,
			PartyGuests.Guest.HOODED])
	assert_array(met).not_contains([PartyGuests.Guest.THIEF, PartyGuests.Guest.COURIER])
	for i in PartyGuests.Guest.size():
		var cutout: Node3D = auto_free(PartyGuests.cutout(i, i))
		assert_float((cutout.get_node("Figure") as Node3D).scale.z).is_equal_approx(PartyGuests.FLAT, 0.001)
