extends GdUnitTestSuite
## Le traverse e la Fiera nel Run (SPEC §3.1, §7.1, §9.4): si aprono da sole la mattina dopo
## l'espansione, il nastro si spezza una volta, la Fiera c'è solo la domenica col suo potenziamento.


## La sera del giorno `day`, col retrobottega `backroom` e la Fiera comprata o no.
func _evening(day: int, backroom: int, fair := false) -> Run:
	var run := Run.new_game(80)
	run.first_day = null
	run.day = day
	run.phase = Run.Phase.EVENING
	run.backroom_level = backroom
	if fair:
		run.upgrades[Upgrades.FAIR_ID] = 1
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func test_a_street_opens_the_morning_after_the_expansion() -> void:
	var run := _evening(9, 4)
	run.money = 100_000_000_00
	assert_bool(run.expand_backroom()).is_true()
	assert_int(run.backroom_level).is_equal(5)
	assert_bool(run.is_cross_street_open(Run.CrossStreets.COMICS)).is_false()
	run.open_shop()
	assert_bool(run.is_cross_street_open(Run.CrossStreets.COMICS)).is_true()
	assert_bool(run.is_cross_street_open(Run.CrossStreets.GALLERY)).is_false()
	assert_array(run.cross_street_days).contains_exactly([10, 0])
	# Il giorno dell'apertura resta quello.
	run.day = 14
	run.phase = Run.Phase.EVENING
	run.backroom_level = 6
	run.open_shop()
	assert_array(run.cross_street_days).contains_exactly([10, 15])


func test_the_ribbon_is_cut_once_and_only_on_an_open_street() -> void:
	var run := _evening(9, 5)
	assert_bool(run.cut_ribbon(Run.CrossStreets.COMICS)).is_false()
	run.open_shop()
	assert_bool(run.cut_ribbon(Run.CrossStreets.GALLERY)).is_false()
	assert_bool(run.cut_ribbon(Run.CrossStreets.COMICS)).is_true()
	assert_bool(run.cut_ribbon(Run.CrossStreets.COMICS)).is_false()


func test_the_fair_is_there_only_on_sunday_with_its_upgrade() -> void:
	for day in range(1, 15):
		var with := _evening(day, 6, true)
		with.open_shop()
		assert_bool(with.has_shop(Run.FAIR)).override_failure_message("giorno %d" % (day + 1)) \
				.is_equal((day + 1) % 7 == 0)
	var without := _evening(6, 6)
	without.open_shop()
	assert_object(without.fair).is_null()
	assert_bool(without.has_shop(Run.FAIR)).is_false()


func test_the_two_fair_sets_alternate_and_there_are_no_old_editions() -> void:
	var sold: Array[String] = []
	for day in [6, 13, 20]:
		var run := _evening(day, 6, true)
		run.open_shop()
		assert_int(run.fair.card_set.level).is_equal(CardSetData.FAIR_LEVEL)
		assert_object(run.fair.old_set).is_null()
		assert_int(run.fair.stock()).is_equal(2500)
		sold.append(run.fair.card_set.id)
	assert_str(sold[0]).is_not_equal(sold[1])
	assert_str(sold[2]).is_equal(sold[0])
	assert_int(Run.FAIR_DATA.old_edition_packs()).is_equal(0)
	assert_that(Run.FAIR_DATA.size).is_equal(Vector2(40, 30))


func test_you_steal_and_get_ejected_at_the_fair_like_in_a_shop() -> void:
	var run := _evening(6, 6, true)
	run.open_shop()
	assert_bool(run.steal_pack(Run.FAIR, 0)).is_true()
	assert_int(run.fair.stock()).is_equal(2499)
	assert_int(run.pockets[0].card_set.level).is_equal(CardSetData.FAIR_LEVEL)
	# La Fiera non è uno dei negozi della strada.
	assert_int(run.shops.size()).is_equal(Run.STARTING_SHOPS)
	assert_array(run.shop_ids()).contains_exactly([0, 1, Run.FAIR])


func test_streets_and_fair_come_back_from_the_save() -> void:
	var run := _evening(6, 6, true)
	run.open_shop()
	run.cut_ribbon(Run.CrossStreets.GALLERY)
	run.steal_pack(Run.FAIR, 3)
	var back := _through_json(run)
	assert_object(back).is_not_null()
	assert_array(back.cross_street_days).contains_exactly([7, 7])
	assert_array(back.ribbons_cut).contains_exactly([false, true])
	assert_int(back.fair.stock()).is_equal(2499)
	assert_bool(back.fair.has_pack(3)).is_false()
	assert_str(back.fair.card_set.id).is_equal(run.fair.card_set.id)


## Chi aveva già il retrobottega grande prima delle traverse le trova aperte, col nastro.
func test_old_saves_open_the_streets_they_already_earned() -> void:
	var run := _evening(9, 5)
	run.open_shop()
	var old := run.to_dict()
	for key in ["cross_street_days", "ribbons_cut", "fair"]:
		old.erase(key)
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(old)))
	assert_array(back.cross_street_days).contains_exactly([10, 0])
	assert_array(back.ribbons_cut).contains_exactly([false, false])


func test_damaged_streets_give_no_run() -> void:
	var run := _evening(9, 5)
	run.open_shop()
	var good := run.to_dict()
	for wrong: Array in [["cross_street_days", [10]], ["cross_street_days", [99, 0]],
			["ribbons_cut", [false, true]], ["ribbons_cut", [1, 0]]]:
		var broken := good.duplicate(true)
		broken[wrong[0]] = wrong[1]
		assert_object(Run.from_dict(broken)).override_failure_message(str(wrong)).is_null()
