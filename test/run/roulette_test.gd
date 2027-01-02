extends GdUnitTestSuite
## La roulette e il timbro dorato (SPEC §3.11): probabilità e pagamenti, lo zero, la carta persa o timbrata, il
## tetto, le copie, il valore ovunque la carta si venda e il salvataggio a giro iniziato.


func _run_at_casino() -> Run:
	var run := Run.new_game(5)
	run.first_day = null
	run.cross_street_days[Run.CrossStreets.COMICS] = 1
	run.casino_password = true
	run.close_shops()
	run.arrive_home()
	for i in 3:
		run.bundle.append(Card.new(CardSets.for_level(1)[0], 90 + i))
	return run


## Punta `card` con la pallina su `number`.
func _spin(run: Run, card: Card, bet: String, number: int) -> Card:
	assert_bool(run.play_roulette(card, bet)).is_true()
	run.roulette.number = number
	return run.settle_roulette()


func test_odds_and_payouts_are_those_of_a_single_zero_wheel() -> void:
	for bet in Roulette.OUTSIDE:
		var double: bool = bet in ["RED", "BLACK", "EVEN", "ODD", "LOW", "HIGH"]
		assert_int(Roulette.covered(bet)).override_failure_message(bet).is_equal(18 if double else 12)
		assert_int(Roulette.payout(bet)).override_failure_message(bet).is_equal(2 if double else 3)
	for number in Roulette.NUMBERS:
		assert_int(Roulette.covered(str(number))).is_equal(1)
		assert_int(Roulette.payout(str(number))).is_equal(36)
	var wheel := Roulette.WHEEL.duplicate()
	wheel.sort()
	assert_array(wheel).is_equal(range(37))


func test_zero_beats_every_bet_but_zero() -> void:
	for bet in Roulette.OUTSIDE:
		assert_bool(Roulette.wins(bet, 0)).override_failure_message(bet).is_false()
	assert_bool(Roulette.wins("0", 0)).is_true()
	assert_bool(Roulette.wins("7", 0)).is_false()


func test_bets_cover_the_right_numbers() -> void:
	# 17: nero, dispari, basso, seconda dozzina, seconda colonna.
	for bet: String in ["BLACK", "ODD", "LOW", "DOZEN2", "COLUMN2", "17"]:
		assert_bool(Roulette.wins(bet, 17)).override_failure_message(bet).is_true()
	for bet: String in ["RED", "EVEN", "HIGH", "DOZEN1", "DOZEN3", "COLUMN1", "COLUMN3", "16"]:
		assert_bool(Roulette.wins(bet, 17)).override_failure_message(bet).is_false()
	for bet: String in ["RED", "EVEN", "HIGH", "DOZEN3", "COLUMN3"]:
		assert_bool(Roulette.wins(bet, 36)).override_failure_message(bet).is_true()
	for bad: String in ["", "37", "-1", "07", "VERDE", "1.5"]:
		assert_bool(Roulette.is_bet(bad)).override_failure_message(bad).is_false()


func test_numbers_come_out_evenly() -> void:
	var run := _run_at_casino()
	var seen := {}
	for i in 37_00:
		var card := run.bundle[0]
		run.play_roulette(card, "RED")
		seen[run.roulette.number] = seen.get(run.roulette.number, 0) + 1
		run.roulette = null
		run.bundle.append(card)
	assert_int(seen.size()).is_equal(37)
	assert_int(seen.values().min()).is_greater(60)
	assert_int(seen.values().max()).is_less(145)


func test_losing_takes_the_card_forever() -> void:
	var run := _run_at_casino()
	var card := run.bundle[1]
	assert_object(_spin(run, card, "RED", 2)).is_null()
	assert_int(run.bundle.size()).is_equal(2)
	assert_bool(run.bundle.has(card)).is_false()
	assert_object(run.roulette).is_null()


func test_winning_brings_it_back_on_top_with_the_stamp() -> void:
	var run := _run_at_casino()
	var card := run.bundle[1]
	card.holo = true
	card.paid = true
	card.duplicated = true
	var price := run.market.price(card)
	var back := _spin(run, card, "DOZEN1", 5)
	assert_int(run.bundle.size()).is_equal(3)
	assert_object(run.bundle_in_order().top()).is_same(back)
	assert_float(back.stamp).is_equal(3.0)
	assert_bool(back.holo and back.paid and back.duplicated).is_true()
	assert_int(run.market.price(back)).is_between(price * 3 - 2, price * 3 + 2)
	assert_str(back.art_key()).is_not_equal(card.art_key())


func test_stamps_multiply_up_to_the_cap() -> void:
	var run := _run_at_casino()
	var cap := Balance.shared().stamp_cap
	var card := run.bundle[0]
	for expected: float in [2.0, 4.0, 8.0, 16.0, 32.0, cap]:
		card = _spin(run, card, "RED", 1)
		assert_float(card.stamp).is_equal(expected)
	assert_bool(run.can_wager(card)).is_false()
	assert_bool(run.play_roulette(card, "RED")).is_false()
	assert_float(run.bundle[0].with_stamp(3).stamp_after(36)).is_equal(cap)


func test_what_cannot_be_wagered() -> void:
	var run := _run_at_casino()
	var copy := run.bundle[0].photocopy(false)
	run.bundle.append(copy)
	assert_bool(run.play_roulette(copy, "RED")).is_false()
	assert_bool(run.play_roulette(Card.new(CardSets.for_level(1)[0], 4), "RED")).is_false()
	assert_bool(run.play_roulette(run.bundle[0], "VERDE")).is_false()
	assert_bool(run.play_roulette(run.bundle[0], "RED")).is_true()
	assert_bool(run.play_roulette(run.bundle[0], "RED")).override_failure_message("due giri insieme").is_false()
	run.settle_roulette()
	run.casino_password = false
	assert_bool(run.play_roulette(run.bundle[0], "RED")).is_false()
	run.casino_password = true
	run.open_shop()
	assert_bool(run.play_roulette(run.bundle[0], "RED")).override_failure_message("di giorno").is_false()


func test_copies_do_not_inherit_the_stamp() -> void:
	var card := Card.new(CardSets.for_level(1)[0], 119).with_stamp(12)
	for ink: bool in [false, true]:
		var copy := card.photocopy(ink)
		assert_float(copy.stamp).is_equal(1.0)
		assert_float(Market.base_price(copy, 1.0)).is_equal_approx(Market.base_price(card) / 12.0, 0.01)


func test_the_stamp_counts_wherever_the_card_is_sold() -> void:
	var market := Market.new(3)
	var plain := Card.new(CardSets.for_level(1)[0], 119)
	var stamped := plain.with_stamp(4)
	assert_int(market.wholesale_price(stamped)).is_between(market.wholesale_price(plain) * 4 - 3,
			market.wholesale_price(plain) * 4 + 3)
	# Asta ed espositori scelgono la più cara.
	assert_object(IllegalAuction.wanted([plain, stamped], market)).is_same(stamped)
	var shop := YourShopSales.new()
	shop.level = 1
	shop.fill_with_priciest([plain, stamped] as Array[Card], market)
	assert_object(shop.cards[0]).is_same(stamped)
	shop.cards = [stamped]
	var dice := RandomNumberGenerator.new()
	dice.seed = 1
	var paid := 0
	for i in 20_000:
		paid = shop.advance_tick(dice, market)
		if paid > 0:
			break
	assert_int(paid).is_equal(roundi(market.price(stamped) * Balance.shared().customer_markup))


func test_the_album_keeps_the_stamp_but_does_not_ask_for_it() -> void:
	var album := Album.new()
	var plain := Card.new(CardSets.for_level(1)[0], 7)
	assert_bool(album.add(plain)).is_true()
	assert_bool(album.can_add(plain.with_stamp(2))).override_failure_message("non è una variante").is_false()
	var other := Album.new()
	other.add(plain.with_stamp(2))
	assert_float(other.cards_at(plain.card_set.id, 7)[0].stamp).is_equal(2.0)


func test_reloading_mid_spin_changes_nothing() -> void:
	for number: int in [1, 2]:
		var run := _run_at_casino()
		var card := run.bundle[0]
		run.play_roulette(card, "RED")
		run.roulette.number = number
		var again := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
		assert_int(again.bundle.size()).is_equal(2)
		assert_int(again.roulette.number).is_equal(number)
		assert_bool(again.roulette.card.same_as(card)).is_true()
		var back := again.settle_roulette()
		assert_bool(back != null).is_equal(number == 1)
		# E il timbro resta.
		var later := Run.from_dict(JSON.parse_string(JSON.stringify(again.to_dict())))
		assert_array(later.bundle.map(func(c: Card) -> float: return c.stamp)).is_equal(
				[1.0, 1.0, 2.0] if number == 1 else [1.0, 1.0])


func test_a_spin_left_halfway_ends_when_the_day_starts() -> void:
	var run := _run_at_casino()
	run.play_roulette(run.bundle[0], "RED")
	run.roulette.number = 1
	run.open_shop()
	assert_object(run.roulette).is_null()
	assert_int(run.bundle.size()).is_equal(3)


func test_damaged_spins_and_old_cards() -> void:
	var run := _run_at_casino()
	run.play_roulette(run.bundle[0], "RED")
	var good: Dictionary = JSON.parse_string(JSON.stringify(run.to_dict()))
	for wrong: Array in [["bet", "VERDE"], ["number", 37], ["card", null]]:
		var bad := good.duplicate(true)
		bad.roulette[wrong[0]] = wrong[1]
		assert_object(Run.from_dict(bad)).override_failure_message(wrong[0]).is_null()
	# Le carte salvate prima del casinò non hanno il timbro; uno oltre il tetto ci rientra.
	good.bundle[0].erase("stamp")
	good.bundle[1].stamp = 500
	var old := Run.from_dict(good)
	assert_float(old.bundle[0].stamp).is_equal(1.0)
	assert_float(old.bundle[1].stamp).is_equal(Balance.shared().stamp_cap)
