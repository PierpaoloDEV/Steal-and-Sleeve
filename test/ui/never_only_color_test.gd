extends GdUnitTestSuite
## "Mai solo colore" (SPEC §10.2): quello che dice un colore lo dice anche una forma.


func test_every_rarity_has_its_number_of_stars() -> void:
	for rarity: int in CardSetData.Rarity.values():
		var chip: RarityChip = auto_free(RarityChip.new())
		chip.show_rarity(rarity)
		assert_int(chip.stars).is_equal(rarity + 1)
		assert_int(CardFace.stars_text(rarity).length()).is_equal(rarity + 1)
		assert_int(roundi(CardFace.rarity_tint(rarity).a * 8.0)).is_equal(rarity + 1)


func test_stars_go_in_centered_rows_of_three() -> void:
	assert_vector(RarityChip.star_place(0, 1)).is_equal(Vector2.ZERO)
	assert_vector(RarityChip.star_place(0, 3)).is_equal(Vector2(-1, 0))
	assert_vector(RarityChip.star_place(3, 4)).is_equal(Vector2(0, 0.5))
	assert_vector(RarityChip.star_place(5, 6)).is_equal(Vector2(1, 0.5))


func test_the_three_belts_have_different_arrows() -> void:
	var counts := []
	for id in ["belt", "fast_belt", "express_belt"]:
		var data := Machines.find(id)
		var view: Node3D = auto_free(MachineView.build(data))
		for part: MeshInstance3D in view.find_children("*", "MeshInstance3D", true, false):
			for surface in part.mesh.get_surface_count():
				var band := part.mesh.surface_get_material(surface) as ShaderMaterial
				if band != null:
					counts.append(band.get_shader_parameter("chevrons"))
					assert_int(counts.back()).is_equal(MachineView.belt_chevrons(data))
					assert_int(band.get_shader_parameter("speed")).is_equal(data.speed)
	assert_array(counts).is_equal([1, 2, 3])


func test_the_timer_shouts_after_the_bell() -> void:
	var hud: DayClockHud = auto_free(DayClockHud.new())
	add_child(hud)
	var run := Run.new_game(3)
	hud.show_run(run)
	assert_str(hud._time.text).not_contains("!")
	run.bell_rung = true
	hud.show_run(run)
	assert_str(hud._time.text).ends_with(" !")
