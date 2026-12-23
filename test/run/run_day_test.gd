extends GdUnitTestSuite
## Il ciclo della giornata nel Run (SPEC §2, §3.2, §3.4, §5.1): giornata da 4 minuti con
## campanella, chiusura e 30 s per rientrare, sera senza timer, giorni della settimana dal
## lunedì, scorte rifornite la mattina, Scivolo e Deposito.


func _ticks(run: Run, count: int) -> void:
	# L'orologio fermo del primo giorno (§2.2) lo prova run_first_day_test: qui corre.
	if run.first_day != null:
		run.first_day.release_clock()
	for i in count:
		run.advance_tick()


func _steal_some(run: Run, count: int) -> void:
	for spot in count:
		assert_bool(run.steal_pack(0, spot)).is_true()


func _end_day_at_home(run: Run) -> void:
	_ticks(run, run.ticks_left)
	run.arrive_home()


func test_new_game_starts_on_monday_with_the_shops_open() -> void:
	var run := Run.new_game()
	assert_int(run.day).is_equal(1)
	assert_int(run.weekday()).is_equal(0)
	assert_int(run.phase).is_equal(Run.Phase.DAY)
	assert_bool(run.shops_open()).is_true()
	assert_int(run.ticks_left).is_equal(4 * 60 * TickClock.TICKS_PER_SECOND)
	assert_int(run.seconds_left()).is_equal(4 * 60)


func test_the_timer_goes_down_to_closing() -> void:
	var run := Run.new_game()
	_ticks(run, run.day_ticks / 2)
	assert_int(run.seconds_left()).is_equal(2 * 60)
	_ticks(run, run.day_ticks / 2 - 1)
	# Finché i negozi sono aperti non si legge mai 0:00.
	assert_int(run.seconds_left()).is_equal(1)


func test_bell_rings_one_minute_before_closing() -> void:
	var run := Run.new_game()
	_ticks(run, run.day_ticks - Run.BELL_TICKS - 1)
	assert_bool(run.bell_rung).is_false()
	run.advance_tick()
	assert_bool(run.bell_rung).is_true()
	assert_bool(run.shops_open()).is_true()


func test_after_four_minutes_the_shops_close() -> void:
	var run := Run.new_game()
	_ticks(run, 4 * 60 * TickClock.TICKS_PER_SECOND - 1)
	assert_bool(run.shops_open()).is_true()
	run.advance_tick()
	assert_int(run.phase).is_equal(Run.Phase.CLOSING)
	assert_bool(run.shops_open()).is_false()
	assert_int(run.ticks_left).is_equal(30 * TickClock.TICKS_PER_SECOND)
	# A negozi chiusi non si ruba né si afferra più niente.
	assert_bool(run.can_steal(0, 0)).is_false()
	assert_bool(run.can_grab(0, 0)).is_false()


func test_closing_puts_the_held_pack_back() -> void:
	var run := Run.new_game()
	assert_bool(run.grab_pack(0, 3)).is_true()
	run.close_shops()
	assert_object(run.held).is_null()
	assert_bool(run.shops[0].has_pack(3)).is_true()


func test_back_home_in_time_keeps_the_pockets() -> void:
	var run := Run.new_game()
	_steal_some(run, 3)
	run.close_shops()
	_ticks(run, Run.HOMECOMING_TICKS - 1)
	run.arrive_home()
	assert_bool(run.is_evening()).is_true()
	assert_int(run.pockets.size()).is_equal(3)
	assert_int(run.packs_lost_today).is_equal(0)


func test_not_back_in_thirty_seconds_loses_the_pockets() -> void:
	var run := Run.new_game()
	_steal_some(run, 3)
	run.close_shops()
	_ticks(run, Run.HOMECOMING_TICKS)
	assert_bool(run.is_evening()).is_true()
	assert_array(run.pockets).is_empty()
	assert_int(run.packs_lost_today).is_equal(3)
	assert_array(run.deposit).is_empty()


func test_arriving_home_during_the_day_changes_nothing() -> void:
	var run := Run.new_game()
	run.arrive_home()
	assert_int(run.phase).is_equal(Run.Phase.DAY)


func test_the_evening_has_no_timer() -> void:
	var run := Run.new_game()
	_end_day_at_home(run)
	assert_bool(run.is_evening()).is_true()
	_ticks(run, 100 * 60 * TickClock.TICKS_PER_SECOND)
	assert_bool(run.is_evening()).is_true()
	assert_int(run.day).is_equal(1)


func test_flipping_the_sign_only_works_in_the_evening() -> void:
	var run := Run.new_game()
	assert_bool(run.open_shop()).is_false()
	run.close_shops()
	assert_bool(run.open_shop()).is_false()
	run.arrive_home()
	assert_bool(run.open_shop()).is_true()
	assert_int(run.day).is_equal(2)
	assert_bool(run.shops_open()).is_true()
	assert_int(run.ticks_left).is_equal(run.day_ticks)
	assert_bool(run.bell_rung).is_false()


func test_weekday_advances_every_day_and_wraps_to_monday() -> void:
	var run := Run.new_game()
	var seen: Array[int] = [run.weekday()]
	for i in 7:
		_end_day_at_home(run)
		run.open_shop()
		seen.append(run.weekday())
	assert_array(seen).is_equal([0, 1, 2, 3, 4, 5, 6, 0])
	assert_int(run.day).is_equal(8)


func test_shops_restock_in_the_morning() -> void:
	var run := Run.new_game()
	_steal_some(run, 4)
	run.empty_pockets()
	assert_int(run.shops[0].stock()).is_equal(run.shops[0].data.packs - 4)
	_end_day_at_home(run)
	assert_int(run.shops[0].stock()).is_equal(run.shops[0].data.packs - 4)
	run.open_shop()
	assert_int(run.shops[0].stock()).is_equal(run.shops[0].data.packs)


func test_a_new_day_clears_strikes_and_bans() -> void:
	var run := Run.new_game()
	for i in RunShop.MAX_STRIKES:
		run.catch_red_handed(0)
	assert_bool(run.is_banned(0)).is_true()
	_end_day_at_home(run)
	run.open_shop()
	assert_bool(run.is_banned(0)).is_false()
	assert_int(run.shops[0].strikes).is_equal(0)


func test_the_chute_moves_the_pockets_to_the_deposit() -> void:
	var run := Run.new_game()
	_steal_some(run, 4)
	assert_bool(run.pockets_full()).is_true()
	assert_bool(run.can_empty_pockets()).is_true()
	var pockets := run.pockets.duplicate()
	assert_int(run.empty_pockets()).is_equal(4)
	assert_array(run.pockets).is_empty()
	assert_array(run.deposit).contains_exactly(pockets)
	assert_int(run.packs_home_today).is_equal(4)
	assert_bool(run.can_empty_pockets()).is_false()
	assert_int(run.empty_pockets()).is_equal(0)


func test_the_deposit_has_no_limit_and_lasts_across_days() -> void:
	var run := Run.new_game()
	run.add_shop(Run.STARTING_SHOP_DATA)
	var total := 0
	for day in 3:
		for shop in run.shops.size():
			for spot in run.shops[shop].data.packs:
				if run.pockets_full():
					total += run.empty_pockets()
				assert_bool(run.steal_pack(shop, spot)).is_true()
		total += run.empty_pockets()
		_end_day_at_home(run)
		run.open_shop()
	assert_int(total).is_equal(3 * 3 * Run.STARTING_SHOP_DATA.packs)
	assert_int(run.deposit.size()).is_equal(total)
	# La giornata nuova riparte da zero nel conto di quelle portate a casa.
	assert_int(run.packs_home_today).is_equal(0)


func test_bought_packs_keep_their_mark_in_the_deposit() -> void:
	var run := Run.new_game()
	run.money = 10000
	run.grab_pack(0, 0)
	run.pay_held(0)
	run.empty_pockets()
	assert_bool(run.deposit[0].paid).is_true()
