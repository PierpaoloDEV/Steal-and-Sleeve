extends GdUnitTestSuite
## Le regole del minigioco del Grimaldello (SPEC §9.1): tre colpi nel verde aprono, fuori no.


func _game() -> LockpickGame:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	return LockpickGame.new(rng)


func test_three_strikes_in_the_green_open_it() -> void:
	var game := _game()
	for pin in LockpickGame.PINS:
		assert_bool(game.is_open()).is_false()
		game.tip = game.zone + game.zone_width() / 2.0
		assert_bool(game.strike()).is_true()
	assert_bool(game.is_open()).is_true()


func test_a_slip_keeps_the_pins_already_set() -> void:
	var game := _game()
	game.tip = game.zone
	game.strike()
	game.tip = game.zone - 0.01 if game.zone > 0.02 else game.zone + game.zone_width() + 0.01
	assert_bool(game.strike()).is_false()
	assert_int(game.pins).is_equal(1)


func test_the_tip_sweeps_the_whole_lock_and_zones_shrink() -> void:
	var game := _game()
	var low := 1.0
	var high := 0.0
	for i in 120:
		game.update(1.0 / 60.0)
		low = minf(low, game.tip)
		high = maxf(high, game.tip)
	assert_float(low).is_less(0.05)
	assert_float(high).is_greater(0.95)
	assert_float(LockpickGame.ZONES[2]).is_less(LockpickGame.ZONES[0])
	assert_float(LockpickGame.SLIP_HEARD_FROM).is_greater(LockpickGame.CLICK_HEARD_FROM)
