extends GdUnitTestSuite
## Il Run è un oggetto di dati che avanza a tick, senza scene.


func test_run_is_plain_data() -> void:
	var run: Object = Run.new()
	assert_bool(run is RefCounted).is_true()
	assert_bool(run is Node).is_false()


func test_run_advances_one_tick_at_a_time() -> void:
	var run := Run.new()
	for i in 25:
		run.advance_tick()
	assert_int(run.tick_count).is_equal(25)


func test_new_game_starts_broke_with_the_starting_shops() -> void:
	var run := Run.new_game()
	assert_int(run.money).is_equal(0)
	assert_int(run.shops.size()).is_equal(Run.STARTING_SHOPS)
	for shop in run.shops:
		assert_int(shop.data.level).is_equal(1)
		assert_int(shop.stock()).is_equal(shop.data.packs)


func test_shops_always_get_the_same_names_in_order() -> void:
	var run := Run.new_game()
	assert_str(run.shops[0].shop_name).is_equal("Il Mazzo")
	assert_str(run.shops[1].shop_name).is_equal("Carte & Co.")
	# Dopo l'ultimo nome della lista si ricomincia dal primo.
	assert_str(RunShop.name_for(RunShop.NAMES.size())).is_equal("Il Mazzo")
	assert_str(RunShop.name_for(RunShop.NAMES.size() + 1)).is_equal("Carte & Co.")


func test_the_game_card_numbers() -> void:
	# Quello che il menu scrive sulla scheda di una partita (§10, §12.5).
	var run := Run.new_game(3)
	assert_int(run.city).is_equal(1)
	assert_float(run.villa_fraction()).is_equal(0.0)
	run.money = Balance.shared().villa_price / 200
	assert_float(run.villa_fraction()).is_equal_approx(0.005, 0.000001)
	run.money = Balance.shared().villa_price * 2
	assert_float(run.villa_fraction()).is_equal(1.0)
	for i in 125 * TickClock.TICKS_PER_SECOND:
		run.advance_tick()
	assert_int(run.play_seconds()).is_equal(125)
