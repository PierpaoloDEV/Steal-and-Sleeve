extends GdUnitTestSuite
## Le tasche nell'HUD (SPEC §3.3, §10): un sacchetto solo col numero accanto, qualunque sia la capienza.

var _screen: Control
var _hud: PocketsHud


func before_test() -> void:
	_screen = auto_free(Control.new())
	add_child(_screen)
	_screen.size = Vector2(1280, 720)
	_hud = PocketsHud.new()
	_screen.add_child(_hud)
	_hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_hud.set_process(false)


func after_test() -> void:
	Settings.set_value("camera_shake", true)
	Game.run = null


func _pack() -> Control:
	return _hud.get_node("Pouch/Bag/Pack") as Control


func test_there_is_one_bag_with_any_number_of_pockets() -> void:
	for slots: int in [4, 10, 20]:
		_hud.show_pockets(3, slots)
		assert_int(_hud.find_children("Bag*", "Panel", true, false).size()).is_equal(1)
		assert_str(_hud.count_text()).is_equal("3/%d" % slots)


func test_the_pack_shows_only_when_there_is_one() -> void:
	_hud.show_pockets(0, 4)
	assert_str(_hud.count_text()).is_equal("0/4")
	assert_bool(_pack().visible).is_false()
	_hud.show_pockets(1, 4)
	assert_bool(_pack().visible).is_true()
	_hud.show_pockets(0, 0)
	assert_str(_hud.count_text()).is_empty()


func test_stolen_cards_count_and_the_bag_does_not() -> void:
	var run := Run.new_game(253)
	Game.run = run
	run.pocket_slots = 10
	for i in 2:
		run.pockets.append(Pack.new(CardSets.base_set(), i))
	run.pocket_cards.append(Card.new(CardSets.base_set(), 0))
	_hud._process(0.0)
	assert_str(_hud.count_text()).is_equal("3/10")
	for i in 12:
		run.pockets.append(Pack.new(CardSets.base_set(), i))
	_hud._process(0.0)
	assert_str(_hud.count_text()).is_equal("10/10")


func test_a_pack_drops_in_unless_shaking_is_off() -> void:
	var rest := -PocketsHud.PEEK
	_hud.show_pockets(1, 4)
	assert_float(_pack().position.y).is_equal(rest)
	_hud.show_pockets(2, 4)
	assert_float(_pack().position.y).is_less(rest)
	await await_millis(int(PocketsHud.DROP_SECONDS * 1000) + 200)
	assert_float(_pack().position.y).is_equal_approx(rest, 0.01)
	# Svuotandole non entra niente.
	_hud.show_pockets(1, 4)
	assert_float(_pack().position.y).is_equal_approx(rest, 0.01)
	Settings.set_value("camera_shake", false)
	_hud.show_pockets(2, 4)
	assert_float(_pack().position.y).is_equal(rest)


## Foglietto, sottotitoli e aiuto della costruzione contano su queste misure (`HALF_WIDTH`, `HEIGHT`).
func test_it_stays_within_the_room_the_others_leave() -> void:
	for space in [Vector2(1280, 720), Vector2(853, 480)]:
		_screen.size = space
		_hud.show_pockets(0, 4)
		_hud.show_pockets(20, 20)
		await await_idle_frame()
		await await_idle_frame()
		var pouch := _hud.get_node("Pouch") as Control
		assert_float(pouch.size.x / 2.0).is_less_equal(PocketsHud.HALF_WIDTH)
		assert_float(space.y - pouch.position.y + PocketsHud.PEEK).is_less_equal(PocketsHud.HEIGHT)
