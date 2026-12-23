extends GdUnitTestSuite
## Il primo giorno nel Run (SPEC §2.2): il Foglietto con le cinque cose, l'orologio fermo fino
## al primo Scivolo o alla prima cacciata, la Segreta garantita del primo giorno, e niente di
## tutto questo dopo il cambio città.


func _evening(run: Run) -> void:
	run.close_shops()
	run.arrive_home()


## Ruba `count` bustine e le butta nello Scivolo.
func _bring_home(run: Run, count: int) -> void:
	for spot in count:
		run.steal_pack(0, spot)
		if run.pockets_full():
			run.empty_pockets()
	run.empty_pockets()


func _rare_slot(pack: Pack) -> CardSetData.Rarity:
	return pack.cards[Pack.COMMONS + 1].rarity()


func test_a_new_game_starts_with_the_note_on_the_board() -> void:
	var run := Run.new_game(7)
	assert_object(run.first_day).is_not_null()
	assert_bool(run.first_day.note_taken).is_false()
	assert_bool(run.note_in_hand()).is_true()
	assert_bool(run.first_day.finished()).is_false()


func test_each_task_is_crossed_out_once() -> void:
	var run := Run.new_game(7)
	assert_bool(run.cross_out(FirstDay.Task.STEAL)).is_true()
	assert_bool(run.cross_out(FirstDay.Task.STEAL)).is_false()
	assert_array(run.first_day.done).contains_exactly([true, false, false, false, false])


func test_after_the_five_tasks_the_note_goes_back_on_the_board() -> void:
	var run := Run.new_game(7)
	for task in FirstDay.Task.size():
		assert_bool(run.note_in_hand()).is_true()
		run.cross_out(task)
	assert_bool(run.first_day.finished()).is_true()
	assert_bool(run.note_in_hand()).is_false()


func test_an_unfinished_note_stays_in_hand_the_next_days() -> void:
	var run := Run.new_game(7)
	run.cross_out(FirstDay.Task.STEAL)
	_evening(run)
	run.open_shop()
	assert_int(run.day).is_equal(2)
	assert_bool(run.note_in_hand()).is_true()


func test_the_first_day_clock_waits_for_the_chute() -> void:
	var run := Run.new_game(7)
	for i in 100:
		run.advance_tick()
	assert_int(run.ticks_left).is_equal(run.day_ticks)
	assert_int(run.clock_minute()).is_equal(Run.OPENING_MINUTE)
	run.steal_pack(0, 0)
	run.empty_pockets()
	run.advance_tick()
	assert_int(run.ticks_left).is_equal(run.day_ticks - 1)


func test_an_empty_chute_does_not_start_the_clock() -> void:
	var run := Run.new_game(7)
	run.empty_pockets()
	run.advance_tick()
	assert_int(run.ticks_left).is_equal(run.day_ticks)


func test_the_first_ejection_starts_the_clock() -> void:
	var run := Run.new_game(7)
	for i in RunShop.MAX_STRIKES:
		run.catch_red_handed(0)
	assert_bool(run.is_banned(0)).is_true()
	run.advance_tick()
	assert_int(run.ticks_left).is_equal(run.day_ticks - 1)


func test_a_strike_without_ejection_keeps_the_clock_still() -> void:
	var run := Run.new_game(7)
	run.catch_red_handed(0)
	run.advance_tick()
	assert_int(run.ticks_left).is_equal(run.day_ticks)


func test_the_first_evening_has_a_secret_among_the_first_packs() -> void:
	for game_seed in 20:
		var run := Run.new_game(game_seed)
		_bring_home(run, 6)
		_evening(run)
		var secrets := 0
		for i in FirstDay.SECRET_AMONG:
			for pack in run.open_packs():
				if _rare_slot(pack) >= CardSetData.Rarity.SECRET:
					secrets += 1
		assert_int(secrets).override_failure_message("seed %d" % game_seed).is_greater_equal(1)
		assert_bool(run.first_day.secret_pending).is_false()


func test_the_secret_lands_in_the_tray() -> void:
	var run := Run.new_game(3)
	run.first_day.secret_at = 1
	_bring_home(run, 2)
	_evening(run)
	var pack: Pack = run.open_packs()[0]
	assert_int(_rare_slot(pack)).is_greater_equal(CardSetData.Rarity.SECRET)
	assert_object(run.tray.back()).is_same(pack.cards[Pack.COMMONS + 1])


func test_with_fewer_packs_the_last_one_has_the_secret() -> void:
	var run := Run.new_game(3)
	run.first_day.secret_at = FirstDay.SECRET_AMONG
	_bring_home(run, 1)
	_evening(run)
	var pack: Pack = run.open_packs()[0]
	assert_int(_rare_slot(pack)).is_greater_equal(CardSetData.Rarity.SECRET)


## Aperte alcune bustine di giorno e altre la sera, la Segreta esce lo stesso e una volta sola.
func test_the_secret_comes_once_even_when_the_first_packs_open_in_the_day() -> void:
	for secret_at in range(1, FirstDay.SECRET_AMONG + 1):
		var run := Run.new_game(3)
		run.first_day.secret_at = secret_at
		_bring_home(run, 6)
		var packs := run.deposit.duplicate()
		var before := packs.map(_rare_slot)
		for i in 2:
			run.open_packs()
		_evening(run)
		while run.can_open_packs():
			run.open_packs()
		var changed := 0
		for i in packs.size():
			if _rare_slot(packs[i]) != before[i]:
				changed += 1
				assert_int(i).is_equal(secret_at - 1)
				assert_int(_rare_slot(packs[i])).is_equal(CardSetData.Rarity.SECRET)
		var already: bool = before[secret_at - 1] >= CardSetData.Rarity.SECRET
		assert_int(changed).is_equal(0 if already else 1)
		assert_bool(run.first_day.secret_pending).is_false()


func test_the_secret_is_only_for_the_first_evening() -> void:
	var run := Run.new_game(3)
	_evening(run)
	run.open_shop()
	assert_bool(run.first_day.secret_pending).is_false()
	run.first_day.release_clock()
	_bring_home(run, 1)
	var pack: Pack = run.deposit[0]
	var rare_before := _rare_slot(pack)
	_evening(run)
	run.open_packs()
	assert_int(_rare_slot(pack)).is_equal(rare_before)


func test_after_the_city_change_there_is_none_of_this() -> void:
	var run := Run.new_game(3)
	run.city = 2
	assert_bool(run.note_in_hand()).is_false()
	assert_bool(run.cross_out(FirstDay.Task.STEAL)).is_false()
	run.advance_tick()
	assert_int(run.ticks_left).is_equal(run.day_ticks - 1)
	run.first_day.secret_at = 1
	_bring_home(run, 1)
	var pack: Pack = run.deposit[0]
	var rare_before := _rare_slot(pack)
	_evening(run)
	run.open_packs()
	assert_int(_rare_slot(pack)).is_equal(rare_before)


func test_the_first_day_is_saved_and_reloaded() -> void:
	var run := Run.new_game(3)
	run.cross_out(FirstDay.Task.CHUTE)
	run.first_day.note_taken = true
	run.first_day.release_clock()
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(loaded).is_not_null()
	assert_array(loaded.first_day.done).contains_exactly([false, true, false, false, false])
	assert_bool(loaded.first_day.note_taken).is_true()
	assert_bool(loaded.first_day.clock_held).is_false()
	assert_int(loaded.first_day.secret_at).is_equal(run.first_day.secret_at)


func test_saves_from_before_have_no_note() -> void:
	var data := Run.new_game(3).to_dict()
	data.erase("first_day")
	var loaded := Run.from_dict(JSON.parse_string(JSON.stringify(data)))
	assert_object(loaded).is_not_null()
	assert_object(loaded.first_day).is_null()
	assert_bool(loaded.note_in_hand()).is_false()


func test_a_broken_first_day_breaks_the_save() -> void:
	var data := Run.new_game(3).to_dict()
	data["first_day"]["done"] = [true]
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
