extends GdUnitTestSuite
## Il leggio con l'Album accanto al banco (SPEC §7.4): di sera "[E] Apri l'Album" apre il
## librone; a destra il mazzetto con le "NUOVA!" in cima e i doppioni in grigio, un'errata si
## vede col suo errore, anche ingrandita passandoci il mouse, ma solo dopo averla messa si legge "ERRORE DI STAMPA"; le Segrete mostrano la frase buffa; "Metti tutte
## le nuove"; un set completato dà avviso, timbro e riga nel resoconto, passando dall'EventBus.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run
var _lectern: AlbumLectern
var _book: AlbumBook


## La città di sera, resoconto già strappato, con le carte `cards` nel mazzetto.
func _load(cards: Array[Card] = []) -> void:
	_run = Run.new_game(97531)
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.bundle.append_array(cards)
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_lectern = _city.your_shop.lectern
	_book = _lectern.book
	await _frames(3)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _card(index: int, holo := false, misprint := Card.Misprint.NONE) -> Card:
	var card := Card.new(CardSets.base_set(), index)
	card.holo = holo
	card.misprint = misprint
	return card


## Il riquadro di `card` nella griglia del mazzetto.
func _cell(card: Card) -> Control:
	for cell: Control in _book._bundle_cells:
		if cell.get_meta("card") == card:
			return cell
	return null


func _use() -> Interactable:
	return _lectern.get_node("Visual/Stand/Interactable") as Interactable


func _open() -> void:
	_use().interact(_player)
	await _frames(1)


func test_the_lectern_stands_beside_the_bench_and_opens_only_in_the_evening() -> void:
	await _load()
	var home := _city.your_shop
	assert_bool(home.contains(_lectern.global_position)).is_true()
	assert_float(_lectern.global_position.distance_to(home.workbench.global_position)).is_less(3.0)
	assert_bool(_use().enabled).is_true()
	_run.open_shop()
	await _frames(1)
	assert_bool(_use().enabled).is_false()
	_lectern.open_for(_player)
	assert_bool(_lectern.is_open()).is_false()


func test_e_opens_the_book_and_closing_frees_the_player() -> void:
	await _load()
	await _open()
	assert_bool(_book.visible).is_true()
	assert_bool(_player.locked).is_true()
	assert_bool(_use().enabled).is_false()
	_book.close()
	await _frames(1)
	assert_bool(_book.visible).is_false()
	assert_bool(_player.locked).is_false()


func test_the_bundle_grid_shows_new_cards_first_and_doubles_in_grey() -> void:
	var old := _card(110)
	var double := _card(110)
	var cheap_new := _card(2)
	var precious_new := _card(105)
	await _load([double, cheap_new, precious_new])
	_run.album.add(old)
	await _open()
	var shown := _book.bundle_shown()
	assert_object(shown[0]).is_same(precious_new)
	assert_object(shown[1]).is_same(cheap_new)
	assert_object(shown[2]).is_same(double)
	assert_bool(_book.is_new(precious_new)).is_true()
	assert_bool(_book.is_grey(precious_new)).is_false()
	assert_bool(_book.is_grey(double)).is_true()
	assert_bool(_book.pick(double)).is_false()
	assert_bool(_run.bundle.has(double)).is_true()


func test_clicking_a_card_puts_it_in_and_turns_to_its_page() -> void:
	var verdura := Card.new(CardSets.find("VER"), 4)
	await _load([verdura])
	await _open()
	var events: Array = []
	EventBus.card_put_in_album.connect(func(set_id: String, index: int) -> void: events.append([set_id, index]))
	assert_bool(_book.pick(verdura)).is_true()
	assert_object(_book.shown_set()).is_same(CardSets.find("VER"))
	assert_bool(_run.album.is_missing(verdura)).is_false()
	assert_array(_run.bundle).is_empty()
	assert_array(_book.bundle_shown()).is_empty()
	assert_array(events).contains_exactly([["VER", 4]])


func test_a_misprint_shows_its_error_in_the_grid_and_its_label_only_once_put_in() -> void:
	var misprint := _card(30, false, Card.Misprint.NAME)
	await _load([misprint])
	_run.album.add(_card(30))
	await _open()
	assert_bool(_book.is_grey(misprint)).is_false()
	assert_bool(_book.is_new(misprint)).is_false()
	assert_int(_book.shown_value(misprint)).is_equal(_run.market.price(misprint))
	assert_int(_book.shown_value(misprint)).is_greater(_run.market.price(_card(30)))
	assert_object(_cell(misprint).get_node("Thumb").get_meta("card")).is_same(misprint)
	assert_str(_book.misprint_text()).is_empty()
	assert_bool(_book.pick(misprint)).is_true()
	_book.click_slot(30)
	assert_object(_book.detail_card()).is_same(misprint)
	assert_str(_book.misprint_text()).is_equal(AlbumBook.misprint_label(misprint))
	assert_str(_book.misprint_text()).contains("×3")
	# Un clic ancora sfoglia l'altra carta del posto, che non è un'errata.
	_book.click_slot(30)
	assert_int(_book.detail_card().misprint).is_equal(Card.Misprint.NONE)
	assert_str(_book.misprint_text()).is_empty()


func test_a_second_misprint_and_a_copy_stay_grey() -> void:
	var misprint := _card(30, false, Card.Misprint.ART)
	var copy := _card(31)
	copy.is_copy = true
	await _load([misprint, copy])
	_run.album.add(_card(30, false, Card.Misprint.NAME))
	await _open()
	assert_bool(_book.is_grey(misprint)).is_true()
	assert_bool(_book.is_grey(copy)).is_true()


func test_hovering_a_bundle_card_enlarges_it_beside_the_grid() -> void:
	var misprint := _card(30, false, Card.Misprint.NAME)
	var other := _card(31)
	await _load([misprint, other])
	# Senza schermo la finestra è minuscola: il libro prende la misura vera del gioco.
	_book.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_book.size = Vector2(1280, 720)
	await _open()
	await _frames(2)
	var zoom := _book.get_node("Zoom") as Control
	assert_bool(zoom.visible).is_false()
	_cell(misprint).mouse_entered.emit()
	assert_object(_book.zoomed()).is_same(misprint)
	assert_bool(zoom.visible).is_true()
	assert_float(zoom.size.x).is_greater(AlbumBook.BUNDLE_WIDTH * 3.0)
	# Sta tutta nello schermo e non copre le carte del mazzetto.
	assert_bool(_book.get_global_rect().encloses(zoom.get_global_rect())).is_true()
	for card: Card in [misprint, other]:
		assert_bool(zoom.get_global_rect().intersects(_cell(card).get_global_rect())).is_false()
	_cell(misprint).mouse_exited.emit()
	assert_object(_book.zoomed()).is_null()
	assert_bool(zoom.visible).is_false()
	# Messa nell'album, o chiuso il libro, non resta ingrandita.
	_cell(misprint).mouse_entered.emit()
	_book.pick(misprint)
	assert_bool(zoom.visible).is_false()
	_cell(other).mouse_entered.emit()
	_book.close()
	assert_bool(zoom.visible).is_false()


func test_a_secret_shows_its_quip_once_its_slot_is_filled() -> void:
	var secret := _card(CardSets.base_set().first_index(CardSetData.Rarity.SECRET))
	await _load([secret])
	await _open()
	_book.click_slot(secret.index)
	assert_str(_book.quip_text()).is_empty()
	_book.pick(secret)
	_book.click_slot(secret.index)
	assert_str(_book.quip_text()).is_equal(tr(CardSets.base_set().quip_key(secret.index)))
	assert_str(_book.quip_text()).is_not_empty()
	_book.click_slot(0)
	assert_str(_book.quip_text()).is_empty()


func test_put_all_new_takes_the_missing_numbers_and_leaves_the_rest() -> void:
	var normal := _card(8)
	var holo := _card(8, true)
	var double := _card(9)
	var fresh := _card(10)
	await _load([normal, holo, double, fresh])
	_run.album.add(_card(9))
	await _open()
	assert_int(_book.put_all_new()).is_equal(2)
	assert_bool(_run.album.cards_at("CON", 8)[0].holo).is_true()
	assert_bool(_run.album.is_missing(fresh)).is_false()
	assert_array(_run.bundle).contains_exactly_in_any_order([normal, double])


func test_completing_a_set_stamps_the_page_shows_a_notice_and_goes_in_the_report() -> void:
	var last := _card(119)
	await _load([last])
	for index in CardSetData.CARD_COUNT - 1:
		_run.album.add(_card(index))
	await _open()
	assert_bool(_book.stamp_shown()).is_false()
	var completed: Array[String] = []
	EventBus.set_completed.connect(func(set_id: String) -> void: completed.append(set_id))
	_book.pick(last)
	assert_array(completed).contains_exactly(["CON"])
	assert_bool(_book.stamp_shown()).is_true()
	await _frames(1)
	assert_str(_city.set_notice.shown_text()).contains(CardSets.base_set().display_name())
	_book.close()
	_run.open_shop()
	_run.close_shops()
	_run.arrive_home()
	assert_array(_run.report.sets_completed).contains_exactly(["CON"])


func test_the_notice_does_not_stop_the_game_and_goes_away() -> void:
	await _load()
	_city.set_notice.show_set("VER")
	assert_str(_city.set_notice.shown_text()).contains(CardSets.find("VER").display_name())
	assert_bool(_player.locked).is_false()
	assert_int(_city.set_notice.mouse_filter).is_equal(Control.MOUSE_FILTER_IGNORE)
	_city.set_notice._process(SetCompletedNotice.SECONDS + 0.1)
	assert_str(_city.set_notice.shown_text()).is_empty()


func test_the_page_of_a_mixed_set_of_old_saves_goes_away_with_its_last_card() -> void:
	var mixed := Card.new(CardSets.find("VER-2-CON-1-5"), 0)
	await _load([mixed])
	await _open()
	assert_object(_book.shown_set()).is_same(mixed.card_set)
	_book.close()
	_run.bundle.clear()
	await _frames(1)
	await _open()
	assert_object(_book.shown_set()).is_same(CardSets.all()[-1])


func test_the_unique_legendaries_have_a_page_with_five_big_places() -> void:
	var unique := Card.new(CardSets.unique_set(), 3)
	await _load([unique])
	await _open()
	assert_object(_book.shown_set()).is_same(CardSets.unique_set())
	assert_bool((_book.find_child("UniqueSlots", true, false) as Control).visible).is_true()
	assert_bool((_book.find_child("Slots", true, false) as Control).visible).is_false()
	assert_bool(_book.pick(unique)).is_true()
	assert_str((_book.find_child("Progress", true, false) as Label).text).is_equal("1/5")
	_book.click_slot(3)
	assert_str(_book.quip_text()).is_equal(tr("CARD_QUIP_UNI_3"))
	assert_bool(_book.stamp_shown()).is_false()
	_book.turn(1)
	assert_bool((_book.find_child("Slots", true, false) as Control).visible).is_true()
