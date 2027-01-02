extends GdUnitTestSuite
## Le carte e le bustine (SPEC §7.1, §7.2): stesso seed stesse carte, probabilità della
## tabella, ~4 € a bustina nel set base, e quello che si salva di una carta.

## Bustine aperte per i test statistici: abbastanza perché le rarità più rare si vedano.
const SAMPLE := 50_000

const Rarity := CardSetData.Rarity


func _base() -> CardSetData:
	return CardSets.base_set()


## Un set uguale al set base ma caricato a parte: nessuna cache in comune.
func _fresh_base() -> CardSetData:
	var card_set := CardSetData.new()
	card_set.id = _base().id
	card_set.level = _base().level
	card_set.card_seed = _base().card_seed
	return card_set


func _cards_of(card_set: CardSetData) -> Array:
	return range(CardSetData.CARD_COUNT).map(func(i: int) -> Array:
		var info := card_set.card(i)
		return [info.name, info.title, info.element, info.attack, info.defense])


func _pack_cards(pack: Pack) -> Array:
	return pack.cards.map(func(c: Card) -> Dictionary: return c.to_dict())


func test_the_base_set_has_120_cards_split_by_rarity() -> void:
	var card_set := _base()
	assert_str(card_set.id).is_equal("CON")
	var counts := [0, 0, 0, 0, 0, 0]
	for i in CardSetData.CARD_COUNT:
		counts[card_set.rarity_of(i)] += 1
	assert_array(counts).is_equal([48, 32, 22, 10, 6, 2])
	assert_int(card_set.first_index(Rarity.LEGENDARY)).is_equal(118)


func test_higher_levels_have_more_secrets_and_legendaries() -> void:
	for level: int in CardSetData.RARITY_COUNTS:
		var counts: Array = CardSetData.RARITY_COUNTS[level]
		assert_int(counts.reduce(func(a: int, b: int) -> int: return a + b)) \
				.override_failure_message("livello %d" % level).is_equal(
				5 if level == CardSetData.UNIQUE_LEVEL else CardSetData.CARD_COUNT)
	assert_array(CardSetData.RARITY_COUNTS[5]).is_equal([40, 32, 22, 10, 10, 6])


func test_same_seed_same_cards() -> void:
	assert_array(_cards_of(_fresh_base())).is_equal(_cards_of(_base()))
	var other := _fresh_base()
	other.card_seed += 1
	assert_array(_cards_of(other)).is_not_equal(_cards_of(_base()))


func test_the_first_city_is_the_same_in_every_game() -> void:
	var one := Run.new_game(1)
	var two := Run.new_game(987_654_321)
	var set_one := one.shops[0].data.sold_set()
	var set_two := two.shops[0].data.sold_set()
	assert_int(set_one.card_seed).is_equal(set_two.card_seed)
	assert_array(_cards_of(set_one)).is_equal(_cards_of(_fresh_base()))


func test_names_never_repeat_and_each_title_is_on_12_cards() -> void:
	var names := {}
	var titles := {}
	for i in CardSetData.CARD_COUNT:
		var info := _base().card(i)
		names[info.name] = true
		titles[info.title] = titles.get(info.title, 0) + 1
	assert_int(names.size()).is_equal(CardSetData.CARD_COUNT)
	assert_int(titles.size()).is_equal(CardSetData.TITLE_COUNT)
	for title: int in titles:
		assert_int(titles[title]).is_equal(12)


func test_a_pack_has_three_commons_a_wildcard_and_a_rare_slot() -> void:
	for pack_seed in 200:
		var pack := Pack.new(_base(), pack_seed)
		assert_int(pack.cards.size()).is_equal(5)
		if pack.golden:
			continue
		for slot in Pack.COMMONS:
			assert_int(pack.cards[slot].rarity()).is_equal(Rarity.COMMON)
		assert_int(pack.cards[4].rarity()).is_greater_equal(Rarity.UNCOMMON)


func test_same_pack_seed_same_cards() -> void:
	assert_array(_pack_cards(Pack.new(_base(), 77))).is_equal(_pack_cards(Pack.new(_base(), 77)))
	assert_array(_pack_cards(Pack.new(_base(), 77))).is_not_equal(_pack_cards(Pack.new(_base(), 78)))


## Quante volte è uscito qualcosa rispetto a quante ce ne si aspettava: dentro 4,5 deviazioni
## standard. I seed sono fissi, quindi il test dà sempre lo stesso risultato.
func _assert_odds(seen: int, trials: int, chance: float, what: String) -> void:
	var expected := trials * chance
	var margin := 4.5 * sqrt(trials * chance * (1.0 - chance)) + 1.0
	assert_float(float(seen)).override_failure_message(
			"%s: %d su %d, attese %.1f ± %.1f" % [what, seen, trials, expected, margin]) \
			.is_between(expected - margin, expected + margin)


func test_odds_match_the_table() -> void:
	var wildcard := [0, 0, 0, 0, 0, 0]
	var rare_slot := [0, 0, 0, 0, 0, 0]
	var golden_cards := [0, 0, 0, 0, 0, 0]
	var golden := 0
	var cards := 0
	var holo := 0
	var misprints := 0
	var high := 0
	var full_art := 0
	for pack_seed in SAMPLE:
		var pack := Pack.new(_base(), pack_seed)
		if pack.golden:
			golden += 1
			for card in pack.cards:
				golden_cards[card.rarity()] += 1
		else:
			wildcard[pack.cards[3].rarity()] += 1
			rare_slot[pack.cards[4].rarity()] += 1
		for card in pack.cards:
			cards += 1
			holo += int(card.holo)
			misprints += int(card.misprint != Card.Misprint.NONE)
			if card.rarity() >= Rarity.SECRET:
				high += 1
				full_art += int(card.full_art)
			else:
				assert_bool(card.full_art).is_false()
	_assert_odds(golden, SAMPLE, Pack.GOLDEN_CHANCE, "Bustine d'oro")
	for rarity in Rarity.values():
		var label: String = Rarity.keys()[rarity]
		_assert_odds(wildcard[rarity], SAMPLE - golden, Pack.WILDCARD_ODDS[rarity], "jolly " + label)
		_assert_odds(rare_slot[rarity], SAMPLE - golden, Pack.RARE_SLOT_ODDS[rarity], "slot raro " + label)
		_assert_odds(golden_cards[rarity], golden * 5, Pack.GOLDEN_ODDS[rarity], "oro " + label)
	_assert_odds(holo, cards, Pack.HOLO_CHANCE, "olografiche")
	_assert_odds(misprints, cards, Pack.MISPRINT_CHANCE, "errori di stampa")
	_assert_odds(full_art, high, Pack.FULL_ART_CHANCE, "Full art")


func test_a_base_set_pack_is_worth_about_4_euros() -> void:
	var total := 0.0
	for pack_seed in SAMPLE:
		for card in Pack.new(_base(), pack_seed).cards:
			total += Market.base_price(card)
	var average := total / SAMPLE / 100.0
	assert_float(average).override_failure_message("media %.2f €" % average).is_between(3.7, 4.3)


func test_variants_multiply_together() -> void:
	var card := Card.new(_base(), _base().first_index(Rarity.LEGENDARY))
	assert_float(card.variant_multiplier()).is_equal(1.0)
	card.holo = true
	card.full_art = true
	assert_float(card.variant_multiplier()).is_equal(6.0)
	card.misprint = Card.Misprint.ART
	assert_float(card.variant_multiplier()).is_equal(42.0)


func test_a_card_saves_as_set_index_variants_copy_duplicated_paid_stamp() -> void:
	var card := Card.new(_base(), 37)
	card.holo = true
	card.misprint = Card.Misprint.STATS
	card.is_copy = true
	card.paid = true
	var saved := card.to_dict()
	assert_array(saved.keys()).contains_exactly_in_any_order(
			["set", "index", "holo", "full_art", "misprint", "copy", "duplicated", "paid", "stamp"])
	var data := SaveReader.new(JSON.parse_string(JSON.stringify(saved)))
	var back := Card.from_reader(data)
	assert_bool(data.broken).is_false()
	assert_dict(back.to_dict()).is_equal(saved)
	assert_bool(back.same_as(card)).is_true()


func test_a_card_from_an_unknown_set_is_broken() -> void:
	var saved := Card.new(_base(), 3).to_dict()
	saved["set"] = "ZZZ"
	var data := SaveReader.new(saved)
	Card.from_reader(data)
	assert_bool(data.broken).is_true()
	saved["set"] = "CON"
	saved["index"] = 120
	data = SaveReader.new(saved)
	Card.from_reader(data)
	assert_bool(data.broken).is_true()


func test_a_paid_pack_marks_its_cards() -> void:
	var pack := Pack.new(_base(), 5)
	pack.paid = true
	assert_bool(pack.cards.all(func(c: Card) -> bool: return c.paid)).is_true()
	var back := Pack.from_reader(SaveReader.new(JSON.parse_string(JSON.stringify(pack.to_dict()))))
	assert_array(_pack_cards(back)).is_equal(_pack_cards(pack))


func test_pack_contents_are_decided_on_the_shelf() -> void:
	var run := Run.new_game(42)
	var on_shelf := _pack_cards(run.shops[0].pack_at(3))
	assert_array(_pack_cards(run.shops[0].pack_at(3))).is_equal(on_shelf)
	assert_array(_pack_cards(run.shops[0].pack_at(4))).is_not_equal(on_shelf)
	assert_bool(run.steal_pack(0, 3)).is_true()
	assert_array(_pack_cards(run.pockets[0])).is_equal(on_shelf)


func test_the_morning_brings_new_packs() -> void:
	var run := Run.new_game(42)
	var yesterday := _pack_cards(run.shops[0].pack_at(0))
	run.close_shops()
	run.arrive_home()
	run.open_shop()
	assert_array(_pack_cards(run.shops[0].pack_at(0))).is_not_equal(yesterday)


func test_reloading_does_not_change_the_packs() -> void:
	var run := Run.new_game(42)
	run.steal_pack(0, 1)
	run.grab_pack(1, 2)
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(back).is_not_null()
	assert_array(_pack_cards(back.pockets[0])).is_equal(_pack_cards(run.pockets[0]))
	assert_array(_pack_cards(back.held)).is_equal(_pack_cards(run.held))
	assert_array(_pack_cards(back.shops[1].pack_at(9))).is_equal(_pack_cards(run.shops[1].pack_at(9)))
