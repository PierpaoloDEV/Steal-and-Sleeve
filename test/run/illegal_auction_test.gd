extends GdUnitTestSuite
## L'asta illegale nel Run (SPEC §5.4, §12.5): quando bussano gli incappucciati, su quale carta,
## come vanno i rilanci, quanto entra nel resoconto e in cassa, e cosa ritrova chi la interrompe.


func _card(rarity: CardSetData.Rarity, offset := 0) -> Card:
	var card_set := CardSets.base_set()
	return Card.new(card_set, card_set.first_index(rarity) + offset)


## Un Run di giorno col bancone aperto e `cards` negli espositori.
func _day_run(p_seed: int, cards: Array[Card]) -> Run:
	var run := Run.new_game(p_seed)
	run.first_day = null
	run.upgrades[Upgrades.YOUR_SHOP_ID] = 1
	run.your_shop.level = 1
	run.your_shop.cards.append_array(cards)
	return run


func _to_evening(run: Run) -> void:
	run.close_shops()
	run.arrive_home()


## Un Run la sera di un'asta: prova i seed finché non bussano.
func _auction_run() -> Run:
	for p_seed in range(1, 500):
		var run := _day_run(p_seed, [_card(CardSetData.Rarity.RARE),
				_card(CardSetData.Rarity.SECRET), _card(CardSetData.Rarity.ULTRA_RARE)])
		_to_evening(run)
		if run.auction != null:
			return run
	fail("nessuna asta in 500 partite")
	return null


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


# --- quando e su cosa -------------------------------------------------------------------------

func test_one_evening_in_ten_has_an_auction() -> void:
	var held := 0
	for p_seed in 2000:
		var run := _day_run(p_seed, [_card(CardSetData.Rarity.SECRET)])
		_to_evening(run)
		held += int(run.auction != null)
	assert_int(held).is_between(150, 250)


func test_never_two_auctions_in_five_days_and_about_one_every_two_weeks() -> void:
	var run := _day_run(31, [])
	var days: Array[int] = []
	for i in 1500:
		run.your_shop.cards.assign([_card(CardSetData.Rarity.SECRET)])
		_to_evening(run)
		if run.auction != null:
			days.append(run.day)
		run.close_report()
		run.open_shop()
	for i in range(1, days.size()):
		assert_int(days[i] - days[i - 1]).is_greater_equal(5)
	assert_int(days.size()).is_between(75, 140)


func test_the_priciest_card_on_show_is_taken_only_from_ultra_rare_up() -> void:
	var market := Market.new(1)
	var rare := _card(CardSetData.Rarity.RARE)
	var ultra := _card(CardSetData.Rarity.ULTRA_RARE)
	var secret := _card(CardSetData.Rarity.SECRET)
	assert_object(IllegalAuction.wanted([], market)).is_null()
	assert_object(IllegalAuction.wanted([rare], market)).is_null()
	assert_object(IllegalAuction.wanted([rare, ultra], market)).is_same(ultra)
	assert_object(IllegalAuction.wanted([rare, secret, ultra], market)).is_same(secret)


func test_the_card_leaves_the_displays() -> void:
	var run := _auction_run()
	assert_int(run.auction.card.rarity()).is_equal(CardSetData.Rarity.SECRET)
	assert_int(run.auction.start_price).is_equal(run.market.price(run.auction.card))
	assert_int(run.your_shop.cards.size()).is_equal(2)
	assert_array(run.your_shop.cards).not_contains([run.auction.card])


# --- i rilanci --------------------------------------------------------------------------------

func test_the_outcomes_are_those_of_the_spec() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var ratios: Array[float] = []
	var most := 0
	for i in 20000:
		var auction := IllegalAuction.hold(_card(CardSetData.Rarity.SECRET), 100_000, rng)
		ratios.append(auction.final_price() / 100_000.0)
		most += int(auction.raises.size() == IllegalAuction.MAX_RAISES)
		for j in range(1, auction.raises.size()):
			if auction.raises[j] == auction.raises[j - 1]:
				fail("ha rilanciato su se stesso")
	ratios.sort()
	assert_float(ratios[0]).is_equal_approx(1.5625, 0.001)
	assert_float(ratios.back()).is_equal_approx(9.313, 0.001)
	assert_float(ratios[10000]).is_equal_approx(2.44, 0.01)
	var total := 0.0
	for ratio in ratios:
		total += ratio
	assert_float(total / ratios.size()).is_between(3.35, 3.65)
	assert_float(most / 20000.0).is_between(0.09, 0.11)


# --- i soldi e il resoconto -------------------------------------------------------------------

func test_the_money_comes_when_it_ends_and_the_report_has_it() -> void:
	var run := _auction_run()
	var paid: int = run.auction.final_price()
	assert_int(run.money).is_equal(0)
	assert_int(run.report.auction_income).is_equal(paid)
	assert_int(run.report.total()).is_equal(paid)
	assert_int(run.close_auction()).is_equal(paid)
	assert_int(run.money).is_equal(paid)
	assert_object(run.auction).is_null()
	assert_int(run.close_auction()).is_equal(0)
	assert_int(run.money).is_equal(paid)


func test_opening_the_shop_never_loses_the_money() -> void:
	var run := _auction_run()
	var paid: int = run.auction.final_price()
	assert_bool(run.open_shop()).is_true()
	assert_object(run.auction).is_null()
	assert_int(run.money).is_equal(paid)


# --- il salvataggio ---------------------------------------------------------------------------

func test_an_interrupted_auction_starts_over_and_ends_the_same() -> void:
	var run := _auction_run()
	var back := _through_json(run)
	assert_object(back).is_not_null()
	assert_bool(back.auction.card.same_as(run.auction.card)).is_true()
	assert_int(back.auction.start_price).is_equal(run.auction.start_price)
	assert_array(back.auction.raises).is_equal(run.auction.raises)
	assert_int(back.last_auction_day).is_equal(run.day)
	assert_int(back.close_auction()).is_equal(run.close_auction())
	assert_int(back.money).is_equal(run.money)
	assert_object(_through_json(back).auction).is_null()


func test_replaying_the_day_gives_the_same_auction() -> void:
	var p_seed := _auction_run().game_seed
	var cards: Array[Card] = [_card(CardSetData.Rarity.SECRET)]
	var one := _day_run(p_seed, cards)
	var two := _day_run(p_seed, cards)
	for i in 7:
		two.rng.randi()
	_to_evening(one)
	_to_evening(two)
	assert_object(two.auction).is_not_null()
	assert_array(two.auction.raises).is_equal(one.auction.raises)


func test_a_damaged_auction_gives_no_run() -> void:
	var good := _auction_run().to_dict()
	assert_object(Run.from_dict(good)).is_not_null()
	for raises: Array in [[], [0], [0, 0], [0, 3], [0, 1.5], ["x", 1],
			[0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0]]:
		var broken := good.duplicate(true)
		broken.auction.raises = raises
		assert_object(Run.from_dict(broken)).override_failure_message(str(raises)).is_null()
	var by_day := good.duplicate(true)
	by_day.phase = "DAY"
	assert_object(Run.from_dict(by_day)).is_null()
	var future := good.duplicate(true)
	future.last_auction_day = 99
	assert_object(Run.from_dict(future)).is_null()
