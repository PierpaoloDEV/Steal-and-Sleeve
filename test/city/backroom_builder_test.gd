extends GdUnitTestSuite
## Costruire nel retrobottega in prima persona (SPEC §6.1) e la Ferramenta della strada
## (§6.3): dal tablet il pezzo finisce in mano, griglia e anteprima verde o rossa, clic piazza,
## i nastri si stendono tenendo premuto e curvano da soli, R ruota, Q rimette via, clic destro
## smonta, ma solo in modalità costruzione; la Ferramenta apre di sera e il suo bancone apre il tablet sulla sua scheda.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _run: Run
var _builder: BackroomBuilder


func _load(level := 2) -> void:
	_run = Run.new_game(6565)
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.money = 1_000_00
	_run.backroom_level = level
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_builder = _city.your_shop.builder
	_builder.standing_override = Vector2i(-3, 4)
	await _frames(2)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _aim(cell: Vector2i) -> void:
	_builder.aim_override = cell
	await _frames(1)


func test_a_picked_part_shows_grid_and_preview() -> void:
	await _load()
	_run.parts["card_box"] = 2
	assert_bool(_city.open_tablet(Tablet.Tab.PARTS)).is_true()
	assert_bool(_city.tablet.pick("card_box")).is_true()
	assert_bool(_city.tablet.visible).is_false()
	assert_bool(_builder.is_holding()).is_true()
	await _aim(Vector2i(1, 2))
	assert_bool(_builder.grid_shown()).is_true()
	assert_object(_builder.ghost()).is_not_null()
	assert_bool(_builder.preview_ok).is_true()
	assert_int(MachineView.count_arrows(_builder.ghost().get_node("Arrows"), true)).is_greater(0)
	await _aim(Vector2i(0, 0))
	assert_bool(_builder.preview_ok).is_false()


func test_clicking_places_until_the_parts_run_out() -> void:
	await _load()
	_run.parts["card_box"] = 1
	_builder.hold("card_box")
	await _aim(Vector2i(1, 2))
	assert_bool(_builder.press_place()).is_true()
	assert_int(_run.part_count("card_box")).is_equal(0)
	assert_bool(_builder.is_holding()).is_false()
	await _frames(1)
	assert_int(_builder.shown_pieces()).is_equal(1)
	assert_object(_builder.view_at(Vector2i(1, 2))).is_not_null()


func test_holding_the_click_lays_belts_that_bend() -> void:
	await _load()
	_run.parts["belt"] = 10
	_builder.hold("belt")
	await _aim(Vector2i(-2, 2))
	_builder.press_place()
	await _aim(Vector2i(0, 2))
	await _aim(Vector2i(0, 4))
	_builder.release_place()
	assert_int(_run.layout.pieces.size()).is_equal(5)
	assert_int(_run.part_count("belt")).is_equal(5)
	var corner := _run.layout.piece_at(Vector2i(0, 2))
	assert_int(corner.turns).is_equal(0)
	assert_int(_run.layout.piece_at(Vector2i(-2, 2)).turns).is_equal(1)
	assert_int(_run.layout.belt_shape(corner)).is_not_equal(BackroomLayout.BeltShape.STRAIGHT)


func test_r_rotates_q_puts_away_and_right_click_dismantles() -> void:
	await _load()
	_run.parts["loading_bay"] = 2
	_builder.hold("loading_bay")
	assert_bool(_builder.press_rotate()).is_true()
	assert_int(_builder.held_turns).is_equal(1)
	await _aim(Vector2i(-2, 2))
	assert_bool(_builder.press_place()).is_true()
	# Guardando il pezzo piazzato, R gira lui e non l'anteprima.
	assert_bool(_builder.press_rotate()).is_true()
	assert_int(_run.layout.piece_at(Vector2i(-2, 2)).turns).is_equal(2)
	assert_int(_builder.held_turns).is_equal(1)
	_builder.put_away()
	assert_bool(_builder.is_holding()).is_false()
	assert_int(_run.part_count("loading_bay")).is_equal(1)
	assert_str(_builder.press_dismantle()).is_equal("loading_bay")
	assert_int(_run.part_count("loading_bay")).is_equal(2)


func _place_bay() -> void:
	await _load()
	_run.parts["loading_bay"] = 1
	_builder.hold("loading_bay")
	await _aim(Vector2i(-2, 2))
	_builder.press_place()
	_builder.set_building(false)


func _hint() -> Label:
	return _builder.get_node("BuildHud/Hint") as Label


func test_outside_build_mode_placed_parts_are_left_alone() -> void:
	await _place_bay()
	await _frames(1)
	assert_bool(_builder.building).is_false()
	assert_bool(_hint().visible).is_false()
	_click("build_remove", true)
	_click("rotate", true)
	assert_int(_run.layout.pieces.size()).is_equal(1)
	assert_int(_run.layout.piece_at(Vector2i(-2, 2)).turns).is_equal(0)
	assert_int(_run.part_count("loading_bay")).is_equal(0)


func test_the_tablet_button_turns_build_mode_on_and_q_leaves_it() -> void:
	await _place_bay()
	_city.open_tablet(Tablet.Tab.PARTS)
	assert_bool(_city.tablet.can_press_build_mode()).is_true()
	assert_bool(_city.tablet.toggle_build_mode()).is_true()
	assert_bool(_city.tablet.visible).is_false()
	await _frames(1)
	assert_bool(_builder.building).is_true()
	assert_bool(_hint().visible).is_true()
	assert_str(_hint().text).contains(tr("BUILD_MODE"))
	_click("put_away", true)
	await _frames(1)
	assert_bool(_builder.building).is_false()
	assert_bool(_hint().visible).is_false()
	_builder.set_building(true)
	_click("build_remove", true)
	assert_int(_run.part_count("loading_bay")).is_equal(1)


func test_q_puts_the_part_away_first_and_then_leaves_build_mode() -> void:
	await _load()
	_run.parts["card_box"] = 1
	_builder.hold("card_box")
	await _aim(Vector2i(1, 2))
	assert_bool(_builder.building).is_true()
	_click("put_away", true)
	assert_bool(_builder.is_holding()).is_false()
	assert_bool(_builder.building).is_true()
	_click("put_away", true)
	assert_bool(_builder.building).is_false()


func test_build_mode_ends_outside_the_back_room_and_by_day() -> void:
	await _load()
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	var street := player.global_position
	player.global_position = _builder.to_global(Backroom.cell_center(Vector2i(0, 3)))
	assert_bool(_builder.set_building(true)).is_true()
	await _frames(1)
	assert_bool(_builder.building).is_true()
	player.global_position = _builder.to_global(Vector3(0, 0, 4))
	await _frames(1)
	assert_bool(_builder.building).is_false()
	assert_bool(_builder.set_building(true)).is_false()
	_city.open_tablet(Tablet.Tab.PARTS)
	assert_bool(_city.tablet.can_press_build_mode()).is_false()
	_city.tablet.close()
	# Un pezzo preso da fuori accende la modalità entrando.
	_run.parts["card_box"] = 1
	_builder.hold("card_box")
	assert_bool(_builder.building).is_false()
	player.global_position = _builder.to_global(Backroom.cell_center(Vector2i(0, 3)))
	await _frames(1)
	assert_bool(_builder.building).is_true()
	_run.open_shop()
	await _frames(1)
	assert_bool(_builder.building).is_false()
	player.global_position = street


## Il mazzetto in mano, coperto o no: la pila e il foglietto vanno insieme.
func _bundle_shown() -> bool:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	var pile: bool = (player.get_node("Head/Camera/HeldBundle") as Node3D).visible
	var note: bool = not (player.get_node("Hud/BundleHud") as BundleHud).shown_lines().is_empty()
	assert_bool(pile).is_equal(note)
	return pile


## Le azioni accese su carte e mazzetti: banco, vassoio, cassetta, cestino, Album ed espositori.
func _card_uses() -> Array[String]:
	var shop := _city.your_shop
	var spots := {
		"bench": shop.workbench._table_use.get_parent(),
		"tray": shop.workbench.get_node("Visual/Tray"),
		"album": shop.lectern.get_node("Visual/Stand"),
		"display": shop.floor_shop.displays[0].get_node("Stand"),
	}
	for piece in _run.layout.pieces:
		if piece.id in [BackroomSim.CARD_BOX_ID, BackroomSim.DESK_ID]:
			spots[piece.id] = _builder.view_at(piece.origin).find_children(
					"Interactable", "", true, false)[0].get_parent()
	var out: Array[String] = []
	for spot: String in spots:
		if not Interactable.all_on(spots[spot]).is_empty():
			out.append(spot)
	out.sort()
	return out


func _load_with_cards() -> void:
	await _load()
	_run.money += _run.upgrade_price(Upgrades.YOUR_SHOP_ID)
	assert_bool(_run.buy_upgrade(Upgrades.YOUR_SHOP_ID)).is_true()
	_run.parts = {BackroomSim.CARD_BOX_ID: 1, BackroomSim.DESK_ID: 1}
	assert_object(_run.place_part(BackroomSim.CARD_BOX_ID, Vector2i(1, 2), 0, Vector2i(-3, 4))).is_not_null()
	assert_object(_run.place_part(BackroomSim.DESK_ID, Vector2i(-2, 2), 0, Vector2i(-3, 4))).is_not_null()
	for piece in _run.layout.pieces:
		piece.collected().append(Goods.of_card(Card.new(CardSets.base_set(), 7)))
	for i in 3:
		_run.bundle.append(Card.new(CardSets.base_set(), i))
	_run.tray.append(Card.new(CardSets.base_set(), 5))
	_run.deposit_boxes.append(Box.new(CardSets.base_set()))
	_builder.aim_override = Vector2i(0, 0)
	await _frames(2)


func test_build_mode_hides_the_bundle_and_leaves_the_cards_alone() -> void:
	await _load_with_cards()
	var all := _card_uses()
	assert_array(all).contains_exactly(["album", "bench", BackroomSim.CARD_BOX_ID, "display", "tray",
			BackroomSim.DESK_ID])
	assert_bool(_bundle_shown()).is_true()
	var cards := _run.bundle.duplicate()
	assert_bool(_builder.set_building(true)).is_true()
	await _frames(2)
	assert_bool(_bundle_shown()).is_false()
	assert_array(_card_uses()).is_empty()
	_click("put_away", true)
	await _frames(2)
	assert_bool(_bundle_shown()).is_true()
	assert_array(_card_uses()).contains_exactly(all)
	assert_array(_run.bundle).contains_exactly(cards)


func test_the_bundle_comes_back_however_build_mode_ends() -> void:
	await _load_with_cards()
	var cards := _run.bundle.duplicate()
	# Fuori dal retrobottega: dentro lo tiene `aim_override`, finché c'è.
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	player.global_position = _builder.to_global(Vector3(0, 0, 4))
	var ways: Array[Callable] = [
		func() -> void: _city.tablet.build_mode_asked.emit(false),
		func() -> void: _builder.aim_override = BackroomLayout.NOWHERE,
		func() -> void: _run.open_shop(),
	]
	for way in ways:
		_builder.aim_override = Vector2i(0, 0)
		assert_bool(_builder.set_building(true)).is_true()
		await _frames(2)
		assert_bool(_bundle_shown()).is_false()
		way.call()
		await _frames(2)
		assert_bool(_builder.building).is_false()
		assert_bool(_bundle_shown()).is_true()
		assert_array(_run.bundle).contains_exactly(cards)


func test_saving_in_build_mode_keeps_the_bundle() -> void:
	await _load_with_cards()
	_builder.set_building(true)
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(_run.to_dict())))
	assert_bool(back.building).is_false()
	assert_int(back.bundle.size()).is_equal(3)
	for i in 3:
		assert_str(back.bundle[i].art_key()).is_equal(_run.bundle[i].art_key())


func test_a_piece_seen_up_close_shows_its_arrows() -> void:
	await _load()
	_run.parts["splitter"] = 1
	_run.backroom_level = 3
	_builder.hold("splitter")
	await _aim(Vector2i(2, 3))
	_builder.press_place()
	await _frames(1)
	var arrows := _builder.look_arrows()
	assert_object(arrows).is_not_null()
	assert_int(MachineView.count_arrows(arrows, false)).is_equal(3)
	assert_int(MachineView.count_arrows(arrows, true)).is_equal(1)


func test_by_day_nothing_is_built() -> void:
	await _load()
	_run.parts["card_box"] = 1
	_run.open_shop()
	assert_bool(_builder.hold("card_box")).is_false()
	assert_bool(_city.open_tablet(Tablet.Tab.PARTS, false, true)).is_true()
	assert_bool(_city.tablet.pick("card_box")).is_false()


func test_the_hardware_store_opens_in_the_evening_and_its_counter_opens_the_tablet() -> void:
	await _load()
	var hardware := _city.hardware
	assert_bool(hardware.is_open()).is_true()
	assert_bool(hardware.counter.enabled).is_true()
	assert_bool(hardware.building.get_node("Door").visible).is_false()
	hardware.counter.interacted.emit(null)
	await _frames(1)
	assert_bool(_city.tablet.visible).is_true()
	assert_int(_city.tablet.tab).is_equal(Tablet.Tab.HARDWARE)
	assert_bool(_city.tablet.at_counter).is_true()
	_city.tablet.close()
	_run.open_shop()
	await _frames(1)
	assert_bool(hardware.is_open()).is_false()
	assert_bool(hardware.counter.enabled).is_false()
	assert_bool(hardware.building.get_node("Door").visible).is_true()


func test_the_preview_says_yes_or_no_with_a_sign_too() -> void:
	await _load()
	_run.parts["card_box"] = 2
	_builder.hold("card_box")
	await _aim(Vector2i(1, 2))
	assert_str((_builder.ghost().get_node("Sign") as Label3D).text).is_equal(BackroomBuilder.OK_SIGN)
	await _aim(Vector2i(0, 0))
	assert_str((_builder.ghost().get_node("Sign") as Label3D).text).is_equal(BackroomBuilder.NO_SIGN)


func _click(action: String, down: bool) -> void:
	var event := InputEventAction.new()
	event.action = action
	event.pressed = down
	_builder._unhandled_input(event)


func test_with_press_once_a_click_starts_the_belts_and_another_ends_them() -> void:
	var old_path: String = Settings.path
	Settings.path = "user://test_settings/builder.cfg"
	Settings.set_value("once_belts", true)
	await _load()
	_run.parts["belt"] = 10
	_builder.hold("belt")
	await _aim(Vector2i(-2, 2))
	_click("build_place", true)
	_click("build_place", false)
	await _aim(Vector2i(0, 2))
	_click("build_place", true)
	_click("build_place", false)
	await _aim(Vector2i(0, 4))
	Settings.set_value("once_belts", false)
	Settings.path = old_path
	assert_int(_run.layout.pieces.size()).is_equal(3)
