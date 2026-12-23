extends GdUnitTestSuite
## Il ciclo della giornata in città (SPEC §2, §3.2, §3.4): lo Scivolo nel tuo negozio, il
## Cartello con la conferma, i negozi che chiudono, il rientro e l'orologio in HUD.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run


func _load() -> void:
	_run = Run.new_game()
	# L'orologio fermo del primo giorno (§2.2) lo prova first_day_test: qui corre.
	_run.first_day.release_clock()
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	await _frames(3)


func after_test() -> void:
	Game.run = null
	TranslationServer.set_locale("it")


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _put_player(at: Vector3) -> void:
	_player.global_position = at
	_player.velocity = Vector3.ZERO
	await _frames(3)


## Stampa tutto lo scontrino del resoconto e lo strappa, come con due colpi di Spazio.
func _tear_receipt() -> void:
	_city.receipt.press()
	_city.receipt.press()
	await await_millis(int(DayReceipt.TEAR_SECONDS * 1000) + 200)


func _interactable(body: Node) -> Interactable:
	return body.get_node("Interactable") as Interactable


func test_the_player_starts_at_home_next_to_the_chute() -> void:
	await _load()
	var home := _city.your_shop
	assert_bool(home.contains(_player.global_position)).is_true()
	assert_float(home.chute.global_position.distance_to(City.YOUR_DOOR)).is_less(3.0)
	assert_str(_interactable(home.chute).prompt_key).is_equal("EMPTY_POCKETS")


func test_chute_empties_the_pockets_into_the_deposit() -> void:
	await _load()
	var emptied: Array[int] = []
	EventBus.pockets_emptied.connect(func(count: int) -> void: emptied.append(count))
	for spot in 3:
		_run.steal_pack(0, spot)
	await _frames(1)
	var chute := _interactable(_city.your_shop.chute)
	assert_bool(chute.enabled).is_true()
	chute.interact(_player)
	assert_array(_run.pockets).is_empty()
	assert_int(_run.deposit.size()).is_equal(3)
	assert_array(emptied).contains_exactly([3])
	await _frames(1)
	assert_bool(chute.enabled).is_false()


func test_in_the_day_only_the_chute_works_at_home() -> void:
	await _load()
	_run.steal_pack(0, 0)
	await _frames(1)
	assert_bool(_interactable(_city.your_shop.chute).enabled).is_true()
	assert_bool(_interactable(_city.your_shop.open_sign).enabled).is_false()
	assert_str(_city.your_shop.sign_key()).is_equal("SIGN_OPEN")


func test_flipping_the_sign_asks_and_starts_the_next_day() -> void:
	await _load()
	var started: Array[int] = []
	EventBus.day_started.connect(func(day: int) -> void: started.append(day))
	_run.close_shops()
	_run.arrive_home()
	await _frames(2)
	var sign := _interactable(_city.your_shop.open_sign)
	assert_bool(sign.enabled).is_true()
	assert_str(_city.your_shop.sign_key()).is_equal("SHOP_CLOSED")
	# Prima chiede: "No" lascia la sera com'è.
	sign.interact(_player)
	assert_bool(_city.confirm.visible).is_true()
	assert_bool(_player.locked).is_true()
	_city.confirm.answer(false)
	assert_bool(_run.is_evening()).is_true()
	assert_bool(_player.locked).is_false()
	assert_bool(_city.receipt.visible).is_false()
	sign.interact(_player)
	_city.confirm.answer(true)
	# Prima della giornata dopo si legge lo scontrino: finché non lo strappi è ancora sera.
	assert_bool(_city.receipt.visible).is_true()
	assert_bool(_player.locked).is_true()
	assert_bool(_run.is_evening()).is_true()
	assert_array(started).is_empty()
	sign.interact(_player)
	assert_bool(_city.confirm.visible).is_false()
	await _tear_receipt()
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_false()
	assert_object(_run.report).is_null()
	assert_bool(_run.shops_open()).is_true()
	assert_int(_run.day).is_equal(2)
	assert_array(started).contains_exactly([2])
	await _frames(2)
	assert_str(_city.your_shop.sign_key()).is_equal("SIGN_OPEN")
	assert_bool(sign.enabled).is_false()


func test_shops_close_their_doors_when_time_is_up() -> void:
	await _load()
	var shop := _city.shops[0]
	assert_bool(shop.is_door_closed()).is_false()
	var closed := [false]
	EventBus.shops_closed.connect(func() -> void: closed[0] = true)
	await _put_player(shop.sidewalk())
	_run.close_shops()
	await _frames(2)
	assert_bool(closed[0]).is_true()
	assert_bool(shop.is_door_closed()).is_true()
	assert_bool(_interactable(shop.pack_body(0)).enabled).is_false()


func test_inside_a_shop_at_closing_the_door_lets_you_out() -> void:
	await _load()
	var shop := _city.shops[0]
	await _put_player(shop.door_inside())
	_run.close_shops()
	await _frames(2)
	assert_bool(shop.is_door_closed()).is_false()
	await _put_player(shop.sidewalk())
	assert_bool(shop.is_door_closed()).is_true()


func test_at_home_when_the_shops_close_the_evening_starts_at_once() -> void:
	await _load()
	_run.close_shops()
	await _frames(2)
	assert_bool(_run.is_evening()).is_true()


func test_back_home_after_closing_starts_the_evening() -> void:
	await _load()
	_run.steal_pack(0, 0)
	await _put_player(_city.shops[0].sidewalk())
	_run.close_shops()
	await _frames(2)
	assert_int(_run.phase).is_equal(Run.Phase.CLOSING)
	await _put_player(_city.your_shop.home_spot())
	assert_bool(_run.is_evening()).is_true()
	assert_int(_run.pockets.size()).is_equal(1)


func test_too_late_loses_the_pockets_and_brings_you_home() -> void:
	await _load()
	var lost: Array[int] = []
	EventBus.evening_started.connect(func(count: int) -> void: lost.append(count))
	_run.steal_pack(0, 0)
	_run.steal_pack(0, 1)
	await _put_player(_city.shops[0].sidewalk())
	_run.close_shops()
	await _frames(1)
	for i in Run.HOMECOMING_TICKS:
		_run.advance_tick()
	await _frames(2)
	assert_bool(_run.is_evening()).is_true()
	assert_array(_run.pockets).is_empty()
	assert_array(lost).contains_exactly([2])
	# Lo schermo si fa nero e sei a casa, libero di muoverti e senza scontrino.
	await await_millis(1500)
	assert_bool(_city.your_shop.contains(_player.global_position)).is_true()
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_false()


func test_brought_home_you_can_open_packs_and_sell_cards() -> void:
	await _load()
	_run.steal_pack(0, 0)
	_run.empty_pockets()
	_run.steal_pack(0, 1)
	await _put_player(_city.shops[0].sidewalk())
	_run.close_shops()
	await _frames(1)
	for i in Run.HOMECOMING_TICKS:
		_run.advance_tick()
	await await_millis(1500)
	assert_int(_run.deposit.size()).is_equal(1)
	assert_bool(_run.can_open_packs()).is_true()
	assert_bool(_run.open_packs().is_empty()).is_false()
	assert_bool(_run.take_tray()).is_true()
	assert_int(_run.load_bundle()).is_greater(0)
	assert_int(_run.depart_vehicle()).is_greater(0)


func test_the_evening_starts_free_and_the_receipt_waits_for_the_sign() -> void:
	await _load()
	for spot in 2:
		_run.steal_pack(0, spot)
	_run.empty_pockets()
	_run.close_shops()
	await _frames(2)
	assert_bool(_run.is_evening()).is_true()
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_false()
	assert_object(_run.report).is_not_null()
	# Quello che vendi stasera è già sullo scontrino di stasera.
	_run.open_packs()
	_run.take_tray()
	_run.load_bundle()
	var earned := _run.depart_vehicle()
	assert_int(earned).is_greater(0)
	TranslationServer.set_locale("it")
	_flip_the_sign()
	_city.receipt.print_all()
	assert_array(_city.receipt.shown_lines()).contains(
			["Bustine portate a casa  2", "Veicolo  " + MoneyText.text(earned)])


## Gira il Cartello e risponde sì.
func _flip_the_sign() -> void:
	_interactable(_city.your_shop.open_sign).interact(_player)
	_city.confirm.answer(true)


## Uscire con lo scontrino davanti: al rientro è ancora sera, e girando il Cartello è lo stesso.
func test_leaving_before_tearing_it_finds_the_evening_and_the_same_receipt() -> void:
	await _load()
	_run.close_shops()
	await _frames(2)
	_run.vehicle_income_since_report = 700
	_flip_the_sign()
	assert_bool(_city.receipt.visible).is_true()
	var lines := _run.report.lines()
	_run = Run.from_dict(JSON.parse_string(JSON.stringify(_run.to_dict())))
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	await _frames(3)
	assert_bool(_run.is_evening()).is_true()
	assert_int(_run.day).is_equal(1)
	assert_bool(_city.receipt.visible).is_false()
	assert_bool(_player.locked).is_false()
	_flip_the_sign()
	assert_bool(_city.receipt.visible).is_true()
	assert_array(_run.report.lines()).is_equal(lines)
	assert_int(_run.report.vehicle_income).is_equal(700)


func test_bell_rings_a_minute_before_closing() -> void:
	await _load()
	var rung := [0]
	EventBus.closing_bell.connect(func() -> void: rung[0] += 1)
	while not _run.bell_rung:
		_run.advance_tick()
	await _frames(2)
	assert_int(rung[0]).is_equal(1)
	var hud := _player.get_node("Hud/DayClockHud") as DayClockHud
	TranslationServer.set_locale("it")
	assert_str(hud.shown_notice()).is_equal("Si chiude tra un minuto!")


func test_hud_shows_weekday_day_number_and_time() -> void:
	await _load()
	TranslationServer.set_locale("it")
	var hud := _player.get_node("Hud/DayClockHud") as DayClockHud
	assert_str(hud.day_text(_run)).is_equal("Lun · Giorno 1")
	assert_str(hud.time_text(_run)).is_equal("09:00")
	for i in 5:
		_run.close_shops()
		_run.arrive_home()
		_run.open_shop()
	assert_str(hud.day_text(_run)).is_equal("Sab · Giorno 6")
	_run.close_shops()
	assert_str(hud.time_text(_run)).is_equal("Rientra! 30 s")
	_run.arrive_home()
	assert_str(hud.time_text(_run)).is_equal("Sera")


## Un box non entra in tasca ma scende dallo stesso Scivolo, e nel Deposito resta un box (§3.6).
func test_the_chute_takes_a_box() -> void:
	await _load()
	_run.boxes.append(CarriedBox.new(Box.new(CardSets.base_set(), 5), 0, 0))
	await _runner.simulate_frames(3)
	var chute := _interactable(_city.your_shop.chute)
	assert_bool(chute.enabled).is_true()
	assert_str(chute.prompt_key).is_equal("DROP_BOX")
	chute.interact(_player)
	await _runner.simulate_frames(3)
	assert_int(_run.deposit_boxes.size()).is_equal(1)
	assert_array(_run.deposit).is_empty()
	assert_bool(chute.enabled).is_false()
