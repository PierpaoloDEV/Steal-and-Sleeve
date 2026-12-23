extends GdUnitTestSuite
## La Bacheca in primo piano (SPEC §2.3): ingrandire, spostare, scambiare fra i posti e con la
## scatola.

var _run: Run
var _panel: PinBoardPanel
var _studio: PolaroidStudio
var _photos: Array[Polaroid] = []


func before_test() -> void:
	_run = Run.new_game(83)
	_run.day = 20
	_photos.clear()
	var moments: Array[Polaroid.Moment] = [Polaroid.Moment.RICH, Polaroid.Moment.BACKROOM,
			Polaroid.Moment.UNPACKER, Polaroid.Moment.GOAL]
	for i in moments.size():
		var photo := Polaroid.new(moments[i])
		photo.day = i + 1
		photo.city = 1
		photo.spot = i if i < 2 else Polaroid.IN_BOX
		_photos.append(photo)
		_run.polaroids.photos.append(photo)
	_studio = auto_free(PolaroidStudio.new())
	add_child(_studio)
	_studio.setup(_run)
	_panel = auto_free(PinBoardPanel.new())
	add_child(_panel)
	_panel.open(_run, _studio)


func test_it_shows_the_board_and_the_box() -> void:
	assert_object(_panel.shown_at(0)).is_same(_photos[0])
	assert_object(_panel.shown_at(1)).is_same(_photos[1])
	for spot in range(2, Polaroids.SPOTS):
		assert_object(_panel.shown_at(spot)).is_null()
	assert_array(_panel.shown_in_box()).is_equal([_photos[2], _photos[3]])


func test_photos_move_and_swap() -> void:
	_panel._drop(Vector2.ZERO, _photos[0], 7)
	assert_object(_panel.shown_at(7)).is_same(_photos[0])
	assert_object(_panel.shown_at(0)).is_null()
	_panel._drop(Vector2.ZERO, _photos[0], 1, _photos[1])
	assert_object(_panel.shown_at(1)).is_same(_photos[0])
	assert_object(_panel.shown_at(7)).is_same(_photos[1])


func test_photos_go_in_and_out_of_the_box() -> void:
	_panel._drop(Vector2.ZERO, _photos[0], Polaroid.IN_BOX)
	assert_int(_photos[0].spot).is_equal(Polaroid.IN_BOX)
	assert_object(_panel.shown_at(0)).is_null()
	_panel._drop(Vector2.ZERO, _photos[2], 1, _photos[1])
	assert_object(_panel.shown_at(1)).is_same(_photos[2])
	assert_int(_photos[1].spot).is_equal(Polaroid.IN_BOX)
	# Lasciata sopra una della scatola, le due si scambiano.
	_panel._drop(Vector2.ZERO, _photos[2], Polaroid.IN_BOX, _photos[3])
	assert_object(_panel.shown_at(1)).is_same(_photos[3])
	assert_int(_photos[2].spot).is_equal(Polaroid.IN_BOX)


func test_a_click_enlarges_and_another_puts_down() -> void:
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.global_position = Vector2(50, 50)
	var release := press.duplicate() as InputEventMouseButton
	release.pressed = false
	_panel._on_print_input(press, _photos[0])
	assert_object(_panel.zoomed()).is_null()
	_panel._on_print_input(release, _photos[0])
	assert_object(_panel.zoomed()).is_same(_photos[0])
	assert_bool(_panel.put_down()).is_true()
	assert_object(_panel.zoomed()).is_null()


func test_a_drag_does_not_enlarge() -> void:
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	var release := press.duplicate() as InputEventMouseButton
	release.pressed = false
	release.global_position = Vector2(80, 0)
	_panel._on_print_input(press, _photos[0])
	_panel._on_print_input(release, _photos[0])
	assert_object(_panel.zoomed()).is_null()


func test_closing_says_if_something_moved() -> void:
	var closed: Array[bool] = []
	_panel.closed.connect(func(changed: bool) -> void: closed.append(changed))
	_panel.close()
	_panel.open(_run, _studio)
	_panel.hang(_photos[0], 5)
	_panel.close()
	assert_array(closed).is_equal([false, true])


func test_a_photo_of_the_day_is_not_shown_before_the_evening() -> void:
	_photos[0].day = _run.day
	_photos[0].city = _run.city
	_panel.refresh()
	assert_object(_panel.shown_at(0)).is_null()


func test_polaroids_slide_past_the_credits() -> void:
	var credits: CreditsRoll = auto_free(CreditsRoll.new())
	add_child(credits)
	credits.show_polaroids(_photos, _studio)
	credits.roll()
	assert_int(credits.find_children("*", "PolaroidPrint", true, false).size()).is_equal(4)
	for count in [1, 4, 18]:
		assert_float(CreditsRoll.photo_start(count - 1, count) + CreditsRoll.PHOTO_SECONDS) \
				.is_less_equal(CreditsRoll.SECONDS)


## Col testo al 150% in una finestra da 1280×720 lo spazio è 853×480 (SPEC §10.2).
func test_it_stays_inside_a_small_screen() -> void:
	var stage: Control = auto_free(Control.new())
	add_child(stage)
	stage.size = Vector2(853, 480)
	var panel: PinBoardPanel = auto_free(PinBoardPanel.new())
	stage.add_child(panel)
	panel.open(_run, _studio)
	panel.look_at_photo(_photos[0])
	for i in 3:
		await get_tree().process_frame
	var screen := Rect2(Vector2.ZERO, stage.size)
	for id in ["Board", "Box"]:
		var part := panel.find_child(id, true, false) as Control
		assert_bool(screen.encloses(part.get_global_transform() * Rect2(Vector2.ZERO, part.size))) \
				.override_failure_message(id).is_true()
	var big := panel.find_child("Big", true, false) as Control
	assert_float(big.size.y).is_less(480.0)
	assert_float(big.position.y).is_greater(0.0)
