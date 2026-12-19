extends GdUnitTestSuite
## I richiami (SPEC §4.3): sono del negozio, al massimo 3, e si azzerano ogni giornata.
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
