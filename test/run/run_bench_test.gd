extends GdUnitTestSuite
## Il Run al banco da lavoro (SPEC §6.2, §7.4): di giorno e di sera si aprono le bustine del Deposito, le
## carte vanno subito nel vassoio, E le passa nel mazzetto; tutto si salva, e i salvataggi di
## prima del banco si caricano ancora.


## Un Run di sera con `count` bustine nel Deposito.
func _evening(count: int) -> Run:
	var run := Run.new_game(1234)
	for spot in count:
		run.steal_pack(0, spot)
	run.empty_pockets()
	run.close_shops()
	run.arrive_home()
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func test_packs_open_day_and_evening_with_something_in_the_deposit() -> void:
	var run := Run.new_game(1)
	assert_bool(run.can_open_packs()).is_false()
	assert_array(run.open_packs()).is_empty()
	run.steal_pack(0, 0)
	run.empty_pockets()
	assert_bool(run.shops_open()).is_true()
	assert_bool(run.can_open_packs()).is_true()
	assert_bool(_evening(1).can_open_packs()).is_true()
	assert_bool(_evening(0).can_open_packs()).is_false()


func test_cards_opened_in_the_day_wait_in_the_tray_for_the_evening() -> void:
	var run := Run.new_game(1)
	run.steal_pack(0, 0)
	run.empty_pockets()
	var cards: Array[Card] = run.open_packs()[0].cards
	run = _through_json(run)
	run.close_shops()
	run.arrive_home()
	assert_int(run.tray.size()).is_equal(cards.size())
	assert_bool(run.take_tray()).is_true()
	assert_int(run.load_bundle()).is_greater(0)


func test_a_box_opens_in_the_day_after_the_loose_packs() -> void:
	var run := Run.new_game(1)
	run.deposit_boxes.append(Box.new(CardSets.base_set(), 6))
	assert_bool(run.shops_open()).is_true()
	assert_bool(run.can_open_box()).is_true()
	run.open_box()
	assert_bool(run.can_open_box()).is_false()
	assert_bool(run.can_open_packs()).is_true()


## Tra la chiusura e la sera passa un attimo: la bustina che si sta strappando si apre lo stesso.
func test_packs_open_while_the_shops_are_closing() -> void:
	var run := Run.new_game(1)
	run.steal_pack(0, 0)
	run.empty_pockets()
	run.close_shops()
	assert_int(run.phase).is_equal(Run.Phase.CLOSING)
	assert_int(run.open_packs().size()).is_equal(1)


func test_opening_moves_the_cards_into_the_tray_at_once() -> void:
	var run := _evening(2)
	var first: Pack = run.deposit[0]
	assert_array(run.next_packs()).is_equal([first])
	var opened := run.open_packs()
	assert_array(opened).is_equal([first])
	assert_int(run.deposit.size()).is_equal(1)
	assert_array(run.tray).is_equal(first.cards)


func test_sleight_of_hand_opens_three_or_five_at_once() -> void:
	var run := _evening(4)
	run.sleight_level = 3
	assert_int(run.open_packs().size()).is_equal(3)
	assert_int(run.tray.size()).is_equal(3 * Pack.CARD_COUNT)
	run.sleight_level = 4
	assert_int(run.open_packs().size()).is_equal(1)
	assert_bool(run.can_open_packs()).is_false()


func test_e_takes_the_tray_as_a_bundle_and_puts_it_back() -> void:
	var run := _evening(1)
	assert_bool(run.take_tray()).is_false()
	run.open_packs()
	var cards := run.tray.duplicate()
	assert_bool(run.take_tray()).is_true()
	assert_array(run.tray).is_empty()
	assert_array(run.bundle).is_equal(cards)
	assert_bool(run.put_back_bundle()).is_true()
	assert_array(run.tray).is_equal(cards)
	assert_bool(run.put_back_bundle()).is_false()


func test_tray_bundle_album_and_sleight_come_back_from_the_save() -> void:
	var run := _evening(3)
	run.sleight_level = 2
	run.open_packs()
	run.take_tray()
	run.open_packs()
	run.album.add(run.tray[0])
	var back := _through_json(run)
	assert_object(back).is_not_null()
	assert_dict(back.to_dict()).is_equal(run.to_dict())
	assert_int(back.tray.size()).is_equal(Pack.CARD_COUNT)
	assert_int(back.bundle.size()).is_equal(Pack.CARD_COUNT)
	assert_bool(back.album.is_missing(run.tray[0])).is_false()
	assert_int(back.sleight_level).is_equal(2)


func test_a_save_from_before_the_bench_still_loads() -> void:
	var data := _evening(1).to_dict()
	for key in ["tray", "bundle", "album", "sleight_level"]:
		data.erase(key)
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(data)))
	assert_object(back).is_not_null()
	assert_array(back.tray).is_empty()
	assert_int(back.album.count()).is_equal(0)
	assert_int(back.sleight_level).is_equal(0)


func test_a_sleight_level_out_of_range_spoils_the_save() -> void:
	var data := _evening(0).to_dict()
	data.sleight_level = 9
	assert_object(Run.from_dict(JSON.parse_string(JSON.stringify(data)))).is_null()
