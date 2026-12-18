extends GdUnitTestSuite
## Rubare passa dal Run (SPEC §3.5 B, §12.2): la bustina lascia lo scaffale del negozio
## e finisce in tasca; a tasche piene non si ruba più.

const LEVEL_1 := "res://data/shops/shop_level_1.tres"

var _run: Run
var _shop: int


func before_test() -> void:
	_run = Run.new()
	_shop = _run.add_shop(load(LEVEL_1))


func test_a_new_shop_has_its_full_stock() -> void:
	assert_int(_run.shops[_shop].stock()).is_equal(40)
	assert_bool(_run.shops[_shop].has_pack(0)).is_true()
	assert_bool(_run.shops[_shop].has_pack(39)).is_true()


func test_pockets_start_empty_with_four_slots() -> void:
	assert_int(_run.pockets.size()).is_equal(0)
	assert_int(_run.pocket_slots).is_equal(4)
	assert_bool(_run.pockets_full()).is_false()


func test_stealing_moves_the_pack_from_the_shelf_to_the_pockets() -> void:
	assert_bool(_run.steal_pack(_shop, 7)).is_true()
	assert_int(_run.pockets.size()).is_equal(1)
	assert_int(_run.shops[_shop].stock()).is_equal(39)
	assert_bool(_run.shops[_shop].has_pack(7)).is_false()
	assert_bool(_run.pockets[0].paid).is_false()


func test_an_empty_spot_cannot_be_stolen_twice() -> void:
	_run.steal_pack(_shop, 7)
	assert_bool(_run.can_steal(_shop, 7)).is_false()
	assert_bool(_run.steal_pack(_shop, 7)).is_false()
	assert_int(_run.pockets.size()).is_equal(1)


func test_full_pockets_stop_the_theft() -> void:
	for slot in 4:
		assert_bool(_run.steal_pack(_shop, slot)).is_true()
	assert_bool(_run.pockets_full()).is_true()
	assert_bool(_run.can_steal(_shop, 4)).is_false()
	assert_bool(_run.steal_pack(_shop, 4)).is_false()
	assert_int(_run.pockets.size()).is_equal(4)
	assert_int(_run.shops[_shop].stock()).is_equal(36)
	assert_bool(_run.shops[_shop].has_pack(4)).is_true()


func test_wrong_shop_or_spot_is_refused() -> void:
	assert_bool(_run.steal_pack(_shop + 1, 0)).is_false()
	assert_bool(_run.steal_pack(-1, 0)).is_false()
	assert_bool(_run.steal_pack(_shop, 40)).is_false()
	assert_bool(_run.steal_pack(_shop, -1)).is_false()
	assert_int(_run.pockets.size()).is_equal(0)


func test_each_shop_has_its_own_stock() -> void:
	var other := _run.add_shop(load(LEVEL_1))
	_run.steal_pack(other, 3)
	assert_int(_run.shops[_shop].stock()).is_equal(40)
	assert_int(_run.shops[other].stock()).is_equal(39)
