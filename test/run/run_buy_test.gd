extends GdUnitTestSuite
## Comprare passa dal Run (SPEC §3.5 A, §12.2): la bustina afferrata lascia lo scaffale e
## resta in mano; al bancone si paga, i soldi calano e va in tasca col segno "comprata".

const LEVEL_1 := "res://data/shops/shop_level_1.tres"
const PRICE := 400

var _run: Run
var _shop: int


func before_test() -> void:
	_run = Run.new()
	_shop = _run.add_shop(load(LEVEL_1))


func test_a_new_run_has_no_money_and_empty_hands() -> void:
	assert_int(_run.money).is_equal(0)
	assert_object(_run.held).is_null()
	assert_int(_run.held_price()).is_equal(0)


func test_level_1_packs_cost_four_euros() -> void:
	assert_int(_run.shops[_shop].data.pack_price).is_equal(PRICE)


func test_grabbing_takes_the_pack_off_the_shelf_into_the_hand() -> void:
	assert_bool(_run.grab_pack(_shop, 5)).is_true()
	assert_object(_run.held).is_not_null()
	assert_bool(_run.held.paid).is_false()
	assert_int(_run.held_price()).is_equal(PRICE)
	assert_int(_run.shops[_shop].stock()).is_equal(39)
	assert_bool(_run.shops[_shop].has_pack(5)).is_false()
	assert_int(_run.pockets.size()).is_equal(0)


func test_one_thing_in_hand_at_a_time() -> void:
	_run.grab_pack(_shop, 5)
	assert_bool(_run.grab_pack(_shop, 6)).is_false()
	assert_bool(_run.steal_pack(_shop, 6)).is_false()
	assert_int(_run.shops[_shop].stock()).is_equal(39)
	assert_int(_run.pockets.size()).is_equal(0)


func test_putting_back_returns_the_pack_to_its_spot() -> void:
	_run.grab_pack(_shop, 5)
	assert_bool(_run.put_back_held()).is_true()
	assert_object(_run.held).is_null()
	assert_bool(_run.shops[_shop].has_pack(5)).is_true()
	assert_int(_run.shops[_shop].stock()).is_equal(40)
	assert_bool(_run.put_back_held()).is_false()


func test_paying_moves_the_money_and_marks_the_pack_bought() -> void:
	_run.money = 1000
	_run.grab_pack(_shop, 5)
	assert_bool(_run.pay_held(_shop)).is_true()
	assert_int(_run.money).is_equal(600)
	assert_object(_run.held).is_null()
	assert_int(_run.pockets.size()).is_equal(1)
	assert_bool(_run.pockets[0].paid).is_true()
	assert_int(_run.shops[_shop].stock()).is_equal(39)


func test_exact_money_is_enough() -> void:
	_run.money = PRICE
	_run.grab_pack(_shop, 5)
	assert_bool(_run.pay_held(_shop)).is_true()
	assert_int(_run.money).is_equal(0)


func test_no_debts() -> void:
	_run.money = PRICE - 1
	_run.grab_pack(_shop, 5)
	assert_bool(_run.can_pay(_shop)).is_false()
	assert_bool(_run.pay_held(_shop)).is_false()
	assert_int(_run.money).is_equal(PRICE - 1)
	assert_object(_run.held).is_not_null()
	assert_int(_run.pockets.size()).is_equal(0)


func test_paying_with_empty_hands_does_nothing() -> void:
	_run.money = 1000
	assert_bool(_run.pay_held(_shop)).is_false()
	assert_int(_run.money).is_equal(1000)


func test_pay_only_at_the_shop_the_pack_comes_from() -> void:
	var other := _run.add_shop(load(LEVEL_1))
	_run.money = 1000
	_run.grab_pack(_shop, 5)
	assert_bool(_run.pay_held(other)).is_false()
	assert_bool(_run.pay_held(_shop)).is_true()


func test_full_pockets_stop_the_grab() -> void:
	for spot in 4:
		_run.steal_pack(_shop, spot)
	assert_bool(_run.can_grab(_shop, 4)).is_false()
	assert_bool(_run.grab_pack(_shop, 4)).is_false()
	assert_object(_run.held).is_null()


func test_stolen_and_bought_packs_share_the_pockets() -> void:
	_run.money = 1000
	_run.steal_pack(_shop, 0)
	_run.grab_pack(_shop, 1)
	_run.pay_held(_shop)
	assert_int(_run.pockets.size()).is_equal(2)
	assert_bool(_run.pockets[0].paid).is_false()
	assert_bool(_run.pockets[1].paid).is_true()
