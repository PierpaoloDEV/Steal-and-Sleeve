extends GdUnitTestSuite
## Il blackjack del casinò (SPEC §3.11): valori e punteggi, l'asso, il banco, i pagamenti, il timbro con la
## virgola, il salvataggio a mano iniziata e il vantaggio del banco.

const Outcome := BlackjackHand.Outcome
## Una Comune per ogni valore: asso, 2…9, e la prima figura.
const ACE := 0
const TEN := 36


func _of(value: int, copy := 0) -> int:
	return (value - 1) * 4 + copy


## Una mano con questi valori in cima al mazzo: tue due, due del banco, poi quelle da pescare.
func _hand(values: Array) -> BlackjackHand:
	var out := BlackjackHand.new()
	out.card = Card.new(CardSets.base_set(), 100)
	var used := {}
	for value: int in values:
		var index := _of(value)
		while used.has(index):
			index += 1
		used[index] = true
		out.deck.append(index)
	for index in BlackjackHand.DECK:
		if not used.has(index):
			out.deck.append(index)
	return out


func _run_at_casino() -> Run:
	var run := Run.new_game(5)
	run.first_day = null
	run.cross_street_days[Run.CrossStreets.COMICS] = 1
	run.casino_password = true
	run.close_shops()
	run.arrive_home()
	for i in 3:
		run.bundle.append(Card.new(CardSets.base_set(), 90 + i))
	return run


func test_the_deck_is_the_48_commons_of_the_base_set() -> void:
	assert_int(CardSets.base_set().rarity_count(CardSetData.Rarity.COMMON)).is_equal(BlackjackHand.DECK)
	var counts := {}
	for index in BlackjackHand.DECK:
		assert_int(CardSets.base_set().rarity_of(index)).is_equal(CardSetData.Rarity.COMMON)
		var value := BlackjackHand.value(index)
		counts[value] = counts.get(value, 0) + 1
	assert_dict(counts).is_equal({1: 4, 2: 4, 3: 4, 4: 4, 5: 4, 6: 4, 7: 4, 8: 4, 9: 4, 10: 12})
	assert_str(BlackjackHand.badge(ACE)).is_equal("A")
	assert_str(BlackjackHand.badge(47)).is_equal("10")
	var dice := RandomNumberGenerator.new()
	var deck := BlackjackHand.deal(null, dice).deck.duplicate()
	deck.sort()
	assert_array(deck).is_equal(range(48))


func test_the_ace_takes_the_best_value() -> void:
	for case: Array in [[[1, 10], 21], [[1, 5], 16], [[1, 5, 10], 16], [[1, 1], 12], [[1, 1, 9], 21],
			[[1, 1, 10], 12], [[10, 9, 5], 24], [[1, 1, 1, 1, 7], 21]]:
		var cards: Array[int] = []
		for i: int in case[0].size():
			cards.append(_of(case[0][i], i % 4))
		assert_int(BlackjackHand.total(cards)).override_failure_message(str(case[0])).is_equal(case[1])


func test_outcomes() -> void:
	# [tue due + banco due + da pescare, quante ne chiedi, com'è andata]
	for case: Array in [
			[[10, 9, 10, 8], 0, Outcome.WON], [[10, 8, 10, 9], 0, Outcome.LOST], [[10, 8, 9, 9], 0, Outcome.PUSH],
			[[1, 10, 10, 9], 0, Outcome.BLACKJACK], [[1, 10, 1, 10], 0, Outcome.PUSH],
			[[10, 9, 1, 10], 0, Outcome.LOST], [[10, 6, 10, 7, 9], 1, Outcome.LOST],
			# Il banco a 16 pesca e sballa; il 21 in tre carte non è un blackjack.
			[[10, 2, 10, 6, 10], 0, Outcome.WON], [[5, 6, 10, 10, 10], 1, Outcome.WON],
			# Sta anche sul 17 con un asso da 11.
			[[10, 8, 1, 6, 4], 0, Outcome.WON]]:
		var hand := _hand(case[0])
		for i: int in case[1]:
			assert_bool(hand.hit()).is_true()
		hand.stand()
		assert_int(hand.outcome()).override_failure_message(str(case[0])).is_equal(case[2])
	var open := _hand([10, 6, 10, 7])
	assert_int(open.outcome()).is_equal(Outcome.PLAYING)
	assert_int(open.dealer().size()).is_equal(2)


func test_a_finished_hand_takes_no_more_cards() -> void:
	for values: Array in [[1, 10, 5, 5], [5, 5, 1, 10]]:
		var hand := _hand(values)
		assert_bool(hand.is_over()).is_true()
		assert_bool(hand.hit()).is_false()
		assert_bool(hand.stand()).is_false()


func test_payouts_and_stamps() -> void:
	for case: Array in [[[10, 9, 10, 8], 2.0], [[1, 10, 10, 9], 2.5], [[10, 8, 9, 9], 1.0], [[10, 8, 10, 9], 0.0]]:
		var run := _run_at_casino()
		var card := run.bundle[0]
		assert_bool(run.deal_blackjack(card)).is_true()
		assert_bool(run.deal_blackjack(run.bundle[0])).override_failure_message("due mani insieme").is_false()
		run.blackjack.deck = _hand(case[0]).deck
		var back := run.settle_blackjack()
		assert_object(run.blackjack).is_null()
		if case[1] == 0.0:
			assert_object(back).is_null()
			assert_int(run.bundle.size()).is_equal(2)
		else:
			assert_float(back.stamp).is_equal(case[1])
			assert_object(run.bundle_in_order().top()).is_same(back)
			assert_bool(back.same_as(card.with_stamp(case[1]))).is_true()


func test_stamps_with_a_decimal_round_down_and_stop_at_the_cap() -> void:
	var card := Card.new(CardSets.base_set(), 100)
	for case: Array in [[1.0, 2.5, 2.5], [2.5, 2.5, 6.2], [6.2, 2.5, 15.5], [2.5, 3.0, 7.5], [6.2, 1.0, 6.2],
			[15.5, 2.5, 36.0], [2.5, 36.0, 36.0]]:
		assert_float(card.with_stamp(case[0]).stamp_after(case[1])).override_failure_message(str(case)) \
				.is_equal_approx(case[2], 0.0001)
	var saved := card.with_stamp(6.2)
	var data := SaveReader.new(JSON.parse_string(JSON.stringify(saved.to_dict())))
	assert_bool(Card.from_reader(data).same_as(saved)).is_true()
	TranslationServer.set_locale("it")
	assert_str(NumberText.factor(6.2)).is_equal("×6,2")
	assert_str(NumberText.factor(36.0)).is_equal("×36")


func test_reloading_does_not_change_the_hand() -> void:
	var run := _run_at_casino()
	var card := run.bundle[0]
	run.deal_blackjack(card)
	run.blackjack.deck = _hand([2, 3, 10, 6, 4, 5, 10]).deck
	run.blackjack.hit()
	var again := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_int(again.bundle.size()).is_equal(2)
	assert_array(again.blackjack.player()).is_equal(run.blackjack.player())
	assert_bool(again.blackjack.card.same_as(card)).is_true()
	for hand: BlackjackHand in [run.blackjack, again.blackjack]:
		hand.hit()
		hand.stand()
	assert_array(again.blackjack.dealer()).is_equal(run.blackjack.dealer())
	assert_int(again.blackjack.outcome()).is_equal(run.blackjack.outcome())


func test_damaged_hands_and_the_morning() -> void:
	var run := _run_at_casino()
	run.deal_blackjack(run.bundle[0])
	var good: Dictionary = JSON.parse_string(JSON.stringify(run.to_dict()))
	assert_object(Run.from_dict(good)).is_not_null()
	for wrong: Array in [["deck", [1, 2, 3]], ["hits", -1], ["hits", 30], ["card", null]]:
		var bad := good.duplicate(true)
		bad.blackjack[wrong[0]] = wrong[1]
		assert_object(Run.from_dict(bad)).override_failure_message(str(wrong)).is_null()
	# Chi comincia la giornata a mano aperta sta con quello che ha.
	run.blackjack.deck = _hand([10, 9, 10, 8]).deck
	run.open_shop()
	assert_object(run.blackjack).is_null()
	assert_int(run.bundle.size()).is_equal(3)


func test_the_house_keeps_what_was_agreed() -> void:
	# Calcolo esatto: 3,9% contro la strategia classica, 5,3% contro chi pesca sempre fino a 17.
	var player: GDScript = load("res://tools/blackjack_sim/blackjack_player.gd")
	assert_float(player.play(40_000, true, 3)[0]).is_between(0.022, 0.056)
	assert_float(player.play(40_000, false, 3)[0]).is_between(0.036, 0.070)
