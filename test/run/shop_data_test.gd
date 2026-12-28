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
	for level in ShopData.LEVELS:
		var data := ShopData.for_level(level)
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
		if file.ends_with(".tres") and file != "fair.tres":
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
	assert_int(ShopData.for_level(4).upgrade_price(0)).is_equal(8_000_00)
	assert_int(ShopData.for_level(4).upgrade_price(1)).is_equal(9_200_00)
	assert_int(ShopData.for_level(5).upgrade_price(1)).is_equal(112_000_00)
	assert_int(ShopData.for_level(6).upgrade_price(1)).is_equal(648_000_00)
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
		_check_register(data)
		var room := Rect2(-data.size / 2.0, data.size).grow(0.01)
		var taken: Array[Rect2] = []
		var shelves := Shop.shelves_of(data)
		shelves.append_array(Shop.cabinet_transforms(data))
		for t in shelves:
			taken.append(_ground(t, Vector2(1.2, Shop.SHELF_DEPTH)))
		assert_int(shelves.size()).is_equal(data.shelf_count() + data.cabinet_count())
		var counter := Shop.counter_position(data)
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


## Superficie e scorta dei livelli 4–6 (§3.7), e gli scaffali non si toccano né si perdono.
func test_the_big_shops_follow_the_stock_table() -> void:
	var table := {4: [Vector2(14, 18), 400, 5, 60_00], 5: [Vector2(18, 24), 800, 10, 160_00],
			6: [Vector2(20, 38), 1600, 20, 160_00]}
	for level: int in table:
		var data := ShopData.for_level(level)
		assert_array([data.size, data.packs, data.boxes, data.pack_price]).is_equal(table[level])
		assert_int(data.floors).is_equal(2 if level == 6 else 1)
		var room := Rect2(-data.size / 2.0, data.size)
		var placed: Array[AABB] = []
		for t: Transform3D in Shop.shelves_of(data) + Shop.cabinet_transforms(data):
			var mine := _ground(t, Vector2(1.2, Shop.SHELF_DEPTH)).grow(-0.01)
			assert_bool(room.encloses(mine)).is_true()
			assert_bool(data.stairs.intersects(mine)).is_false()
			var box := AABB(Vector3(mine.position.x, t.origin.y, mine.position.y), Vector3(mine.size.x, 1.7, mine.size.y))
			for other in placed:
				assert_bool(other.intersects(box)).override_failure_message("livello %d: %s" % [level, t.origin]).is_false()
			placed.append(box)
		assert_int(placed.size()).is_equal(data.shelf_count() + data.cabinet_count())


## Ogni livello ha i suoi tavoli dei giocatori (§3.7), la Fiera no; attorno ci si passa.
func test_every_level_has_tables_clear_of_the_furniture() -> void:
	var shops: Array[ShopData] = [Run.FAIR_DATA]
	for level in ShopData.LEVELS:
		shops.append(ShopData.for_level(level))
	for data in shops:
		assert_bool(data.table_spots.is_empty()).override_failure_message("Livello %d" % data.level) \
				.is_equal(data.is_fair())
		var counter := Shop._footprint(Transform3D(Basis.IDENTITY, Shop.counter_position(data)),
				Vector2(Shop.COUNTER_SIZE.x, Shop.COUNTER_SIZE.z))
		var taken: Array[Rect2] = [counter]
		if data.stairs.has_area():
			taken.append(data.stairs)
		for t in Shop.table_transforms(data):
			var place := Shop._footprint(t, GameTable.FOOTPRINT)
			for other in taken:
				assert_bool(place.grow(0.35).intersects(other)).override_failure_message("Livello %d" % data.level).is_false()
			taken.append(place)
			assert_bool(Rect2(-data.size / 2.0, data.size).encloses(place)).is_true()
			for other in Shop.shelves_of(data) + Shop.cabinet_transforms(data):
				assert_bool(place.intersects(Shop._footprint(other, Vector2(1.2, Shop.SHELF_DEPTH)))).is_false()
			for spot in data.key_spots:
				assert_bool(place.has_point(Vector2(spot.position.x, spot.position.z))).is_false()


## I mobili coprono ogni scaffale una volta sola e al suo posto; quelli lunghi ci sono dappertutto e
## non mescolano set nuovo e Vecchie edizioni.
func test_shelf_units_cover_every_shelf() -> void:
	var shops: Array[ShopData] = [Run.FAIR_DATA]
	for level in ShopData.LEVELS:
		shops.append(ShopData.for_level(level))
	for data in shops:
		var placed := Shop.shelves_of(data)
		@warning_ignore("integer_division")
		var first_old := (data.packs - data.old_edition_packs()) / ShopData.PACKS_PER_SHELF
		var seen := {}
		var long := 0
		for unit in ShelfUnit.units_of(data):
			if unit.shelves.size() == ShelfUnit.LONG_BAYS:
				long += 1
			var middle := (unit.shelves.size() - 1) / 2.0
			for bay in unit.shelves.size():
				var shelf := unit.shelves[bay]
				assert_bool(seen.has(shelf)).is_false()
				seen[shelf] = true
				assert_bool(shelf >= first_old).is_equal(unit.shelves[0] >= first_old)
				var at := unit.transform * Vector3((bay - middle) * Shop.SHELF_STEP, 0, 0)
				assert_vector(at).is_equal_approx(placed[shelf].origin, Vector3.ONE * 0.01)
				assert_vector(unit.transform.basis.z).is_equal_approx(placed[shelf].basis.z, Vector3.ONE * 0.01)
		assert_int(seen.size()).is_equal(data.shelf_count())
		assert_int(long).override_failure_message("Livello %d" % data.level).is_greater(0)


## La cassa con la chiave sta sul bancone: se il bancone si sposta, deve seguirlo.
func _check_register(data: ShopData) -> void:
	for spot in data.key_spots:
		if spot.name_key == "KEY_SPOT_REGISTER":
			var offset := spot.position - Shop.counter_position(data)
			assert_float(absf(offset.x)).is_less(Shop.COUNTER_SIZE.x / 2.0)
			assert_float(absf(offset.z)).is_less(Shop.COUNTER_SIZE.z / 2.0)
