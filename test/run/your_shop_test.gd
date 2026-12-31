extends GdUnitTestSuite
## Il tuo negozio (SPEC §5.4, §9.7): espositori da 20 carte, clienti decisi nel tick solo di
## giorno e solo con qualcosa esposto, +30% sul prezzo di mercato senza saturazione, Riccone e
## Influencer, Scaffale sigillati, l'Alimentatore espositori che ferma la linea a negozio pieno, il
## riempimento a mano dal mazzetto e il salvataggio.

static var DAY := Balance.shared().day_ticks()


## Un Run nel Capannone, di sera e col resoconto già letto, col tuo negozio al livello `level`.
func _evening(level := 1) -> Run:
	var run := Run.new_game(7474)
	# Senza Foglietto: l'orologio del primo giorno non aspetta niente (§2.2).
	run.first_day = null
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.backroom_level = 6
	for i in level:
		run.money += run.upgrade_price(Upgrades.YOUR_SHOP_ID)
		assert_bool(run.buy_upgrade(Upgrades.YOUR_SHOP_ID)).is_true()
	run.money = 0
	return run


func _ticks(run: Run, count: int) -> void:
	for i in count:
		run.advance_tick()


## `count` carte Rare, tutte diverse, così valgono qualcosa e non si confondono.
func _cards(count: int) -> Array[Card]:
	var out: Array[Card] = []
	var card_set := CardSets.base_set()
	var rares := card_set.rarity_count(CardSetData.Rarity.RARE)
	for i in count:
		out.append(Card.new(card_set, card_set.first_index(CardSetData.Rarity.RARE) + i % rares))
	return out


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


# --- i livelli (§5.4, §9.7) -------------------------------------------------------------------

func test_the_levels_have_the_displays_and_customers_of_the_spec() -> void:
	assert_array(range(6).map(YourShopSales.displays_at)).is_equal([0, 2, 4, 6, 8, 12])
	assert_array(range(6).map(YourShopSales.customers_at)).is_equal([0, 3, 6, 10, 15, 20])


func test_buying_the_upgrade_opens_the_counter_with_two_displays_of_twenty_cards() -> void:
	var run := _evening(0)
	assert_bool(run.your_shop.is_open()).is_false()
	assert_int(run.your_shop.card_capacity()).is_equal(0)
	run = _evening(1)
	assert_bool(run.your_shop.is_open()).is_true()
	assert_int(run.your_shop.card_capacity()).is_equal(40)


func test_the_sealed_shelf_comes_at_level_three() -> void:
	var pack := Pack.new(CardSets.base_set(), 1)
	assert_bool(_evening(2).your_shop.show_pack(pack)).is_false()
	var run := _evening(3)
	assert_bool(run.your_shop.show_pack(pack)).is_true()
	# Un box prende 5 posti dei 20 dello scaffale: con 16 bustine non ci sta più.
	for i in 15:
		run.your_shop.show_pack(Pack.new(CardSets.base_set(), 10 + i))
	assert_bool(run.your_shop.show_box(Box.new(CardSets.base_set(), 3))).is_false()
	assert_bool(run.your_shop.show_pack(Pack.new(CardSets.base_set(), 99))).is_true()
	assert_int(run.your_shop.sealed_room()).is_equal(SEALED_LEFT_AFTER_17)


const SEALED_LEFT_AFTER_17 := YourShopSales.SEALED_SLOTS - 17


# --- i clienti nel tick (§5.4, §6.7) ----------------------------------------------------------

func test_nobody_comes_in_if_the_displays_are_empty() -> void:
	var run := _evening(5)
	run.open_shop()
	_ticks(run, DAY / 2)
	assert_int(run.money).is_equal(0)
	assert_array(run.your_shop.take_visits()).is_empty()


func test_customers_buy_by_day_and_their_money_lands_in_the_report() -> void:
	var run := _evening(1)
	for card in _cards(40):
		run.your_shop.show_card(card)
	run.open_shop()
	_ticks(run, DAY)
	var visits := run.your_shop.take_visits()
	# 3 clienti al minuto per 4 minuti: una dozzina circa.
	assert_int(visits.size()).is_between(4, 24)
	var paid := 0
	var taken := 0
	for visit in visits:
		paid += visit.paid
		taken += visit.cards.size()
		assert_int(visit.cards.size()).is_between(1, 3)
	assert_int(run.your_shop.cards.size()).is_equal(40 - taken)
	assert_int(run.money).is_equal(paid)
	assert_int(run.phase).is_equal(Run.Phase.CLOSING)
	run.arrive_home()
	assert_int(run.report.customers_income).is_equal(paid)


func test_nobody_comes_in_by_evening() -> void:
	var run := _evening(5)
	for card in _cards(200):
		run.your_shop.show_card(card)
	_ticks(run, DAY)
	assert_int(run.money).is_equal(0)
	assert_int(run.your_shop.cards.size()).is_equal(200)


func test_customers_pay_thirty_percent_over_market_and_do_not_saturate_it() -> void:
	var shop := YourShopSales.new()
	shop.level = 1
	var market := Market.new(5)
	market.begin_day(3)
	for card in _cards(40):
		shop.show_card(card)
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for i in 6000:
		shop.advance_tick(rng, market)
	var visits := shop.take_visits()
	assert_int(visits.size()).is_greater(0)
	for visit in visits:
		var expected := 0
		for card in visit.cards:
			expected += roundi(market.price(card) * 1.3)
		assert_int(visit.paid).is_equal(expected)
		assert_int(visit.kind).is_equal(YourShopSales.Kind.NORMAL)
	assert_dict(market.sold_today).is_empty()


func test_the_rich_customer_comes_from_level_four_and_pays_double() -> void:
	var market := Market.new(5)
	for level in [3, 4]:
		var shop := YourShopSales.new()
		shop.level = level
		var rng := RandomNumberGenerator.new()
		rng.seed = 21
		var rich := 0
		for batch in 40:
			for card in _cards(shop.card_room()):
				shop.show_card(card)
			for i in 600:
				shop.advance_tick(rng, market)
		for visit in shop.take_visits():
			if visit.kind == YourShopSales.Kind.RICH:
				rich += 1
				var expected := 0
				for card in visit.cards:
					expected += roundi(market.price(card) * 2.0)
				assert_int(visit.paid).is_equal(expected)
		if level == 3:
			assert_int(rich).is_equal(0)
		else:
			assert_int(rich).is_greater(0)


func test_the_influencer_brings_thirty_percent_more_customers_the_day_after() -> void:
	var shop := YourShopSales.new()
	shop.level = 2
	var market := Market.new(5)
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	for card in _cards(80):
		shop.show_card(card)
	shop.influencer_due = true
	for i in 6000:
		shop.advance_tick(rng, market)
	assert_bool(shop.influencer_came).is_true()
	assert_float(shop.arrival_chance()).is_equal_approx(6.0 / 600.0, 0.0001)
	shop.begin_day(rng)
	assert_bool(shop.boosted).is_true()
	assert_float(shop.arrival_chance()).is_equal_approx(6.0 * 1.3 / 600.0, 0.0001)
	shop.begin_day(rng)
	assert_bool(shop.boosted).is_false()


func test_the_influencer_never_comes_before_level_two() -> void:
	var shop := YourShopSales.new()
	shop.level = 1
	var rng := RandomNumberGenerator.new()
	for day in 200:
		shop.begin_day(rng)
		assert_bool(shop.influencer_due).is_false()
	shop.level = 2
	var due := 0
	for day in 700:
		shop.begin_day(rng)
		due += int(shop.influencer_due)
	# Circa un giorno su 7.
	assert_int(due).is_between(60, 140)


func test_sealed_goods_sell_at_the_shop_price() -> void:
	var shop := YourShopSales.new()
	shop.level = 3
	var pack := Pack.new(CardSets.base_set(), 1)
	shop.show_pack(pack)
	var rng := RandomNumberGenerator.new()
	rng.seed = 8
	while shop.visits.is_empty():
		shop.advance_tick(rng, Market.new(5))
	assert_int(shop.visits[0].paid).is_equal(CardSets.base_set().pack_price())
	assert_bool(shop.is_empty()).is_true()


func test_same_seed_same_customers() -> void:
	var incomes: Array[int] = []
	for attempt in 2:
		var run := _evening(2)
		for card in _cards(80):
			run.your_shop.show_card(card)
		run.open_shop()
		_ticks(run, DAY / 2)
		incomes.append(run.money)
	assert_int(incomes[0]).is_greater(0)
	assert_int(incomes[1]).is_equal(incomes[0])


# --- riempire gli espositori (§5.4) -----------------------------------------------------------

func test_by_hand_in_the_evening_cards_go_from_the_bundle_to_the_displays() -> void:
	var run := _evening(1)
	run.bundle.append_array(_cards(3))
	var card := run.bundle[1]
	assert_bool(run.show_card(card)).is_true()
	assert_array(run.your_shop.cards).contains_exactly([card])
	assert_bool(run.bundle.has(card)).is_false()
	assert_bool(run.show_card(card)).is_false()


func test_a_card_on_display_comes_back_on_top_of_the_bundle() -> void:
	var run := _evening()
	run.bundle.append_array(_cards(4))
	var card := run.bundle[1]
	assert_bool(run.show_card(card)).is_true()
	# Una carta entra e una esce senza che nessuno guardi il mazzetto in mezzo.
	var other := run.bundle_in_order().top()
	assert_bool(run.show_card(other)).is_true()
	assert_bool(run.take_from_display(card)).is_true()
	assert_array(run.your_shop.cards).contains_exactly([other])
	assert_object(run.bundle_in_order().top()).is_same(card)
	assert_int(run.bundle.size()).is_equal(3)
	# Non è più lì: una seconda volta non ne crea un'altra.
	assert_bool(run.take_from_display(card)).is_false()
	assert_int(run.bundle.size()).is_equal(3)
	var back := _through_json(run)
	assert_int(back.bundle.size()).is_equal(3)
	assert_int(back.your_shop.cards.size()).is_equal(1)


func test_a_card_sold_to_a_customer_cannot_be_taken_back() -> void:
	var run := _evening()
	run.bundle.append_array(_cards(1))
	var card := run.bundle[0]
	run.show_card(card)
	run.open_shop()
	for i in DAY:
		run.advance_tick()
		if run.your_shop.cards.is_empty():
			break
	assert_array(run.your_shop.cards).is_empty()
	assert_bool(run.take_from_display(card)).is_false()
	assert_array(run.bundle).is_empty()


func test_fill_with_the_priciest_takes_the_dearest_cards_first() -> void:
	var run := _evening(1)
	var card_set := CardSets.base_set()
	var commons := card_set.rarity_count(CardSetData.Rarity.COMMON)
	for i in 50:
		run.bundle.append(Card.new(card_set, card_set.first_index(CardSetData.Rarity.COMMON) + i % commons))
	var rares := _cards(5)
	run.bundle.append_array(rares)
	assert_int(run.fill_displays_with_priciest()).is_equal(40)
	for card in rares:
		assert_bool(run.your_shop.cards.has(card)).is_true()
	assert_int(run.bundle.size()).is_equal(15)
	assert_int(run.fill_displays_with_priciest()).is_equal(0)


func test_without_the_counter_nothing_goes_on_display_by_hand() -> void:
	var run := _evening(0)
	run.bundle.append_array(_cards(2))
	assert_bool(run.show_card(run.bundle[0])).is_false()
	assert_int(run.fill_displays_with_priciest()).is_equal(0)


func test_by_day_displays_and_sealed_shelf_fill_by_hand_too() -> void:
	var run := _evening(3)
	run.bundle.append_array(_cards(2))
	run.deposit.append(Pack.new(CardSets.base_set(), 1))
	run.deposit_boxes.append(Box.new(CardSets.base_set(), 2))
	run.open_shop()
	assert_bool(run.is_evening()).is_false()
	assert_bool(run.show_card(run.bundle[0])).is_true()
	assert_int(run.fill_displays_with_priciest()).is_equal(1)
	assert_bool(run.show_deposit_pack()).is_true()
	assert_bool(run.show_deposit_box()).is_true()
	assert_int(run.your_shop.cards.size()).is_equal(2)


func test_the_sealed_shelf_takes_packs_and_boxes_from_the_deposit() -> void:
	var run := _evening(3)
	run.deposit.append(Pack.new(CardSets.base_set(), 1))
	run.deposit_boxes.append(Box.new(CardSets.base_set(), 2))
	assert_bool(run.show_deposit_pack()).is_true()
	assert_bool(run.show_deposit_box()).is_true()
	assert_array(run.deposit).is_empty()
	assert_array(run.deposit_boxes).is_empty()
	assert_int(run.your_shop.sealed_room()).is_equal(YourShopSales.SEALED_SLOTS - 6)


# --- l'Alimentatore espositori (§6.3, §6.4) ---------------------------------------------------

## Una fila di nastri piena di carte che finisce in un Alimentatore espositori.
func _feeder_line(run: Run, count: int) -> void:
	var cards := _cards(count)
	var length := ceili(count / 2.0)
	for z in length:
		var belt := run.layout.add("belt", Vector2i(0, z), 0)
		for progress in [BackroomSim.CELL_STEPS, BackroomSim.SPACING]:
			if not cards.is_empty():
				var goods := Goods.of_card(cards.pop_back())
				goods.progress = progress
				belt.goods.append(goods)
	run.layout.add("display_feeder", Vector2i(0, length), 0)


func _on_belts(run: Run) -> int:
	var count := 0
	for piece in run.layout.pieces:
		count += piece.goods.size()
	return count


func test_the_feeder_fills_the_displays_and_stops_the_line_when_they_are_full() -> void:
	var run := _evening(1)
	_feeder_line(run, 50)
	_ticks(run, 60 * TickClock.TICKS_PER_SECOND)
	assert_int(run.your_shop.cards.size()).is_equal(40)
	assert_int(_on_belts(run)).is_equal(10)


func test_the_feeder_takes_packs_only_with_the_sealed_shelf() -> void:
	for level in [2, 3]:
		var run := _evening(level)
		var belt := run.layout.add("belt", Vector2i(0, 0), 0)
		var goods := Goods.of_pack(Pack.new(CardSets.base_set(), 4))
		goods.progress = BackroomSim.CELL_STEPS
		belt.goods.append(goods)
		run.layout.add("display_feeder", Vector2i(0, 1), 0)
		_ticks(run, 20)
		assert_int(run.your_shop.packs.size()).is_equal(1 if level == 3 else 0)


# --- salvataggio (§12.5) ----------------------------------------------------------------------

func test_the_displays_and_the_influencer_survive_a_save() -> void:
	var run := _evening(3)
	for card in _cards(5):
		run.your_shop.show_card(card)
	run.your_shop.show_pack(Pack.new(CardSets.base_set(), 9))
	run.your_shop.influencer_came = true
	run.your_shop.income_since_report = 1234
	var back := _through_json(run)
	assert_object(back).is_not_null()
	assert_int(back.your_shop.level).is_equal(3)
	assert_int(back.your_shop.cards.size()).is_equal(5)
	assert_int(back.your_shop.packs.size()).is_equal(1)
	assert_bool(back.your_shop.influencer_came).is_true()
	assert_int(back.your_shop.income_since_report).is_equal(1234)


func test_more_cards_than_the_displays_hold_is_a_broken_save() -> void:
	var run := _evening(1)
	var saved := run.to_dict()
	saved["your_shop"]["cards"] = _cards(41).map(func(c: Card) -> Dictionary: return c.to_dict())
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(saved)))).is_null()


func test_an_old_save_has_empty_displays() -> void:
	var run := _evening(1)
	var saved := run.to_dict()
	saved.erase("your_shop")
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_object(back).is_not_null()
	assert_bool(back.your_shop.is_open()).is_true()
	assert_bool(back.your_shop.is_empty()).is_true()
