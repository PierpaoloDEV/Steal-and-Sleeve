extends GdUnitTestSuite
## Le scene visive (SPEC §12.6): ognuna ha i suoi segnaposto `Marker3D` col nome fisso che
## il codice cerca, ciascuno spiegato nella sua descrizione, e sta nel suo ingombro. Chi
## rifà un oggetto in Blender cambia solo la scena: se questi test passano, il gioco non se
## ne accorge.

const DOOR := "res://scenes/city/visual/shop_door.tscn"
const COUNTER := "res://scenes/city/visual/counter.tscn"
const SHELF := "res://scenes/city/visual/shelf.tscn"
const SHELF_LONG := "res://scenes/city/visual/shelf_long.tscn"
const GAME_TABLE := "res://scenes/city/visual/game_table.tscn"
const PASSERBY := "res://scenes/npc/visual/passerby_model.tscn"
const TABLE_PLAYER := "res://scenes/npc/visual/table_player.tscn"
const PACK := "res://scenes/city/visual/pack.tscn"
const MIRROR := "res://scenes/city/anti_theft_mirror.tscn"
const HOUSES := "res://scenes/city/visual/palazzine_kit.tscn"
const SCENERY := "res://scenes/city/visual/city_scenery.tscn"
const CLERK := "res://scenes/npc/visual/clerk_model.tscn"
const GUARD := "res://scenes/npc/visual/guard_model.tscn"
const CAMERA := "res://scenes/city/visual/security_camera.tscn"
const CHUTE := "res://scenes/home/visual/chute.tscn"
const SIGN := "res://scenes/home/visual/sign.tscn"
const BUILDING := "res://scenes/home/visual/your_shop_building.tscn"
const WORKBENCH := "res://scenes/home/visual/workbench.tscn"
const PICKUP := "res://scenes/home/visual/pickup.tscn"
const STUDIO := "res://scenes/ui/visual/creature_studio.tscn"
const BOX := "res://scenes/city/visual/box.tscn"
const VACUUM := "res://scenes/player/visual/vacuum.tscn"
const KEY := "res://scenes/city/visual/key.tscn"
const CABINET := "res://scenes/city/visual/cabinet.tscn"
const SHOP_LEVELS: Array[String] = [
	"res://data/shops/shop_level_1.tres", "res://data/shops/shop_level_2.tres",
	"res://data/shops/shop_level_3.tres", "res://data/shops/shop_level_4.tres",
	"res://data/shops/shop_level_5.tres", "res://data/shops/shop_level_6.tres",
	"res://data/shops/fair.tres",
]
const OLD_EDITIONS := "res://scenes/city/visual/old_editions_sign.tscn"
## I nodi col nome fisso di ogni stanza del retrobottega (`backroom_l<n>.tscn`).
const BACKROOM_NAMED: Array[String] = ["Floor", "LeftWall", "RightWall", "BackWall",
		"BackWall/Garage", "BackWall/Garage/GarageSpot", "BackWall/Garage/GarageMin",
		"BackWall/Garage/GarageMax", "BackWall/Garage/GarageSpot/Twin0",
		"BackWall/Garage/GarageSpot/Twin1", "InteriorMin", "InteriorMax"]

## I nodi di ogni obiettivo finale, cancello e fondale: uguali in tutti i temi (§3.1).
const GOAL_NAMED: Array[String] = ["Villa", "SaleSign/Words", "Driveway", "Garden/PoolMin",
			"Garden/PoolMax", "Party/EntrySpot", "Party/Cutout0", "Party/Cutout9", "Party/VehicleSpot",
			"Party/ViewSpot", "Party/LookSpot", "Party/AboveSpot", "Party/Firework0", "Party/Firework7",
			"Party/Confetti0", "Party/Confetti3"]
const GATE_NAMED: Array[String] = ["LeafLeft", "LeafRight", "Thermometer/Fill",
			"Thermometer/Percent", "Thermometer/PopSpot", "AgentSpot", "EveningSign"]
const SCENERY_NAMED: Array[String] = ["Hill/Villa", "Edges/Gate", "Edges/HomeWest", "Edges/HomeSouth",
		"StatueSidewalk", "StatueMonument"]
## I segnaposto (e i nodi col nome fisso) che il codice cerca in ogni scena.
const NAMED := {
	DOOR: ["Panel", "Panel/ClosedSign", "Panel/ClosedSign/Words"],
	COUNTER: ["ClerkSpot"],
	SHELF: ["PackSpot0", "PackSpot1", "PackSpot2", "PackSpot3", "PackSpot4", "PackSpot5",
			"PackSpot6", "PackSpot7"],
	SHELF_LONG: ["PackSpot0", "PackSpot7", "PackSpot8", "PackSpot15", "PackSpot16", "PackSpot23"],
	GAME_TABLE: ["Seat0", "Seat1", "Seat2", "Seat3"],
	PASSERBY: ["Model", "AnimationTree", "Head", "Model/armature/Skeleton3D/Hips/PocketR",
			"Model/armature/Skeleton3D/Hips/PocketL"],
	TABLE_PLAYER: ["Model", "AnimationTree", "Head", "HandL", "HandR", "FootL", "FootR", "Pocket",
			"Model/armature/Skeleton3D/PhotoPose"],
	PACK: ["Mesh"],
	MIRROR: ["Glass"],
	HOUSES: ["Model"],
	SCENERY: SCENERY_NAMED,
	"res://scenes/city/visual/city_scenery_sea.tscn": SCENERY_NAMED,
	"res://scenes/city/visual/city_scenery_mountain.tscn": SCENERY_NAMED,
	"res://scenes/city/visual/city_scenery_tropical.tscn": SCENERY_NAMED,
	"res://scenes/city/visual/statue.tscn": ["Mesh"],
	"res://scenes/city/visual/statue_plinth.tscn": ["StatueSpot"],
	"res://scenes/city/visual/statue_monument.tscn": ["Pedestal/Mesh", "Pedestal/Body/Shape",
			"Pedestal/Words", "Pedestal/WordsBack", "Pedestal/StatueSpot"],
	CLERK: ["Model", "AnimationTree", "Head", "Head/Eyes", "Hand", "MarkSpot", "BubbleSpot"],
	GUARD: ["Model", "AnimationTree", "Head", "Head/Eyes", "Hand", "MarkSpot", "BubbleSpot"],
	CAMERA: ["Head", "Head/Case/Light", "Sight"],
	CHUTE: [],
	SIGN: ["Inside", "Outside"],
	BUILDING: ["ChuteSpot", "SignSpot", "HomeSpot", "InteriorMin", "InteriorMax",
			"WorkbenchSpot", "LecternSpot", "BackroomSpot", "DisplaySpot0", "DisplaySpot11",
			"SealedSpot", "ClerkSpot", "CounterFront", "NamePlateSpot", "DoorInside", "DoorOutside",
			"DecorSpot", "AuctionSpot0", "AuctionSpot1", "AuctionSpot2", "AuctionCardSpot",
			"AuctionViewSpot", "AuctionLookSpot", "TrophySpot", "StatueSpot",
			"AchievementsSpot"],
	OLD_EDITIONS: ["Words"],
	BOX: ["Mesh"],
	KEY: ["Mesh"],
	VACUUM: ["Mouth", "Nozzle", "WideNozzle"],
	CABINET: ["Door", "Door/Lock", "BoxSpot0", "BoxSpot1", "BoxSpot2", "BoxSpot3"],
	"res://scenes/city/visual/key_spot_register.tscn": ["KeySpot"],
	"res://scenes/city/visual/key_spot_jacket.tscn": ["KeySpot"],
	"res://scenes/city/visual/key_spot_vase.tscn": ["KeySpot"],
	"res://scenes/city/visual/key_spot_drawer.tscn": ["KeySpot"],
	"res://scenes/city/visual/key_spot_doormat.tscn": ["KeySpot"],
	PICKUP: ["Bed", "Bed/Cargo", "Cab", "StatusSpot"],
	WORKBENCH: ["Table", "Tray", "CrateSpot", "TraySpot", "ViewSpot", "LookSpot", "StandSpot"],
	STUDIO: ["Parts", "Creature", "Camera", "WorldEnvironment"],
	"res://scenes/home/visual/display_case.tscn": ["Stand", "Cards", "CardSpot0", "CardSpot19",
			"BrowseSpot"],
	"res://scenes/home/visual/covered_display.tscn": ["Stand", "Words"],
	"res://scenes/home/visual/sealed_shelf.tscn": ["Stand", "PackSpot0", "PackSpot19", "BoxSpot0",
			"BoxSpot3", "BrowseSpot"],
	"res://scenes/home/visual/your_shop_decor.tscn": ["NeonSign", "Luxury", "Boutique"],
	"res://scenes/home/visual/name_plate.tscn": ["Words"],
	"res://scenes/home/visual/pin_board.tscn": ["Board", "NoteSpot", "Box", "Box/BoxSpot",
			"PhotoSpot0", "PhotoSpot1", "PhotoSpot2", "PhotoSpot3", "PhotoSpot4", "PhotoSpot5",
			"PhotoSpot6", "PhotoSpot7", "PhotoSpot8", "PhotoSpot9", "PhotoSpot10", "PhotoSpot11"],
	"res://scenes/home/visual/polaroid.tscn": ["Paper", "Photo", "Caption", "Pin"],
	"res://scenes/player/visual/player_model.tscn": ["Model", "AnimationTree", "Head"],
	"res://scenes/home/visual/auction_stand.tscn": ["Card"],
	"res://scenes/city/visual/grenade.tscn": ["Body"],
	"res://scenes/city/visual/shutter.tscn": ["Roll", "Slats/Slat0", "Slats/Slat10"],
	"res://scenes/city/visual/vortex_tornado.tscn": ["Outer", "Inner"],
	"res://scenes/city/visual/vortex_drain.tscn": ["Whirl"],
	"res://scenes/city/visual/vortex_black_hole.tscn": ["Void", "Ring"],
	"res://scenes/npc/visual/hooded_model.tscn": ["Model", "AnimationTree", "Head", "Bid",
			"Model/armature/Skeleton3D/Hood/Rim0", "Model/armature/Skeleton3D/Hood/Rim1",
			"Model/armature/Skeleton3D/Hood/Rim2"],
	"res://scenes/npc/visual/thief_model.tscn": ["Model", "AnimationTree", "Head", "Hand"],
	"res://scenes/npc/visual/courier_bike.tscn": ["Rider", "Cargo", "Crank", "Crank/FootL",
			"Crank/FootR", "GripL", "GripR", "WheelFront", "WheelBack"],
	"res://scenes/npc/visual/courier_scooter.tscn": ["Rider", "Cargo", "FootL", "FootR", "GripL",
			"GripR", "WheelFront", "WheelBack"],
	"res://scenes/npc/visual/drone.tscn": ["Cargo", "Rotor0", "Rotor3"],
	"res://scenes/npc/visual/cargo_drone.tscn": ["Cargo", "Rotor0", "Rotor5"],
	"res://scenes/city/visual/villa_hill.tscn": GOAL_NAMED,
	"res://scenes/city/visual/yacht_goal.tscn": GOAL_NAMED,
	"res://scenes/city/visual/castle_goal.tscn": GOAL_NAMED,
	"res://scenes/city/visual/island_goal.tscn": GOAL_NAMED,
	"res://scenes/city/visual/villa_gate.tscn": GATE_NAMED,
	"res://scenes/city/visual/gate_sea.tscn": GATE_NAMED,
	"res://scenes/city/visual/gate_mountain.tscn": GATE_NAMED,
	"res://scenes/city/visual/gate_tropical.tscn": GATE_NAMED,
	"res://scenes/city/visual/cutout_base.tscn": ["FigureSpot", "Name"],
	"res://scenes/npc/visual/agent_model.tscn": ["Model", "AnimationTree", "Head", "Bubble"],
	"res://scenes/home/visual/trophy_shelf.tscn": ["TrophySpot0", "TrophySpot2", "FrameSpot0", "FrameSpot2"],
	"res://scenes/home/visual/achievements_board.tscn": ["Board", "ViewSpot", "Title", "Count", "Row0",
			"Row1", "Row2", "Row3", "Row4"],
	"res://scenes/home/visual/trophy_villa.tscn": ["Words"],
	"res://scenes/home/visual/trophy_yacht.tscn": ["Words"],
	"res://scenes/home/visual/trophy_castle.tscn": ["Words"],
	"res://scenes/home/visual/trophy_island.tscn": ["Words"],
	"res://scenes/home/visual/deed_frame.tscn": ["Words"],
	"res://scenes/city/visual/street_grate.tscn": ["Body/Shape", "Words"],
	"res://scenes/city/visual/casino.tscn": ["Alley/Lit", "Door/Hatch", "Door/Eyes", "Door/Shape", "Bubble",
			"Room/RouletteSpot", "Room/BlackjackSpot", "Room/Bouncer/Model"],
	"res://scenes/city/visual/roulette_table.tscn": ["Body/Shape", "Wheel/Numbers", "Ball", "CardSpot", "Result"],
	"res://scenes/city/visual/blackjack_table.tscn": ["Body/Shape", "CardSpot", "Rules"],
	"res://scenes/city/visual/comics_street.tscn": ["Roadworks/Grate", "Passage", "Sign", "Beyond"],
	"res://scenes/city/visual/gallery_street.tscn": ["Roadworks/Grate", "Passage", "Sign", "Beyond",
			"Beyond/FairPoster"],
	"res://scenes/city/visual/comics_front.tscn": ["Wide", "Wide/Awning", "Sign/Words"],
	"res://scenes/city/visual/gallery_front.tscn": ["Wide", "Wide/Awning", "Sign/Words"],
	"res://scenes/city/visual/opening_ribbon.tscn": ["Left", "Right", "Bow", "Balloons"],
	"res://scenes/npc/visual/customer_model.tscn": ["Model", "AnimationTree", "Head", "Hand",
			"Model/armature/Skeleton3D/Looks/Cap", "Model/armature/Skeleton3D/Looks/Beanie",
			"Model/armature/Skeleton3D/Looks/TopHat", "Model/armature/Skeleton3D/Looks/Shades",
			"Model/armature/Skeleton3D/Carry/Bag", "MarkSpot", "BubbleSpot"],
}
const SHOP_NAMED := {
	"interior_scene": ["Floor", "Lamp"],
	"facade_scene": ["Door", "DoorInside", "Sidewalk", "DoorSign"],
	"front_scene": ["Words", "Model/Trim", "Model/Sign0", "Model/Sign2", "Model/Awning0", "Model/Awning2",
			"Model/Decor0", "Model/Decor2"],
}
const EPS := 0.01


func _instance(path: String) -> Node3D:
	return auto_free((load(path) as PackedScene).instantiate())


## L'ingombro di tutte le mesh della scena, nello spazio della sua radice.
func _aabb(root: Node3D) -> AABB:
	var boxes: Array[AABB] = []
	_collect(root, Transform3D.IDENTITY, boxes)
	var total := boxes[0]
	for box in boxes:
		total = total.merge(box)
	return total


func _collect(node: Node, to_root: Transform3D, boxes: Array[AABB]) -> void:
	for child in node.get_children():
		var t := to_root
		if child is Node3D:
			t = to_root * (child as Node3D).transform
		if child is MeshInstance3D and (child as MeshInstance3D).mesh != null:
			boxes.append(t * (child as MeshInstance3D).get_aabb())
		_collect(child, t, boxes)


## Dove sta il nodo `path`, nello spazio della radice (la scena non è nell'albero).
func _point(root: Node3D, path: String) -> Vector3:
	var t := Transform3D.IDENTITY
	var at: Node = root.get_node(path)
	while at != root:
		if at is Node3D:
			t = (at as Node3D).transform * t
		at = at.get_parent()
	return t.origin


func _assert_size(actual: Vector3, expected: Vector3) -> void:
	assert_vector(actual).is_equal_approx(expected, Vector3.ONE * EPS)


func test_every_visual_scene_has_its_named_nodes_and_explains_its_markers() -> void:
	var scenes := NAMED.duplicate()
	for path in SHOP_LEVELS:
		var data: ShopData = load(path)
		scenes[data.interior_scene] = SHOP_NAMED["interior_scene"]
		scenes[data.facade_scene] = SHOP_NAMED["facade_scene"]
		if data.front_scene != "":
			scenes[data.front_scene] = SHOP_NAMED["front_scene"]
	for level in Backroom.SCENE_LEVELS:
		scenes[Backroom.SCENE % level] = BACKROOM_NAMED
	for scene: String in scenes:
		var root := _instance(scene)
		for node_path: String in scenes[scene]:
			assert_object(root.get_node_or_null(node_path)) \
					.override_failure_message("%s: manca %s" % [scene, node_path]).is_not_null()
		for marker in root.find_children("*", "Marker3D", true, false):
			assert_str(marker.editor_description) \
					.override_failure_message("%s: %s senza spiegazione" % [scene, marker.name]) \
					.is_not_empty()


func test_shop_rooms_are_as_big_as_their_data() -> void:
	for path in SHOP_LEVELS:
		var data: ShopData = load(path)
		var half := data.size / 2.0
		var t := Shop.WALL_THICKNESS
		var interior := _instance(data.interior_scene)
		var floor_box := _aabb(interior.get_node("Floor") as Node3D)
		assert_float(floor_box.size.x).is_equal_approx(data.size.x, EPS)
		assert_float(floor_box.size.z).is_equal_approx(data.size.y, EPS)
		var walls := _aabb(interior)
		assert_float(walls.size.x).is_equal_approx(data.size.x + 2.0 * t, EPS)
		assert_float(walls.position.z).is_equal_approx(-half.y - t, EPS)
		# La facciata sta a filo del lotto: il suo lato strada è a metà profondità più il muro.
		var facade := _instance(data.facade_scene)
		var front := _aabb(facade)
		assert_float(front.end.z).is_equal_approx(half.y + t, 0.05)
		assert_float(front.size.x).is_equal_approx(data.size.x + 2.0 * t, EPS)
		var inside := _point(facade, "DoorInside")
		var outside := _point(facade, "Sidewalk")
		assert_float(absf(inside.x)).is_less(half.x)
		assert_float(inside.z).is_between(0.0, half.y)
		assert_float(outside.z).is_greater(half.y + t)
		assert_float(_point(facade, "DoorSign").y).is_between(1.0, 2.0)


func test_door_hinges_at_its_origin() -> void:
	var door := _instance(DOOR)
	var box := _aabb(door)
	assert_float(box.position.y).is_equal_approx(0.0, EPS)
	assert_float(box.end.x).is_equal_approx(0.0, EPS)
	assert_float(box.size.x).is_between(1.0, 1.4)


## La saracinesca è disegnata chiusa: copre tutta la porta (§3.8 B).
func test_shutter_covers_the_door() -> void:
	var slats := _instance("res://scenes/city/visual/shutter.tscn").get_node("Slats") as Node3D
	var box := _aabb(slats)
	assert_int(slats.get_child_count()).is_equal(roundi(Shutter.HEIGHT / Shutter.SLAT))
	assert_float(box.position.y).is_equal_approx(0.0, EPS)
	assert_float(box.end.y).is_equal_approx(Shutter.HEIGHT, EPS)
	assert_float(box.size.x).is_greater_equal(Shop.DOOR_WIDTH)


func test_counter_fits_its_footprint() -> void:
	var counter := _instance(COUNTER)
	var box := _aabb(counter)
	assert_float(box.size.x).is_equal_approx(Shop.COUNTER_SIZE.x, EPS)
	assert_float(box.size.z).is_equal_approx(Shop.COUNTER_SIZE.z, EPS)
	assert_float(box.position.y).is_equal_approx(0.0, EPS)
	assert_float(box.size.y).is_between(Shop.COUNTER_SIZE.y, Shop.COUNTER_SIZE.y + 0.4)
	var shape := (counter.get_node("Shape") as CollisionShape3D).shape as BoxShape3D
	_assert_size(shape.size, Shop.COUNTER_SIZE)
	# Il commesso sta a terra dietro il bancone, dal lato della vetrina (+Z).
	var post := _point(counter, "ClerkSpot")
	assert_float(post.y).is_equal_approx(0.0, EPS)
	assert_float(post.z).is_greater(Shop.COUNTER_SIZE.z / 2.0)


func test_shelf_and_packs_fit_their_footprint() -> void:
	var shelf := _instance(SHELF)
	var box := _aabb(shelf)
	assert_float(box.size.x).is_equal_approx(1.2, EPS)
	assert_float(box.size.z).is_equal_approx(Shop.SHELF_DEPTH, EPS)
	assert_float(box.position.y).is_equal_approx(0.0, EPS)
	for i in ShopData.PACKS_PER_SHELF:
		var spot := _point(shelf, "PackSpot%d" % i)
		# Ogni posto è sul fronte, dentro lo scaffale, e la bustina ci sta sotto il ripiano sopra.
		assert_float(absf(spot.x) + Shop.PACK_SIZE.x / 2.0).is_less(box.size.x / 2.0)
		assert_float(spot.z).is_between(0.0, Shop.SHELF_DEPTH / 2.0)
		assert_float(spot.y + Shop.PACK_SIZE.y).is_less(box.end.y)
	var pack := _instance(PACK)
	var pack_box := _aabb(pack)
	_assert_size(pack_box.size, Shop.PACK_SIZE)
	assert_float(pack_box.position.y).is_equal_approx(0.0, EPS)


## Lo scaffale lungo prende il posto di tre scaffali affiancati, otto bustine per campata.
func test_long_shelf_takes_three_shelves() -> void:
	var box := _aabb(_instance(SHELF_LONG))
	assert_float(box.size.x).is_equal_approx(2.0 * Shop.SHELF_STEP + 1.2, EPS)
	assert_float(box.size.z).is_equal_approx(Shop.SHELF_DEPTH, EPS)
	assert_float(box.size.y).is_equal_approx(_aabb(_instance(SHELF)).size.y, EPS)


## Le bustine poggiano sui ripiani del modello, col bordo in alto contro lo schienale, e non entrano in
## niente: ripiani, fianchi, schienale, fascia.
func test_packs_rest_on_the_model_shelves() -> void:
	for path: String in {SHELF: 1, SHELF_LONG: ShelfUnit.LONG_BAYS}:
		var shelf := _instance(path)
		var faces := PackedVector3Array()
		_collect_faces(shelf, Transform3D.IDENTITY, faces)
		var spots := shelf.find_children("PackSpot*", "Marker3D")
		assert_int(spots.size() % ShopData.PACKS_PER_SHELF).is_equal(0)
		for marker: Marker3D in spots:
			var pack := AABB(Vector3(-Shop.PACK_SIZE.x / 2.0, 0.0, -Shop.PACK_SIZE.z / 2.0), Shop.PACK_SIZE)
			# Il bordo dietro, in basso e in alto.
			var at := marker.transform * Vector3(0, 0, -Shop.PACK_SIZE.z / 2.0)
			var top := marker.transform * Vector3(0, Shop.PACK_SIZE.y, -Shop.PACK_SIZE.z / 2.0)
			var from_pack := marker.transform.affine_inverse()
			var panel := -INF
			var ground := -INF
			var inside := 0
			for i in range(0, faces.size(), 3):
				var hit: Variant = Geometry3D.segment_intersects_triangle(at + Vector3.UP * 0.05,
						at + Vector3.DOWN * 0.05, faces[i], faces[i + 1], faces[i + 2])
				if hit != null:
					ground = maxf(ground, hit.y)
				hit = Geometry3D.segment_intersects_triangle(top + Vector3.BACK * 0.01,
						top + Vector3.FORWARD * 0.05, faces[i], faces[i + 1], faces[i + 2])
				if hit != null:
					panel = maxf(panel, hit.z)
				if _touches(pack.grow(-0.001), from_pack * faces.slice(i, i + 3)):
					inside += 1
			assert_float(ground).override_failure_message("%s %s non poggia: %s" % [path, marker.name, ground]) \
					.is_equal_approx(at.y, 0.002)
			assert_float(panel).override_failure_message("%s %s non tocca lo schienale" % [path, marker.name]) \
					.is_equal_approx(top.z, 0.002)
			assert_int(inside).override_failure_message("%s %s entra nel modello" % [path, marker.name]).is_equal(0)


## Se il triangolo `face` entra in `box`.
func _touches(box: AABB, face: PackedVector3Array) -> bool:
	if not AABB(face[0], Vector3.ZERO).expand(face[1]).expand(face[2]).intersects(box):
		return false
	for plane: Plane in [Plane(Vector3.RIGHT, box.end.x), Plane(Vector3.LEFT, -box.position.x),
			Plane(Vector3.UP, box.end.y), Plane(Vector3.DOWN, -box.position.y),
			Plane(Vector3.BACK, box.end.z), Plane(Vector3.FORWARD, -box.position.z)]:
		face = Geometry3D.clip_polygon(face, plane)
		if face.is_empty():
			return false
	return true


func _collect_faces(node: Node, to_root: Transform3D, faces: PackedVector3Array) -> void:
	for child in node.get_children():
		var t := to_root * (child as Node3D).transform if child is Node3D else to_root
		if child is MeshInstance3D and (child as MeshInstance3D).mesh != null:
			faces.append_array(t * (child as MeshInstance3D).mesh.get_faces())
		_collect_faces(child, t, faces)


## Il tavolo coi quattro posti, ognuno voltato verso il suo avversario, sta nell'ingombro che la griglia dei
## percorsi tiene libero; chi gioca sta seduto, più basso di chi è in piedi.
func test_game_table_and_its_players_fit_their_footprint() -> void:
	var table := _instance(GAME_TABLE)
	var half := GameTable.FOOTPRINT / 2.0
	for i in ShopData.PLAYERS_PER_TABLE:
		var seat := table.get_node("Seat%d" % i) as Marker3D
		var rival := table.get_node("Seat%d" % (i ^ 1)) as Marker3D
		assert_vector(-seat.basis.z).is_equal_approx(seat.position.direction_to(rival.position), Vector3.ONE * EPS)
		assert_float(absf(seat.position.x) + GameTable.BODY_RADIUS).is_less(half.x)
		assert_float(absf(seat.position.z) + GameTable.BODY_RADIUS).is_less(half.y)
	var box := _aabb(table)
	assert_float(box.end.x).is_less(half.x)
	assert_float(box.end.z).is_less(half.y)
	var player := _instance(TABLE_PLAYER)
	var clerk := _instance(CLERK)
	assert_float(_point(player, "Head").y).is_less(_point(clerk, "Head").y)
	# La tasca è dietro, abbastanza in fuori da mirare la bustina e non il corpo.
	assert_float(_point(player, "Pocket").z).is_greater(0.2)


func test_mirror_glass_is_its_own() -> void:
	var glass := _instance(MIRROR).get_node("Glass") as MeshInstance3D
	var material := glass.material_override as ShaderMaterial
	assert_object(material).is_not_null()
	# Ogni specchio mostra la sua camera: il materiale non è condiviso tra le istanze.
	assert_bool(material.resource_local_to_scene).is_true()
	assert_float(_aabb(_instance(MIRROR)).size.x).is_between(0.5, 0.8)


func test_clerk_model_stands_in_its_envelope() -> void:
	var clerk := _instance(CLERK)
	var box := _aabb(clerk)
	assert_float(box.position.y).is_equal_approx(0.0, EPS)
	assert_float(box.size.y).is_between(1.7, 1.95)
	# Il corpo a fagiolo è largo ~0,6 m, con le braccia lungo i fianchi ~0,85 (guida di stile §2).
	assert_float(box.size.x).is_less(0.95)
	assert_float(box.size.z).is_less(0.8)
	# Gli occhi sono dove guarda il cono visivo; icona e battuta stanno sopra la testa.
	assert_float(_point(clerk, "Head/Eyes").y).is_equal_approx(Clerk.EYES_HEIGHT, EPS)
	assert_float(_point(clerk, "MarkSpot").y).is_greater(box.end.y)
	assert_float(_point(clerk, "BubbleSpot").y).is_greater(_point(clerk, "MarkSpot").y)
	# La mano è davanti al corpo (-Z), all'altezza del bancone.
	var hand := _point(clerk, "Hand")
	assert_float(hand.z).is_less(0.0)
	assert_float(hand.y).is_between(0.9, 1.3)


## Il controllore è più alto del commesso, ma guarda dalla stessa altezza; la telecamera misura la
## vista a quell'altezza, così gli scaffali la fermano.
func test_guard_and_camera_look_from_eye_height() -> void:
	var guard := _instance(GUARD)
	assert_float(_aabb(guard).size.y).is_greater(_aabb(_instance(CLERK)).size.y)
	assert_float(_point(guard, "Head/Eyes").y).is_equal_approx(Clerk.EYES_HEIGHT, EPS)
	var camera := _instance(CAMERA)
	assert_float(_point(camera, "Sight").y).is_equal_approx(Clerk.EYES_HEIGHT, EPS)
	assert_float(_aabb(camera).position.y).is_greater(2.2)


func test_clerk_model_has_the_shared_skeleton_and_animations() -> void:
	var clerk := _instance(CLERK)
	var skeleton := clerk.find_child("Skeleton3D", true, false) as Skeleton3D
	assert_object(skeleton).is_not_null()
	# Lo scheletro condiviso di blender/README.md.
	for bone in ["root", "hips", "spine", "head", "upper_arm_l", "forearm_l", "hand_l",
			"upper_arm_r", "forearm_r", "hand_r", "thigh_l", "shin_l", "foot_l",
			"thigh_r", "shin_r", "foot_r"]:
		assert_int(skeleton.find_bone(bone)).override_failure_message("manca l'osso " + bone) \
				.is_greater_equal(0)
	var player := clerk.find_child("AnimationPlayer", true, false) as AnimationPlayer
	for name in CharacterModel.MOTIONS:
		assert_bool(player.has_animation(name)).override_failure_message("manca " + name).is_true()
		assert_int(player.get_animation(name).loop_mode) \
				.override_failure_message(name + " non va in loop").is_equal(Animation.LOOP_LINEAR)
	for name in [CharacterModel.SURPRISE, CharacterModel.SHOUT]:
		assert_bool(player.has_animation(name)).override_failure_message("manca " + name).is_true()
	# Il telefono è in mano destra e la testa la gira il codice sopra l'animazione.
	assert_object(skeleton.find_child("Phone", true, false)).is_not_null()
	assert_object((skeleton.find_child("HeadTurn", false, false) as HeadTurn).head) \
			.is_same(clerk.get_node("Head"))


func test_clerk_face_is_the_shared_skin_shader() -> void:
	var clerk := _instance(CLERK)
	var faces := CharacterModel._with_material(clerk, "skin")
	assert_int(faces.size()).is_equal(ClerkModel.BODIES)
	var face := faces[0] as MeshInstance3D
	# Il materiale è quello della libreria: le espressioni sono parametri d'istanza.
	var found := false
	for surface in face.mesh.get_surface_count():
		if face.mesh.surface_get_material(surface) == load("res://assets/materials/skin.tres"):
			found = true
	assert_bool(found).is_true()


## Le dodici persone: una corporatura e una faccia sola accese, dentro il budget (guida di stile §1).
func test_every_clerk_is_one_person_within_the_budget() -> void:
	var clerk := _instance(CLERK) as ClerkModel
	for person in ClerkModel.LOOKS.size():
		clerk.set_person(person)
		var shown := clerk.find_children("Body*", "MeshInstance3D", true, false) \
				+ clerk.find_children("Look*", "MeshInstance3D", true, false)
		shown = shown.filter(func(part: MeshInstance3D) -> bool: return part.visible)
		assert_int(shown.size()).is_equal(2)
		assert_int(_triangles(clerk)).override_failure_message("persona %d" % person).is_less_equal(12000)


func test_people_in_uniform_look_from_eye_height_within_the_budget() -> void:
	for path in [GUARD, "res://scenes/npc/visual/agent_model.tscn",
			"res://scenes/npc/visual/courier_model.tscn", "res://scenes/npc/visual/your_clerk_model.tscn"]:
		var person := _instance(path)
		assert_float(_point(person, "Head/Eyes").y).is_equal_approx(Clerk.EYES_HEIGHT, EPS)
		assert_int(_triangles(person)).override_failure_message(path).is_less_equal(12000)
		var skeleton := person.find_child("Skeleton3D", true, false) as Skeleton3D
		assert_int(skeleton.get_bone_count()).is_equal(16)
		assert_object((skeleton.get_node("HeadTurn") as HeadTurn).head).is_same(person.get_node("Head"))
		var player := person.find_child("AnimationPlayer", true, false) as AnimationPlayer
		for motion in CharacterModel.MOTIONS:
			assert_int(player.get_animation(motion).loop_mode).is_equal(Animation.LOOP_LINEAR)


## Le dodici persone, il Riccone e l'Influencer: un corpo solo, dentro il budget da vicino e coi circa
## 3.000 triangoli della folla da lontano.
func test_every_customer_is_one_person_within_the_budget() -> void:
	var faces := {}
	for look in ["", "Cap", "Beanie", "TopHat", "Shades"]:
		var customer := _instance("res://scenes/npc/visual/customer_model.tscn") as CustomerModel
		add_child(customer)
		if look != "":
			(customer.get_node("Model/armature/Skeleton3D/Looks/" + look) as Node3D).visible = true
		(customer.get_node("Model/armature/Skeleton3D/Carry/Bag") as Node3D).visible = true
		for person in CustomerModel.PEOPLE.size():
			customer.set_person(person)
			var near := 0
			var far := 0
			var bodies := 0
			for part: MeshInstance3D in customer.find_children("*", "MeshInstance3D", true, false):
				if not part.is_visible_in_tree():
					continue
				var count := _mesh_triangles(part.mesh)
				if part.visibility_range_begin == 0.0:
					near += count
					bodies += 1 if part.skin != null else 0
				# Borsa e telefono non sono della folla.
				if part.visibility_range_end == 0.0 and part.name not in ["Bag", "Phone"]:
					far += count
			var what := "persona %d, %s" % [person, look]
			assert_int(bodies).override_failure_message(what).is_equal(1)
			assert_int(near).override_failure_message(what).is_less_equal(12000)
			assert_int(far).override_failure_message(what).is_between(1000, 3100)
			assert_float(customer.stature()).is_between(0.85, 1.15)
			faces[[CustomerModel.PEOPLE[person][0], CustomerModel.PEOPLE[person][2]]] = true
	assert_int(faces.size()).is_equal(CustomerModel.PEOPLE.size())
	for person in CustomerModel.SEATED:
		assert_int(CustomerModel.PEOPLE[person][0]).is_not_equal(3)


## La Banda è più bassa di tutti; Capobanda, incappucciati e giocatore hanno scheletro e animazioni comuni.
func test_thieves_hooded_and_player_share_the_skeleton_within_the_budget() -> void:
	var clerk_head := _point(_instance(CLERK), "Head").y
	for path in ["res://scenes/npc/visual/thief_model.tscn", "res://scenes/npc/visual/hooded_model.tscn",
			"res://scenes/player/visual/player_model.tscn", "res://scenes/npc/visual/customer_model.tscn"]:
		var person := _instance(path) as CharacterModel
		var skeleton := person.find_child("Skeleton3D", true, false) as Skeleton3D
		assert_int(skeleton.get_bone_count()).is_equal(16)
		assert_float(skeleton.get_bone_global_rest(skeleton.find_bone("head")).origin.y) \
				.is_equal_approx(_point(person, "Head").y, EPS)
		var player := person.find_child("AnimationPlayer", true, false) as AnimationPlayer
		for motion in CharacterModel.MOTIONS:
			assert_int(player.get_animation(motion).loop_mode).is_equal(Animation.LOOP_LINEAR)
		assert_int(CharacterModel._with_material(person, "skin").size()).is_greater(0)
		if person is CustomerModel:
			continue
		var thief := person as ThiefModel
		for i in 4 if thief != null else 1:
			if thief != null:
				thief.set_member(i, i == 3)
				assert_float(_point(thief, "Head").y).is_less(clerk_head * 0.92)
			assert_int(_triangles(person)).override_failure_message("%s %d" % [path, i]).is_less_equal(12000)


func _mesh_triangles(mesh: Mesh) -> int:
	var total := 0
	for surface in mesh.get_surface_count():
		total += (mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	return total


## I triangoli delle mesh accese di `root`.
func _triangles(root: Node) -> int:
	var total := 0
	for part: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if part.visible:
			for surface in part.mesh.get_surface_count():
				total += int(part.mesh.surface_get_array_index_len(surface) / 3.0)
	return total


func test_chute_and_sign_fit_their_footprint() -> void:
	var chute := _aabb(_instance(CHUTE))
	assert_float(chute.position.y).is_equal_approx(0.0, EPS)
	assert_float(chute.size.x).is_equal_approx(0.8, EPS)
	assert_float(chute.size.z).is_equal_approx(0.8, EPS)
	assert_float(chute.size.y).is_between(1.0, 1.05)
	var sign := _instance(SIGN)
	var board := _aabb(sign)
	assert_float(board.size.x).is_equal_approx(0.8, EPS)
	assert_float(board.size.y).is_equal_approx(0.32, EPS)
	# Le due facce stanno ai due lati della vetrina.
	assert_float(board.size.z).is_between(Shop.WALL_THICKNESS, Shop.WALL_THICKNESS + 0.1)


func test_your_shop_is_as_wide_as_the_map_says() -> void:
	var building := _instance(BUILDING)
	var a := _point(building, "InteriorMin")
	var b := _point(building, "InteriorMax")
	assert_float(absf(b.x - a.x)).is_equal_approx(City.YOUR_SHOP_WIDTH, EPS)
	# Il fronte è a filo della strada (z = 0) e il negozio si allunga verso -Z.
	assert_float(maxf(a.z, b.z)).is_equal_approx(-Shop.WALL_THICKNESS, EPS)
	assert_float(_aabb(building).end.z).is_less(0.4)
	for spot in ["ChuteSpot", "SignSpot", "HomeSpot"]:
		var p := _point(building, spot)
		assert_float(p.z).is_between(minf(a.z, b.z), maxf(a.z, b.z) + 0.05)
		assert_float(absf(p.x)).is_less(City.YOUR_SHOP_WIDTH / 2.0)


func test_pickup_fits_in_the_garage_behind_the_backroom() -> void:
	for level in Backroom.SCENE_LEVELS:
		var room_scene := _instance(Backroom.SCENE % level)
		var low := _point(room_scene, "BackWall/Garage/GarageMin").min(_point(room_scene, "BackWall/Garage/GarageMax"))
		var high := _point(room_scene, "BackWall/Garage/GarageMin").max(_point(room_scene, "BackWall/Garage/GarageMax"))
		# Il garage sta dietro il retrobottega, oltre il muro di fondo.
		var back := minf(_point(room_scene, "InteriorMin").z, _point(room_scene, "InteriorMax").z)
		assert_float(high.z).is_between(back - Shop.WALL_THICKNESS - 0.05, back + 0.05)
		var pickup := _aabb(_instance(PICKUP))
		assert_float(pickup.position.y).is_equal_approx(0.0, 0.05)
		var spot := _point(room_scene, "BackWall/Garage/GarageSpot")
		var room := AABB(low, high - low)
		# Il `GarageSpot` è dove arriva il retro.
		var placed := AABB(spot + pickup.position - Vector3(0, 0, pickup.end.z), pickup.size)
		assert_bool(room.encloses(AABB(Vector3(placed.position.x, low.y, placed.position.z),
				Vector3(placed.size.x, 0.1, placed.size.z)))).is_true()
		# Tra il cassone e il varco resta il posto per caricarlo in piedi.
		assert_float(high.z - placed.end.z).is_between(0.5, 1.0)


## Ogni veicolo della scala (§5.2) ha i nodi che cerca il garage, sta a terra, entra nella
## larghezza del suo posto accanto al gemello e lascia davanti al cassone il posto per caricarlo.
## Anche il Tir si ferma prima delle palazzine di fronte.
func test_every_vehicle_fits_its_spot_in_the_garage() -> void:
	var room_scene := _instance(Backroom.SCENE % Backroom.SCENE_LEVELS[0])
	var low := _point(room_scene, "BackWall/Garage/GarageMin").min(_point(room_scene, "BackWall/Garage/GarageMax"))
	var high := _point(room_scene, "BackWall/Garage/GarageMin").max(_point(room_scene, "BackWall/Garage/GarageMax"))
	var spot := _point(room_scene, "BackWall/Garage/GarageSpot")
	for tier in Garage.SCENES.size():
		var vehicle: Node3D = auto_free(Garage.SCENES[tier].instantiate())
		for path in ["Bed", "Bed/Cargo", "Cab", "StatusSpot"]:
			assert_object(vehicle.get_node_or_null(path)).override_failure_message(
					"tier %d: manca %s" % [tier, path]).is_not_null()
		var box := _aabb(vehicle)
		assert_float(box.position.y).is_equal_approx(0.0, 0.05)
		assert_float(box.end.y).override_failure_message("tier %d: troppo alto" % tier) \
				.is_less(high.y - low.y)
		# Due gemelli affiancati: ognuno sta nella sua metà della piazzola.
		assert_float(box.size.x).override_failure_message("tier %d: troppo largo" % tier) \
				.is_less_equal((high.x - low.x) / 2.0)
		assert_float(spot.z - box.size.z).override_failure_message(
				"tier %d: arriva alle palazzine di fronte" % tier).is_greater(low.z)


## Le stanze del retrobottega sono grandi quanto dice §6.1 (`Backroom.size`), attaccate al muro
## di mezzo e allineate col locale.
func test_backroom_rooms_are_as_big_as_their_level() -> void:
	for level in Backroom.SCENE_LEVELS:
		var room_scene := _instance(Backroom.SCENE % level)
		var a := _point(room_scene, "InteriorMin")
		var b := _point(room_scene, "InteriorMax")
		var size := Backroom.size(level)
		assert_float(absf(b.x - a.x)).is_equal_approx(size.x, EPS)
		assert_float(absf(b.z - a.z)).is_equal_approx(size.y, EPS)
		assert_float(maxf(a.z, b.z)).is_equal_approx(0.0, EPS)
		var middle := Backroom.center_x(level)
		assert_float((a.x + b.x) / 2.0).is_equal_approx(middle, EPS)
		assert_float(minf(a.x, b.x)).is_equal_approx(-Backroom.left_cells(level) * Backroom.CELL, EPS)
		assert_float((room_scene.get_node("Floor") as Node3D).position.x).is_equal_approx(middle, EPS)
		var floor_box := ((room_scene.get_node("Floor") as MeshInstance3D).mesh as BoxMesh).size
		assert_float(floor_box.x).is_equal_approx(size.x, EPS)
		assert_float(floor_box.z).is_equal_approx(size.y, EPS)
		# I muri che si spostano stanno appena fuori dallo spazio dentro.
		assert_float((room_scene.get_node("LeftWall") as Node3D).position.x).is_less(middle - size.x / 2.0)
		assert_float((room_scene.get_node("RightWall") as Node3D).position.x).is_greater(middle + size.x / 2.0)
		assert_float((room_scene.get_node("BackWall") as Node3D).position.z).is_less(-size.y)


## Banco e leggio stanno nella Stanzetta, contro il muro di mezzo: ci restano a ogni espansione.
func test_bench_and_lectern_fit_in_the_smallest_backroom() -> void:
	var building := _instance(BUILDING)
	var start := _point(building, "BackroomSpot")
	var size := Backroom.size(1)
	for spot in ["WorkbenchSpot", "LecternSpot"]:
		var p := _point(building, spot) - start
		assert_float(absf(p.x)).is_less(size.x / 2.0)
		assert_float(p.z).is_between(-size.y, 0.0)


func test_city_scenery_follows_the_map() -> void:
	var scenery := _instance(SCENERY)
	assert_vector(_point(scenery, "Edges/Gate")).is_equal_approx(City.gate_position(), Vector3.ONE * EPS)
	var villa := scenery.get_node("Hill/Villa") as Node3D
	assert_float(villa.position.x + (scenery.get_node("Hill") as Node3D).position.x).is_equal_approx(City.VILLA_X, EPS)
	assert_float(villa.position.y - City.VILLA_SIZE.y / 2.0).is_equal_approx(City.HILL_HEIGHT, EPS)
	# La Ferramenta è una scena sua: la si misura dove il fondale la mette.
	var store_node := scenery.get_node("HardwareStore") as Node3D
	var store := store_node.transform * _aabb(store_node)
	assert_float(store.size.x).is_equal_approx(City.HARDWARE_SIZE.x, EPS)
	assert_float(store.end.z).is_between(-City.STREET_HALF - EPS, -City.STREET_HALF + 0.2)
	# La grata di ogni traversa sta sul suo imbocco, dal lato giusto della strada.
	for street in CrossStreet.SCENES.size():
		var scene := _instance(CrossStreet.SCENES[street].resource_path)
		var site := scene.get_node("Roadworks") as Node3D
		assert_vector(site.position).is_equal_approx(Vector3(CrossStreet.X[street], 0,
				CrossStreet.SIDE[street] * City.STREET_HALF), Vector3.ONE * EPS)


## I pezzi delle palazzine (§3.1) sono larghi e alti quanto dice il loro nome e quanto crede `Palazzine`,
## se no tra l'uno e l'altro resterebbe un buco; e non arrivano mai sulla strada.
func test_house_pieces_fit_together() -> void:
	var pieces := {}
	for piece: MeshInstance3D in _instance(HOUSES).find_children("*", "MeshInstance3D", true, false):
		pieces[String(piece.name)] = piece.get_aabb()
	for width in range(1, Palazzine.WIDEST_PIECE + 1):
		var names: Array[String] = ["ground_%d_a", "storey_%d_a", "roof_%d_pitched", "roof_%d_flat"]
		if width > 1:
			names.append("storey_%d_c")
		if width > 3:
			names.append("storey_%d_b")
		for piece in names:
			var box: AABB = pieces[piece % width]
			assert_float(box.size.x).override_failure_message(piece % width).is_equal_approx(width, EPS)
			assert_float(box.end.z).override_failure_message(piece % width).is_less(0.6)
		if width > 2:
			assert_float(pieces["ground_%d_b" % width].size.x).is_less_equal(width + EPS)
		assert_float(pieces["ground_%d_a" % width].end.y).is_less_equal(Palazzine.GROUND_HEIGHT + EPS)
		assert_float(pieces["storey_%d_a" % width].end.y).is_less_equal(Palazzine.STOREY_HEIGHT + EPS)
	for piece: String in ["edge", "dormer", "chimney"]:
		assert_bool(pieces.has(piece)).is_true()


## Le palazzine sopra negozi, tuo negozio e Ferramenta cominciano dove quelli finiscono: più in alto
## resterebbe una fessura, più in basso taglierebbero la facciata.
func test_houses_start_where_the_shops_end() -> void:
	for path in SHOP_LEVELS:
		var data: ShopData = load(path)
		if data.level < 1 or path.ends_with("fair.tres"):
			continue
		var top := _aabb(_instance(data.facade_scene)).end.y
		assert_float(top).override_failure_message("livello %d: %f" % [data.level, top]) \
				.is_between(City.shop_top(data.level) - 0.05, City.shop_top(data.level))
	assert_float(_aabb(_instance(BUILDING)).end.y).is_equal_approx(City.YOUR_SHOP_TOP, EPS)
	var store := _instance(SCENERY).get_node("HardwareStore") as Node3D
	assert_float((store.transform * _aabb(store)).end.y).is_equal_approx(City.HARDWARE_TOP, EPS)
