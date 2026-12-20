extends GdUnitTestSuite
## Lo Smistatore programmabile (SPEC §6.4): le tre cassette con gli adesivi, l'ordine, le
## configurazioni pronte, le uscite senza nastro, il posto prenotato nell'album, le regole che
## restano allo smontaggio e nel salvataggio.
## Le coordinate seguono `BackroomLayout`: il verso 0 va verso +z (il fondo), 1 verso +x.
## Lo smistatore di prova sta in (0, 5) girato verso +z: occupa x 0–1, z 5–7, prende da (0, 4);
## uscita sinistra (●) verso x = -1, destra (▲) verso x = 2, davanti (■) verso z = 8.

const SORTER := Vector2i(0, 5)
const FEED := Vector2i(0, 4)
const LEFT_BOX := Vector2i(-2, 6)
const RIGHT_BOX := Vector2i(3, 6)
const FRONT_BOX := Vector2i(0, 9)


func _run() -> Run:
	var run := Run.new_game(6868)
	run.backroom_level = 6
	return run


func _card(index: int) -> Card:
	return Card.new(CardSets.base_set(), index)


func _of_rarity(rarity: CardSetData.Rarity, offset := 0) -> Card:
	return _card(CardSets.base_set().first_index(rarity) + offset)


## Nastro → smistatore, con un nastro e una cassetta su ogni uscita. `left_belts` nastri in fila
## sull'uscita sinistra, così le carte ci restano un po'.
func _sorter(run: Run, left_belts := 1) -> BackroomLayout.Piece:
	run.layout.add("belt", FEED, 0)
	var sorter := run.layout.add("programmable_sorter", SORTER, 0)
	for i in left_belts:
		run.layout.add("belt", Vector2i(-1 - i, 6), 3)
	run.layout.add("card_box", Vector2i(-1 - left_belts, 6), 0)
	run.layout.add("belt", Vector2i(2, 6), 1)
	run.layout.add("card_box", RIGHT_BOX, 0)
	run.layout.add("belt", Vector2i(0, 8), 0)
	run.layout.add("card_box", FRONT_BOX, 0)
	return sorter


## Fa girare `ticks` tick mettendo sul nastro d'ingresso le cose di `queue`, appena c'è posto.
func _ticks(run: Run, ticks: int, queue: Array = []) -> void:
	for i in ticks:
		var belt := run.layout.piece_at(FEED)
		if not queue.is_empty() and belt.goods.size() < BackroomSim.BELT_SLOTS \
				and (belt.goods.is_empty() or belt.goods.back().progress >= BackroomSim.SPACING):
			var next: Variant = queue.pop_front()
			belt.goods.append(Goods.of_pack(next) if next is Pack else Goods.of_card(next))
		run.advance_tick()


func _in(run: Run, cell: Vector2i) -> Array:
	return run.layout.piece_at(cell).goods.map(func(g: Goods) -> Variant:
		return g.pack if g.is_pack() else g.card)


# --- le regole da sole ---------------------------------------------------------------------

const ALL: Array[bool] = [true, true, true]


func test_a_new_sorter_starts_from_album_first() -> void:
	var rules := SorterRules.new()
	assert_array(rules.exits).contains_exactly([0, 1, 2])
	assert_int(rules.stickers[0].size()).is_equal(1)
	assert_int(rules.stickers[0][0].kind).is_equal(SorterRules.Kind.MISSING)
	assert_int(rules.stickers[1][0].kind).is_equal(SorterRules.Kind.PRICE_MIN)
	assert_int(SorterRules.PRICE_STEPS[rules.stickers[1][0].value]).is_equal(500)


func test_more_stickers_on_a_box_mean_or() -> void:
	var rules := SorterRules.new()
	rules.apply(SorterRules.Preset.KEEP_TREASURES)
	var holo := _of_rarity(CardSetData.Rarity.COMMON)
	holo.holo = true
	assert_int(rules.box_for(_of_rarity(CardSetData.Rarity.SECRET), false, 0, ALL)).is_equal(0)
	assert_int(rules.box_for(holo, false, 0, ALL)).is_equal(0)
	assert_int(rules.box_for(_of_rarity(CardSetData.Rarity.ULTRA_RARE), false, 0, ALL)).is_equal(2)


func test_the_first_box_chooses_first_and_the_last_takes_the_rest() -> void:
	var rules := SorterRules.new()
	var missing_rich := _of_rarity(CardSetData.Rarity.LEGENDARY)
	assert_int(rules.box_for(missing_rich, true, 100_00, ALL)).is_equal(0)
	assert_int(rules.box_for(missing_rich, false, 100_00, ALL)).is_equal(1)
	assert_int(rules.box_for(missing_rich, false, 1_00, ALL)).is_equal(2)
	# Una bustina non ha niente da guardare: va nell'ultima.
	assert_int(rules.box_for(null, true, 0, ALL)).is_equal(2)


func test_every_preset_fills_its_boxes() -> void:
	var rules := SorterRules.new()
	rules.apply(SorterRules.Preset.RICH_WINDOW)
	assert_int(rules.stickers[0][0].kind).is_equal(SorterRules.Kind.RARITY_MIN)
	assert_int(rules.stickers[0][0].value).is_equal(CardSetData.Rarity.RARE)
	assert_int(rules.stickers[1][0].kind).is_equal(SorterRules.Kind.MISSING)
	rules.apply(SorterRules.Preset.KEEP_TREASURES)
	assert_int(rules.stickers[0].size()).is_equal(2)
	assert_bool(rules.stickers[1].is_empty()).is_true()
	rules.apply(SorterRules.Preset.ALL_AWAY)
	assert_bool(rules.stickers[0].is_empty() and rules.stickers[1].is_empty()).is_true()
	assert_int(rules.box_for(_of_rarity(CardSetData.Rarity.LEGENDARY), true, 100_00, ALL)).is_equal(2)


func test_the_last_box_has_no_stickers() -> void:
	var rules := SorterRules.new()
	assert_object(rules.add(2, SorterRules.Kind.COPY)).is_null()
	assert_object(rules.add(1, SorterRules.Kind.COPY)).is_not_null()
	assert_int(rules.stickers[1].size()).is_equal(2)
	rules.remove(1, 0)
	assert_int(rules.stickers[1][0].kind).is_equal(SorterRules.Kind.COPY)


func test_every_sticker_looks_at_its_own_thing() -> void:
	var copy := _of_rarity(CardSetData.Rarity.RARE)
	copy.is_copy = true
	var misprint := _of_rarity(CardSetData.Rarity.COMMON)
	misprint.misprint = Card.Misprint.ART
	var rare := _of_rarity(CardSetData.Rarity.RARE)
	var k := SorterRules.Kind
	assert_bool(SorterRules.Sticker.new(k.COPY).matches(copy, false, 0)).is_true()
	assert_bool(SorterRules.Sticker.new(k.COPY).matches(rare, false, 0)).is_false()
	assert_bool(SorterRules.Sticker.new(k.IN_ALBUM).matches(rare, false, 0)).is_true()
	assert_bool(SorterRules.Sticker.new(k.RARITY_MAX, CardSetData.Rarity.RARE).matches(rare, false, 0)).is_true()
	assert_bool(SorterRules.Sticker.new(k.RARITY_MAX, CardSetData.Rarity.UNCOMMON).matches(rare, false, 0)).is_false()
	var variant_art := SorterRules.Sticker.new(k.VARIANT, SorterRules.Variation.MISPRINT)
	assert_bool(variant_art.matches(misprint, false, 0)).is_true()
	assert_bool(SorterRules.Sticker.new(k.VARIANT, SorterRules.Variation.HOLO).matches(misprint, false, 0)).is_false()
	assert_bool(SorterRules.Sticker.new(k.PRICE_MAX).matches(rare, false, 1_00)).is_true()
	assert_bool(SorterRules.Sticker.new(k.PRICE_MAX).matches(rare, false, 1_01)).is_false()


func test_a_click_goes_round_and_the_wheel_stops_at_the_ends() -> void:
	var sticker := SorterRules.Sticker.new(SorterRules.Kind.RARITY_MIN)
	assert_int(sticker.value).is_equal(CardSetData.Rarity.RARE)
	sticker.shift(1)
	assert_int(sticker.value).is_equal(CardSetData.Rarity.ULTRA_RARE)
	sticker.value = CardSetData.Rarity.LEGENDARY
	sticker.shift(1, false)
	assert_int(sticker.value).is_equal(CardSetData.Rarity.LEGENDARY)
	sticker.shift(1)
	assert_int(sticker.value).is_equal(CardSetData.Rarity.COMMON)


func test_swapping_two_boxes_swaps_their_exits_and_keeps_the_stickers() -> void:
	var rules := SorterRules.new()
	rules.swap(0)
	assert_array(rules.exits).contains_exactly([1, 0, 2])
	assert_int(rules.stickers[0][0].kind).is_equal(SorterRules.Kind.MISSING)
	rules.swap(1)
	assert_array(rules.exits).contains_exactly([1, 2, 0])


func test_a_box_whose_exit_has_no_belt_takes_nothing() -> void:
	var rules := SorterRules.new()
	var card := _of_rarity(CardSetData.Rarity.COMMON)
	assert_int(rules.box_for(card, true, 0, [false, true, true])).is_equal(2)
	# E senza nastro sull'ultima, una carta che nessuno vuole non ha dove andare.
	assert_int(rules.box_for(card, false, 0, [true, true, false])).is_equal(-1)
	assert_int(rules.box_for(card, true, 0, [true, true, false])).is_equal(0)


# --- nella simulazione ---------------------------------------------------------------------

func test_each_card_goes_to_the_box_that_wants_it() -> void:
	var run := _run()
	_sorter(run)
	var owned_cheap := _of_rarity(CardSetData.Rarity.COMMON)
	var owned_rich := _of_rarity(CardSetData.Rarity.ULTRA_RARE)
	run.album.add(owned_cheap)
	run.album.add(owned_rich)
	var missing := _of_rarity(CardSetData.Rarity.COMMON, 1)
	var pack := Pack.new(CardSets.base_set(), 3)
	_ticks(run, 150, [Card.new(owned_cheap.card_set, owned_cheap.index), missing,
			Card.new(owned_rich.card_set, owned_rich.index), pack])
	assert_array(_in(run, LEFT_BOX)).contains_exactly([missing])
	assert_int(_in(run, RIGHT_BOX).size()).is_equal(1)
	assert_int((_in(run, RIGHT_BOX)[0] as Card).index).is_equal(owned_rich.index)
	# Il resto davanti: la carta comune già nell'album; la bustina si ferma alla cassetta carte,
	# che non prende bustine, ma sul nastro giusto.
	assert_int(_in(run, FRONT_BOX).size()).is_equal(1)
	assert_object(run.layout.piece_at(Vector2i(0, 8)).goods[0].pack).is_same(pack)


func test_the_tray_takes_the_colour_of_the_exit_and_keeps_it_on_the_belt() -> void:
	var run := _run()
	_sorter(run)
	var belt := run.layout.piece_at(Vector2i(-1, 6))
	var queue: Array = [_of_rarity(CardSetData.Rarity.COMMON, 2)]
	for i in 60:
		_ticks(run, 1, queue)
		if not belt.goods.is_empty():
			break
	assert_int(belt.goods.size()).is_equal(1)
	assert_int(belt.goods[0].tray).is_equal(0)
	# Arrivata nella cassetta carte, il vassoio non c'è più.
	_ticks(run, 40)
	assert_int(run.layout.piece_at(LEFT_BOX).goods[0].tray).is_equal(-1)


func test_a_card_that_left_for_the_album_books_its_place() -> void:
	var run := _run()
	# Nastri lunghi sull'uscita sinistra: la prima carta ci sta ancora quando arriva la seconda.
	_sorter(run, 4)
	var first := _of_rarity(CardSetData.Rarity.COMMON, 3)
	var twin := Card.new(first.card_set, first.index)
	_ticks(run, 30, [first, twin])
	assert_bool(run.layout.piece_at(Vector2i(-1, 6)).goods.any(func(g: Goods) -> bool:
		return g.reserved) or run.layout.piece_at(Vector2i(-2, 6)).goods.any(
		func(g: Goods) -> bool: return g.reserved)).is_true()
	_ticks(run, 150)
	assert_array(_in(run, Vector2i(-5, 6))).contains_exactly([first])
	assert_array(_in(run, FRONT_BOX)).contains_exactly([twin])


func test_changing_the_rules_does_not_turn_a_card_that_already_has_its_tray() -> void:
	var run := _run()
	var sorter := _sorter(run)
	var card := _of_rarity(CardSetData.Rarity.COMMON, 4)
	for i in 30:
		_ticks(run, 1, [card] if i == 0 else [])
		if not sorter.goods.is_empty():
			break
	assert_int(sorter.goods.size()).is_equal(1)
	assert_int(sorter.goods[0].tray).is_equal(0)
	sorter.rules.apply(SorterRules.Preset.ALL_AWAY)
	_ticks(run, 60)
	assert_array(_in(run, LEFT_BOX)).contains_exactly([card])
	# Le carte dopo invece seguono le regole nuove, subito.
	var next := _of_rarity(CardSetData.Rarity.COMMON, 5)
	_ticks(run, 60, [next])
	assert_array(_in(run, FRONT_BOX)).contains_exactly([next])


func test_with_its_exit_full_the_sorter_waits() -> void:
	var run := _run()
	_sorter(run)
	var box := run.layout.piece_at(LEFT_BOX)
	while box.goods.size() < BackroomSim.CARD_BOX_SLOTS:
		box.goods.append(Goods.of_card(_card(0)))
	var cards: Array = []
	for i in 6:
		cards.append(_of_rarity(CardSetData.Rarity.COMMON, 6 + i))
	_ticks(run, 200, cards)
	# Tutte mancano nell'album: nessuna va altrove, la linea si ferma.
	assert_bool(_in(run, FRONT_BOX).is_empty()).is_true()
	assert_bool(_in(run, RIGHT_BOX).is_empty()).is_true()
	assert_int(run.programmable_sorter(SORTER).goods.size()).is_equal(1)


func test_an_exit_without_a_belt_is_skipped() -> void:
	var run := _run()
	_sorter(run)
	run.layout.remove(run.layout.piece_at(Vector2i(-1, 6)))
	var sorter := run.programmable_sorter(SORTER)
	assert_array(run.layout.usable_exits(sorter)).contains_exactly([false, true, true])
	var missing := _of_rarity(CardSetData.Rarity.COMMON, 12)
	_ticks(run, 80, [missing])
	assert_array(_in(run, FRONT_BOX)).contains_exactly([missing])


func test_the_box_names_come_from_the_end_of_the_belt() -> void:
	var run := _run()
	var sorter := _sorter(run)
	assert_str(SorterRules.exit_name_key(run.layout, sorter, 0)).is_equal("MACHINE_CARD_BOX")
	run.layout.remove(run.layout.piece_at(RIGHT_BOX))
	assert_str(SorterRules.exit_name_key(run.layout, sorter, 1)).is_equal("SORTER_DEST_BELT")
	run.layout.add("collector", Vector2i(3, 6), 1)
	assert_str(SorterRules.exit_name_key(run.layout, sorter, 1)).is_equal("SORTER_DEST_COLLECTION")
	run.layout.remove(run.layout.piece_at(Vector2i(0, 8)))
	assert_str(SorterRules.exit_name_key(run.layout, sorter, 2)).is_equal("")


func test_a_dismantled_sorter_remembers_its_rules() -> void:
	var run := Run.new_game(68)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.backroom_level = 6
	run.parts[BackroomSim.PROGRAMMABLE_SORTER_ID] = 1
	var placed := run.place_part(BackroomSim.PROGRAMMABLE_SORTER_ID, SORTER, 0)
	assert_object(placed).is_not_null()
	placed.rules.apply(SorterRules.Preset.KEEP_TREASURES)
	placed.rules.swap(1)
	assert_str(run.dismantle(SORTER)).is_equal(BackroomSim.PROGRAMMABLE_SORTER_ID)
	var again := run.place_part(BackroomSim.PROGRAMMABLE_SORTER_ID, Vector2i(3, 3), 1)
	assert_int(again.rules.stickers[0].size()).is_equal(2)
	assert_array(again.rules.exits).contains_exactly([0, 2, 1])
	# Uno nuovo, senza niente da ricordare, parte da "Prima l'album".
	run.parts[BackroomSim.PROGRAMMABLE_SORTER_ID] = 1
	var fresh := run.place_part(BackroomSim.PROGRAMMABLE_SORTER_ID, SORTER, 0)
	assert_int(fresh.rules.stickers[0][0].kind).is_equal(SorterRules.Kind.MISSING)


func test_rules_trays_and_memory_survive_a_save() -> void:
	var run := _run()
	var sorter := _sorter(run, 3)
	sorter.rules.apply(SorterRules.Preset.RICH_WINDOW)
	sorter.rules.add(0, SorterRules.Kind.PRICE_MAX).shift(2)
	sorter.rules.swap(0)
	run.sorter_memory.append(SorterRules.new())
	_ticks(run, 25, [_of_rarity(CardSetData.Rarity.ULTRA_RARE), _of_rarity(CardSetData.Rarity.COMMON, 20)])
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(loaded).is_not_null()
	assert_str(JSON.stringify(loaded.to_dict())).is_equal(JSON.stringify(run.to_dict()))
	_ticks(run, 100)
	_ticks(loaded, 100)
	assert_str(JSON.stringify(loaded.to_dict())).is_equal(JSON.stringify(run.to_dict()))
	assert_int(loaded.sorter_memory.size()).is_equal(1)


func test_a_load_with_a_broken_sticker_is_refused() -> void:
	var run := _run()
	_sorter(run)
	var dict := run.to_dict()
	for item: Dictionary in dict["layout"]:
		if item["id"] == BackroomSim.PROGRAMMABLE_SORTER_ID:
			item["rules"]["stickers"][0][0]["value"] = 99
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(dict)))).is_null()
