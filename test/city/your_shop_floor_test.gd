extends GdUnitTestSuite
## Il locale del tuo negozio quando vende (SPEC §5.4): gli espositori del livello dentro i muri
## con le carte in mostra, lo Scaffale sigillati dal livello 3, il commesso al bancone con la
## targhetta, l'arredo dei livelli, il pannello che si apre da un espositore, e i clienti
## che entrano, guardano, pagano e se ne vanno, col suono del Riccone e dell'Influencer.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run
var _floor: YourShopFloor


## La città di sera, resoconto già strappato, col tuo negozio al livello `level`.
func _load(level := 1, cards: Array[Card] = []) -> void:
	_run = Run.new_game(97531)
	_run.first_day = null
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.backroom_level = 6
	for i in level:
		_run.money += _run.upgrade_price(Upgrades.YOUR_SHOP_ID)
		assert_bool(_run.buy_upgrade(Upgrades.YOUR_SHOP_ID)).is_true()
	_run.money = 0
	_run.bundle.append_array(cards)
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_floor = _city.your_shop.floor_shop
	await _frames(3)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


## `count` carte Rare, tutte diverse.
func _cards(count: int) -> Array[Card]:
	var out: Array[Card] = []
	var card_set := CardSets.base_set()
	var rares := card_set.rarity_count(CardSetData.Rarity.RARE)
	for i in count:
		out.append(Card.new(card_set, card_set.first_index(CardSetData.Rarity.RARE) + i % rares))
	return out


func _use(index := 0) -> Interactable:
	return _floor.displays[index].get_node("Stand/Interactable") as Interactable


func _visit(kind: YourShopSales.Kind, display := 0) -> void:
	var visit := YourShopSales.Visit.new()
	visit.kind = kind
	visit.display = display
	_run.your_shop.visits.append(visit)


func _flat(point: Vector3) -> Vector2:
	return Vector2(point.x, point.z)


# --- i livelli --------------------------------------------------------------------------------

func test_without_the_upgrade_the_shop_stays_as_it_was() -> void:
	await _load(0)
	assert_int(_floor.displays.size()).is_equal(0)
	assert_object(_floor.clerk).is_null()
	assert_object(_floor.sealed_shelf).is_null()
	for group in ["NeonSign", "Luxury", "Boutique"]:
		assert_bool((_floor.decor.get_node(group) as Node3D).visible).is_false()


func test_the_first_displays_wait_under_a_cloth_and_nobody_can_use_them() -> void:
	await _load(0, _cards(3))
	assert_int(_floor.covered.size()).is_equal(YourShopSales.displays_at(1))
	for i in _floor.covered.size():
		var cover := _floor.covered[i]
		assert_object(cover.transform).is_equal(_floor._marker("DisplaySpot%d" % i).transform)
		assert_array(cover.find_children("*", "Interactable", true, false)).is_empty()
	_floor.open_for(_player)
	assert_bool(_floor.is_open()).is_false()
	assert_bool(_run.show_top_card()).is_false()
	_visit(YourShopSales.Kind.NORMAL)
	await _frames(1)
	assert_int(_floor.customer_count()).is_equal(0)


func test_the_tag_only_says_locked_and_fits_in_every_language() -> void:
	var before := TranslationServer.get_locale()
	await _load(0)
	var words := _floor.covered[0].get_node("Words") as FittedSign
	assert_str(words.text).is_equal("DISPLAY_COVERED")
	for code in ["it", "en", "es", "fr", "de", "pt_BR"]:
		TranslationServer.set_locale(code)
		await _frames(1)
		assert_bool(words.fits()).override_failure_message(code).is_true()
		assert_int(words.font_size).override_failure_message(code).is_greater_equal(48)
	TranslationServer.set_locale(before)


func test_buying_the_counter_takes_the_cloth_away_and_leaves_the_displays_there() -> void:
	await _load(0)
	var spots: Array[Transform3D] = []
	for cover in _floor.covered:
		spots.append(cover.global_transform)
	_run.money += _run.upgrade_price(Upgrades.YOUR_SHOP_ID)
	assert_bool(_run.buy_upgrade(Upgrades.YOUR_SHOP_ID)).is_true()
	await _frames(2)
	assert_array(_floor.covered).is_empty()
	assert_array(_floor.find_children("Covered*", "", false, false)).is_empty()
	assert_int(_floor.displays.size()).is_equal(spots.size())
	for i in spots.size():
		assert_object(_floor.displays[i].global_transform).is_equal(spots[i])


func test_each_level_shows_its_displays_and_decor() -> void:
	await _load(1)
	assert_int(_floor.displays.size()).is_equal(2)
	assert_array(_floor.covered).is_empty()
	assert_object(_floor.clerk).is_not_null()
	assert_object(_floor.sealed_shelf).is_null()
	assert_bool((_floor.decor.get_node("NeonSign") as Node3D).visible).is_false()
	for level in [2, 3, 4, 5]:
		_run.money += _run.upgrade_price(Upgrades.YOUR_SHOP_ID)
		assert_bool(_run.buy_upgrade(Upgrades.YOUR_SHOP_ID)).is_true()
		await _frames(1)
		assert_int(_floor.displays.size()).is_equal(YourShopSales.displays_at(level))
		assert_bool(_floor.sealed_shelf != null).is_equal(level >= 3)
		assert_bool((_floor.decor.get_node("NeonSign") as Node3D).visible).is_true()
		assert_bool((_floor.decor.get_node("Luxury") as Node3D).visible).is_equal(level >= 4)
		assert_bool((_floor.decor.get_node("Boutique") as Node3D).visible).is_equal(level >= 5)


func test_the_displays_stand_inside_the_shop_apart_from_each_other_and_the_counter() -> void:
	await _load(5)
	var home := _city.your_shop
	var spots: Array[Vector3] = []
	for display in _floor.displays:
		spots.append(display.global_position)
		var browse := (display.get_node("BrowseSpot") as Node3D).global_position
		assert_bool(home.contains(browse)).is_true()
		# Il davanti guarda dove sta chi guarda: dentro il locale.
		assert_bool(home.contains(display.to_global(Vector3(0, 0, 0.3)))).is_true()
	spots.append(_floor.sealed_shelf.global_position)
	for i in spots.size():
		for j in range(i + 1, spots.size()):
			assert_float(_flat(spots[i]).distance_to(_flat(spots[j]))).is_greater(1.2)
	var counter := (_floor._marker("CounterFront") as Node3D).global_position
	for spot in spots:
		assert_float(_flat(spot).distance_to(_flat(counter))).is_greater(1.2)


func test_the_clerk_has_a_funny_name_on_the_plate_that_stays_with_the_game() -> void:
	await _load(1)
	assert_array(YourShopFloor.CLERK_NAMES).contains([_floor.clerk_name])
	var plate := _floor.get_node("NamePlate/Words") as Label3D
	assert_str(plate.text).is_equal(_floor.clerk_name)
	var counter := (_floor._marker("CounterFront") as Node3D).global_position
	assert_float(_flat(_floor.clerk.global_position).distance_to(_flat(counter))).is_less(2.5)


# --- le carte in mostra ---------------------------------------------------------------------

func test_the_cards_shown_fill_the_first_display_and_then_the_next() -> void:
	await _load(1, _cards(25))
	assert_int(_floor.cards_shown(0)).is_equal(0)
	_run.fill_displays_with_priciest()
	await _frames(1)
	assert_int(_floor.cards_shown(0)).is_equal(20)
	assert_int(_floor.cards_shown(1)).is_equal(5)


func test_the_sealed_shelf_shows_boxes_and_packs() -> void:
	await _load(3)
	_run.deposit.append(Pack.new(CardSets.base_set(), 1))
	_run.deposit.append(Pack.new(CardSets.base_set(), 2))
	_run.deposit_boxes.append(Box.new(CardSets.base_set(), 3))
	assert_bool(_run.show_deposit_box()).is_true()
	assert_bool(_run.show_deposit_pack()).is_true()
	assert_bool(_run.show_deposit_pack()).is_true()
	await _frames(1)
	assert_object(_floor.sealed_shown()).is_equal(Vector2i(2, 1))


# --- il pannello ----------------------------------------------------------------------------

func test_by_day_a_display_opens_the_panel_and_the_clock_runs() -> void:
	await _load(1, _cards(3))
	assert_bool(_use().enabled).is_true()
	_run.open_shop()
	await _frames(1)
	assert_bool(_use().enabled).is_true()
	_use().interact(_player)
	assert_bool(_floor.is_open()).is_true()
	var left := _run.ticks_left
	assert_int(_floor.panel.fill_priciest()).is_equal(3)
	await _frames(20)
	assert_int(_run.ticks_left).is_less(left)
	# Un cliente ne compra una mentre il pannello è aperto: il conto in alto lo segue.
	_run.your_shop.cards.resize(1)
	await _frames(2)
	assert_str(_floor.panel.cards_count_text()).is_equal(tr("DISPLAYS_CARDS") % [1, 40])


## La sera dell'asta può trovarti col pannello aperto: si chiude, e resti fermo a guardare.
func test_the_auction_closes_the_panel_left_open_by_day() -> void:
	await _load(1)
	_run.open_shop()
	await _frames(1)
	_floor.open_for(_player)
	_run.close_shops()
	_run.arrive_home()
	var card: Card = _cards(1)[0]
	_run.your_shop.cards.append(card)
	_run.auction = IllegalAuction.hold(card, 1000, RandomNumberGenerator.new())
	await _frames(2)
	assert_bool(_floor.is_open()).is_false()
	assert_bool(_player.locked).is_true()


func test_the_panel_fills_the_displays_and_frees_the_player_when_closed() -> void:
	await _load(1, _cards(45))
	_use().interact(_player)
	await _frames(1)
	assert_bool(_floor.is_open()).is_true()
	assert_bool(_player.locked).is_true()
	var panel := _floor.panel
	assert_int(panel.bundle_shown().size()).is_equal(45)
	var priciest := panel.bundle_shown()[0]
	assert_bool(panel.pick(priciest)).is_true()
	assert_array(_run.your_shop.cards).contains([priciest])
	assert_int(panel.fill_priciest()).is_equal(39)
	assert_int(_run.bundle.size()).is_equal(5)
	assert_str(panel.cards_count_text()).contains("40")
	assert_str(panel.sealed_count_text()).is_empty()
	panel.close()
	await _frames(1)
	assert_bool(_player.locked).is_false()


func _show_top(index := 0) -> Interactable:
	return _floor.displays[index].get_node("Stand/ShowTop") as Interactable


func _wheel(button: MouseButton) -> void:
	var notch := InputEventMouseButton.new()
	notch.button_index = button
	notch.pressed = true
	_player._unhandled_input(notch)


func _tap(action: String) -> void:
	Input.action_press(action)
	await _frames(1)
	Input.action_release(action)
	await _frames(1)


## La rotella sceglie, E espone proprio quella che si vede in mano (§5.4, §7.4).
func test_the_wheel_picks_the_card_that_e_puts_on_display() -> void:
	await _load(1, _cards(5))
	var order := _run.bundle_in_order()
	var before := order.at
	_wheel(MOUSE_BUTTON_WHEEL_DOWN)
	_wheel(MOUSE_BUTTON_WHEEL_DOWN)
	assert_int(order.at).is_equal(posmod(before + 2, 5))
	_wheel(MOUSE_BUTTON_WHEEL_UP)
	assert_int(order.at).is_equal(posmod(before + 1, 5))
	await _frames(1)
	var held := _player.get_node("Head/Camera/HeldBundle") as HeldBundle
	var seen := held._card
	assert_object(seen).is_same(order.top())
	_show_top().interact(_player)
	assert_array(_run.your_shop.cards).contains_exactly([seen])
	assert_bool(_floor.is_open()).is_false()


func test_the_wheel_leaves_the_bundle_alone_when_it_is_needed_elsewhere() -> void:
	await _load(1, _cards(5))
	var before := _run.bundle_in_order().at
	_player.cursor_free = true
	_wheel(MOUSE_BUTTON_WHEEL_DOWN)
	_player.cursor_free = false
	_run.building = true
	_wheel(MOUSE_BUTTON_WHEEL_DOWN)
	_run.building = false
	_floor.open_for(_player)
	_wheel(MOUSE_BUTTON_WHEEL_DOWN)
	_floor.panel.close()
	assert_int(_run.bundle_in_order().at).is_equal(before)


## Il prompt dice tutti e due i tasti; senza una carta da esporre, o senza posto, resta F.
func test_the_prompt_tells_both_keys_and_only_f_when_e_can_do_nothing() -> void:
	await _load(1, _cards(1))
	var stand := _floor.displays[0].get_node("Stand")
	assert_object(Interactable.find_on(stand)).is_same(_show_top())
	assert_str(_show_top().prompt_text()).contains("[E]").contains("[F]")
	_show_top().interact(_player)
	assert_object(Interactable.find_on(stand)).is_same(_use())
	assert_str(_use().prompt_text()).contains("[F]")
	_run.bundle.append_array(_cards(1))
	while _run.your_shop.card_room() > 0:
		_run.your_shop.cards.append(_cards(1)[0])
	await _frames(1)
	assert_object(Interactable.find_on(stand)).is_same(_use())


## Mirando davvero l'espositore: F apre il pannello, F lo chiude e non si riapre da solo.
func test_f_opens_the_panel_and_f_closes_it() -> void:
	await _load(1, _cards(3))
	var stand := _floor.displays[0]
	var browse := (stand.get_node("BrowseSpot") as Node3D).global_position
	_player.global_position = Vector3(browse.x, _player.global_position.y, browse.z)
	_player.face(stand.to_global(Vector3(0, 0.6, 0)))
	await _frames(3)
	assert_object(_player.focused).is_same(_show_top())
	await _tap("grab")
	assert_bool(_floor.is_open()).is_true()
	var press := InputEventAction.new()
	press.action = "grab"
	press.pressed = true
	Input.parse_input_event(press)
	await _frames(3)
	assert_bool(_floor.is_open()).is_false()
	var release := InputEventAction.new()
	release.action = "grab"
	Input.parse_input_event(release)
	await _frames(2)
	assert_bool(_floor.is_open()).is_false()
	await _tap("interact")
	assert_int(_run.your_shop.cards.size()).is_equal(1)


func _click(cell: Control) -> void:
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	cell.gui_input.emit(click)


## A mani vuote e con gli espositori pieni F apre lo stesso, e un clic riprende la carta.
func test_a_click_takes_a_card_back_from_the_full_displays() -> void:
	await _load(1, _cards(40))
	_run.fill_displays_with_priciest()
	await _frames(1)
	assert_array(_run.bundle).is_empty()
	assert_bool(_use().enabled).is_true()
	_use().interact(_player)
	var panel := _floor.panel
	assert_int(panel.displayed_shown().size()).is_equal(40)
	var card := panel.displayed_shown()[3]
	_click(panel._displayed_cells[3])
	assert_array(_run.bundle).contains_exactly([card])
	assert_array(panel.bundle_shown()).contains_exactly([card])
	assert_int(panel.displayed_shown().size()).is_equal(39)
	_click(panel._cells[0])
	assert_array(_run.bundle).is_empty()
	assert_int(panel.displayed_shown().size()).is_equal(40)
	panel.close()


## Un cliente compra mentre guardi: la carta sparisce dalla griglia e non si riprende più.
func test_a_card_sold_while_the_panel_is_open_leaves_the_grid() -> void:
	await _load(1, _cards(3))
	_run.fill_displays_with_priciest()
	_floor.open_for(_player)
	var panel := _floor.panel
	var sold := panel.displayed_shown()[0]
	_run.your_shop.cards.erase(sold)
	assert_bool(panel.take_back(sold)).is_false()
	assert_array(_run.bundle).is_empty()
	_run.your_shop.cards.pop_back()
	await _frames(1)
	assert_int(panel.displayed_shown().size()).is_equal(1)
	assert_int(panel._displayed_cells.size()).is_equal(1)
	panel.close()


func test_the_panel_puts_deposit_packs_on_the_sealed_shelf() -> void:
	await _load(3)
	_run.deposit.append(Pack.new(CardSets.base_set(), 1))
	_floor.open_for(_player)
	var panel := _floor.panel
	assert_str(panel.sealed_count_text()).contains("0")
	assert_bool(panel.add_pack()).is_true()
	assert_bool(panel.add_box()).is_false()
	assert_int(_run.your_shop.packs.size()).is_equal(1)
	panel.close()


# --- i clienti ------------------------------------------------------------------------------

func test_a_customer_walks_to_the_display_pays_and_leaves() -> void:
	await _load(1, _cards(20))
	_run.fill_displays_with_priciest()
	_visit(YourShopSales.Kind.NORMAL, 1)
	await _frames(1)
	assert_int(_floor.customer_count()).is_equal(1)
	var customer := _floor.customers()[0]
	customer.set_physics_process(false)
	var home := _city.your_shop
	var browse := (_floor.displays[1].get_node("BrowseSpot") as Node3D).global_position
	var nearest := INF
	for step in 1200:
		customer.advance(0.05)
		if customer.is_gone():
			break
		nearest = minf(nearest, _flat(customer.global_position).distance_to(_flat(browse)))
	assert_float(nearest).is_less(0.05)
	assert_bool(customer.has_paid()).is_true()
	assert_bool(customer.is_gone()).is_true()
	assert_bool(home.contains(customer.global_position)).is_false()
	await _frames(2)
	assert_int(_floor.customer_count()).is_equal(0)


func test_the_clerk_rings_up_the_sale() -> void:
	await _load(1)
	_visit(YourShopSales.Kind.NORMAL)
	await _frames(1)
	var customer := _floor.customers()[0]
	customer.set_physics_process(false)
	while not customer.has_paid():
		customer.advance(0.05)
	assert_int(_floor.clerk.motion).is_equal(CharacterModel.Motion.WORK)
	var voice := customer.get_node("Voice") as AudioStreamPlayer3D
	assert_bool(voice.playing).is_true()
	assert_str(voice.bus).is_equal("Voices")


func test_the_rich_customer_and_the_influencer_have_their_look_and_sound() -> void:
	await _load(4)
	_visit(YourShopSales.Kind.RICH)
	await _frames(1)
	assert_str(_floor.customers()[0].look_name()).is_equal("TopHat")
	var sound := _floor.get_node("Sound") as AudioStreamPlayer3D
	assert_object(sound.stream).is_same(SoundBook.stream(&"guest_rich"))
	_visit(YourShopSales.Kind.INFLUENCER)
	await _frames(1)
	assert_str(_floor.customers()[1].look_name()).is_equal("Shades")
	assert_object(sound.stream).is_same(SoundBook.stream(&"guest_influencer"))


func test_a_sealed_customer_goes_to_the_shelf() -> void:
	await _load(3)
	_visit(YourShopSales.Kind.NORMAL, -1)
	await _frames(1)
	var customer := _floor.customers()[0]
	customer.set_physics_process(false)
	var shelf := (_floor.sealed_shelf.get_node("BrowseSpot") as Node3D).global_position
	var nearest := INF
	while not customer.has_paid():
		customer.advance(0.05)
		nearest = minf(nearest, _flat(customer.global_position).distance_to(_flat(shelf)))
	assert_float(nearest).is_less(0.05)


func test_no_more_than_eight_customers_at_once() -> void:
	await _load(5)
	for i in 12:
		_visit(YourShopSales.Kind.NORMAL, i % 12)
	await _frames(1)
	assert_int(_floor.customer_count()).is_equal(YourShopFloor.MAX_CUSTOMERS)
	assert_array(_run.your_shop.visits).is_empty()


func test_customers_come_in_by_day_when_the_displays_have_cards() -> void:
	await _load(5, _cards(200))
	_run.fill_displays_with_priciest()
	_run.open_shop()
	for i in 6000:
		_run.advance_tick()
		if not _run.your_shop.visits.is_empty():
			break
	await _frames(1)
	assert_int(_floor.customer_count()).is_greater(0)
