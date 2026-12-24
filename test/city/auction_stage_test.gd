extends GdUnitTestSuite
## La scena dell'asta illegale in città (SPEC §5.4, §12.5): si apre da sola a inizio sera, i tre arrivano al bancone, i prezzi salgono, Spazio la velocizza, i soldi
## arrivano alla fine; interrotta, al rientro ricomincia.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run
var _stage: AuctionStage


func after_test() -> void:
	Game.run = null
	TranslationServer.set_locale("it")


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


## La città a inizio sera con un'asta: una Leggendaria da 100 € e tre rilanci.
func _load() -> void:
	_run = Run.new_game(97531)
	_run.first_day = null
	_run.upgrades[Upgrades.YOUR_SHOP_ID] = 1
	_run.your_shop.level = 1
	_run.close_shops()
	_run.arrive_home()
	var auction := IllegalAuction.new()
	var card_set := CardSets.base_set()
	auction.card = Card.new(card_set, card_set.first_index(CardSetData.Rarity.LEGENDARY))
	auction.start_price = 10_000
	auction.raises = [0, 2, 1]
	_run.auction = auction
	_run.report.auction_income = auction.final_price()
	Game.start(_run)
	await _open()


func _open() -> void:
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_stage = _city.your_shop.auction_stage
	# Il tempo della scena lo fa andare il test.
	_stage.set_process(false)
	await _frames(3)


## Va avanti finché la scena non è alla fase `phase`.
func _until(phase: AuctionStage.Phase) -> void:
	for i in 2000:
		if _stage.phase == phase:
			return
		_stage.advance(0.05)
	fail("la scena non arriva alla fase %d" % phase)


func test_the_auction_opens_the_evening() -> void:
	await _load()
	assert_bool(_stage.is_playing()).is_true()
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_true()
	assert_object(_player.get_viewport().get_camera_3d()).is_same(_stage.get_node("Camera"))
	# Durante l'asta il Cartello non chiede niente.
	(_city.your_shop.open_sign.get_node("Interactable") as Interactable).interact(_player)
	assert_bool(_city.confirm.visible).is_false()


func test_three_hooded_bidders_come_to_the_counter_and_raise() -> void:
	await _load()
	_until(AuctionStage.Phase.OPENING)
	assert_int(_stage.bidders.size()).is_equal(3)
	for bidder in _stage.bidders:
		assert_bool(_city.your_shop.contains(bidder.global_position)).is_true()
	assert_str(_stage.panel.shown_price()).is_equal(MoneyText.text(10_000))
	var said: Array[String] = []
	var listen := func(who: String, words: String, _source: Node3D, _from: float) -> void:
		said.append(who + " " + words)
	EventBus.voice_heard.connect(listen)
	_until(AuctionStage.Phase.BIDDING)
	EventBus.voice_heard.disconnect(listen)
	assert_array(said).contains_exactly(["CAPTION_HOODED " + MoneyText.text(12_500)])
	assert_bool((_stage.bidders[0].get_node("Voice") as AudioStreamPlayer3D).playing).is_true()
	assert_str(_stage.bidders[0].shown_bid()).is_equal(MoneyText.text(12_500))
	_stage.advance(AuctionStage.BID_SECONDS)
	assert_str(_stage.bidders[0].shown_bid()).is_empty()
	assert_str(_stage.bidders[2].shown_bid()).is_equal(MoneyText.text(15_625))
	assert_bool(_stage.panel.is_sold()).is_false()
	_until(AuctionStage.Phase.SOLD)
	assert_bool(_stage.panel.is_sold()).is_true()
	assert_str(_stage.panel.shown_price()).is_equal(MoneyText.text(19_531))


func test_the_sheet_lands_centered_on_the_right() -> void:
	await _load()
	_until(AuctionStage.Phase.OPENING)
	await await_millis(600)
	# Senza schermo la finestra è minuscola: conta il posto, non se ci sta.
	var screen := _stage.panel.size
	var sheet := _stage.panel.sheet_rect()
	assert_float(sheet.get_center().y).is_equal_approx(screen.y / 2.0, 1.0)
	assert_float(sheet.end.x).is_equal_approx(screen.x - 36.0, 1.0)


func test_at_the_end_the_money_comes_and_the_evening_is_yours() -> void:
	await _load()
	var sold: Array[int] = []
	var listen := func(income: int) -> void: sold.append(income)
	EventBus.auction_sold.connect(listen)
	assert_int(_run.money).is_equal(0)
	_until(AuctionStage.Phase.LEAVING)
	EventBus.auction_sold.disconnect(listen)
	assert_array(sold).contains_exactly([19_531])
	assert_int(_run.money).is_equal(19_531)
	assert_object(_run.auction).is_null()
	assert_bool(_stage.panel.visible).is_false()
	assert_object(_player.get_viewport().get_camera_3d()).is_not_same(_stage.get_node("Camera"))
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_false()
	# L'incasso è sullo scontrino che si legge girando il Cartello.
	(_city.your_shop.open_sign.get_node("Interactable") as Interactable).interact(_player)
	_city.confirm.answer(true)
	_city.receipt.print_all()
	assert_array(_city.receipt.shown_lines()).contains(
			["Asta illegale  " + MoneyText.text(19_531)])
	# Gli incappucciati escono da soli.
	_until(AuctionStage.Phase.IDLE)
	assert_array(_stage.bidders).is_empty()


func test_space_only_makes_it_faster() -> void:
	await _load()
	var press := InputEventAction.new()
	press.action = "jump"
	press.pressed = true
	_stage._unhandled_input(press)
	assert_bool(_stage.fast).is_true()
	assert_bool(_stage.is_playing()).is_true()
	assert_object(_run.auction).is_not_null()


func test_an_interrupted_auction_plays_again_on_return() -> void:
	await _load()
	_until(AuctionStage.Phase.BIDDING)
	_run = Run.from_dict(JSON.parse_string(JSON.stringify(_run.to_dict())))
	assert_int(_run.money).is_equal(0)
	Game.start(_run)
	await _open()
	assert_int(_stage.phase).is_equal(AuctionStage.Phase.KNOCK)
	_until(AuctionStage.Phase.LEAVING)
	assert_int(_run.money).is_equal(19_531)
	assert_bool(_player.locked).is_false()


func test_without_an_auction_you_are_free_at_once() -> void:
	_run = Run.new_game(5)
	_run.close_shops()
	_run.arrive_home()
	Game.start(_run)
	await _open()
	assert_bool(_stage.is_playing()).is_false()
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_false()
