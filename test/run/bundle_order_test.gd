extends GdUnitTestSuite
## Il mazzetto in mano in ordine di valore e la carta in cima (SPEC §7.4, §5.4).

const Rarity := CardSetData.Rarity


func _card(rarity: CardSetData.Rarity, offset := 0) -> Card:
	return Card.new(CardSets.base_set(), CardSets.base_set().first_index(rarity) + offset)


func _run(cards: Array[Card], level := 0) -> Run:
	var run := Run.new_game(5)
	for i in level:
		run.money += run.upgrade_price(Upgrades.YOUR_SHOP_ID)
		run.buy_upgrade(Upgrades.YOUR_SHOP_ID)
	run.your_shop.level = level
	run.bundle.append_array(cards)
	return run


func test_empty_handed_there_is_no_top_card() -> void:
	var run := _run([])
	run.bundle_in_order().scroll(1)
	assert_object(run.bundle_in_order().top()).is_null()
	assert_int(run.bundle_in_order().top_price()).is_equal(0)
	assert_bool(run.show_top_card()).is_false()


func test_the_last_card_taken_is_on_top_and_the_wheel_goes_by_value() -> void:
	var legendary := _card(Rarity.LEGENDARY)
	var common := _card(Rarity.COMMON)
	var secret := _card(Rarity.SECRET)
	var run := _run([common, legendary, secret])
	var order := run.bundle_in_order()
	assert_array(order.cards).contains_exactly([legendary, secret, common])
	assert_object(order.top()).is_same(secret)
	order.scroll(1)
	assert_object(order.top()).is_same(common)
	order.scroll(1)
	assert_object(order.top()).is_same(legendary)
	order.scroll(-1)
	assert_object(order.top()).is_same(common)
	# Il mazzetto vero non cambia ordine: il veicolo carica come prima.
	assert_array(run.bundle).contains_exactly([common, legendary, secret])


func test_new_cards_go_on_top_and_a_chosen_card_stays_when_others_leave() -> void:
	var secret := _card(Rarity.SECRET)
	var run := _run([secret, _card(Rarity.RARE), _card(Rarity.COMMON)])
	run.bundle_in_order().scroll(1)
	assert_object(run.bundle_in_order().top()).is_same(secret)
	run.bundle.pop_back()
	assert_object(run.bundle_in_order().top()).is_same(secret)
	run.tray.append(_card(Rarity.COMMON, 1))
	run.take_tray()
	assert_object(run.bundle_in_order().top()).is_same(run.bundle.back())


func test_a_new_day_puts_the_bundle_in_order_again() -> void:
	var cards: Array[Card] = []
	for i in 30:
		cards.append(_card(Rarity.COMMON, i))
	var run := _run(cards)
	var top := run.bundle_in_order().top()
	run.market.begin_day(9)
	var order := run.bundle_in_order()
	assert_object(order.top()).is_same(top)
	assert_int(order.top_price()).is_equal(run.market.price(top))
	for i in range(1, order.cards.size()):
		assert_int(run.market.price(order.cards[i])).is_less_equal(run.market.price(order.cards[i - 1]))


func test_the_top_card_goes_on_display_and_the_next_one_comes_up() -> void:
	var legendary := _card(Rarity.LEGENDARY)
	var secret := _card(Rarity.SECRET)
	var run := _run([secret, _card(Rarity.COMMON), legendary], 1)
	assert_bool(run.show_top_card()).is_true()
	assert_array(run.your_shop.cards).contains_exactly([legendary])
	assert_object(run.bundle_in_order().top()).is_same(secret)


func test_with_full_displays_nothing_happens() -> void:
	var run := _run([_card(Rarity.RARE)], 1)
	while run.your_shop.card_room() > 0:
		run.your_shop.cards.append(_card(Rarity.COMMON))
	assert_bool(run.can_show_top_card()).is_false()
	assert_bool(run.show_top_card()).is_false()
	assert_int(run.bundle.size()).is_equal(1)


## Duemila carte (§7.4): si scorrono tutte, e ogni scatto e ogni carta esposta stanno in un
## fotogramma.
func test_two_thousand_cards_scroll_without_hitches() -> void:
	var cards: Array[Card] = []
	for i in 2000:
		cards.append(Card.new(CardSets.base_set(), i % CardSetData.CARD_COUNT))
	var run := _run(cards, 1)
	var start := Time.get_ticks_usec()
	run.bundle_in_order()
	var first := Time.get_ticks_usec() - start
	var seen := {}
	start = Time.get_ticks_usec()
	for i in 2000:
		run.bundle_in_order().scroll(1)
		seen[run.bundle_in_order().top()] = true
	var each := (Time.get_ticks_usec() - start) / 2000.0
	assert_int(seen.size()).is_equal(2000)
	start = Time.get_ticks_usec()
	run.show_top_card()
	run.bundle_in_order()
	var shown := Time.get_ticks_usec() - start
	print("mazzetto da 2000: primo ordine %d us, scatto %.1f us, esporre %d us" % [first, each, shown])
	assert_float(each).is_less(1000.0)
	assert_int(shown).is_less(16000)
