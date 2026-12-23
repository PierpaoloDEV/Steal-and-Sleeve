extends GdUnitTestSuite
## Le Polaroid nel Run (SPEC §2.3): i 14 momenti e gli obiettivi finali, una volta sola; due insieme
## danno la più rara; chi è in posa; 12 posti e la scatola; cosa si salva e cosa sparisce.

const M := Polaroid.Moment


func _base() -> CardSetData:
	return CardSets.base_set()


func _card(rarity: CardSetData.Rarity, full_art := false) -> Card:
	var card := Card.new(_base(), _base().first_index(rarity))
	card.full_art = full_art
	return card


## Una bustina con `cards` e il resto di Comuni.
func _pack(cards: Array[Card]) -> Pack:
	var pack := Pack.new(_base(), 1)
	pack.golden = false
	pack.cards.clear()
	pack.cards.append_array(cards)
	while pack.cards.size() < Pack.CARD_COUNT:
		pack.cards.append(_card(CardSetData.Rarity.COMMON))
	return pack


func _day() -> Run:
	var run := Run.new_game(83)
	run.first_day = null
	return run


func _evening(level := 2) -> Run:
	var run := _day()
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.backroom_level = level
	run.money = 1_000_000_000_000
	return run


func _reload(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func _moments(run: Run) -> Array:
	return run.polaroids.photos.map(func(p: Polaroid) -> int: return p.moment)


func _open(run: Run, cards: Array[Card]) -> void:
	run.deposit.assign([_pack(cards)])
	run.open_packs()


# --- i momenti --------------------------------------------------------------------------------

func test_the_first_stolen_pack_only_once() -> void:
	var run := _day()
	assert_bool(run.steal_pack(1, 0)).is_true()
	assert_bool(run.steal_pack(0, 0)).is_true()
	assert_array(_moments(run)).is_equal([M.STOLEN])
	var photo := run.polaroids.photos[0]
	assert_int(photo.shop).is_equal(1)
	assert_int(photo.shop_level).is_equal(1)
	assert_int(photo.day).is_equal(1)


func test_the_third_strike_is_a_photo_but_the_grenade_closing_is_not() -> void:
	var run := _day()
	run.close_for_grenade(1)
	run.catch_red_handed(0)
	run.catch_red_handed(0)
	assert_array(_moments(run)).is_empty()
	run.catch_red_handed(0)
	assert_array(_moments(run)).is_equal([M.EJECTED])


func test_grenade_and_escape() -> void:
	var run := _day()
	run.open_vortex(0, [0, 1, 2], [])
	run.escape_siren(0)
	assert_array(_moments(run)).is_equal([M.GRENADE, M.SIREN])


func test_each_rare_card_has_its_moment() -> void:
	var run := _evening()
	_open(run, [_card(CardSetData.Rarity.ULTRA_RARE)])
	assert_array(_moments(run)).is_empty()
	_open(run, [_card(CardSetData.Rarity.SECRET)])
	_open(run, [_card(CardSetData.Rarity.LEGENDARY)])
	_open(run, [_card(CardSetData.Rarity.SECRET, true)])
	assert_array(_moments(run)).is_equal([M.SECRET, M.LEGENDARY, M.FULL_ART])
	assert_int(run.polaroids.photos[1].card().index).is_equal(_base().first_index(CardSetData.Rarity.LEGENDARY))


func test_two_moments_together_give_the_rarest_and_the_other_waits() -> void:
	var run := _evening()
	_open(run, [_card(CardSetData.Rarity.SECRET, true)])
	assert_array(_moments(run)).is_equal([M.FULL_ART])
	_open(run, [_card(CardSetData.Rarity.SECRET, true)])
	assert_array(_moments(run)).is_equal([M.FULL_ART, M.SECRET])


func test_packs_opened_together_are_one_moment() -> void:
	var run := _evening()
	run.sleight_level = 4
	run.deposit.assign([_pack([_card(CardSetData.Rarity.LEGENDARY)]), _pack([_card(CardSetData.Rarity.SECRET)])])
	run.open_packs()
	assert_array(_moments(run)).is_equal([M.LEGENDARY])


func test_the_golden_pack_shows_all_five_cards() -> void:
	var run := _evening()
	var pack := _pack([_card(CardSetData.Rarity.LEGENDARY)])
	pack.golden = true
	run.deposit.assign([pack])
	run.open_packs()
	assert_array(_moments(run)).is_equal([M.GOLDEN])
	assert_int(run.polaroids.photos[0].cards.size()).is_equal(5)


func test_misprints_have_no_photo_and_are_never_given_away() -> void:
	var run := _evening()
	var wrong := _card(CardSetData.Rarity.RARE)
	wrong.misprint = Card.Misprint.ART
	_open(run, [wrong])
	assert_array(_moments(run)).is_empty()
	var secret := _card(CardSetData.Rarity.SECRET)
	secret.misprint = Card.Misprint.NAME
	_open(run, [secret])
	assert_int(run.polaroids.photos[0].card().misprint).is_equal(Card.Misprint.NONE)
	assert_int(secret.misprint).is_equal(Card.Misprint.NAME)


func test_the_first_machine_is_not_a_belt_nor_an_empty_desk() -> void:
	var run := _evening(4)
	run.parts = {"belt": 1, BackroomSim.DESK_ID: 1, BackroomSim.CARD_BOX_ID: 1}
	assert_object(run.place_part("belt", Vector2i(5, 5), 0)).is_not_null()
	assert_object(run.place_part(BackroomSim.DESK_ID, Vector2i(2, 4), 0)).is_not_null()
	assert_array(_moments(run)).is_empty()
	assert_object(run.place_part(BackroomSim.CARD_BOX_ID, Vector2i(5, 7), 0)).is_not_null()
	assert_array(_moments(run)).is_equal([M.MACHINE])
	assert_str(run.polaroids.photos[0].machine).is_equal(BackroomSim.CARD_BOX_ID)
	# Assunto lo sbustatore, la scrivania vuota ha qualcuno.
	assert_bool(run.buy_upgrade(Upgrades.UNPACKER_ID)).is_true()
	assert_array(_moments(run)).is_equal([M.MACHINE, M.UNPACKER])


func test_the_unpacker_arrives_with_his_desk() -> void:
	var run := _evening(4)
	run.buy_upgrade(Upgrades.UNPACKER_ID)
	assert_array(_moments(run)).is_empty()
	run.parts = {BackroomSim.DESK_ID: 1, BackroomSim.CARD_BOX_ID: 1}
	run.place_part(BackroomSim.DESK_ID, Vector2i(2, 4), 0)
	run.place_part(BackroomSim.CARD_BOX_ID, Vector2i(5, 7), 0)
	assert_array(_moments(run)).is_equal([M.UNPACKER, M.MACHINE])


func test_machines_pose_with_what_they_find() -> void:
	for example: Array in [[BackroomSim.DESK_ID, Polaroid.Who.UNPACKER], [BackroomSim.ARM_ID, Polaroid.Who.ARM],
			[BackroomSim.LINE_ID, Polaroid.Who.LINE]]:
		var run := _evening(6)
		run.upgrades[Upgrades.UNPACKER_ID] = 1
		var piece := run.layout.add(example[0], Vector2i(3, 3), 0)
		piece.goods.append(Goods.of_pack(_pack([_card(CardSetData.Rarity.SECRET)])))
		for i in 200:
			run.advance_tick()
		assert_array(_moments(run)).is_equal([M.SECRET])
		assert_int(run.polaroids.photos[0].who).is_equal(example[1])


func test_a_completed_set_by_hand_and_by_the_collector() -> void:
	for by_hand: bool in [true, false]:
		var run := _evening()
		for index in range(1, CardSetData.CARD_COUNT):
			run.album.add(Card.new(_base(), index))
		var last := Card.new(_base(), 0)
		if by_hand:
			run.bundle.append(last)
			run.put_in_album(last)
		else:
			run.layout.add(BackroomSim.COLLECTOR_ID, Vector2i(2, 3), 0)
			run.layout.add("belt", Vector2i(2, 2), 0).goods.append(Goods.of_card(last))
			for i in 60:
				run.advance_tick()
		assert_array(_moments(run)).is_equal([M.SET])
		assert_str(run.polaroids.photos[0].card().card_set.id).is_equal(_base().id)


func test_the_first_rich_customer() -> void:
	var run := _day()
	run.upgrades[Upgrades.YOUR_SHOP_ID] = 4
	run.your_shop.level = 4
	var rich := 0
	for i in 40000:
		run.phase = Run.Phase.DAY
		run.ticks_left = 1000
		if run.your_shop.cards.size() < 5:
			run.your_shop.cards.append(_card(CardSetData.Rarity.COMMON))
		run.advance_tick()
		for visit in run.your_shop.take_visits():
			rich += int(visit.kind == YourShopSales.Kind.RICH)
		assert_bool(run.polaroids.has(M.RICH)).is_equal(rich > 0)
		if rich > 0:
			return
	fail("nessun Riccone")


func test_the_auction_the_last_backroom_and_the_goal() -> void:
	var run := _evening(Upgrades.MAX_BACKROOM - 2)
	run.money = 9_000_000_000_000_000_000
	run.auction = IllegalAuction.hold(_card(CardSetData.Rarity.SECRET), 1000, RandomNumberGenerator.new())
	run.close_auction()
	run.expand_backroom()
	assert_array(_moments(run)).is_equal([M.AUCTION])
	run.expand_backroom()
	assert_array(_moments(run)).is_equal([M.AUCTION, M.BACKROOM])
	run.buy_villa()
	assert_array(_moments(run)).is_equal([M.AUCTION, M.BACKROOM, M.GOAL])


# --- quando si vedono ---------------------------------------------------------------------------

func test_by_day_nothing_shows_until_the_evening() -> void:
	var run := _day()
	run.steal_pack(0, 0)
	var photo := run.polaroids.photos[0]
	assert_bool(run.can_see_polaroid(photo)).is_false()
	run.close_shops()
	assert_bool(run.can_see_polaroid(photo)).is_false()
	run.arrive_home()
	assert_bool(run.can_see_polaroid(photo)).is_true()
	# Già appesa: niente lampo.
	assert_bool(run.polaroids.has_fresh()).is_false()
	run.open_shop()
	assert_bool(run.can_see_polaroid(photo)).is_true()


func test_in_the_evening_it_develops_at_once() -> void:
	var run := _evening()
	_open(run, [_card(CardSetData.Rarity.SECRET)])
	assert_bool(run.can_see_polaroid(run.polaroids.photos[0])).is_true()
	assert_array(run.polaroids.take_fresh()).is_equal([run.polaroids.photos[0]])
	assert_bool(run.polaroids.has_fresh()).is_false()


func test_the_goal_hangs_the_morning_after_without_a_flash() -> void:
	var run := _evening()
	run.buy_villa()
	var photo := run.polaroids.photos[0]
	assert_bool(run.can_see_polaroid(photo)).is_false()
	assert_bool(run.polaroids.has_fresh()).is_false()
	run.continue_in_city()
	assert_bool(run.can_see_polaroid(photo)).is_true()


func test_photos_come_with_you_and_every_goal_has_its_own() -> void:
	var run := _evening()
	run.buy_villa()
	var next := run.next_city(CityChange.new(run))
	assert_array(_moments(next)).is_equal([M.GOAL])
	assert_bool(next.can_see_polaroid(next.polaroids.photos[0])).is_true()
	next.close_shops()
	next.arrive_home()
	next.close_report()
	next.money = next.villa_price()
	assert_bool(next.buy_villa()).is_true()
	assert_array(next.polaroids.photos.map(func(p: Polaroid) -> int: return p.city)).is_equal([1, 2])


# --- posti e scatola ----------------------------------------------------------------------------

## Quindici foto, una per momento, scattate in fila.
func _all_photos() -> Polaroids:
	var polaroids := Polaroids.new()
	for moment: int in M.values():
		polaroids.offer(Polaroid.new(moment as Polaroid.Moment))
		polaroids.shoot(1, 1)
	return polaroids


func test_twelve_spots_then_the_box() -> void:
	var polaroids := _all_photos()
	for spot in Polaroids.SPOTS:
		assert_int(polaroids.at(spot).moment).is_equal(spot)
	assert_int(polaroids.boxed().size()).is_equal(3)


func test_moving_swapping_and_putting_away() -> void:
	var polaroids := _all_photos()
	var first := polaroids.at(0)
	var second := polaroids.at(1)
	var boxed := polaroids.boxed()[0]
	assert_bool(polaroids.move(first, 1)).is_true()
	assert_int(second.spot).is_equal(0)
	assert_bool(polaroids.move(boxed, 1)).is_true()
	assert_int(first.spot).is_equal(Polaroid.IN_BOX)
	assert_bool(polaroids.move(second, Polaroid.IN_BOX)).is_true()
	assert_object(polaroids.at(0)).is_null()
	assert_bool(polaroids.move(first, Polaroids.SPOTS)).is_false()
	assert_bool(polaroids.move(first, Polaroid.IN_BOX)).is_false()
	assert_bool(polaroids.move(Polaroid.new(), 0)).is_false()


func test_a_new_photo_takes_the_first_empty_spot() -> void:
	var run := _evening()
	_open(run, [_card(CardSetData.Rarity.SECRET)])
	_open(run, [_card(CardSetData.Rarity.LEGENDARY)])
	run.polaroids.move(run.polaroids.at(0), 7)
	_open(run, [_card(CardSetData.Rarity.SECRET, true)])
	assert_int(run.polaroids.at(0).moment).is_equal(M.FULL_ART)


# --- salvataggio --------------------------------------------------------------------------------

func test_photos_are_saved_as_data() -> void:
	var run := _day()
	run.steal_pack(1, 0)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	_open(run, [_card(CardSetData.Rarity.SECRET)])
	run.polaroids.move(run.polaroids.at(1), 9)
	var back := _reload(run)
	assert_array(back.polaroids.to_list()).is_equal(run.polaroids.to_list())
	# Ricaricando sono già appese e quei momenti non tornano.
	assert_bool(back.polaroids.has_fresh()).is_false()
	_open(back, [_card(CardSetData.Rarity.SECRET)])
	assert_int(back.polaroids.photos.size()).is_equal(2)


func test_restarting_the_day_loses_its_photos() -> void:
	var run := _day()
	var morning: Dictionary = JSON.parse_string(JSON.stringify(run.to_dict()))
	run.steal_pack(0, 0)
	var again := Run.from_dict(morning)
	assert_array(_moments(again)).is_empty()
	again.steal_pack(0, 0)
	assert_array(_moments(again)).is_equal([M.STOLEN])


func test_old_saves_have_an_empty_board() -> void:
	var source := _day().to_dict()
	source.erase("polaroids")
	assert_array(_moments(Run.from_dict(JSON.parse_string(JSON.stringify(source))))).is_empty()


func test_damaged_photos_are_refused() -> void:
	var run := _day()
	run.steal_pack(0, 0)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	_open(run, [_card(CardSetData.Rarity.SECRET)])
	var damages: Array[Callable] = [
		func(p: Array) -> void: p[0]["spot"] = 12,
		func(p: Array) -> void: p[0]["spot"] = p[1]["spot"],
		func(p: Array) -> void: p[0]["moment"] = "BOH",
		func(p: Array) -> void: p[0]["shop_level"] = 0,
		func(p: Array) -> void: p[1]["cards"] = [],
		func(p: Array) -> void: p[0]["day"] = 0,
		func(p: Array) -> void: p.append(p[1].merged({"spot": 5}, true)),
	]
	for damage in damages:
		var source: Dictionary = JSON.parse_string(JSON.stringify(run.to_dict()))
		damage.call(source["polaroids"])
		assert_object(Run.from_dict(source)).is_null()
