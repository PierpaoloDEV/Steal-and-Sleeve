extends GdUnitTestSuite
## I macchinari del livello 3 dentro la simulazione (SPEC §6.3, §6.4, §7.4): splitter, unione,
## smistatore per rarità e Raccoglitore, con i flussi che passano da loro.
## Le coordinate seguono `BackroomLayout`: il verso 0 va verso +z (il fondo), 1 verso +x.


func _run() -> Run:
	var run := Run.new_game(6767)
	run.backroom_level = 6
	return run


## La carta numero `index` del set base.
func _card(index: int) -> Card:
	return Card.new(CardSets.base_set(), index)


## Una carta del set base della rarità `rarity`.
func _of_rarity(rarity: CardSetData.Rarity) -> Card:
	return _card(CardSets.base_set().first_index(rarity))


## Fa girare `ticks` tick; a ogni tick mette la prima carta di ogni fila di `feeds` sul suo nastro,
## se c'è posto: `feeds` è cella del nastro → carte ancora da mettere.
func _ticks(run: Run, ticks: int, feeds := {}) -> void:
	for i in ticks:
		for cell: Vector2i in feeds:
			var queue: Array = feeds[cell]
			var belt := run.layout.piece_at(cell)
			if queue.is_empty() or belt.goods.size() >= BackroomSim.BELT_SLOTS:
				continue
			if not belt.goods.is_empty() and belt.goods.back().progress < BackroomSim.SPACING:
				continue
			belt.goods.append(Goods.of_card(queue.pop_front()))
		run.advance_tick()


func _cards_in(run: Run, cell: Vector2i) -> Array:
	return run.layout.piece_at(cell).goods.map(func(g: Goods) -> Card: return g.card)


func _fill_box(run: Run, cell: Vector2i) -> void:
	var box := run.layout.piece_at(cell)
	while box.goods.size() < BackroomSim.CARD_BOX_SLOTS:
		box.goods.append(Goods.of_card(_card(0)))


# --- splitter ------------------------------------------------------------------------------

## Nastro → splitter, con un nastro e una cassetta su ogni lato.
func _splitter(run: Run) -> void:
	run.layout.add("belt", Vector2i(0, 4), 0)
	run.layout.add("splitter", Vector2i(0, 5), 0)
	run.layout.add("belt", Vector2i(1, 5), 1)
	run.layout.add("card_box", Vector2i(2, 5), 0)
	run.layout.add("belt", Vector2i(-1, 5), 3)
	run.layout.add("card_box", Vector2i(-2, 5), 0)


func test_the_splitter_sends_one_thing_each_way() -> void:
	var run := _run()
	_splitter(run)
	var cards: Array = []
	for i in 20:
		cards.append(_card(i))
	_ticks(run, 200, {Vector2i(0, 4): cards.duplicate()})
	var right := _cards_in(run, Vector2i(2, 5))
	var left := _cards_in(run, Vector2i(-2, 5))
	assert_int(right.size()).is_equal(10)
	assert_int(left.size()).is_equal(10)
	# Una di qua e una di là, nell'ordine in cui arrivano.
	var first := right if right.has(cards[0]) else left
	var second := left if first == right else right
	for i in 10:
		assert_object(first[i]).is_same(cards[2 * i])
		assert_object(second[i]).is_same(cards[2 * i + 1])


func test_with_one_side_full_the_splitter_sends_everything_the_other_way() -> void:
	var run := _run()
	_splitter(run)
	_fill_box(run, Vector2i(2, 5))
	var cards: Array = []
	for i in 20:
		cards.append(_card(i))
	_ticks(run, 250, {Vector2i(0, 4): cards})
	# Il nastro verso la cassetta piena si riempie con due carte, poi va tutto dall'altro lato.
	assert_int(run.layout.piece_at(Vector2i(1, 5)).goods.size()).is_equal(BackroomSim.BELT_SLOTS)
	assert_int(_cards_in(run, Vector2i(-2, 5)).size()).is_equal(20 - BackroomSim.BELT_SLOTS)


func test_the_splitter_only_takes_from_behind() -> void:
	var run := _run()
	run.layout.add("splitter", Vector2i(0, 5), 0)
	# Un nastro che arriva dal davanti: lo splitter non lo prende e il nastro resta fermo.
	run.layout.add("belt", Vector2i(0, 6), 2)
	_ticks(run, 50, {Vector2i(0, 6): [_card(1)]})
	assert_array(run.layout.piece_at(Vector2i(0, 5)).goods).is_empty()
	assert_int(run.layout.piece_at(Vector2i(0, 6)).goods.size()).is_equal(1)


# --- unione --------------------------------------------------------------------------------

func test_the_merger_joins_two_flows_taking_in_turn() -> void:
	var run := _run()
	run.layout.add("belt", Vector2i(0, 4), 0)
	run.layout.add("belt", Vector2i(-1, 5), 1)
	run.layout.add("merger", Vector2i(0, 5), 0)
	run.layout.add("belt", Vector2i(0, 6), 0)
	run.layout.add("card_box", Vector2i(0, 7), 0)
	var behind: Array = []
	var aside: Array = []
	for i in 40:
		behind.append(_card(i))
		aside.append(_card(40 + i))
	# Il nastro d'uscita porta 2 oggetti/s (le prime carte arrivano dopo 2 s): le due file
	# aspettano e l'unione prende a turno.
	_ticks(run, 100, {Vector2i(0, 4): behind.duplicate(), Vector2i(-1, 5): aside.duplicate()})
	var got := _cards_in(run, Vector2i(0, 7))
	var from_behind := got.filter(func(c: Card) -> bool: return behind.has(c)).size()
	var from_aside := got.filter(func(c: Card) -> bool: return aside.has(c)).size()
	assert_int(from_behind + from_aside).is_between(15, 18)
	assert_int(absi(from_behind - from_aside)).is_less_equal(1)


func test_the_merger_does_not_take_from_the_front() -> void:
	var run := _run()
	run.layout.add("merger", Vector2i(0, 5), 0)
	run.layout.add("belt", Vector2i(0, 6), 2)
	_ticks(run, 50, {Vector2i(0, 6): [_card(1)]})
	assert_array(run.layout.piece_at(Vector2i(0, 5)).goods).is_empty()


# --- smistatore per rarità -----------------------------------------------------------------

## Nastro → smistatore 2×2: davanti nastro e cassetta per il resto, a destra per le rare.
func _sorter(run: Run) -> void:
	run.layout.add("belt", Vector2i(0, 4), 0)
	run.layout.add("rarity_sorter", Vector2i(0, 5), 0)
	run.layout.add("belt", Vector2i(0, 7), 0)
	run.layout.add("card_box", Vector2i(0, 8), 0)
	run.layout.add("belt", Vector2i(2, 5), 1)
	run.layout.add("card_box", Vector2i(3, 5), 0)


func test_the_rarity_sorter_sends_cards_from_its_threshold_up_to_the_side() -> void:
	var run := _run()
	_sorter(run)
	var common := _of_rarity(CardSetData.Rarity.COMMON)
	var uncommon := _of_rarity(CardSetData.Rarity.UNCOMMON)
	var rare := _of_rarity(CardSetData.Rarity.RARE)
	var legendary := _of_rarity(CardSetData.Rarity.LEGENDARY)
	_ticks(run, 100, {Vector2i(0, 4): [common, rare, uncommon, legendary]})
	# Uno smistatore nuovo ha la soglia a Rara.
	assert_array(_cards_in(run, Vector2i(3, 5))).contains_exactly([rare, legendary])
	assert_array(_cards_in(run, Vector2i(0, 8))).contains_exactly([common, uncommon])


func test_a_higher_threshold_keeps_more_cards_on_the_main_line() -> void:
	var run := _run()
	_sorter(run)
	assert_int(run.cycle_sorter_threshold(Vector2i(1, 6))).is_equal(CardSetData.Rarity.ULTRA_RARE)
	var rare := _of_rarity(CardSetData.Rarity.RARE)
	var ultra := _of_rarity(CardSetData.Rarity.ULTRA_RARE)
	_ticks(run, 100, {Vector2i(0, 4): [rare, ultra]})
	assert_array(_cards_in(run, Vector2i(3, 5))).contains_exactly([ultra])
	assert_array(_cards_in(run, Vector2i(0, 8))).contains_exactly([rare])


func test_the_threshold_goes_round_from_uncommon_to_legendary() -> void:
	var run := _run()
	_sorter(run)
	var seen: Array[int] = []
	for i in 5:
		seen.append(run.cycle_sorter_threshold(Vector2i(0, 5)))
	assert_array(seen).contains_exactly([CardSetData.Rarity.ULTRA_RARE, CardSetData.Rarity.SECRET,
			CardSetData.Rarity.LEGENDARY, CardSetData.Rarity.UNCOMMON, CardSetData.Rarity.RARE])
	assert_int(run.cycle_sorter_threshold(Vector2i(0, 4))).is_equal(-1)


func test_with_its_way_full_the_sorter_waits_instead_of_sending_the_card_elsewhere() -> void:
	var run := _run()
	_sorter(run)
	_fill_box(run, Vector2i(3, 5))
	# Due rare riempiono il nastro verso la cassetta piena; la terza resta nello smistatore.
	var rares: Array = []
	for i in 3:
		rares.append(_of_rarity(CardSetData.Rarity.RARE))
	var common := _of_rarity(CardSetData.Rarity.COMMON)
	_ticks(run, 100, {Vector2i(0, 4): rares + [common]})
	assert_array(_cards_in(run, Vector2i(1, 5))).contains_exactly([rares[2]])
	assert_array(_cards_in(run, Vector2i(0, 8))).is_empty()
	assert_array(_cards_in(run, Vector2i(0, 4))).contains_exactly([common])


func test_both_sides_of_the_sorter_take_the_rare_cards_in_turn() -> void:
	var run := _run()
	_sorter(run)
	run.layout.add("belt", Vector2i(-1, 6), 3)
	run.layout.add("card_box", Vector2i(-2, 6), 0)
	var rares: Array = []
	for i in 6:
		rares.append(_of_rarity(CardSetData.Rarity.RARE))
	_ticks(run, 100, {Vector2i(0, 4): rares})
	assert_int(_cards_in(run, Vector2i(3, 5)).size()).is_equal(3)
	assert_int(_cards_in(run, Vector2i(-2, 6)).size()).is_equal(3)


# --- Raccoglitore --------------------------------------------------------------------------

## Nastro → Raccoglitore 1×2 → nastro → cassetta.
func _collector(run: Run, belt_ahead := true) -> void:
	run.layout.add("belt", Vector2i(0, 4), 0)
	run.layout.add("collector", Vector2i(0, 5), 0)
	if belt_ahead:
		run.layout.add("belt", Vector2i(0, 7), 0)
		run.layout.add("card_box", Vector2i(0, 8), 0)


func test_the_collector_files_missing_cards_and_lets_the_others_through() -> void:
	var run := _run()
	_collector(run)
	run.album.add(_card(3))
	var copy := _card(5)
	copy.is_copy = true
	var new_one := _card(1)
	var double := _card(3)
	_ticks(run, 100, {Vector2i(0, 4): [new_one, double, copy]})
	assert_array(run.album.cards_at(CardSets.base_set().id, 1)).contains_exactly([new_one])
	assert_bool(run.album.is_missing(_card(5))).is_true()
	assert_array(_cards_in(run, Vector2i(0, 8))).contains_exactly([double, copy])
	var news := run.take_collector_news()
	assert_array(news.cards).contains_exactly([new_one])
	assert_array(run.take_collector_news().cards).is_empty()


func test_a_card_sent_to_the_collector_books_its_place() -> void:
	var run := _run()
	_collector(run)
	var first := _card(7)
	var second := _card(7)
	_ticks(run, 100, {Vector2i(0, 4): [first, second]})
	assert_array(run.album.cards_at(CardSets.base_set().id, 7)).contains_exactly([first])
	assert_array(_cards_in(run, Vector2i(0, 8))).contains_exactly([second])


func test_alone_on_the_line_the_collector_also_keeps_missing_variants() -> void:
	var run := _run()
	_collector(run)
	run.album.add(_card(2))
	var holo := _card(2)
	holo.holo = true
	_ticks(run, 60, {Vector2i(0, 4): [holo]})
	assert_int(run.album.cards_at(CardSets.base_set().id, 2).size()).is_equal(2)
	assert_array(_cards_in(run, Vector2i(0, 8))).is_empty()


func test_without_a_belt_ahead_the_collector_stops_at_the_first_card_to_let_through() -> void:
	var run := _run()
	_collector(run, false)
	run.album.add(_card(3))
	var double := _card(3)
	var new_one := _card(4)
	_ticks(run, 100, {Vector2i(0, 4): [double, new_one]})
	assert_array(_cards_in(run, Vector2i(0, 5))).contains_exactly([double])
	# Si è fermato: la carta nuova aspetta sul nastro e non entra nell'album.
	assert_array(_cards_in(run, Vector2i(0, 4))).contains_exactly([new_one])
	assert_bool(run.album.is_missing(new_one)).is_true()


func test_with_the_belt_ahead_full_the_collector_stops() -> void:
	var run := _run()
	_collector(run, false)
	# Il nastro davanti va contro il muro: si riempie con due carte.
	run.layout.add("belt", Vector2i(0, 7), 0)
	run.album.add(_card(3))
	var queue: Array = []
	for i in 4:
		queue.append(_card(3))
	var new_one := _card(9)
	queue.append(new_one)
	_ticks(run, 150, {Vector2i(0, 4): queue})
	assert_int(run.layout.piece_at(Vector2i(0, 7)).goods.size()).is_equal(2)
	assert_int(run.layout.piece_at(Vector2i(0, 5)).goods.size()).is_equal(1)
	assert_bool(run.album.is_missing(new_one)).is_true()


func test_the_collector_completes_a_set_like_a_hand_would() -> void:
	var run := _run()
	_collector(run)
	for i in range(1, CardSetData.CARD_COUNT):
		run.album.add(_card(i))
	_ticks(run, 60, {Vector2i(0, 4): [_card(0)]})
	assert_bool(run.album.is_complete(CardSets.base_set())).is_true()
	assert_array(run.sets_completed_since_report).contains_exactly([CardSets.base_set().id])
	assert_array(run.take_collector_news().sets).contains_exactly([CardSets.base_set().id])
	# Una variante dopo non lo completa di nuovo.
	var holo := _card(0)
	holo.holo = true
	_ticks(run, 60, {Vector2i(0, 4): [holo]})
	assert_array(run.sets_completed_since_report).contains_exactly([CardSets.base_set().id])


# --- salvataggio e determinismo ------------------------------------------------------------

## Baia → scrivania → splitter: da un lato il Raccoglitore, dall'altro lo smistatore per rarità.
func _factory() -> Run:
	var run := _run()
	run.upgrades[Upgrades.UNPACKER_ID] = 1
	run.upgrades[Upgrades.UNPACKER_SPEED_ID] = 4
	run.layout.add("loading_bay", Vector2i(0, 2), 0)
	run.layout.add("belt", Vector2i(0, 4), 0)
	run.layout.add("belt", Vector2i(0, 5), 0)
	run.layout.add("unpacker_desk", Vector2i(0, 6), 0)
	run.layout.add("belt", Vector2i(2, 6), 1)
	run.layout.add("splitter", Vector2i(3, 6), 1)
	run.layout.add("belt", Vector2i(4, 6), 1)
	run.layout.add("collector", Vector2i(5, 6), 1)
	run.layout.add("belt", Vector2i(7, 6), 1)
	run.layout.add("card_box", Vector2i(8, 6), 0)
	run.layout.add("belt", Vector2i(3, 7), 0)
	run.layout.add("rarity_sorter", Vector2i(3, 8), 0)
	run.layout.add("card_box", Vector2i(3, 10), 0)
	run.layout.add("card_box", Vector2i(5, 8), 0)
	for i in 12:
		run.deposit.append(Pack.new(CardSets.base_set(), 500 + i))
	return run


func test_the_level_three_machines_give_the_same_result_through_a_save() -> void:
	var straight := _factory()
	straight.cycle_sorter_threshold(Vector2i(3, 8))
	_ticks(straight, 900)
	var saved := _factory()
	saved.cycle_sorter_threshold(Vector2i(3, 8))
	_ticks(saved, 413)
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(saved.to_dict())))
	assert_object(loaded).is_not_null()
	assert_int(loaded.layout.piece_at(Vector2i(3, 8)).threshold).is_equal(CardSetData.Rarity.ULTRA_RARE)
	_ticks(loaded, 900 - 413)
	assert_str(JSON.stringify(loaded.to_dict())).is_equal(JSON.stringify(straight.to_dict()))
	# E le carte sono arrivate dappertutto: nell'album, oltre il Raccoglitore e nello smistatore.
	assert_int(straight.album.count()).is_greater(0)
	var sorted := straight.layout.piece_at(Vector2i(3, 10)).goods.size() \
			+ straight.layout.piece_at(Vector2i(5, 8)).goods.size()
	assert_int(sorted).is_greater(0)


func test_a_load_with_two_things_in_a_splitter_is_refused() -> void:
	var run := _run()
	run.layout.add("splitter", Vector2i(0, 5), 0)
	var dict := run.to_dict()
	var goods := Goods.of_card(_card(1))
	dict["layout"][0]["goods"] = [goods.to_dict(), goods.to_dict()]
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(dict)))).is_null()
