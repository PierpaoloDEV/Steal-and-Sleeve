extends GdUnitTestSuite
## Il mazzetto in mano a schermo (SPEC §7.4): il foglietto dice quante carte sono e quante per
## rarità, a mani vuote non c'è niente, e la pila in mano è più spessa quando sono di più.

const Rarity := CardSetData.Rarity

var _locale := ""


func before_test() -> void:
	_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")


func after_test() -> void:
	TranslationServer.set_locale(_locale)
	Game.run = null


func _card(rarity: CardSetData.Rarity) -> Card:
	return Card.new(CardSets.base_set(), CardSets.base_set().first_index(rarity))


func _hud(run: Run) -> BundleHud:
	Game.run = run
	var hud: BundleHud = auto_free(BundleHud.new())
	add_child(hud)
	hud.show_run(run)
	return hud


func test_it_counts_the_cards_and_each_rarity_from_the_rarest() -> void:
	var run := Run.new_game(5)
	for rarity: CardSetData.Rarity in [Rarity.COMMON, Rarity.RARE, Rarity.COMMON, Rarity.LEGENDARY]:
		run.bundle.append(_card(rarity))
	var hud := _hud(run)
	assert_array(hud.shown_lines()).contains_exactly(["Mazzetto: 4 carte", "★★★★★★ 1", "★★★ 1", "★ 2"])


func test_empty_handed_there_is_nothing() -> void:
	var run := Run.new_game(5)
	var hud := _hud(run)
	assert_array(hud.shown_lines()).is_empty()
	run.tray.append(_card(Rarity.SECRET))
	run.take_tray()
	hud.show_run(run)
	assert_int(hud.shown_lines().size()).is_equal(2)
	run.put_back_bundle()
	hud.show_run(run)
	assert_array(hud.shown_lines()).is_empty()
	hud.show_run(null)
	assert_array(hud.shown_lines()).is_empty()


## Un errore di stampa non si segnala: se ne accorge il giocatore (§7.2).
func test_a_misprint_reads_like_any_other_card() -> void:
	var plain := Run.new_game(5)
	plain.bundle.append(_card(Rarity.RARE))
	var wrong := Run.new_game(5)
	wrong.bundle.append(_card(Rarity.RARE))
	wrong.bundle[0].misprint = Card.Misprint.ART
	assert_array(_hud(wrong).shown_lines()).is_equal(_hud(plain).shown_lines())


## Il primo giorno il Foglietto è lì sotto: se ci arriva sopra, il conteggio va accanto all'orologio.
func test_it_moves_beside_the_clock_when_the_note_needs_the_room() -> void:
	var run := Run.new_game(5)
	run.bundle.append(_card(Rarity.RARE))
	var hud := _hud(run)
	hud.set_anchors_preset(Control.PRESET_TOP_LEFT)
	hud.size = Vector2(1280, 720)
	hud._place()
	var sheet := hud.get_node("Sheet") as Control
	assert_vector(sheet.position).is_equal_approx(Vector2(BundleHud.MARGIN, BundleHud.TOP), Vector2.ONE)
	var note: TodoNote = auto_free(TodoNote.new())
	add_child(note)
	note.visible = true
	(note.get_node("Sheet") as Control).position = Vector2(28, BundleHud.TOP + 20.0)
	hud._place()
	assert_vector(sheet.position).is_equal_approx(BundleHud.BESIDE, Vector2.ONE)
	note.visible = false
	hud._place()
	assert_vector(sheet.position).is_equal_approx(Vector2(BundleHud.MARGIN, BundleHud.TOP), Vector2.ONE)


func test_the_pile_in_hand_is_thicker_with_more_cards() -> void:
	assert_float(HeldBundle.thickness(1)).is_equal_approx(HeldBundle.THIN, 0.0001)
	assert_float(HeldBundle.thickness(100)).is_greater(HeldBundle.thickness(10))
	assert_float(HeldBundle.thickness(100000)).is_equal_approx(HeldBundle.THICK, 0.0001)
	var run := Run.new_game(5)
	Game.run = run
	var held: HeldBundle = auto_free(HeldBundle.new())
	add_child(held)
	assert_bool(held.visible).is_false()
	run.bundle.append(_card(Rarity.RARE))
	held._refresh()
	assert_bool(held.visible).is_true()
