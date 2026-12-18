extends GdUnitTestSuite
## Il negozio di livello 1 nei dati (SPEC §3.7): 8×8 m, 40 bustine, nessun box.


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
