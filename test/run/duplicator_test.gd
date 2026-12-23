extends GdUnitTestSuite
## Il Duplicatore di carte (SPEC §6.8, §9.6): ogni originale ha una probabilità di essere copiato
## una volta sola; copie e originali già fotocopiati passano e basta. La copia ha il timbro, vale
## una percentuale dell'originale, perde le varianti salvo l'Inchiostro olografico, nell'1% dei
## casi esce stampata male, non entra nell'album e conta per la saturazione al grossista.
## Il Duplicatore di prova sta in (0, 5) girato verso +z: occupa x 0–1, z 5–7, prende da (0, 4);
## le sue uscite sono a sinistra (x = -1), a destra (x = 2) e davanti (z = 8).

const Rarity := CardSetData.Rarity
const DUPLICATOR := Vector2i(0, 5)
const FEED := Vector2i(0, 4)
const FRONT_BOX := Vector2i(0, 9)


func _run() -> Run:
	var run := Run.new_game(7070)
	run.backroom_level = 6
	return run


func _card(index := 0) -> Card:
	return Card.new(CardSets.base_set(), index)


func _of_rarity(rarity: Rarity, offset := 0) -> Card:
	return _card(CardSets.base_set().first_index(rarity) + offset)


## Un Duplicatore che tira i dadi con `chance` e un generatore dal seed `seed`.
func _duplicator(chance: float, seed := 1) -> Duplicator:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var duplicator := Duplicator.of_levels(0, 0, 0, false, rng)
	duplicator.chance = chance
	return duplicator


## Nastro → Duplicatore → nastro davanti → cassetta. Se `sides`, anche un nastro e una cassetta
## per lato.
func _line(run: Run, sides := false) -> BackroomLayout.Piece:
	run.layout.add("belt", FEED, 0)
	var piece := run.layout.add("duplicator", DUPLICATOR, 0)
	run.layout.add("belt", Vector2i(0, 8), 0)
	run.layout.add("card_box", FRONT_BOX, 0)
	if sides:
		run.layout.add("belt", Vector2i(-1, 6), 3)
		run.layout.add("card_box", Vector2i(-2, 6), 0)
		run.layout.add("belt", Vector2i(2, 6), 1)
		run.layout.add("card_box", Vector2i(3, 6), 0)
	return piece


## `ticks` tick di logistica con il Duplicatore `duplicator`, mettendo sul nastro d'ingresso le
## carte di `queue` appena c'è posto.
func _ticks(run: Run, ticks: int, duplicator: Duplicator, queue: Array[Card] = []) -> void:
	for i in ticks:
		var belt := run.layout.piece_at(FEED)
		if not queue.is_empty() and belt.goods.size() < BackroomSim.BELT_SLOTS \
				and (belt.goods.is_empty() or belt.goods.back().progress >= BackroomSim.SPACING):
			belt.goods.append(Goods.of_card(queue.pop_front()))
		var filed: Array[Card] = []
		var completed: Array[String] = []
		BackroomSim.advance(run.layout, run.deposit, 0, 0, run.album, filed, completed, run.market,
				null, duplicator)


func _boxed(run: Run, cell := FRONT_BOX) -> Array[Card]:
	var out: Array[Card] = []
	for goods in run.layout.piece_at(cell).goods:
		out.append(goods.card)
	return out


func test_a_lucky_original_comes_out_with_its_copy() -> void:
	var card := _of_rarity(Rarity.LEGENDARY)
	card.paid = true
	var copy := _duplicator(1.0).copy_of(card)
	assert_object(copy).is_not_null()
	assert_bool(copy.is_copy).is_true()
	assert_bool(copy.duplicated).is_true()
	assert_bool(copy.paid).is_true()
	assert_object(copy.card_set).is_same(card.card_set)
	assert_int(copy.index).is_equal(card.index)
	assert_bool(card.duplicated).is_true()
	assert_bool(card.is_copy).is_false()


func test_an_unlucky_original_loses_nothing_but_is_marked() -> void:
	var card := _of_rarity(Rarity.SECRET)
	assert_object(_duplicator(0.0).copy_of(card)).is_null()
	assert_bool(card.duplicated).is_true()
	assert_bool(card.is_copy).is_false()


func test_no_copies_of_copies_and_no_second_pass() -> void:
	var duplicator := _duplicator(1.0)
	var card := _of_rarity(Rarity.ULTRA_RARE)
	var copy := duplicator.copy_of(card)
	assert_object(duplicator.copy_of(copy)).is_null()
	assert_object(duplicator.copy_of(card)).is_null()
	assert_bool(copy.can_be_copied()).is_false()
	assert_bool(card.can_be_copied()).is_false()


func test_copies_lose_their_variants_unless_holo_ink() -> void:
	var card := _of_rarity(Rarity.LEGENDARY)
	card.holo = true
	card.full_art = true
	card.misprint = Card.Misprint.STATS
	var duplicator := _duplicator(1.0)
	duplicator.misprint_chance = 0.0
	var plain := duplicator.copy_of(card)
	assert_bool(plain.holo or plain.full_art).is_false()
	assert_int(plain.misprint).is_equal(Card.Misprint.NONE)
	card.duplicated = false
	duplicator.holo_ink = true
	var inked := duplicator.copy_of(card)
	assert_bool(inked.holo and inked.full_art).is_true()
	# L'Inchiostro tiene olografica e Full art, non l'errore di stampa.
	assert_int(inked.misprint).is_equal(Card.Misprint.NONE)


func test_one_copy_in_a_hundred_comes_out_misprinted() -> void:
	var duplicator := _duplicator(1.0, 42)
	var misprints := 0
	var kinds := {}
	for i in 20_000:
		var copy := duplicator.copy_of(_card(i % CardSetData.CARD_COUNT))
		if copy.misprint != Card.Misprint.NONE:
			misprints += 1
			kinds[copy.misprint] = true
	assert_int(misprints).is_between(150, 250)
	assert_int(kinds.size()).is_equal(3)


func test_the_chance_and_quality_ladders_follow_the_spec() -> void:
	assert_array(Balance.shared().duplicator_chances).is_equal([0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
	assert_array(Balance.shared().duplicator_qualities).is_equal([0.4, 0.5, 0.6, 0.7])
	assert_array(Balance.shared().duplicator_rates).is_equal([6, 15, 30])
	var duplicator := _duplicator(Balance.shared().duplicator_chances[0], 9)
	var copies := 0
	for i in 5_000:
		if duplicator.copy_of(_card(i % CardSetData.CARD_COUNT)) != null:
			copies += 1
	assert_int(copies).is_between(900, 1100)


func test_on_the_belt_originals_and_copies_both_come_out() -> void:
	var run := _run()
	_line(run)
	var queue: Array[Card] = []
	for i in 4:
		queue.append(_of_rarity(Rarity.RARE, i))
	var originals := queue.duplicate()
	_ticks(run, 4 * 110 + 60, _duplicator(1.0), queue)
	var out := _boxed(run)
	assert_int(out.size()).is_equal(8)
	assert_int(out.filter(func(c: Card) -> bool: return c.is_copy).size()).is_equal(4)
	for card: Card in originals:
		assert_bool(card in out).is_true()
		assert_bool(card.duplicated).is_true()


func test_mk1_takes_ten_seconds_a_card() -> void:
	var run := _run()
	var piece := _line(run)
	piece.goods.append(Goods.of_card(_of_rarity(Rarity.RARE)))
	var duplicator := _duplicator(1.0)
	_ticks(run, 99, duplicator)
	assert_int(piece.goods.size()).is_equal(1)
	_ticks(run, 1, duplicator)
	assert_int(piece.goods.size()).is_equal(2)
	# Mk3: 30 carte al minuto, una ogni 2 secondi.
	var fast := _run()
	var fast_piece := _line(fast)
	fast_piece.goods.append(Goods.of_card(_of_rarity(Rarity.RARE)))
	duplicator.rate = Balance.shared().duplicator_rates[2]
	_ticks(fast, 20, duplicator)
	assert_int(fast_piece.goods.size()).is_equal(2)


func test_copies_and_already_copied_originals_just_pass() -> void:
	var run := _run()
	_line(run)
	var copy := _duplicator(1.0).copy_of(_of_rarity(Rarity.LEGENDARY))
	var done := _of_rarity(Rarity.SECRET)
	done.duplicated = true
	var queue: Array[Card] = [copy, done]
	# Molto meno dei 10 secondi che servirebbero per fotocopiarle.
	_ticks(run, 40, _duplicator(1.0), queue)
	assert_array(_boxed(run)).contains_exactly([copy, done])


func test_two_duplicators_in_a_row_do_not_multiply_cards() -> void:
	var run := _run()
	_line(run)
	var queue: Array[Card] = []
	for i in 3:
		queue.append(_of_rarity(Rarity.ULTRA_RARE, i))
	_ticks(run, 3 * 110 + 60, _duplicator(1.0), queue)
	# Quello che è uscito dal primo rientra in un altro Duplicatore: passa tutto com'è.
	var first := _boxed(run)
	var again := _run()
	_line(again)
	var requeue: Array[Card] = first.duplicate()
	_ticks(again, 80, _duplicator(1.0), requeue)
	assert_array(_boxed(again)).contains_exactly(first)


func test_it_hands_out_in_turn_to_front_and_sides() -> void:
	var run := _run()
	_line(run, true)
	var queue: Array[Card] = []
	for i in 3:
		queue.append(_of_rarity(Rarity.RARE, i))
	_ticks(run, 3 * 110 + 80, _duplicator(1.0), queue)
	var total := 0
	for cell in [FRONT_BOX, Vector2i(-2, 6), Vector2i(3, 6)]:
		var count := _boxed(run, cell).size()
		assert_int(count).override_failure_message(str(cell)).is_greater(0)
		total += count
	assert_int(total).is_equal(6)


func test_without_a_way_out_it_holds_the_card_and_takes_no_more() -> void:
	var run := _run()
	run.layout.add("belt", FEED, 0)
	var piece := run.layout.add("duplicator", DUPLICATOR, 0)
	var queue: Array[Card] = [_of_rarity(Rarity.RARE), _of_rarity(Rarity.RARE, 1)]
	_ticks(run, 300, _duplicator(1.0), queue)
	assert_int(piece.goods.size()).is_equal(2)
	assert_bool(piece.goods[1].card.is_copy).is_true()
	assert_int(run.layout.piece_at(FEED).goods.size()).is_equal(1)


func test_the_run_duplicates_with_its_upgrades_and_its_saved_luck() -> void:
	var run := _run()
	_line(run)
	run.upgrades[Upgrades.DUPLICATOR_CHANCE_ID] = 5
	run.upgrades[Upgrades.DUPLICATOR_SPEED_ID] = 2
	run.upgrades[Upgrades.HOLO_INK_ID] = 1
	var duplicator := run.duplicator()
	assert_float(duplicator.chance).is_equal(0.7)
	assert_int(duplicator.rate).is_equal(30)
	assert_bool(duplicator.holo_ink).is_true()
	assert_object(duplicator.rng).is_same(run.rng)
	for i in 20:
		run.layout.piece_at(FEED).goods.clear()
		var feed := Goods.of_card(_of_rarity(Rarity.RARE, i % 10))
		feed.progress = BackroomSim.CELL_STEPS
		run.layout.piece_at(FEED).goods.append(feed)
		var twin := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
		for t in 25:
			run.advance_tick()
			twin.advance_tick()
		assert_dict(twin.to_dict()).is_equal(run.to_dict())
	var copies := _boxed(run).filter(func(c: Card) -> bool: return c.is_copy).size()
	assert_int(copies).is_between(6, 20)


func test_a_copy_is_worth_the_copy_quality_of_the_original() -> void:
	var run := _run()
	var card := _of_rarity(Rarity.LEGENDARY)
	var copy := card.photocopy(false)
	assert_int(run.market.price(copy)).is_equal(roundi(Market.base_price(card) * 0.4 * run.market.demand(card)))
	run.backroom_level = 6
	run.parts["duplicator"] = 1
	run.money = 100_000_000_00
	run.close_shops()
	run.arrive_home()
	run.close_report()
	assert_bool(run.buy_upgrade(Upgrades.DUPLICATOR_QUALITY_ID)).is_true()
	assert_float(run.market.copy_quality).is_equal(0.5)
	assert_int(run.market.price(copy)).is_equal(roundi(Market.base_price(card) * 0.5 * run.market.demand(card)))
	# Il valore della copia resta dopo un salvataggio.
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_float(back.market.copy_quality).is_equal(0.5)


func test_the_upgrades_need_a_duplicator_and_open_by_backroom() -> void:
	var run := _run()
	run.backroom_level = 4
	assert_bool(run.upgrade_open(Upgrades.DUPLICATOR_CHANCE_ID)).is_false()
	run.parts["duplicator"] = 1
	assert_bool(run.upgrade_open(Upgrades.DUPLICATOR_CHANCE_ID)).is_true()
	assert_bool(run.upgrade_open(Upgrades.DUPLICATOR_QUALITY_ID)).is_true()
	assert_bool(run.upgrade_open(Upgrades.DUPLICATOR_SPEED_ID)).is_false()
	assert_bool(run.upgrade_open(Upgrades.HOLO_INK_ID)).is_false()
	# Al Magazzino: probabilità fino al 40%, qualità fino al 60% (§9.0).
	assert_int(Upgrades.find(Upgrades.DUPLICATOR_CHANCE_ID).levels_open(4)).is_equal(2)
	assert_int(Upgrades.find(Upgrades.DUPLICATOR_QUALITY_ID).levels_open(4)).is_equal(2)
	assert_int(Upgrades.find(Upgrades.DUPLICATOR_QUALITY_ID).levels_open(5)).is_equal(2)
	assert_int(Upgrades.find(Upgrades.DUPLICATOR_SPEED_ID).levels_open(5)).is_equal(1)
	# Anche già piazzato vale.
	run.parts.erase("duplicator")
	run.layout.add("duplicator", DUPLICATOR, 0)
	assert_bool(run.upgrade_open(Upgrades.DUPLICATOR_CHANCE_ID)).is_true()
	run.backroom_level = 5
	assert_bool(run.upgrade_open(Upgrades.HOLO_INK_ID)).is_true()


func test_copies_never_enter_the_album_and_pass_the_collector() -> void:
	var album := Album.new()
	var copy := _of_rarity(Rarity.RARE).photocopy(false)
	assert_bool(album.can_add(copy)).is_false()
	assert_bool(album.add(copy)).is_false()


func test_fifty_copies_of_a_card_sell_in_one_load_and_saturate_the_market() -> void:
	var run := _run()
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.upgrades[Upgrades.VEHICLE_ID] = 2
	run._apply_fleet_upgrades()
	var original := _of_rarity(Rarity.LEGENDARY)
	for i in 50:
		run.bundle.append(original.photocopy(false))
	assert_int(run.load_bundle()).is_equal(50)
	var single := run.market.price(original.photocopy(false))
	var earned := run.depart_vehicle()
	assert_int(run.market.most_duplicates_today()).is_equal(50)
	assert_int(run.market.sold_today[Market.key(original)]).is_equal(50)
	# Contano per la saturazione: 50 copie valgono meno di 50 volte la prima.
	assert_int(earned).is_less(single * 50)
	assert_int(run.market.wholesale_price(original)).is_equal(roundi(run.market.price(original) * 0.5))
	# Il conteggio resta nel salvataggio e riparte col giorno nuovo.
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_int(back.market.most_duplicates_today()).is_equal(50)
	back.market.begin_day(back.day + 1)
	assert_int(back.market.most_duplicates_today()).is_equal(0)


func test_a_duplicator_holding_a_card_and_its_copy_is_a_valid_save() -> void:
	var run := _run()
	var piece := _line(run)
	var card := _of_rarity(Rarity.RARE)
	piece.goods.append(Goods.of_card(card))
	assert_bool(BackroomSim.holds_valid(piece)).is_true()
	piece.goods.append(Goods.of_card(card.photocopy(false)))
	assert_bool(BackroomSim.holds_valid(piece)).is_true()
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(back).is_not_null()
	piece.goods.append(Goods.of_card(_of_rarity(Rarity.RARE, 1)))
	assert_bool(BackroomSim.holds_valid(piece)).is_false()
