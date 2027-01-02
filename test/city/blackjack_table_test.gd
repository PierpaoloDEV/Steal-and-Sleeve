extends GdUnitTestSuite
## Il tavolo del blackjack (SPEC §3.11): si punta, si chiede e si sta dal pannello, ogni mossa è salvata prima
## di vedersi, il banco scopre le carte una alla volta e una mano lasciata a metà si riprende.

const SLOT := 3
const DIR := "user://test_blackjack"
const Move := BlackjackPanel.Move

var _run: Run
var _table: BlackjackTable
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
	_run.bundle = [Card.new(CardSets.base_set(), 3), Card.new(CardSets.base_set(), 100)]
	SaveSystem.slot = SLOT
	Game.start(_run)
	_open_table()


func after_test() -> void:
	SaveSystem.files.erase(SLOT)
	SaveSystem.files = _files
	SaveSystem.slot = 0
	Game.run = null


func _open_table() -> void:
	_table = auto_free(BlackjackTable.new())
	add_child(_table)
	_table.setup(_run)
	_table.set_process(false)
	_table.panel.set_process(false)
	_table._process(0.0)
	_table.play.interact(null)


## Punta la carta in cima con questi valori nel mazzo (come in `blackjack_test`), e aspetta le prime quattro.
func _deal(values: Array) -> void:
	_table.panel.ask(Move.DEAL)
	var deck: Array[int] = []
	for value: int in values:
		var index := (value - 1) * 4
		while index in deck:
			index += 1
		deck.append(index)
	for index in 48:
		if not index in deck:
			deck.append(index)
	_run.blackjack.deck = deck
	_tick()


## Lascia passare il tempo di tutte le carte.
func _tick() -> void:
	for i in 20:
		_table.panel._process(BlackjackPanel.STEP_SECONDS)


func _saved() -> Run:
	return SaveSystem.files.read(SLOT).run


func test_a_won_hand() -> void:
	var card := _run.bundle[1]
	assert_bool(_table.panel.can_ask(Move.HIT)).is_false()
	_deal([5, 6, 9, 10, 10])
	assert_array(_run.bundle).not_contains([card])
	assert_object(_saved().blackjack).is_not_null()
	# La seconda del banco è coperta.
	assert_array(_table.panel.badges()).is_equal([["9"], ["5", "6"]])
	assert_str(_table.panel.texts()[0]).is_equal("Banco: 9")
	_table.panel.ask(Move.HIT)
	assert_int(_saved().blackjack.hits).is_equal(1)
	_tick()
	assert_array(_table.panel.badges()).is_equal([["9", "10"], ["5", "6", "10"]])
	assert_array(_table.panel.texts()).is_equal(["Banco: 19", "Tu: 21", "Hai vinto: timbro ×2"])
	assert_float(_run.bundle_in_order().top().stamp).is_equal(2.0)
	assert_object(_saved().blackjack).is_null()
	assert_bool(_table.panel.can_ask(Move.DEAL)).is_true()


func test_a_lost_hand_and_an_ace() -> void:
	_deal([1, 7, 10, 10])
	assert_str(_table.panel.texts()[1]).is_equal("Tu: 18")
	_table.panel.ask(Move.STAND)
	assert_bool(_saved().blackjack.stood).is_true()
	_tick()
	assert_str(_table.panel.texts()[2]).contains("Persa")
	assert_int(_run.bundle.size()).is_equal(1)


func test_leaving_halfway_and_coming_back() -> void:
	_deal([5, 6, 9, 10, 10])
	_table.panel.close()
	_table._process(0.0)
	assert_str(_table.play.prompt_key).is_equal("BLACKJACK_RESUME")
	_run = Run.from_dict(JSON.parse_string(JSON.stringify(_run.to_dict())))
	Game.start(_run)
	_open_table()
	assert_array(_table.panel.badges()).is_equal([["9"], ["5", "6"]])
	assert_bool(_table.panel.can_ask(Move.HIT)).is_true()
	# Chi chiude mentre il banco scopre le carte ha già il suo risultato.
	_table.panel.ask(Move.HIT)
	_table.panel.close()
	assert_object(_run.blackjack).is_null()
	assert_int(_run.bundle.size()).is_equal(2)


func test_copies_are_refused() -> void:
	_run.bundle = [_run.bundle[1].photocopy(false)]
	_table.panel.refresh()
	assert_bool(_table.panel.can_ask(Move.DEAL)).is_false()
	assert_str(_table.panel.texts()[2]).is_equal(tr("ROULETTE_NO_COPIES"))
