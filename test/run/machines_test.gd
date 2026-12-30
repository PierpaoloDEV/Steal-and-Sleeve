extends GdUnitTestSuite
## I macchinari nei dati (SPEC §6.3) e la disposizione del retrobottega (§6.1): celle fisse,
## ingombri girati, rotazione sul posto, nastri che curvano da soli e salvataggio.


func test_every_file_in_the_folder_is_listed_and_loads() -> void:
	var files := []
	for file in DirAccess.get_files_at(Machines.DIR):
		if file.ends_with(".tres"):
			files.append(file.get_basename())
	assert_array(files).contains_exactly_in_any_order(Machines.IDS)
	for id in Machines.IDS:
		var data := Machines.find(id)
		assert_object(data).override_failure_message(id).is_not_null()
		assert_str(data.id).is_equal(id)
		assert_int(data.backroom).override_failure_message(id).is_between(2, 6)
		# Solo la scrivania non si compra: arriva con lo sbustatore (§6.5).
		assert_bool(data.for_sale()).override_failure_message(id).is_equal(id != BackroomSim.DESK_ID)


func test_names_and_effects_are_translated() -> void:
	TranslationServer.set_locale("it")
	for data in Machines.all():
		assert_str(tr(data.name_key)).override_failure_message(data.id).is_not_equal(data.name_key)
		assert_str(tr(data.effect_key)).override_failure_message(data.id).is_not_equal(data.effect_key)


func test_sizes_and_prices_follow_the_spec() -> void:
	assert_str(Machines.find("unpacking_line").footprint_text()).is_equal("3×5")
	assert_int(Machines.find("belt").price).is_equal(200)
	assert_int(Machines.find("belt").resale()).is_equal(100)
	assert_bool(Machines.find("express_belt").belt).is_true()
	assert_that(Machines.find("duplicator").size_turned(1)).is_equal(Vector2i(3, 2))
	assert_array(Machines.of_level(2).map(func(d: MachineData) -> String: return d.id)) \
			.contains_exactly(["belt", "loading_bay", "unpacker_desk", "card_box"])


func test_fixed_cells_are_never_built_on() -> void:
	var layout := BackroomLayout.new()
	var box := Machines.find("card_box")
	for cell in Backroom.fixed_cells(2):
		assert_bool(layout.fits(box, cell, 0, 2)).override_failure_message(str(cell)).is_false()
	# Il varco del garage è in fondo alla stanza del livello: a quella del 3 si sposta.
	assert_bool(layout.fits(box, Vector2i(0, 5), 0, 2)).is_false()
	assert_bool(layout.fits(box, Vector2i(0, 5), 0, 3)).is_true()
	assert_bool(layout.fits(box, Vector2i(2, 1), 0, 2)).is_true()
	assert_bool(layout.fits(box, Vector2i(3, 1), 0, 2)).is_false()


func test_a_machine_never_goes_where_you_stand_a_belt_does() -> void:
	var layout := BackroomLayout.new()
	var here := Vector2i(1, 2)
	assert_bool(layout.fits(Machines.find("card_box"), here, 0, 2, here)).is_false()
	assert_bool(layout.fits(Machines.find("belt"), here, 0, 2, here)).is_true()


func test_pieces_do_not_overlap_and_turn_on_the_spot() -> void:
	var layout := BackroomLayout.new()
	var desk := Machines.find("loading_bay")
	var piece := layout.add("loading_bay", Vector2i(1, 1), 0)
	assert_array(piece.cells()).contains_exactly_in_any_order([Vector2i(1, 1), Vector2i(1, 2)])
	assert_bool(layout.fits(desk, Vector2i(1, 2), 0, 2)).is_false()
	assert_bool(layout.rotate(piece, 2)).is_true()
	assert_int(piece.turns).is_equal(1)
	assert_array(piece.cells()).contains_exactly_in_any_order([Vector2i(1, 1), Vector2i(2, 1)])
	# Se girato di nuovo tocca un altro pezzo, non ruota e resta com'era.
	layout.add("card_box", Vector2i(1, 2), 0)
	assert_bool(layout.rotate(piece, 2)).is_false()
	assert_int(piece.turns).is_equal(1)


func test_belts_bend_towards_where_goods_come_from() -> void:
	var layout := BackroomLayout.new()
	# Un nastro che va verso destra (+x) e poi uno che va verso il fondo: il secondo curva.
	var first := layout.add("belt", Vector2i(-1, 2), 1)
	var second := layout.add("belt", Vector2i(0, 2), 0)
	assert_int(layout.belt_shape(first)).is_equal(BackroomLayout.BeltShape.STRAIGHT)
	assert_int(layout.belt_shape(second)).is_equal(BackroomLayout.BeltShape.FROM_LEFT)
	var behind := layout.add("belt", Vector2i(0, 1), 0)
	assert_int(layout.belt_shape(second)).is_equal(BackroomLayout.BeltShape.STRAIGHT)
	assert_object(behind).is_not_null()


func test_steps_between_lay_cells_one_after_another() -> void:
	assert_array(BackroomLayout.steps_between(Vector2i(0, 1), Vector2i(2, 2))) \
			.is_equal([Vector2i(1, 1), Vector2i(2, 1), Vector2i(2, 2)])
	assert_int(BackroomLayout.turns_of(Vector2i(0, 1))).is_equal(0)
	assert_int(BackroomLayout.turns_of(Vector2i(1, 0))).is_equal(1)
	assert_int(BackroomLayout.turns_of(Vector2i(2, 0))).is_equal(-1)


func test_the_layout_round_trips_and_spots_broken_saves() -> void:
	var layout := BackroomLayout.new()
	layout.add("unpacker_desk", Vector2i(-3, 2), 2)
	layout.add("belt", Vector2i(1, 3), 3)
	var reader := SaveReader.new({})
	var back := BackroomLayout.from_list(reader, JSON.parse_string(JSON.stringify(layout.to_list())))
	assert_bool(reader.broken).is_false()
	assert_array(back.to_list()).is_equal(layout.to_list())
	assert_bool(back.is_valid(2)).is_true()
	back.add("card_box", Vector2i(1, 3), 0)
	assert_bool(back.is_valid(2)).is_false()
	var broken := SaveReader.new({})
	BackroomLayout.from_list(broken, [{"id": "teleporter", "x": 0, "z": 1, "turns": 0}])
	assert_bool(broken.broken).is_true()


## Un nastro si incastra da solo nei macchinari che tocca (§6.1): davanti in chi prende, dagli altri lati da chi dà.
func test_a_belt_knows_which_machines_it_joins() -> void:
	var none := BackroomLayout.Joint.NONE
	var mouth := BackroomLayout.Joint.MOUTH
	var chute := BackroomLayout.Joint.CHUTE
	var layout := BackroomLayout.new()
	var belt := layout.add("belt", Vector2i(0, 5), 0)
	assert_array(layout.belt_joints(belt)).is_equal([none, none, none, none])
	var before := layout.add("splitter", Vector2i(0, 4), 0)
	var after := layout.add("collector", Vector2i(0, 6), 0)
	assert_array(layout.belt_joints(belt)).is_equal([mouth, none, chute, none])
	# Il Raccoglitore girato dà le spalle al nastro: lì non si entra. Lo splitter al contrario non gli dà niente.
	layout.turn(after, 2)
	layout.turn(before, 2)
	assert_array(layout.belt_joints(belt)).is_equal([none, none, none, none])
	# La scrivania dà a chi le corre accanto, da una bocca; un nastro si immette dall'altro lato.
	layout.add("unpacker_desk", Vector2i(1, 5), 0)
	layout.add("belt", Vector2i(-1, 5), 1)
	assert_array(layout.belt_joints(belt)).is_equal([none, mouth, none, BackroomLayout.Joint.BELT])
