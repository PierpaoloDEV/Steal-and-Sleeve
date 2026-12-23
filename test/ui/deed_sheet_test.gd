extends GdUnitTestSuite
## Il Rogito (SPEC §2.1): si stampa riga per riga in ~10 s, Spazio stampa tutto, il timbro alla
## fine, la fascia del bonus velocità cerchiata e i due post-it solo quando c'è da scegliere.

var _sheet: DeedSheet


func before_test() -> void:
	TranslationServer.set_locale("it")
	_sheet = auto_free(DeedSheet.new())
	add_child(_sheet)
	_sheet.set_process(false)


func _deed(day := 98) -> Deed:
	var deed := Deed.new()
	deed.day = day
	deed.stats.ticks = 61_230 * TickClock.TICKS_PER_SECOND
	deed.stats.packs_stolen = 41_000
	deed.stats.ejections = 37
	deed.stats.money_earned = 91_234_567_00
	return deed


func test_it_prints_line_by_line_in_about_ten_seconds() -> void:
	_sheet.show_deed(_deed(), DeedSheet.Mode.CHOICE)
	assert_float(_sheet.print_seconds()).is_between(8.0, 12.0)
	assert_array(_sheet.shown_lines()).is_empty()
	_sheet._process(DeedSheet.HEAD_SECONDS + DeedSheet.ROW_SECONDS * 1.9)
	assert_int(_sheet.shown_lines().size()).is_equal(2)
	assert_bool(_sheet.is_stamped()).is_false()
	assert_bool(_sheet.is_choosing()).is_false()


func test_space_prints_everything_with_the_statistics_and_the_stamp() -> void:
	_sheet.show_deed(_deed(), DeedSheet.Mode.CHOICE)
	_sheet.press()
	var lines := _sheet.shown_lines()
	assert_int(lines.size()).is_equal(8)
	assert_str(lines[0]).is_equal("Giorni impiegati  98")
	assert_str(lines[1]).is_equal("Ore di gioco  17 h 00 min")
	assert_str(lines[2]).is_equal("Bustine rubate  41.000")
	assert_str(lines[7]).contains(MoneyText.text(91_234_567_00))
	assert_bool(_sheet.is_stamped()).is_true()
	assert_bool(_sheet.is_choosing()).is_true()
	# Un altro Spazio non sceglie niente.
	var chosen := [false]
	_sheet.continue_chosen.connect(func() -> void: chosen[0] = true)
	_sheet.press()
	assert_bool(chosen[0]).is_false()


func test_the_choices_stay_below_the_sheet() -> void:
	var deed := _deed()
	var card_set := CardSets.base_set()
	deed.stats.best_card = Card.new(card_set, 0)
	_sheet.show_deed(deed, DeedSheet.Mode.CHOICE)
	_sheet.press()
	# I post-it cadono al loro posto.
	await await_millis(900)
	var paper := _sheet.get_node("Board/Paper") as Control
	var choice := _sheet.get_node("Board/Choices/Continue") as Control
	assert_float(paper.position.y + paper.size.y).is_less_equal(choice.position.y + 12.0)


func test_the_speed_note_circles_your_tier() -> void:
	for expected: Array in [[80, "85", 14], [98, "100", 12], [140, "dopo", 10]]:
		_sheet.show_deed(_deed(expected[0]), DeedSheet.Mode.CHOICE, true)
		var note := _sheet.get_node("Board/Speed")
		assert_str((note.find_child("Mine*", true, false) as Label).text).contains(expected[1])
		assert_str((note.find_child("Notoriety*", true, false) as Label).text).contains(str(expected[2]))


func test_the_first_time_it_leads_to_the_credits() -> void:
	var asked := [0]
	_sheet.credits_asked.connect(func() -> void: asked[0] += 1)
	_sheet.show_deed(_deed(), DeedSheet.Mode.FIRST)
	_sheet.press()
	assert_bool(_sheet.is_choosing()).is_false()
	assert_int(asked[0]).is_equal(0)
	_sheet.press()
	assert_int(asked[0]).is_equal(1)
