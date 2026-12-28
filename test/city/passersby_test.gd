extends GdUnitTestSuite
## I passanti della strada (SPEC §3.9): quanti sono, dove camminano, entrano nei negozi, e quello che gli
## si sfila dalla tasca.

const CITY := "res://scenes/city/city.tscn"
const STEP := 0.1

var _city: City
var _run: Run
var _player: Player
var _street: Passersby


func before_test() -> void:
	_run = Run.new_game()
	Game.start(_run)
	var runner := scene_runner(CITY)
	_city = runner.scene() as City
	_player = runner.find_child("Player") as Player
	_player.set_physics_process(false)
	_street = _city.passersby
	await _frames(6)
	# Il tempo lo fa andare il test.
	_street.set_physics_process(false)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _advance(seconds: float) -> void:
	for i in roundi(seconds / STEP):
		_street.advance(STEP)


func _pack() -> StreetLoot:
	var loot := StreetLoot.new()
	loot.pack = Pack.new(_run.shops[0].card_set, 7)
	return loot


func _card() -> StreetLoot:
	var loot := StreetLoot.new()
	var dice := RandomNumberGenerator.new()
	dice.seed = 7
	loot.card = RunShop.rare_card(_run.shops[0].card_set, dice)
	return loot


## Un passante fermo in mezzo al marciapiede con `loot` in tasca.
func _standing(loot: StreetLoot) -> Passerby:
	_advance(2.0)
	for person in _street.people.duplicate():
		_street._remove(person)
	await _frames(2)
	var person := _street._add(_street._window(16.0, 1.0), 1000.0)
	person.drop_loot()
	person.carry(_run, loot)
	return person


## Il giocatore a `far` metri dietro `person` (davanti se negativo), con gli occhi sulla tasca.
func _stand_behind(person: Passerby, far := 1.0) -> void:
	var back := person.global_basis.z
	_player.global_position = person.global_position + back * far
	_player.face(person._grip.global_position if person._grip != null else person.global_position + Vector3.UP)
	await _frames(2)
	person.sync(_player.global_position)
	_player._update_focus()


func test_eight_by_day_and_three_with_empty_pockets_in_the_evening() -> void:
	_advance(60.0)
	assert_int(_street.people.size()).is_between(Passersby.BY_DAY - 3, Passersby.BY_DAY)
	_run.close_shops()
	_run.arrive_home()
	_player.global_position = _city.your_shop.home_spot()
	_advance(120.0)
	assert_int(_street.people.size()).is_less_equal(Passersby.BY_EVENING + 1)
	for person in _street.people:
		assert_object(person.loot).is_null()


func test_they_walk_the_street_without_going_through_things() -> void:
	var space := _city.get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	var ball := SphereShape3D.new()
	ball.radius = 0.15
	query.shape = ball
	query.collision_mask = 1
	query.exclude = [_player.get_rid()]
	var walked := 0.0
	var entered := 0
	for step in 3000:
		var before := {}
		for person in _street.people:
			before[person] = person.position
		_street.advance(STEP)
		for person: Passerby in before:
			if person not in _street.people:
				entered += int(person.entering >= 0)
				continue
			walked += person.position.distance_to(before[person])
			if absf(person.position.z) < City.STREET_HALF - 0.3:
				query.transform.origin = person.model.global_position + Vector3.UP * 0.8
				var hits := space.intersect_shape(query)
				assert_array(hits).override_failure_message("%s dentro %s in %s" % [person.name,
						hits.map(func(h: Dictionary) -> String: return str(h.collider)), person.position]).is_empty()
	assert_float(walked).is_greater(500.0)
	assert_int(entered).is_greater(2)


func test_a_pack_goes_in_your_pocket() -> void:
	var person: Passerby = await _standing(_pack())
	await _stand_behind(person)
	assert_object(_player.focused).is_not_null()
	assert_str(_player.focused.prompt_key).is_equal("PICK_POCKET")
	assert_float(_player.focused.hold_seconds).is_equal(Perks.pocket_seconds(_run))
	# Per strada nessuno sorveglia: non è un furto da beccare.
	assert_bool(_player.focused.is_theft).is_false()
	var before := _run.pockets.size()
	_player.focused.interact(_player)
	assert_int(_run.pockets.size()).is_equal(before + 1)
	assert_object(person.loot).is_null()


func test_a_card_goes_in_your_pocket_as_a_card() -> void:
	var loot := _card()
	var person: Passerby = await _standing(loot)
	await _stand_behind(person)
	assert_str(_player.focused.prompt_key).is_equal("PICK_CARD")
	_player.focused.interact(_player)
	assert_int(_run.pocket_cards.size()).is_equal(1)
	assert_bool(_run.pocket_cards[0].rarity() >= CardSetData.Rarity.RARE).is_true()


func test_not_from_the_front_nor_from_far() -> void:
	var person: Passerby = await _standing(_pack())
	await _stand_behind(person, -1.0)
	assert_object(_player.focused).is_null()
	await _stand_behind(person, Player.REACH + 1.0)
	assert_object(_player.focused).is_null()


func test_not_with_full_pockets_nor_in_the_evening() -> void:
	while not _run.pockets_full():
		assert_bool(_run.rob_passerby(_pack())).is_true()
	assert_bool(_run.rob_passerby(_pack())).is_false()
	_run.pockets.clear()
	_run.close_shops()
	assert_bool(_run.can_rob_passerby()).is_true()
	_run.arrive_home()
	assert_bool(_run.rob_passerby(_pack())).is_false()


func test_one_in_four_has_something_from_a_shop_you_have() -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 11
	var sets := _run.shops.map(func(shop: RunShop) -> CardSetData: return shop.card_set)
	var packs := 0
	var cards := 0
	for i in 4000:
		var loot := StreetLoot.roll(_run, dice)
		if loot == null:
			continue
		packs += int(loot.pack != null)
		cards += int(loot.card != null)
		assert_bool((loot.pack.card_set if loot.pack != null else loot.card.card_set) in sets).is_true()
	assert_float((packs + cards) / 4000.0).is_equal_approx(StreetLoot.CHANCE, 0.03)
	assert_float(float(cards) / (packs + cards)).is_equal_approx(StreetLoot.CARD_CHANCE, 0.05)


func test_walking_alone_they_leave_the_run_alone() -> void:
	var before := JSON.stringify(_run.to_dict())
	_advance(60.0)
	assert_str(JSON.stringify(_run.to_dict())).is_equal(before)


## Va avanti finché uno sta per entrare in un negozio, ancora in strada.
func _going_in() -> Passerby:
	for step in 3000:
		_street.advance(STEP)
		for person in _street.people:
			if person.entering >= 0 and absf(person.position.z) < City.STREET_HALF - 1.0:
				return person
	return null


func test_who_was_going_in_turns_away_when_the_shops_close() -> void:
	var going := _going_in()
	assert_object(going).is_not_null()
	_run.close_shops()
	for step in 600:
		_street.advance(STEP)
		if not is_instance_valid(going) or going not in _street.people:
			break
		assert_float(absf(going.position.z)).is_less(City.STREET_HALF)


## Se alla chiusura non trova subito un altro posto non tira dritto dentro: aspetta, e poi se ne va.
func test_who_was_going_in_waits_outside_until_there_is_somewhere_to_go() -> void:
	var going := _going_in()
	assert_object(going).is_not_null()
	_run.close_shops()
	# Nessun posto libero: ogni tentativo di mandarlo altrove fallisce.
	_street._grid.fill_solid_region(_street._grid.region)
	var stopped := going.position
	_advance(10.0)
	assert_bool(going in _street.people).is_true()
	assert_vector(going.position).is_equal(stopped)
	_street._build_grid()
	_advance(5.0)
	assert_bool(going not in _street.people or going.position.distance_to(stopped) > 1.0).is_true()
