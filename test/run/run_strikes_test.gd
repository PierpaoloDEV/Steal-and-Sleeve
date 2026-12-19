extends GdUnitTestSuite
## I richiami (SPEC §4.3): sono del negozio, al massimo 3, e si azzerano ogni giornata.
## Al terzo sei cacciato (§4.2): quel negozio resta chiuso per te fino a fine giornata.
## Un flagrante non tocca le tasche né la scorta.

const LEVEL_1 := "res://data/shops/shop_level_1.tres"

var _run: Run
var _shop: int


func before_test() -> void:
	_run = Run.new()
	_shop = _run.add_shop(load(LEVEL_1))


func test_a_shop_starts_with_no_strikes() -> void:
	assert_int(_run.shops[_shop].strikes).is_equal(0)


func test_each_catch_is_one_strike_up_to_three() -> void:
	for expected in [1, 2, 3]:
		assert_bool(_run.catch_red_handed(_shop)).is_true()
		assert_int(_run.shops[_shop].strikes).is_equal(expected)
	assert_bool(_run.catch_red_handed(_shop)).is_false()
	assert_int(_run.shops[_shop].strikes).is_equal(RunShop.MAX_STRIKES)


func test_strikes_belong_to_their_shop() -> void:
	var other := _run.add_shop(load(LEVEL_1))
	_run.catch_red_handed(_shop)
	assert_int(_run.shops[other].strikes).is_equal(0)


func test_pockets_and_stock_stay_as_they_are() -> void:
	_run.steal_pack(_shop, 0)
	_run.catch_red_handed(_shop)
	assert_int(_run.pockets.size()).is_equal(1)
	assert_int(_run.shops[_shop].stock()).is_equal(39)


func test_strikes_reset_for_a_new_day() -> void:
	_run.catch_red_handed(_shop)
	_run.catch_red_handed(_shop)
	_run.shops[_shop].reset_strikes()
	assert_int(_run.shops[_shop].strikes).is_equal(0)


func test_wrong_shop_is_refused() -> void:
	assert_bool(_run.catch_red_handed(-1)).is_false()
	assert_bool(_run.catch_red_handed(_shop + 1)).is_false()


func _strike_out() -> void:
	for i in RunShop.MAX_STRIKES:
		_run.catch_red_handed(_shop)


func test_the_third_strike_bans_you_from_the_shop() -> void:
	_run.catch_red_handed(_shop)
	_run.catch_red_handed(_shop)
	assert_bool(_run.is_banned(_shop)).is_false()
	_run.catch_red_handed(_shop)
	assert_bool(_run.is_banned(_shop)).is_true()
	assert_int(_run.ejections_today).is_equal(1)


func test_a_banned_shop_lets_you_neither_steal_nor_buy() -> void:
	_strike_out()
	assert_bool(_run.can_steal(_shop, 0)).is_false()
	assert_bool(_run.steal_pack(_shop, 0)).is_false()
	assert_bool(_run.can_grab(_shop, 0)).is_false()
	assert_bool(_run.grab_pack(_shop, 0)).is_false()
	assert_int(_run.shops[_shop].stock()).is_equal(40)


func test_the_ban_is_only_for_that_shop() -> void:
	var other := _run.add_shop(load(LEVEL_1))
	_strike_out()
	assert_bool(_run.is_banned(other)).is_false()
	assert_bool(_run.can_steal(other, 0)).is_true()


func test_ejected_you_keep_your_pockets_and_the_pack_in_hand_goes_back() -> void:
	_run.steal_pack(_shop, 0)
	_run.money = 10_000
	_run.grab_pack(_shop, 1)
	_strike_out()
	assert_int(_run.pockets.size()).is_equal(1)
	assert_object(_run.held).is_null()
	assert_bool(_run.shops[_shop].has_pack(1)).is_true()
	assert_int(_run.money).is_equal(10_000)


func test_ejections_count_through_the_day() -> void:
	var other := _run.add_shop(load(LEVEL_1))
	_strike_out()
	for i in RunShop.MAX_STRIKES:
		_run.catch_red_handed(other)
	assert_int(_run.ejections_today).is_equal(2)


func test_a_new_day_reopens_the_shop_and_clears_strikes() -> void:
	_strike_out()
	_run.begin_day()
	assert_bool(_run.is_banned(_shop)).is_false()
	assert_int(_run.shops[_shop].strikes).is_equal(0)
	assert_int(_run.ejections_today).is_equal(0)
	assert_bool(_run.can_steal(_shop, 0)).is_true()
