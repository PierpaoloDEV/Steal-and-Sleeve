extends GdUnitTestSuite
## I potenziamenti del giocatore nel Run (SPEC §3.5, §9.1, §9.3): giacca, carrello, sconti al
## bancone, Scontrino falso, consumabili e Tutto lo scaffale. Tutto torna dal salvataggio.

const LEVEL_1 := "res://data/shops/shop_level_1.tres"

var _run: Run
var _shop: int


func before_test() -> void:
	_run = Run.new()
	_run.rng.seed = 62
	_shop = _run.add_shop(load(LEVEL_1))


func _evening(money: int) -> Run:
	var run := Run.new_game(62)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.money = money
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


# --- Giacca ---

func test_buying_the_jacket_adds_two_pockets() -> void:
	var run := _evening(100_00)
	assert_bool(run.buy_upgrade("jacket")).is_true()
	assert_int(run.pocket_slots).is_equal(6)
	assert_int(_through_json(run).pocket_slots).is_equal(6)


# --- Parlantina e Saldi ---

func test_smooth_talk_lowers_the_price_at_the_counter() -> void:
	_run.upgrades["smooth_talk"] = 2
	_run.money = 10_00
	_run.grab_pack(_shop, 0)
	assert_int(_run.held_price()).is_equal(320)
	assert_bool(_run.pay_held(_shop)).is_true()
	assert_int(_run.money).is_equal(680)
	assert_int(_run.spent_at_counter_today).is_equal(320)


func test_thursday_sale_stacks_with_smooth_talk() -> void:
	_run.upgrades["smooth_talk"] = 3
	_run.upgrades["thursday_sale"] = 1
	_run.day = 4
	assert_int(_run.pack_price_at(_shop)).is_equal(160)


# --- Carrello ---

func test_without_the_cart_one_thing_in_hand() -> void:
	_run.grab_pack(_shop, 0)
	assert_bool(_run.can_grab(_shop, 1)).is_false()


func test_the_cart_carries_ten_packs_to_the_counter() -> void:
	_run.upgrades["shopping_cart"] = 1
	for spot in 10:
		assert_bool(_run.grab_pack(_shop, spot)).is_true()
	assert_bool(_run.grab_pack(_shop, 10)).is_false()
	assert_int(_run.held_items.size()).is_equal(10)
	assert_int(_run.held_price()).is_equal(10 * 400)
	# Non si ruba con la roba da pagare nel carrello.
	assert_bool(_run.can_steal(_shop, 20)).is_false()


func test_paying_the_cart_fills_the_pockets_and_keeps_the_rest_in_the_cart() -> void:
	_run.upgrades["shopping_cart"] = 1
	_run.money = 100_00
	for spot in 10:
		_run.grab_pack(_shop, spot)
	assert_bool(_run.pay_held(_shop)).is_true()
	assert_int(_run.money).is_equal(60_00)
	assert_int(_run.pockets.size()).is_equal(4)
	assert_int(_run.cart_paid.size()).is_equal(6)
	assert_bool(_run.cart_paid.all(func(p: Pack) -> bool: return p.paid)).is_true()
	# Nel carrello restano 4 posti: si torna a prendere, fino a riempirlo.
	for spot in range(20, 24):
		assert_bool(_run.grab_pack(_shop, spot)).is_true()
	assert_bool(_run.can_grab(_shop, 30)).is_false()


func test_the_chute_empties_the_cart_too() -> void:
	_run.upgrades["shopping_cart"] = 1
	_run.money = 100_00
	for spot in 6:
		_run.grab_pack(_shop, spot)
	_run.pay_held(_shop)
	assert_int(_run.empty_pockets()).is_equal(6)
	assert_int(_run.deposit.size()).is_equal(6)
	assert_array(_run.cart_paid).is_empty()


func test_the_cart_only_takes_packs_from_one_shop() -> void:
	_run.upgrades["shopping_cart"] = 1
	var other := _run.add_shop(load(LEVEL_1))
	_run.grab_pack(_shop, 0)
	assert_bool(_run.can_grab(other, 0)).is_false()


func test_closing_puts_every_pack_in_hand_back() -> void:
	_run.upgrades["shopping_cart"] = 1
	for spot in 3:
		_run.grab_pack(_shop, spot)
	_run.close_shops()
	assert_array(_run.held_items).is_empty()
	assert_int(_run.shops[_shop].stock()).is_equal(40)


func test_put_back_returns_the_last_pack_grabbed() -> void:
	_run.upgrades["shopping_cart"] = 1
	_run.grab_pack(_shop, 3)
	_run.grab_pack(_shop, 7)
	assert_bool(_run.put_back_held()).is_true()
	assert_bool(_run.shops[_shop].has_pack(7)).is_true()
	assert_int(_run.held_spot).is_equal(3)


func test_stranded_loses_the_cart_too() -> void:
	var run := Run.new_game(3)
	run.upgrades["shopping_cart"] = 1
	run.cart_paid.append(Pack.new(CardSets.base_set(), 1))
	run.pockets.append(Pack.new(CardSets.base_set(), 2))
	run.close_shops()
	for i in Run.HOMECOMING_TICKS:
		run.advance_tick()
	assert_int(run.packs_lost_today).is_equal(2)
	assert_array(run.cart_paid).is_empty()


func test_cart_and_hands_survive_the_save() -> void:
	_run.upgrades["shopping_cart"] = 1
	_run.money = 100_00
	_run.grab_pack(_shop, 0)
	_run.pay_held(_shop)
	for spot in [1, 2, 3, 4, 5]:
		_run.grab_pack(_shop, spot)
	_run.pay_held(_shop)
	_run.grab_pack(_shop, 8)
	_run.grab_pack(_shop, 9)
	var back := _through_json(_run)
	assert_int(back.cart_paid.size()).is_equal(2)
	assert_int(back.held_items.size()).is_equal(2)
	assert_int(back.held_spot).is_equal(9)
	assert_int(back.held_shop).is_equal(_shop)


func test_old_saves_with_one_pack_in_hand_still_load() -> void:
	_run.grab_pack(_shop, 4)
	var saved := _run.to_dict()
	saved.erase("held_items")
	saved.erase("cart_paid")
	saved.erase("supplies")
	saved["held"] = _run.held.to_dict()
	saved["held_shop"] = _shop
	saved["held_spot"] = 4
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_object(back).is_not_null()
	assert_int(back.held_spot).is_equal(4)


# --- Scontrino falso ---

func test_fake_receipt_saves_about_half_the_catches() -> void:
	_run.upgrades["fake_receipt"] = 1
	var excused := 0
	for i in 200:
		_run.shops[_shop].reset_strikes()
		if not _run.catch_red_handed(_shop):
			assert_bool(_run.last_catch_excused).is_true()
			excused += 1
		else:
			assert_bool(_run.last_catch_excused).is_false()
	assert_int(excused).is_between(70, 130)


func test_without_receipt_every_catch_is_a_strike() -> void:
	assert_bool(_run.catch_red_handed(_shop)).is_true()
	assert_bool(_run.last_catch_excused).is_false()


# --- Consumabili ---

func test_coins_are_bought_one_at_a_time_at_ten_euros() -> void:
	var run := _evening(100_00)
	run.backroom_level = 2
	assert_bool(run.buy_upgrade("coin")).is_true()
	assert_bool(run.buy_upgrade("coin")).is_true()
	assert_int(run.supply("coin")).is_equal(2)
	assert_int(run.money).is_equal(80_00)
	assert_int(run.upgrade_level("coin")).is_equal(0)
	# Non finiscono mai nella sezione Al massimo.
	assert_bool(run.upgrade_open("coin")).is_true()
	assert_int(_through_json(run).supply("coin")).is_equal(2)


func test_coins_wait_for_the_backroom_2() -> void:
	var run := _evening(100_00)
	assert_bool(run.buy_upgrade("coin")).is_false()


func test_throwing_a_coin_uses_it() -> void:
	_run.supplies["coin"] = 1
	assert_bool(_run.throw_coin()).is_true()
	assert_int(_run.supply("coin")).is_equal(0)
	assert_bool(_run.throw_coin()).is_false()


func test_disguise_lets_you_back_in_once_a_day() -> void:
	var other := _run.add_shop(load(LEVEL_1))
	_run.supplies["disguise"] = 2
	assert_bool(_run.can_disguise(_shop)).is_false()
	for i in 3:
		_run.catch_red_handed(_shop)
		_run.catch_red_handed(other)
	assert_bool(_run.use_disguise(_shop)).is_true()
	assert_bool(_run.is_banned(_shop)).is_false()
	assert_int(_run.shops[_shop].strikes).is_equal(0)
	assert_int(_run.supply("disguise")).is_equal(1)
	# Una volta al giorno.
	assert_bool(_run.use_disguise(other)).is_false()
	_run.begin_day()
	assert_bool(_run.disguise_used_today).is_false()


func test_disguise_price_is_fifty_euros() -> void:
	assert_int(Upgrades.find("disguise").price(0)).is_equal(50_00)
	assert_int(Upgrades.find("coin").price(0)).is_equal(10_00)


# --- Tutto lo scaffale ---

func test_whole_shelf_needs_the_upgrade() -> void:
	_run.money = 1_000_00
	assert_bool(_run.can_whole_shelf(_shop)).is_false()
	assert_bool(_run.buy_whole_shelf(_shop, [5] as Array[int])).is_false()


func test_whole_shelf_delivers_to_the_deposit_and_empties_the_shelf() -> void:
	_run.upgrades["whole_shelf"] = 1
	_run.upgrades["smooth_talk"] = 3
	_run.money = 1_000_00
	var lines := _run.whole_shelf_lines(_shop)
	assert_int(lines.size()).is_equal(1)
	assert_int(lines[0].stock).is_equal(40)
	assert_int(lines[0].unit_price).is_equal(280)
	assert_int(_run.whole_shelf_total(_shop, [25] as Array[int])).is_equal(25 * 280)
	assert_bool(_run.buy_whole_shelf(_shop, [25] as Array[int])).is_true()
	assert_int(_run.money).is_equal(1_000_00 - 25 * 280)
	assert_int(_run.spent_at_counter_today).is_equal(25 * 280)
	assert_int(_run.deposit.size()).is_equal(25)
	assert_bool(_run.deposit.all(func(p: Pack) -> bool: return p.paid)).is_true()
	assert_int(_run.shops[_shop].stock()).is_equal(15)
	# Non si ruba più quello che è stato comprato, fino al mattino.
	assert_int(_run.whole_shelf_lines(_shop)[0].stock).is_equal(15)
	_run.begin_day()
	assert_int(_run.shops[_shop].stock()).is_equal(40)


func test_whole_shelf_takes_the_packs_still_there() -> void:
	_run.upgrades["whole_shelf"] = 1
	_run.money = 1_000_00
	_run.steal_pack(_shop, 0)
	assert_bool(_run.buy_whole_shelf(_shop, [39] as Array[int])).is_true()
	assert_int(_run.shops[_shop].stock()).is_equal(0)
	assert_bool(_run.buy_whole_shelf(_shop, [1] as Array[int])).is_false()


func test_whole_shelf_never_goes_into_debt() -> void:
	_run.upgrades["whole_shelf"] = 1
	_run.money = 10_00
	var line := _run.whole_shelf_lines(_shop)[0]
	assert_int(Run.whole_shelf_max(line, _run.money)).is_equal(2)
	assert_bool(_run.buy_whole_shelf(_shop, [3] as Array[int])).is_false()
	assert_int(_run.money).is_equal(10_00)
	assert_bool(_run.buy_whole_shelf(_shop, [0] as Array[int])).is_false()


func test_whole_shelf_is_closed_when_banned_or_with_full_hands() -> void:
	_run.upgrades["whole_shelf"] = 1
	_run.money = 1_000_00
	_run.grab_pack(_shop, 0)
	assert_bool(_run.can_whole_shelf(_shop)).is_false()
	_run.put_back_held()
	for i in 3:
		_run.catch_red_handed(_shop)
	assert_bool(_run.can_whole_shelf(_shop)).is_false()
