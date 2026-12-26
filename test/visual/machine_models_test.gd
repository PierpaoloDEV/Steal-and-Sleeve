extends GdUnitTestSuite
## I modelli dei macchinari del retrobottega (SPEC §6.1, §12.6; guida di stile §1): ognuno ha la sua scena,
## sta nel suo ingombro e nel budget, usa solo i materiali della libreria, ha una bocca o uno scivolo dove
## dicono i dati, e le sue parti si muovono con la simulazione.

const LIBRARY := "res://assets/materials/"
const BUDGET := 4000
## Una forma di nastro (la curva dell'express, la più fitta, ne ha 586): nel capannone ce ne sono centinaia.
const BELT_BUDGET := 600
const EPS := 0.01


func _view(data: MachineData, shape := BackroomLayout.BeltShape.STRAIGHT,
		joints: Array[BackroomLayout.Joint] = []) -> Node3D:
	var view := MachineView.build(data, shape, joints)
	add_child(auto_free(view))
	return view


func _parts(view: Node3D) -> Array[Node]:
	return view.find_children("*", "MeshInstance3D", true, false)


func _box(view: Node3D) -> AABB:
	var box := AABB()
	for part: MeshInstance3D in _parts(view):
		var own := view.global_transform.affine_inverse() * part.global_transform * part.mesh.get_aabb()
		box = own if box.size == Vector3.ZERO else box.merge(own)
	return box


func test_every_machine_has_its_model_within_footprint_and_budget() -> void:
	for data: MachineData in Machines.all():
		for shape: int in (BackroomLayout.BeltShape.values() if data.belt else [0]):
			var view := _view(data, shape)
			var what := "%s (%d)" % [data.id, shape]
			var triangles := 0
			for part: MeshInstance3D in _parts(view):
				@warning_ignore("integer_division")
				triangles += part.mesh.get_faces().size() / 3
				for surface in part.mesh.get_surface_count():
					assert_str(part.mesh.surface_get_material(surface).resource_path) \
							.override_failure_message("%s: %s ha un materiale suo" % [what, part.name]).starts_with(LIBRARY)
			assert_int(triangles).override_failure_message("%s: %d triangoli" % [what, triangles]) \
					.is_between(1, BELT_BUDGET if data.belt else BUDGET)
			var box := _box(view)
			var half := Vector2(data.footprint) * Backroom.CELL / 2.0
			assert_bool(box.position.x >= -half.x - EPS and box.end.x <= half.x + EPS \
					and box.position.z >= -half.y - EPS and box.end.z <= half.y + EPS and box.position.y >= -EPS) \
					.override_failure_message("%s esce dall'ingombro: %s" % [what, box]).is_true()
			if data.belt:
				# Ci si cammina sopra, e la merce scorre appena sopra la gomma.
				assert_float(box.end.y).is_less(0.25)


## La gomma guarda in su in ogni forma e in ogni incastro: al rovescio non si vedrebbe.
func test_the_rubber_of_every_belt_faces_up() -> void:
	for data: MachineData in Machines.all():
		if not data.belt:
			continue
		for shape: int in BackroomLayout.BeltShape.values():
			var view := _view(data, shape, [BackroomLayout.Joint.MOUTH, BackroomLayout.Joint.NONE,
					BackroomLayout.Joint.MOUTH, BackroomLayout.Joint.NONE])
			var bands := 0
			for part: MeshInstance3D in _parts(view):
				for surface in part.mesh.get_surface_count():
					if not part.mesh.surface_get_material(surface) in MachineView.BANDS:
						continue
					bands += 1
					for normal: Vector3 in part.mesh.surface_get_arrays(surface)[Mesh.ARRAY_NORMAL]:
						assert_float(normal.y).override_failure_message("%s (%d)" % [data.id, shape]).is_greater(0.9)
			assert_int(bands).is_equal(3)


## Un nastro si allunga solo verso i macchinari che tocca, abbastanza da entrare nella bocca (§6.1).
func test_a_belt_reaches_into_the_machines_it_touches() -> void:
	var half := Backroom.CELL / 2.0
	for data: MachineData in Machines.all():
		if not data.belt:
			continue
		var joints: Array[BackroomLayout.Joint] = []
		joints.assign([1, 0, 0, 0])
		var into := _box(_view(data, 0, joints))
		assert_float(into.position.z).is_less(-half - 0.28)
		assert_float(into.end.z).is_equal_approx(half, EPS)
		joints.assign([0, 0, 0, 1])
		var from_left := _box(_view(data, BackroomLayout.BeltShape.FROM_LEFT, joints))
		assert_float(from_left.position.x).is_less(-half - 0.28)
		assert_float(from_left.position.z).is_greater(-half - EPS)
		joints.assign([0, 0, 2, 0])
		assert_float(_box(_view(data, 0, joints)).end.z).is_greater(half + 0.004)
		# Dritto è largo quanto la luce delle bocche, 0,75 m, e chi si immette di fianco parte dal bordo.
		assert_float(_box(_view(data)).size.x).is_less(0.75)
		joints.assign([0, 0, 0, BackroomLayout.Joint.BELT])
		assert_float(_box(_view(data, 0, joints)).position.x).is_equal_approx(-half, EPS)


func test_the_paint_is_the_color_of_the_tablet() -> void:
	for data: MachineData in Machines.all():
		var paint := load(LIBRARY + "paint_machine_%s.tres" % data.id) as StandardMaterial3D
		assert_bool(paint.albedo_color.is_equal_approx(data.color)).override_failure_message(data.id).is_true()


## Dove la merce entra c'è la tendina verde, dove esce il labbro arancione, al centro di ogni cella: è lì che
## arrivano i nastri.
func test_mouths_and_chutes_are_where_goods_go() -> void:
	for data: MachineData in Machines.all():
		if data.belt or data.ports in [MachineData.Ports.FREE, MachineData.Ports.NONE]:
			continue
		var view := _view(data)
		var arrows: Node3D = auto_free(MachineView.arrows(data))
		for arrow: Node3D in arrows.get_children():
			var wanted := "plastic_green" if arrow.name.begins_with("In") else "plastic_orange"
			assert_bool(_has_near(view, wanted, arrow.position)).override_failure_message(
					"%s: manca %s a %s" % [data.id, wanted, arrow.name]).is_true()


func _has_near(view: Node3D, material: String, at: Vector3) -> bool:
	for part: MeshInstance3D in _parts(view):
		for surface in part.mesh.get_surface_count():
			if part.mesh.surface_get_material(surface).resource_name != material:
				continue
			for point: Vector3 in part.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
				var flat := part.global_transform * point - at
				if absf(flat.y) < 0.35 and Vector2(flat.x, flat.z).length() < 0.8:
					return true
	return false


func test_every_motion_moves_a_part_of_the_model() -> void:
	for data: MachineData in Machines.all():
		if data.belt:
			continue
		var view := _view(data)
		assert_object(view).override_failure_message(data.id).is_instanceof(MachineModel)
		for motion: MachineMotion in view.find_children("*", "MachineMotion", true, false):
			assert_object(view.get_node_or_null(motion.part)).override_failure_message(
					"%s: %s non trova %s" % [data.id, motion.name, motion.part]).is_not_null()


func test_the_arm_follows_the_work_and_stops_with_it() -> void:
	var arm := _view(Machines.find(BackroomSim.ARM_ID)) as MachineModel
	var turret := arm.get_node("Model/TurretA") as Node3D
	arm.follow(1, 0.0, true, 0.0, -1)
	var back := turret.basis
	arm.follow(2, 0.0, true, 0.3, -1)
	arm.follow(3, 0.0, true, 0.6, -1)
	arm.follow(4, 0.0, true, 0.6, -1)
	var front := turret.basis
	assert_bool(front.is_equal_approx(back)).is_false()
	assert_vector(front * Vector3.FORWARD).is_equal_approx(Vector3.FORWARD, Vector3.ONE * 0.01)
	# In pausa il tick non cambia: resta com'è.
	arm.follow(4, 0.0, true, 0.6, -1)
	assert_bool(turret.basis.is_equal_approx(front)).is_true()


func test_every_arm_tier_has_its_own_silhouette() -> void:
	var arm := _view(Machines.find(BackroomSim.ARM_ID)) as MachineModel
	var seen := []
	for tier in Balance.shared().arm_rates.size():
		arm.show_tier(tier)
		seen.append(["TurretA", "TurretB", "TurretC"].filter(func(part: String) -> bool:
			return (arm.get_node("Model/" + part) as Node3D).visible).size())
		assert_str((arm.get_node("TierFront") as Label3D).text).is_equal("Mk%d" % (tier + 1))
	assert_array(seen).is_equal([1, 2, 3])


func test_the_sorter_lights_as_many_stars_as_its_threshold() -> void:
	var sorter := _view(Machines.find(BackroomSim.RARITY_SORTER_ID)) as MachineModel
	for rarity: int in CardSetData.Rarity.values():
		sorter.show_threshold(rarity)
		assert_int(sorter.stars.filter(func(star: NodePath) -> bool:
			return (sorter.get_node(star) as Node3D).visible).size()).is_equal(rarity + 1)


func test_the_pointers_show_where_goods_go() -> void:
	var layout := BackroomLayout.new()
	var works := MachineWorks.new(layout)
	var splitter := layout.add("splitter", Vector2i(0, 5), 0)
	assert_int(works.side(splitter)).is_equal(-1)
	layout.add("belt", Vector2i(1, 5), 1)
	assert_int(works.side(splitter)).is_equal(1)
	var sorter := layout.add("programmable_sorter", Vector2i(4, 5), 0)
	var goods := Goods.of_card(Card.new(CardSets.base_set(), 0))
	for exit in SorterRules.BOXES:
		goods.tray = exit
		sorter.goods.assign([goods])
		assert_int(works.side(sorter)).is_equal(SorterRules.EXIT_SIDES[exit])
	var model := _view(splitter.data()) as MachineModel
	for tick in 20:
		model.follow(tick, 0.0, true, -1.0, 1)
	assert_vector((model.get_node("Model/Pointer") as Node3D).basis * Vector3.FORWARD) \
			.is_equal_approx(Vector3.RIGHT, Vector3.ONE * 0.02)


func test_a_machine_that_swallows_goods_moves_while_they_arrive() -> void:
	var layout := BackroomLayout.new()
	var works := MachineWorks.new(layout)
	var belt := layout.add("belt", Vector2i(0, 4), 0)
	var collector := layout.add("collector", Vector2i(0, 5), 0)
	assert_bool(works.is_busy(collector)).is_false()
	var goods := Goods.of_card(Card.new(CardSets.base_set(), 0))
	goods.progress = BackroomSim.CELL_STEPS
	belt.goods.append(goods)
	assert_bool(works.is_busy(collector)).is_true()
