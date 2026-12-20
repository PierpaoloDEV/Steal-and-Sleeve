extends GdUnitTestSuite
## Lo Smistatore programmabile nel retrobottega (SPEC §6.4): E apre il pannello delle tre
## cassette e ferma il giocatore, gli adesivi cambiano le regole subito, le cassette prendono il
## nome da ciò che c'è in fondo al nastro, le carte arrivate restano in vista; sui nastri il
## vassoio sotto la carta ha colore e forma dell'uscita.

const CITY := "res://scenes/city/city.tscn"
const SORTER := Vector2i(-4, 3)

var _runner: GdUnitSceneRunner
var _city: City
var _run: Run


func _load() -> void:
	_run = Run.new_game(6868)
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.backroom_level = 4
	assert_bool(_run.layout.fits(Machines.find(BackroomSim.PROGRAMMABLE_SORTER_ID), SORTER, 0,
			_run.backroom_level)).is_true()
	_run.layout.add("belt", SORTER + Vector2i(0, -1), 0)
	_run.layout.add(BackroomSim.PROGRAMMABLE_SORTER_ID, SORTER, 0)
	# Uscita sinistra → Raccoglitore; destra → cassetta carte; davanti niente.
	_run.layout.add("belt", SORTER + Vector2i(-1, 1), 3)
	_run.layout.add("collector", SORTER + Vector2i(-3, 1), 3)
	_run.layout.add("belt", SORTER + Vector2i(2, 1), 1)
	_run.layout.add("card_box", SORTER + Vector2i(3, 1), 0)
	Game.start(_run)
	Game.paused = true
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_city.your_shop.builder.goods.always_draw = true
	await _frames(2)


func after_test() -> void:
	Game.paused = false
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame


func _use() -> Interactable:
	for node in _city.your_shop.builder.find_children("Interactable", "Interactable", true, false):
		if (node as Interactable).prompt_key == "SORTER_RULES":
			return node
	return null


func test_e_on_the_sorter_opens_its_panel_and_stops_the_player() -> void:
	await _load()
	assert_object(_use()).is_not_null()
	_use().interact(null)
	var panel := _city.sorter_panel
	assert_bool(panel.visible).is_true()
	assert_bool(_city._find_player().locked).is_true()
	assert_str(panel.box_title(0)).is_equal("1 ● " + tr("SORTER_DEST_COLLECTION"))
	assert_str(panel.box_title(1)).is_equal("2 ▲ " + tr("MACHINE_CARD_BOX"))
	assert_str(panel.box_title(2)).is_equal("3 ■ " + tr("SORTER_DEST_NONE"))
	assert_int(panel.find_child("Sheet", true, false).get_child_count()).is_equal(8)
	panel.close()
	assert_bool(_city._find_player().locked).is_false()


func test_the_panel_changes_the_rules_at_once() -> void:
	await _load()
	_use().interact(null)
	var panel := _city.sorter_panel
	var rules := _run.programmable_sorter(SORTER).rules
	assert_bool(panel.add_sticker(1, SorterRules.Kind.RARITY_MIN)).is_true()
	assert_int(rules.stickers[1].size()).is_equal(2)
	assert_str(panel.sticker_texts(1)[1]).contains(tr("RARITY_RARE"))
	panel.shift_sticker(1, 1, 1)
	assert_str(panel.sticker_texts(1)[1]).contains(tr("RARITY_ULTRA_RARE"))
	panel.remove_sticker(1, 0)
	assert_int(rules.stickers[1].size()).is_equal(1)
	# L'ultima cassetta non prende adesivi.
	assert_bool(panel.add_sticker(2, SorterRules.Kind.COPY)).is_false()
	panel.swap(0)
	assert_str(panel.box_title(0)).is_equal("1 ▲ " + tr("MACHINE_CARD_BOX"))
	(panel.find_child("Preset3", true, false) as Button).pressed.emit()
	assert_bool(rules.stickers[0].is_empty() and rules.stickers[1].is_empty()).is_true()
	panel.close()


func test_the_card_that_comes_in_flies_to_its_box_and_stays_in_view() -> void:
	await _load()
	_use().interact(null)
	var panel := _city.sorter_panel
	var card := Card.new(CardSets.base_set(), 5)
	_run.layout.piece_at(SORTER + Vector2i(0, -1)).goods.append(Goods.of_card(card))
	for i in 20:
		_run.advance_tick()
		await _frames(1)
	# Manca nell'album: è andata verso la Collezione, e la cassetta 1 la mostra.
	assert_array(panel.recent(0)).contains_exactly([card])
	assert_bool(panel.recent(1).is_empty()).is_true()
	panel.close()


func test_the_tray_under_the_card_shows_its_exit_on_the_belt() -> void:
	await _load()
	var goods := _city.your_shop.builder.goods
	var belt := _run.layout.piece_at(SORTER + Vector2i(2, 1))
	var going := Goods.of_card(Card.new(CardSets.base_set(), 7))
	going.tray = 1
	belt.goods.append(going)
	await _frames(2)
	assert_int(goods.shown_trays(1)).is_equal(1)
	assert_int(goods.shown_trays(0)).is_equal(0)
