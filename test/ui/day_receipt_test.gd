extends GdUnitTestSuite
## Lo scontrino del resoconto serale (SPEC §5.5): si stampa riga per riga coi numeri che
## salgono, Spazio stampa tutto, a scontrino finito Spazio lo strappa; timbro "RECORD!".

var _receipt: DayReceipt


func before_test() -> void:
	TranslationServer.set_locale("it")
	_receipt = auto_free(DayReceipt.new())
	add_child(_receipt)
	_receipt.set_process(false)


func after_test() -> void:
	TranslationServer.set_locale("it")


func _quiet_day() -> DayReport:
	var report := DayReport.new()
	report.day = 4
	report.packs_home = 12
	return report


func _rich_day() -> DayReport:
	var report := DayReport.new()
	report.day = 23
	report.packs_home = 143
	report.packs_record_before = 128
	report.vehicle_income = 342000
	report.customers_income = 61200
	report.auction_income = 185000
	report.spent_at_counter = 800
	report.total_record_before = 510000
	report.ejected_from = ["Il Mazzo"]
	report.gold_packs = [{"card": "Il Portinaio Supremo", "rarity": ""}]
	report.sets_completed = ["Il Condominio"]
	report.trends = [{"card": "Gatto", "percent": 28}, {"card": "Zerbino", "percent": -24},
			{"card": "Ascensore", "percent": 19}]
	return report


## Fa passare `seconds` di stampa a piccoli passi, come i frame.
func _run_for(seconds: float) -> void:
	var left := seconds
	while left > 0.0:
		var step := minf(left, 1.0 / 60.0)
		_receipt._process(step)
		left -= step


func test_it_prints_line_by_line() -> void:
	_receipt.show_report(_quiet_day())
	assert_int(_receipt.state).is_equal(DayReceipt.State.PRINTING)
	assert_array(_receipt.shown_lines()).contains_exactly(["· BOTTINO ·"])
	_run_for(0.2)
	assert_int(_receipt.shown_lines().size()).is_equal(2)
	_run_for(_receipt.print_seconds())
	assert_int(_receipt.state).is_equal(DayReceipt.State.DONE)
	assert_array(_receipt.shown_lines()).contains_exactly([
		"· BOTTINO ·", "Bustine portate a casa  12", "· INCASSI ·", "= = = = = = = = = = = = = = = = = = = = ",
		"TOTALE  0 €", "grazie e a domani",
	])


func test_numbers_climb_from_zero_in_a_third_of_a_second() -> void:
	_receipt.show_report(_quiet_day())
	_run_for(DayReceipt.HEAD_SECONDS + 0.01)
	var line := _receipt.shown_lines()[1]
	assert_str(line).is_not_equal("Bustine portate a casa  12")
	_run_for(DayReceipt.ROW_SECONDS)
	assert_str(_receipt.shown_lines()[1]).is_equal("Bustine portate a casa  12")


func test_timings_follow_the_spec() -> void:
	# Ogni riga ~0,3 s, il TOTALE ~1 s: una giornata qualunque dura pochi secondi.
	_receipt.show_report(_quiet_day())
	var quiet := _receipt.print_seconds()
	assert_float(quiet).is_equal_approx(DayReceipt.HEAD_SECONDS * 2 + DayReceipt.ROW_SECONDS
			+ DayReceipt.RULE_SECONDS + DayReceipt.TOTAL_SECONDS + DayReceipt.FOOTER_SECONDS, 0.001)
	assert_float(DayReceipt.ROW_SECONDS).is_equal_approx(0.3, 0.05)
	assert_float(DayReceipt.TOTAL_SECONDS).is_equal_approx(1.0, 0.1)
	_receipt.show_report(_rich_day())
	assert_float(_receipt.print_seconds()).is_between(6.0, 10.0)


func test_space_prints_it_all_then_tears_it() -> void:
	_receipt.show_report(_rich_day())
	var torn := [false]
	_receipt.torn.connect(func() -> void: torn[0] = true)
	_receipt.press()
	assert_int(_receipt.state).is_equal(DayReceipt.State.DONE)
	var lines := _receipt.shown_lines()
	assert_str(lines[lines.size() - 1]).is_equal("grazie e a domani")
	assert_array(lines).contains(["TOTALE  5.874 €  RECORD!  prima: 5.100 €"])
	assert_bool(torn[0]).is_false()
	_receipt.press()
	assert_int(_receipt.state).is_equal(DayReceipt.State.TEARING)
	await await_millis(int(DayReceipt.TEAR_SECONDS * 1000) + 200)
	assert_bool(torn[0]).is_true()
	assert_bool(_receipt.visible).is_false()


func test_a_click_prints_it_all_but_does_not_tear() -> void:
	_receipt.show_report(_quiet_day())
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	_receipt._unhandled_input(click)
	assert_int(_receipt.state).is_equal(DayReceipt.State.DONE)
	_receipt._unhandled_input(click)
	assert_int(_receipt.state).is_equal(DayReceipt.State.DONE)
	var space := InputEventAction.new()
	space.action = "jump"
	space.pressed = true
	_receipt._unhandled_input(space)
	assert_int(_receipt.state).is_equal(DayReceipt.State.TEARING)


func test_record_stamps_come_after_the_number_with_the_old_record() -> void:
	_receipt.show_report(_rich_day())
	assert_int(_receipt.shown_stamps()).is_equal(0)
	_run_for(DayReceipt.HEAD_SECONDS + DayReceipt.ROW_SECONDS + 0.05)
	assert_int(_receipt.shown_stamps()).is_equal(1)
	assert_bool(_receipt.shown_lines()[1].contains("prima: 128")).is_true()
	_receipt.print_all()
	assert_int(_receipt.shown_stamps()).is_equal(2)


func test_no_stamp_without_a_record() -> void:
	_receipt.show_report(_quiet_day())
	_receipt.print_all()
	assert_int(_receipt.shown_stamps()).is_equal(0)


func test_rich_day_shows_spent_news_specials_and_trends() -> void:
	_receipt.show_report(_rich_day())
	_receipt.print_all()
	var lines := _receipt.shown_lines()
	assert_array(lines).contains([
		"Speso al bancone  -8 €", "Cacciato da  Il Mazzo", "★ BUSTINA D'ORO! ★  Il Portinaio Supremo",
		"★ SET COMPLETATO ★  Il Condominio", "Gatto  ▲ +28%", "Zerbino  ▼ -24%",
	])


func test_a_second_report_starts_fresh() -> void:
	_receipt.show_report(_rich_day())
	_receipt.print_all()
	_receipt.show_report(_quiet_day())
	assert_int(_receipt.state).is_equal(DayReceipt.State.PRINTING)
	_receipt.print_all()
	assert_int(_receipt.shown_lines().size()).is_equal(6)


func test_the_receipt_font_has_every_letter_and_symbol_it_prints() -> void:
	# Le lettere delle 6 lingue (§11) e i simboli dello scontrino, senza contare sui
	# caratteri installati nel computer di chi gioca.
	var font := DayReceipt.receipt_font() as FontVariation
	var fonts: Array[Font] = [font.base_font]
	fonts.append_array(font.fallbacks)
	for c in "àèéìòùÀÈÉñÑ¿¡çÇœêâîôûëïüäöüÄÖÜßãõáíóú€·°★▲▼%&":
		var found := fonts.any(func(f: Font) -> bool: return f.has_char(c.unicode_at(0)))
		assert_bool(found).override_failure_message("manca %s" % c).is_true()
