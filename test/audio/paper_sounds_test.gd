extends GdUnitTestSuite
## I suoni di carta dell'interfaccia (SPEC §10.3): ogni pulsante risponde senza sovrapporsi, un numero
## che cambia di continuo tace, la stampante va a tempo con le righe.

const IDS: Array[StringName] = [&"ui_touch", &"ui_press", &"ui_sheet", &"ui_pen", &"ui_signature", &"ui_tape",
	&"receipt_print", &"receipt_tear"]
const STEP := 1.0 / 60.0

var _heard: Array[StringName] = []


func before_test() -> void:
	# Il tempo lo si manda avanti a mano: parte lontano da quello che si è sentito prima.
	Audio.paper.set_process(false)
	Audio.paper._process(100.0)
	_heard.clear()
	Audio.paper.played.connect(_on_played)


func after_test() -> void:
	Audio.paper.played.disconnect(_on_played)
	Audio.paper.stop_printing()
	Audio.paper.set_process(true)


func _on_played(id: StringName) -> void:
	_heard.append(id)


func _count(id: StringName) -> int:
	return _heard.count(id)


func _button() -> Button:
	var button: Button = auto_free(Button.new())
	add_child(button)
	return button


## Il mouse arriva su `button`, da un punto diverso da prima.
func _point(button: Button) -> void:
	Audio.paper._mouse_at = Vector2.INF
	button.mouse_entered.emit()


func test_every_sound_is_a_recorded_file() -> void:
	for id in IDS:
		var stream := SoundBook.stream(id)
		var varied := stream as AudioStreamRandomizer
		var first := varied.get_stream(0) if varied != null else stream
		assert_str(first.resource_path).starts_with("res://assets/audio/flat/")


func test_any_button_answers_by_itself() -> void:
	var button := _button()
	_point(button)
	assert_array(_heard).contains_exactly([&"ui_touch"])
	button.pressed.emit()
	assert_array(_heard).contains_exactly([&"ui_touch", &"ui_press"])


func test_a_button_put_back_answers_once() -> void:
	var button := _button()
	remove_child(button)
	add_child(button)
	button.pressed.emit()
	assert_int(_count(&"ui_press")).is_equal(1)


func test_a_disabled_button_is_silent() -> void:
	var button := _button()
	button.disabled = true
	_point(button)
	assert_array(_heard).is_empty()


func test_rushing_over_buttons_does_not_pile_up() -> void:
	var buttons: Array[Button] = []
	for i in 30:
		buttons.append(_button())
	# Trenta voci in mezzo secondo.
	for button in buttons:
		_point(button)
		Audio.paper._process(STEP)
	assert_int(_count(&"ui_touch")).is_between(2, ceili(0.5 / PaperSounds.TOUCH_GAP))
	# Un altoparlante solo: quello nuovo prende il posto di quello di prima.
	assert_int(Audio.paper.find_children("Button*", "AudioStreamPlayer", false, false).size()).is_equal(1)


## Una lista che si ridisegna sotto un mouse fermo.
func test_a_still_mouse_is_silent() -> void:
	_point(_button())
	Audio.paper._process(1.0)
	_button().mouse_entered.emit()
	assert_int(_count(&"ui_touch")).is_equal(1)


func test_the_first_choice_of_a_screen_is_silent() -> void:
	_button().grab_focus()
	assert_array(_heard).is_empty()


func test_keys_are_heard_moving() -> void:
	Input.action_press(&"ui_down")
	_button().grab_focus()
	Input.action_release(&"ui_down")
	assert_array(_heard).contains_exactly([&"ui_touch"])


func test_a_number_that_keeps_changing_goes_quiet() -> void:
	for i in 600:
		Audio.paper.number()
		Audio.paper._process(STEP)
	assert_int(_count(&"ui_pen")).is_equal(1)
	# Dopo una pausa si torna a sentirla.
	Audio.paper._process(PaperSounds.NUMBER_STILL)
	Audio.paper.number()
	assert_int(_count(&"ui_pen")).is_equal(2)


func test_a_number_every_couple_of_seconds_does_not_scratch_each_time() -> void:
	for i in 10:
		Audio.paper.number()
		Audio.paper._process(2.0)
	assert_int(_count(&"ui_pen")).is_equal(5)


func test_sheets_falling_together_rustle_once() -> void:
	for i in 5:
		Audio.paper.sheet()
	assert_int(_count(&"ui_sheet")).is_equal(1)


func test_it_is_heard_in_the_pause_menu() -> void:
	get_tree().paused = true
	var can := Audio.paper.can_process() and Audio.paper._button.can_process()
	get_tree().paused = false
	assert_bool(can).is_true()


# --- lo scontrino -----------------------------------------------------------------------------

func _receipt() -> DayReceipt:
	var receipt: DayReceipt = auto_free(DayReceipt.new())
	add_child(receipt)
	receipt.set_process(false)
	var report := DayReport.new()
	report.day = 23
	report.packs_home = 143
	report.packs_record_before = 128
	report.vehicle_income = 342000
	report.total_record_before = 510000
	receipt.show_report(report)
	return receipt


func test_the_printer_follows_the_rows() -> void:
	var receipt := _receipt()
	var guard := 0
	while receipt.state == DayReceipt.State.PRINTING and guard < 2000:
		guard += 1
		receipt._process(STEP)
		# Tante partenze quante righe si vedono, tanti colpi quanti timbri.
		assert_int(_count(&"receipt_print")).is_equal(maxi(receipt.shown_lines().size(), 1))
		assert_int(_count(&"stamp")).is_equal(receipt.shown_stamps())
		Audio.paper._process(STEP)
	assert_int(receipt.shown_stamps()).is_greater(0)
	Audio.paper._process(STEP * 2)
	assert_bool(Audio.paper.is_printing()).is_false()


func test_the_printer_stops_under_the_stamp() -> void:
	var receipt := _receipt()
	while receipt.shown_stamps() == 0:
		receipt._process(STEP)
		Audio.paper._process(STEP)
	for i in 3:
		receipt._process(STEP)
		Audio.paper._process(STEP)
	assert_bool(Audio.paper.is_printing()).is_false()


func test_printing_it_all_is_one_stamp_and_no_printer() -> void:
	var receipt := _receipt()
	receipt._process(STEP)
	receipt.press()
	assert_int(_count(&"receipt_print")).is_equal(1)
	assert_int(_count(&"stamp")).is_equal(1)
	assert_bool(Audio.paper.is_printing()).is_false()
	receipt.press()
	assert_int(_count(&"receipt_tear")).is_equal(1)
