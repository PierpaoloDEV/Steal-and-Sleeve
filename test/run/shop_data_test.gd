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
	for path in ["res://data/shops/shop_level_1.tres", "res://data/shops/shop_level_2.tres",
			"res://data/shops/shop_level_3.tres"]:
		var data: ShopData = load(path)
		assert_array(data.clerks).contains_exactly(ShopData.clerks_for_level(data.level))


func test_level_3_shop() -> void:
	var data := ShopData.for_level(3)
	assert_int(data.level).is_equal(3)
	assert_that(data.size).is_equal(Vector2(12, 14))
	assert_int(data.packs).is_equal(150)
	assert_int(data.boxes).is_equal(2)
	assert_int(data.pack_price).is_equal(2400)


func test_every_level_is_in_the_list() -> void:
	for level in ShopData.LEVELS:
		assert_int(ShopData.for_level(level).level).is_equal(level)
	assert_object(ShopData.for_level(ShopData.top_level() + 1)).is_null()
	for file in DirAccess.get_files_at(ShopData.DIR):
		if file.ends_with(".tres"):
			assert_bool(ShopData.LEVELS.has(int(file.get_basename().get_slice("_", 2)))) \
					.override_failure_message(file).is_true()


## Il listino di §8.2 e §8.3: il prezzo dipende da quanti negozi sono già arrivati al livello.
func test_upgrade_prices_follow_the_price_list() -> void:
	var two := ShopData.for_level(2)
	var three := ShopData.for_level(3)
	var euros_two: Array[int] = []
	var euros_three: Array[int] = []
	for nth in 10:
		euros_two.append(roundi(two.upgrade_price(nth) / 100.0))
		euros_three.append(roundi(three.upgrade_price(nth) / 100.0))
	assert_array(euros_two).is_equal([60, 150, 150, 300, 400, 500, 700, 900, 1500, 1500])
	assert_array(euros_three).is_equal([500, 1000, 1800, 2500, 3500, 5000, 6000, 7000, 9000, 9000])
	assert_int(ShopData.for_level(1).upgrade_price(0)).is_equal(0)
	var growing := ShopData.new()
	growing.upgrade_prices = PackedInt64Array([8_000_00])
	growing.upgrade_growth = 1.15
	assert_int(growing.upgrade_price(1)).is_equal(9_200_00)


## I punti della chiave (§3.6) stanno nei dati: da 3 a 5 dove ci sono box, dentro al negozio e
## senza finire in uno scaffale, in una vetrinetta o nel bancone.
func test_shops_with_boxes_have_three_to_five_key_spots() -> void:
	for level in ShopData.LEVELS:
		var data := ShopData.for_level(level)
		if data.boxes == 0:
			assert_array(data.key_spots).is_empty()
			continue
		assert_int(data.key_spots.size()).is_between(3, 5)
		var room := Rect2(-data.size / 2.0, data.size).grow(0.01)
		var taken: Array[Rect2] = []
		var shelves := Shop.shelf_transforms(data.size, data.shelf_count())
		shelves.append_array(Shop.cabinet_transforms(data))
		for t in shelves:
			taken.append(_ground(t, Vector2(1.2, Shop.SHELF_DEPTH)))
		assert_int(shelves.size()).is_equal(data.shelf_count() + data.cabinet_count())
		var counter := Shop.counter_position(data.size)
		taken.append(_ground(Transform3D(Basis.IDENTITY, counter),
				Vector2(Shop.COUNTER_SIZE.x, Shop.COUNTER_SIZE.z)))
		var names := {}
		for spot in data.key_spots:
			names[spot.name_key] = true
			assert_str(tr(spot.name_key)).is_not_equal(spot.name_key)
			assert_bool(ResourceLoader.exists(spot.scene)).is_true()
			var at := Vector2(spot.position.x, spot.position.z)
			assert_bool(room.has_point(at)).override_failure_message(spot.name_key).is_true()
			if spot.footprint == Vector2.ZERO:
				continue
			var mine := _ground(spot.transform(), spot.footprint)
			assert_bool(room.encloses(mine)).override_failure_message(spot.name_key).is_true()
			for other in taken:
				assert_bool(other.intersects(mine)).override_failure_message(
						"%s, livello %d" % [spot.name_key, level]).is_false()
		assert_int(names.size()).is_equal(data.key_spots.size())


## Il rettangolo a terra di un mobile largo `size.x` e profondo `size.y` messo in `t`.
func _ground(t: Transform3D, size: Vector2) -> Rect2:
	var half := (t.basis * Vector3(size.x, 0, size.y)).abs() / 2.0
	return Rect2(t.origin.x - half.x, t.origin.z - half.z, half.x * 2.0, half.z * 2.0)
