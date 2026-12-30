extends GdUnitTestSuite
## La vista della logistica nel retrobottega (SPEC §6.7): bustine e carte disegnate con
## `MultiMesh` dove la simulazione dice che sono, interpolate tra i tick lungo il percorso del
## nastro (curve comprese); lo sbustatore che lavora, dorme o si guarda intorno; E sulla cassetta
## carte mette le carte nel mazzetto, E sullo smistatore per rarità ne cambia la soglia; quello
## che il Raccoglitore mette nell'album si annuncia.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _run: Run
var _goods: BackroomGoods


func _load() -> void:
	_run = Run.new_game(6606)
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.backroom_level = 3
	_run.upgrades[Upgrades.UNPACKER_ID] = 1
	_run.layout.add("loading_bay", Vector2i(0, 2), 0)
	_run.layout.add("belt", Vector2i(0, 4), 0)
	_run.layout.add("belt", Vector2i(0, 5), 0)
	_run.layout.add("unpacker_desk", Vector2i(0, 6), 0)
	_run.layout.add("belt", Vector2i(2, 6), 1)
	_run.layout.add("card_box", Vector2i(3, 6), 0)
	Game.start(_run)
	Game.paused = true
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_goods = _city.your_shop.builder.goods
	_goods.always_draw = true
	await _frames(2)


func after_test() -> void:
	Game.paused = false
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame


func _ticks(count: int) -> void:
	for i in count:
		_run.advance_tick()


func test_packs_and_cards_are_drawn_where_the_simulation_has_them() -> void:
	await _load()
	assert_int(_goods.shown_packs()).is_equal(0)
	assert_str(_goods.worker_mark(Vector2i(0, 6))).is_equal("z Z")
	for i in 3:
		_run.deposit.append(Pack.new(CardSets.base_set(), i))
	_ticks(12)
	await _frames(1)
	# Due bustine sui nastri e una nella baia.
	assert_int(_goods.shown_packs()).is_equal(3)
	_ticks(30)
	await _frames(1)
	assert_object(_goods.worker_at(Vector2i(0, 6))).is_not_null()
	assert_str(_goods.worker_mark(Vector2i(0, 6))).is_equal("")
	_ticks(170)
	await _frames(1)
	assert_int(_goods.shown_cards()).is_greater(0)


func test_with_no_unpacker_the_desk_stays_empty() -> void:
	await _load()
	_run.upgrades.erase(Upgrades.UNPACKER_ID)
	await _frames(1)
	assert_object(_goods.worker_at(Vector2i(0, 6))).is_null()


func test_far_from_the_shop_nothing_is_drawn() -> void:
	await _load()
	_goods.always_draw = false
	await _stand(Vector3(60, 0, 15))
	_run.deposit.append(Pack.new(CardSets.base_set(), 1))
	_ticks(12)
	await _frames(1)
	# La simulazione va avanti ma non si disegna niente.
	assert_int(_goods.shown_packs()).is_equal(0)
	assert_object(_goods.worker_at(Vector2i(0, 6))).is_null()
	assert_array(_run.deposit).is_empty()
	assert_int(_run.layout.piece_at(Vector2i(0, 5)).goods.size()).is_equal(1)


## Dal locale davanti e dalla strada davanti alla vetrina il retrobottega è già al lavoro (#248).
func test_from_the_front_room_and_the_street_the_goods_are_drawn() -> void:
	await _load()
	_goods.always_draw = false
	_run.deposit.append(Pack.new(CardSets.base_set(), 1))
	_ticks(12)
	for spot: Vector3 in [Vector3(0, 0, 4), Vector3(0, 0, 10), Vector3(-8, 0, 20)]:
		await _stand(Vector3(60, 0, 15))
		assert_int(_goods.shown_packs()).is_equal(0)
		await _stand(spot)
		assert_int(_goods.shown_packs()).is_equal(1)
		assert_object(_goods.worker_at(Vector2i(0, 6))).is_not_null()


## Ogni linea dritta che dalla strada passa dalla vetrina e dal passaggio nel muro di mezzo parte da un punto da
## cui si disegna; il negozio accanto e il resto della strada no.
func test_every_line_of_sight_into_the_backroom_is_covered() -> void:
	await _load()
	var building := _city.your_shop.get_node("Building")
	var edges: Array[float] = []
	for wall_name: String in ["MiddleWall", "MiddleWall2"]:
		var wall := building.get_node(wall_name) as Node3D
		var half := ((wall.get_node("Shape") as CollisionShape3D).shape as BoxShape3D).size.x / 2.0
		edges.append(wall.position.x + (half if wall.position.x < 0.0 else -half))
	var glass := City.YOUR_SHOP_WIDTH / 2.0
	for from in edges:
		for to: float in [-glass, 0.0, glass]:
			for out: float in [0.0, 1.0, 7.5, City.STREET_HALF * 2.0]:
				var x := from + (to - from) * (BackroomGoods.FRONT_DEPTH + out) / BackroomGoods.FRONT_DEPTH
				assert_bool(BackroomGoods.can_see(1, Vector3(x, 1.6, BackroomGoods.FRONT_DEPTH + out))) \
						.override_failure_message("Da x=%.1f, a %.1f m dalla vetrina" % [x, out]).is_true()
	for level: int in [1, 6, 8]:
		var size := Backroom.size(level)
		assert_bool(BackroomGoods.can_see(level, Vector3(Backroom.center_x(level), 1.6, -size.y - 10.0))).is_true()
		assert_bool(BackroomGoods.can_see(level, Vector3(-20, 1.6, 4))).is_false()
		assert_bool(BackroomGoods.can_see(level, Vector3(-40, 1.6, 15))).is_false()


## Mette il giocatore, e la sua camera, in `spot` nello spazio della stanza.
func _stand(spot: Vector3) -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Node3D
	player.global_position = _goods.to_global(spot)
	await _frames(2)


func test_e_on_the_card_box_puts_its_cards_in_the_bundle() -> void:
	await _load()
	var box := _run.layout.piece_at(Vector2i(3, 6))
	for card in Pack.new(CardSets.base_set(), 9).cards:
		box.goods.append(Goods.of_card(card))
	_run.bundle.clear()
	assert_int(_city.your_shop.builder.take_card_box(Vector2i(3, 6))).is_equal(Pack.CARD_COUNT)
	assert_int(_run.bundle.size()).is_equal(Pack.CARD_COUNT)
	assert_array(box.goods).is_empty()


func test_the_basket_shows_its_cards_and_e_takes_them() -> void:
	await _load()
	var desk := _run.layout.piece_at(Vector2i(0, 6))
	var use := _desk_use()
	assert_bool(use.enabled).is_false()
	for card in Pack.new(CardSets.base_set(), 9).cards:
		desk.basket.append(Goods.of_card(card))
	await _frames(2)
	assert_int(_goods.shown_cards()).is_equal(1)
	assert_bool(use.enabled).is_true()
	_run.bundle.clear()
	use.interacted.emit(null)
	assert_int(_run.bundle.size()).is_equal(Pack.CARD_COUNT)
	await _frames(2)
	assert_int(_goods.shown_cards()).is_equal(0)


func _desk_use() -> Interactable:
	for use: Interactable in _city.your_shop.builder.find_children("Interactable", "Interactable", true, false):
		if use.get_parent().get_meta("backroom_cell", null) == Vector2i(0, 6):
			return use
	return null


func test_goods_follow_the_belt_and_its_curve() -> void:
	var layout := BackroomLayout.new()
	var belt := layout.add("belt", Vector2i(0, 0), 1)
	var center := Backroom.cell_center(Vector2i(0, 0)) + Vector3(0, BackroomGoods.BELT_TOP, 0)
	var half := Backroom.CELL / 2.0
	# Entrata da dietro (andava verso destra): dal bordo sinistro al bordo destro.
	var straight := Goods.new()
	straight.entered = 1
	assert_vector(BackroomGoods.belt_point(layout, belt, straight, 0.0)).is_equal_approx(
			center + Vector3(-half, 0, 0), Vector3.ONE * 0.001)
	straight.progress = BackroomSim.CELL_STEPS
	straight.last_progress = BackroomSim.CELL_STEPS
	assert_vector(BackroomGoods.belt_point(layout, belt, straight, 0.0)).is_equal_approx(
			center + Vector3(half, 0, 0), Vector3.ONE * 0.001)
	# Entrata andando verso il fondo: arriva dal lato del muro di mezzo, poi gira a destra.
	var bend := Goods.new()
	bend.entered = 0
	bend.last_progress = 0
	bend.progress = BackroomSim.SPACING
	assert_vector(BackroomGoods.belt_point(layout, belt, bend, 0.0)).is_equal_approx(
			center + Vector3(0, 0, half), Vector3.ONE * 0.001)
	assert_vector(BackroomGoods.belt_point(layout, belt, bend, 1.0)).is_equal_approx(
			center, Vector3.ONE * 0.001)


## In curva la merce sta sul mezzo della gomma, che gira attorno all'angolo.
func test_goods_stay_on_the_rubber_of_a_curve() -> void:
	var layout := BackroomLayout.new()
	layout.add("belt", Vector2i(0, 0), 0)
	var belt := layout.add("belt", Vector2i(0, 1), 1)
	var half := Backroom.CELL / 2.0
	var center := Backroom.cell_center(Vector2i(0, 1)) + Vector3(0, BackroomGoods.BELT_TOP, 0)
	var corner := center + Vector3(half, 0, half)
	var goods := Goods.new()
	assert_vector(BackroomGoods.belt_point(layout, belt, goods, 0.0)).is_equal_approx(
			center + Vector3(0, 0, half), Vector3.ONE * 0.001)
	for step in BackroomSim.CELL_STEPS + 1:
		goods.progress = step
		goods.last_progress = step
		assert_float(BackroomGoods.belt_point(layout, belt, goods, 0.0).distance_to(corner)).is_equal_approx(half, 0.001)
	assert_vector(BackroomGoods.belt_point(layout, belt, goods, 0.0)).is_equal_approx(
			center + Vector3(half, 0, 0), Vector3.ONE * 0.001)


## Chi si immette di fianco in un nastro dritto ne scavalca la sponda e poi segue il nastro.
func test_goods_merging_from_the_side_climb_over_the_rail() -> void:
	var layout := BackroomLayout.new()
	layout.add("belt", Vector2i(0, 0), 0)
	var belt := layout.add("belt", Vector2i(0, 1), 0)
	layout.add("belt", Vector2i(-1, 1), 1)
	var center := Backroom.cell_center(Vector2i(0, 1)) + Vector3(0, BackroomGoods.BELT_TOP, 0)
	var goods := Goods.new()
	goods.entered = 1
	var highest := 0.0
	for step in BackroomSim.CELL_STEPS + 1:
		goods.progress = step
		goods.last_progress = step
		highest = maxf(highest, BackroomGoods.belt_point(layout, belt, goods, 0.0).y - center.y)
	assert_float(highest).is_greater(0.04)
	assert_vector(BackroomGoods.belt_point(layout, belt, goods, 0.0)).is_equal_approx(
			center + Vector3(0, 0, -Backroom.CELL / 2.0), Vector3.ONE * 0.001)


## La merce sparisce dentro la bocca e nasce dentro la fessura dello scivolo, non al bordo della cella (§6.1).
func test_goods_go_into_the_mouth_and_come_down_the_chute() -> void:
	var layout := BackroomLayout.new()
	layout.add("splitter", Vector2i(0, 0), 0)
	var belt := layout.add("belt", Vector2i(0, 1), 0)
	layout.add("card_box", Vector2i(0, 2), 0)
	var center := Backroom.cell_center(Vector2i(0, 1)) + Vector3(0, BackroomGoods.BELT_TOP, 0)
	var goods := Goods.new()
	var start := BackroomGoods.belt_point(layout, belt, goods, 0.0)
	# La faccia dello splitter è a 0,25 m dal bordo, e la fessura è più alta del nastro.
	assert_float(start.z - center.z).is_greater(Backroom.CELL / 2.0 + 0.25)
	assert_float(start.y - center.y).is_greater(0.1)
	var last := start
	for step in range(1, BackroomSim.CELL_STEPS + 1):
		goods.progress = step
		goods.last_progress = step
		var at := BackroomGoods.belt_point(layout, belt, goods, 0.0)
		assert_float(at.z).is_less(last.z)
		assert_float(at.y).is_less_equal(last.y + 0.0001)
		if step == BackroomSim.SPACING:
			assert_vector(at).is_equal_approx(center, Vector3.ONE * 0.001)
		last = at
	assert_float(last.y).is_equal_approx(center.y, 0.001)
	assert_float(center.z - last.z).is_greater(Backroom.CELL / 2.0 + 0.19)


func test_e_on_the_rarity_sorter_changes_its_threshold_and_the_prompt_says_it() -> void:
	await _load()
	_run.layout.add("rarity_sorter", Vector2i(-4, 3), 0)
	await _frames(2)
	var piece := _run.layout.piece_at(Vector2i(-4, 3))
	var use: Interactable = null
	for node in _city.your_shop.builder.find_children("Interactable", "Interactable", true, false):
		if (node as Interactable).prompt_key == "SORTER_THRESHOLD":
			use = node
	assert_object(use).is_not_null()
	assert_str(use.verb()).contains(tr("RARITY_RARE"))
	use.interact(null)
	assert_int(piece.threshold).is_equal(CardSetData.Rarity.ULTRA_RARE)
	assert_str(use.verb()).contains(tr("RARITY_ULTRA_RARE"))


func test_a_card_filed_by_the_collector_is_announced() -> void:
	await _load()
	var heard: Array[String] = []
	var listen := func(set_id: String) -> void: heard.append(set_id)
	EventBus.set_completed.connect(listen)
	for i in range(1, CardSetData.CARD_COUNT):
		_run.album.add(Card.new(CardSets.base_set(), i))
	_run.layout.add("belt", Vector2i(-4, 2), 0)
	_run.layout.add("collector", Vector2i(-4, 3), 0)
	_run.layout.piece_at(Vector2i(-4, 2)).goods.append(Goods.of_card(Card.new(CardSets.base_set(), 0)))
	_ticks(20)
	await _frames(2)
	EventBus.set_completed.disconnect(listen)
	assert_array(heard).contains_exactly([CardSets.base_set().id])
	assert_array(_run.collector_completed).is_empty()
