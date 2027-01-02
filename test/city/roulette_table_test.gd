extends GdUnitTestSuite
## Il tavolo della roulette (SPEC §3.11): si apre il pannello, si sceglie carta e puntata, si salva prima di
## vedere il risultato, la pallina si ferma sul numero deciso e la carta torna o no.

const SLOT := 3
const DIR := "user://test_roulette"

var _run: Run
var _table: RouletteTable
var _player: Player
var _files: SaveFiles


func before_test() -> void:
	TranslationServer.set_locale("it")
	_files = SaveSystem.files
	SaveSystem.files = SaveFiles.new(DIR)
	_run = Run.new_game(5)
	_run.first_day = null
	_run.cross_street_days[Run.CrossStreets.COMICS] = 1
	_run.casino_password = true
	_run.close_shops()
	_run.arrive_home()
	_run.bundle = [Card.new(CardSets.for_level(1)[0], 3), Card.new(CardSets.for_level(1)[0], 100)]
	SaveSystem.slot = SLOT
	Game.start(_run)
	_open_table()


func after_test() -> void:
	SaveSystem.files.erase(SLOT)
	SaveSystem.files = _files
	SaveSystem.slot = 0
	Game.run = null


func _open_table() -> void:
	_table = auto_free(RouletteTable.new())
	add_child(_table)
	_table.setup(_run)
	_table.set_process(false)
	_table._process(0.0)


func _bet(bet: String, number: int) -> void:
	_table.play.interact(null)
	_table.panel.choose(bet)
	# Il numero si decide puntando: qui si sceglie il primo stato del caso che lo dà.
	for i in 100_000:
		var state := _run.rng.state
		if _run.rng.randi_range(0, 36) == number:
			_run.rng.state = state
			break
	_table.panel.wager()
	_table._process(0.0)


func test_panel_says_odds_and_prize() -> void:
	_table.play.interact(null)
	_table._process(0.0)
	assert_bool(_table.panel.visible).is_true()
	assert_bool(_table.play.enabled).is_false()
	var card := _run.bundle[1]
	assert_object(_table.panel.card()).is_same(card)
	_table.panel.choose("17")
	assert_str(_table.panel.info_text()).contains("1 numeri su 37").contains("×36") \
			.contains(MoneyText.text(_run.market.price(card.with_stamp(36))))
	_table.panel.scroll(1)
	assert_object(_table.panel.card()).is_same(_run.bundle[0])
	# L'ultima presa va in cima.
	_run.bundle.append(card.photocopy(false))
	_table.panel.scroll(0)
	assert_bool(_table.panel.card().is_copy).is_true()
	assert_bool(_table.panel.can_spin()).is_false()
	_run.bundle.clear()
	_table.panel.scroll(0)
	assert_bool(_table.panel.can_spin()).is_false()


func test_the_bet_is_saved_before_the_result_and_the_card_comes_back() -> void:
	var card := _run.bundle[1]
	_bet("RED", 7)
	assert_bool(_table.panel.visible).is_false()
	assert_bool(_table.is_spinning()).is_true()
	assert_str(_table.result_text()).is_empty()
	assert_array(_run.bundle).not_contains([card])
	var saved: Run = _files_run()
	assert_int(saved.roulette.number).is_equal(7)
	assert_int(saved.bundle.size()).is_equal(1)
	_table._process(RouletteTable.SPIN_SECONDS * 0.95)
	assert_bool(_table.is_spinning()).is_true()
	assert_int(_table.number_under_ball()).is_equal(7)
	_table._process(RouletteTable.SPIN_SECONDS)
	assert_bool(_table.is_spinning()).is_false()
	assert_str(_table.result_text()).contains("7").contains("×2")
	assert_int(_run.bundle.size()).is_equal(2)
	assert_float(_run.bundle_in_order().top().stamp).is_equal(2.0)
	_table._process(0.0)
	assert_bool(_table.play.enabled).is_true()


func test_reopening_the_game_plays_the_same_spin_again() -> void:
	_bet("RED", 2)
	_run = _files_run()
	Game.start(_run)
	_open_table()
	assert_bool(_table.is_spinning()).is_true()
	_table._process(RouletteTable.SPIN_SECONDS)
	assert_str(_table.result_text()).contains("2").contains("Persa")
	assert_int(_run.bundle.size()).is_equal(1)
	assert_object(_files_run().roulette).is_null()


func test_the_ball_stops_on_every_number() -> void:
	for number in Roulette.NUMBERS:
		_run.roulette = RouletteSpin.new(_run.bundle[0], "RED", number)
		_table._process(0.0)
		_table._process(RouletteTable.SPIN_SECONDS * 0.999)
		assert_int(_table.number_under_ball()).is_equal(number)
		_run.roulette = null
		_table._process(0.0)


func _files_run() -> Run:
	return SaveSystem.files.read(SLOT).run
