extends GdUnitTestSuite
## Le stanze segrete nel Run (SPEC §3.10): in quali negozi stanno, quando si apre il passaggio, cosa
## resta la mattina dopo e nel salvataggio.


## Una partita di giorno con tutti i negozi, al livello `level`.
func _city(level := 2, p_seed := 7) -> Run:
	var run := Run.new()
	run.game_seed = p_seed
	for i in Run.SECRET_ROOM_BANDS[-1].y + 1:
		run.add_shop(ShopData.for_level(level))
	return run


func _reload(saved: Dictionary) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(saved)))


func test_five_shops_one_for_each_band() -> void:
	for p_seed in 50:
		var run := Run.new()
		run.game_seed = p_seed
		var found := run.secret_shops()
		assert_array(found).has_size(5)
		for i in found.size():
			var band := Run.SECRET_ROOM_BANDS[i]
			assert_int(found[i]).is_between(band.x, band.y)
		assert_array(run.secret_shops()).is_equal(found)


func test_the_bands_cover_every_lot_of_the_city() -> void:
	var next := 0
	for band in Run.SECRET_ROOM_BANDS:
		assert_int(band.x).is_equal(next)
		next = band.y + 1
	assert_int(next).is_equal(City.all_lots())


func test_different_games_and_cities_hide_them_elsewhere() -> void:
	var seen := {}
	for p_seed in 20:
		for city in [1, 2]:
			var run := Run.new()
			run.game_seed = p_seed
			run.city = city
			seen[run.secret_shops()] = true
	assert_int(seen.size()).is_greater(10)


func test_the_room_shows_up_at_level_2_and_stays() -> void:
	for level in ShopData.LEVELS:
		var run := _city(level)
		for shop in run.shops.size():
			assert_bool(run.has_secret_room(shop)) \
					.is_equal(level >= 2 and run.secret_shops().has(shop))
	assert_bool(_city().has_secret_room(Run.FAIR)).is_false()


func test_pulling_the_lever_opens_it_until_the_morning() -> void:
	var run := _city()
	var shop := run.secret_shops()[0]
	assert_bool(run.open_secret(shop)).is_true()
	assert_bool(run.shops[shop].secret_open).is_true()
	assert_bool(run.open_secret(shop)).is_false()
	run.begin_day()
	assert_bool(run.shops[shop].secret_open).is_false()
	assert_bool(run.shops[shop].secret_found).is_true()
	assert_bool(run.can_open_secret(shop)).is_true()


func test_a_shop_without_a_room_has_nothing_to_open() -> void:
	var run := _city()
	for shop in run.shops.size():
		if not run.secret_shops().has(shop):
			assert_bool(run.open_secret(shop)).is_false()


func test_it_stays_shut_when_banned_or_closed() -> void:
	var run := _city()
	var shop := run.secret_shops()[0]
	run.shops[shop].banned = true
	assert_bool(run.can_open_secret(shop)).is_false()
	run.shops[shop].banned = false
	run.phase = Run.Phase.CLOSING
	assert_bool(run.can_open_secret(shop)).is_false()


func test_with_full_pockets_the_lever_acts_like_the_packs_until_found() -> void:
	var run := _city()
	var shop := run.secret_shops()[0]
	while not run.pockets_full():
		run.steal_pack(shop, run.shops[shop].filled_spots()[0])
	assert_bool(run.can_open_secret(shop)).is_false()
	run.shops[shop].secret_found = true
	assert_bool(run.can_open_secret(shop)).is_true()


func test_levelling_up_keeps_the_discovery() -> void:
	var run := _city()
	var shop := run.secret_shops()[0]
	run.open_secret(shop)
	run.shops[shop].level_up(ShopData.for_level(3), run.sets_of_level(3)[0], null)
	assert_bool(run.has_secret_room(shop)).is_true()
	assert_bool(run.shops[shop].secret_found).is_true()
	assert_bool(run.shops[shop].secret_open).is_false()


func test_it_is_saved_and_old_saves_have_everything_to_find() -> void:
	var run := _city()
	var shop := run.secret_shops()[0]
	run.open_secret(shop)
	var saved := run.to_dict()
	var loaded := _reload(saved)
	assert_object(loaded).is_not_null()
	assert_array(loaded.secret_shops()).is_equal(run.secret_shops())
	assert_bool(loaded.shops[shop].secret_found).is_true()
	assert_bool(loaded.shops[shop].secret_open).is_true()
	var old := saved.duplicate(true)
	for one: Dictionary in old.shops:
		one.erase("secret_found")
		one.erase("secret_open")
	loaded = _reload(old)
	assert_object(loaded).is_not_null()
	assert_bool(loaded.shops[shop].secret_found).is_false()
	assert_bool(loaded.shops[shop].secret_open).is_false()
