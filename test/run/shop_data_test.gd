extends GdUnitTestSuite
## I negozi nei dati (SPEC §3.7, §7.1): livello 1 8×8 m con 40 bustine, livello 2 10×10 m
## con 80; i commessi di ogni livello vengono dalla tabella di §4.4.


func test_level_1_shop() -> void:
	var data: ShopData = load("res://data/shops/shop_level_1.tres")
	assert_int(data.level).is_equal(1)
	assert_that(data.size).is_equal(Vector2(8, 8))
	assert_int(data.packs).is_equal(40)
	assert_int(data.boxes).is_equal(0)


func test_shelves_hold_all_the_packs() -> void:
	var data := ShopData.new()
	data.packs = 40
	assert_int(data.shelf_count()).is_equal(5)
	assert_int(data.shelf_count() * ShopData.PACKS_PER_SHELF).is_greater_equal(data.packs)
	data.packs = 41
	assert_int(data.shelf_count()).is_equal(6)


func test_level_2_shop() -> void:
	var data: ShopData = load("res://data/shops/shop_level_2.tres")
	assert_int(data.level).is_equal(2)
	assert_that(data.size).is_equal(Vector2(10, 10))
	assert_int(data.packs).is_equal(80)
	assert_int(data.boxes).is_equal(1)
	assert_int(data.pack_price).is_equal(1000)


func test_clerks_by_level() -> void:
	var k := ShopData.ClerkKind
	assert_array(ShopData.clerks_for_level(1)).contains_exactly([k.DISTRACTED])
	assert_array(ShopData.clerks_for_level(2)).contains_exactly([k.WANDERER])
	assert_array(ShopData.clerks_for_level(4)).contains_exactly([k.CURIOUS, k.WANDERER])
	assert_array(ShopData.clerks_for_level(6)).contains_exactly(
			[k.CURIOUS, k.DISTRACTED, k.WANDERER, k.WANDERER])
	assert_array(ShopData.clerks_for_level(99)).is_empty()


func test_shop_files_use_the_clerks_of_their_level() -> void:
	for path in ["res://data/shops/shop_level_1.tres", "res://data/shops/shop_level_2.tres"]:
		var data: ShopData = load(path)
		assert_array(data.clerks).contains_exactly(ShopData.clerks_for_level(data.level))
