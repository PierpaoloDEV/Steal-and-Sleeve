extends GdUnitTestSuite
## Il banco da lavoro nel retrobottega (SPEC §6.2): di giorno e di sera ci si siede, si strappano le
## bustine trascinando o con un clic, le carte vanno nel vassoio, E prende il mazzetto, la
## raffica si ferma sulle carte rare e E fa alzare.

const CITY := "res://scenes/city/city.tscn"
const R := CardSetData.Rarity

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run
var _bench: Workbench
var _old_path := ""
var _old_stop := 0
var _old_auto := false
var _old_tip := false


func before_test() -> void:
	_old_path = Settings.path
	_old_stop = Settings.get_value("burst_stop")
	_old_auto = Settings.get_value("auto_open")
	_old_tip = Settings.get_value("auto_open_tip")
	Settings.path = "user://test_settings/workbench.cfg"
	Settings.set_value("auto_open", false)
	Settings.set_value("auto_open_tip", false)


## La città di sera, resoconto già strappato, con `count` bustine nel Deposito.
func _load(count := 2, sleight := 0) -> void:
	_run = Run.new_game(4321)
	for spot in count:
		_run.steal_pack(0, spot)
	_run.empty_pockets()
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	_run.sleight_level = sleight
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_bench = _city.your_shop.workbench
	await _frames(3)


## La città di giorno, con `count` bustine nel Deposito.
func _load_day(count := 2) -> void:
	_run = Run.new_game(4321)
	for spot in count:
		_run.steal_pack(0, spot)
	_run.empty_pockets()
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_bench = _city.your_shop.workbench
	await _put_home()


## Il giocatore nel suo negozio, dove la chiusura fa cominciare subito la sera.
func _put_home() -> void:
	_player.global_position = _city.your_shop.home_spot()
	_player.velocity = Vector3.ZERO
	await _frames(3)


func after_test() -> void:
	Settings.set_value("burst_stop", _old_stop)
	Settings.set_value("auto_open", _old_auto)
	Settings.set_value("auto_open_tip", _old_tip)
	Settings.path = _old_path
	Input.action_release("burst")
	Input.action_release("interact")
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _use(body: Node) -> Interactable:
	return body.get_node("Interactable") as Interactable


## Aspetta che il banco arrivi in `state`, al massimo `seconds`.
func _until(state: Workbench.State, seconds := 8.0) -> void:
	var waited := 0.0
	while _bench.state != state and waited < seconds:
		await get_tree().process_frame
		waited += get_process_delta_time()
	assert_int(_bench.state).is_equal(state)


func test_the_bench_is_in_the_backroom_and_needs_packs() -> void:
	await _load()
	var home := _city.your_shop
	assert_bool(home.contains(_bench.global_position)).is_true()
	var table := _use(_bench.get_node("Visual/Table"))
	assert_str(table.prompt_key).is_equal("OPEN_PACKS")
	assert_bool(table.enabled).is_true()
	_run.deposit.clear()
	await _frames(1)
	assert_bool(table.enabled).is_false()


func test_sitting_locks_the_player_and_brings_a_pack() -> void:
	await _load()
	_use(_bench.get_node("Visual/Table")).interact(_player)
	assert_bool(_bench.is_seated()).is_true()
	assert_bool(_player.locked).is_true()
	await _until(Workbench.State.TEAR)
	await _frames(1)
	assert_str(_bench.hint_text()).contains(tr("BENCH_TEAR"))


func test_dragging_gives_way_then_tears_on_its_own() -> void:
	await _load()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	var cards: Array[Card] = _run.deposit[0].cards
	_bench.press()
	_bench.drag(Vector2(Workbench.TEAR_PIXELS * Workbench.TEAR_GIVE * 0.5, 0))
	await _frames(2)
	# Non ha ancora ceduto: la bustina è ancora nel Deposito.
	assert_int(_run.deposit.size()).is_equal(2)
	_bench.drag(Vector2(Workbench.TEAR_PIXELS, 0))
	_bench.release()
	await _until(Workbench.State.SHOWN)
	assert_int(_run.deposit.size()).is_equal(1)
	assert_array(_run.tray).is_equal(cards)


func test_a_click_tears_and_another_sends_everything_to_the_tray() -> void:
	await _load()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	_bench.press()
	_bench.release()
	await _until(Workbench.State.SHOWN)
	_bench.press()
	await _until(Workbench.State.TEAR)
	assert_int(_run.deposit.size()).is_equal(1)
	await _frames(20)
	assert_int(_bench.tray_shown()).is_equal(Pack.CARD_COUNT)


func test_when_the_deposit_is_empty_the_bench_says_so() -> void:
	await _load(1)
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	_bench.press()
	_bench.release()
	await _until(Workbench.State.SHOWN)
	_bench.collect()
	await _until(Workbench.State.EMPTY)
	await _frames(1)
	assert_str(_bench.hint_text()).contains(tr("BENCH_EMPTY"))


func test_e_stands_up_and_does_not_sit_again_at_once() -> void:
	await _load()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	Input.action_press("interact")
	var event := InputEventAction.new()
	event.action = "interact"
	event.pressed = true
	_bench._unhandled_input(event)
	await _frames(3)
	assert_bool(_bench.is_seated()).is_false()
	assert_bool(_player.locked).is_false()
	assert_bool(_use(_bench.get_node("Visual/Table")).enabled).is_false()
	Input.action_release("interact")
	await _frames(2)
	assert_bool(_use(_bench.get_node("Visual/Table")).enabled).is_true()


func test_standing_up_mid_climb_keeps_the_cards_in_the_tray() -> void:
	await _load()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	_bench.press()
	_bench.release()
	await _until(Workbench.State.OPENING)
	_bench.stand_up()
	await _frames(3)
	assert_int(_run.tray.size()).is_equal(Pack.CARD_COUNT)
	assert_int(_bench.tray_shown()).is_equal(Pack.CARD_COUNT)


func test_e_on_the_tray_takes_the_bundle_and_f_puts_it_back() -> void:
	await _load()
	var tray := _bench.get_node("Visual/Tray")
	assert_object(Interactable.find_on(tray)).is_null()
	_run.open_packs()
	await _frames(2)
	assert_str(Interactable.find_on(tray).prompt_text()).is_equal("[E] " + tr("TAKE_BUNDLE"))
	Interactable.find_on(tray).interact(_player)
	assert_int(_run.bundle.size()).is_equal(Pack.CARD_COUNT)
	await _frames(2)
	assert_str(Interactable.find_on(tray).prompt_text()).is_equal("[F] " + tr("PUT_BACK_BUNDLE"))
	assert_int(_bench.tray_shown()).is_equal(0)
	Interactable.find_on(tray).interact(_player)
	assert_array(_run.bundle).is_empty()
	assert_int(_run.tray.size()).is_equal(Pack.CARD_COUNT)


## Con carte in mano e nel vassoio si sceglie: E prende anche quelle, F posa. Nessuna si perde.
func test_by_day_with_cards_in_both_places_e_takes_and_f_puts_down() -> void:
	await _load_day(2)
	var tray := _bench.get_node("Visual/Tray")
	var put := tray.get_node("PutBundle") as Interactable
	# Un mazzetto già in mano, come dal cestino della scrivania, e altre carte nel vassoio.
	_run.open_packs()
	_run.take_tray()
	_run.open_packs()
	var cards := _run.tray.duplicate()
	cards.append_array(_run.bundle)
	assert_int(cards.size()).is_equal(2 * Pack.CARD_COUNT)
	await _frames(2)
	assert_bool(_run.is_evening()).is_false()
	var take := Interactable.find_on(tray)
	assert_str(take.prompt_text()).is_equal("[E] %s · %s" % [tr("TAKE_BUNDLE"), tr("PUT_BACK_BUNDLE_NOTE") % "F"])
	assert_bool(put.enabled and not put.show_prompt).is_true()
	assert_str(put.input_action).is_equal("grab")
	put.interact(_player)
	assert_array(_run.bundle).is_empty()
	assert_bool(_run.tray == cards).is_true()
	await _frames(2)
	assert_bool(put.enabled).is_false()
	take.interact(_player)
	assert_array(_run.tray).is_empty()
	assert_bool(_run.bundle == cards).is_true()
	# E sopra un mazzetto già in mano aggiunge le carte nuove.
	_run.tray.append(cards.pop_back())
	_run.bundle.pop_back()
	await _frames(2)
	take.interact(_player)
	assert_int(_run.bundle.size()).is_equal(2 * Pack.CARD_COUNT)


func test_without_sleight_of_hand_space_does_not_burst() -> void:
	await _load()
	_bench.sit(_player)
	Input.action_press("burst")
	await _until(Workbench.State.TEAR)
	await _frames(10)
	assert_bool(_bench.bursting()).is_false()
	assert_int(_run.deposit.size()).is_equal(2)


func test_holding_space_bursts_through_the_deposit() -> void:
	await _load(3, PackOpening.BURST_LEVEL)
	# Una soglia che nessuna carta raggiunge, se non c'è una Bustina d'oro.
	Settings.set_value("burst_stop", R.LEGENDARY)
	_bench.sit(_player)
	Input.action_press("burst")
	await _until(Workbench.State.EMPTY, 20.0)
	assert_array(_run.deposit).is_empty()
	assert_int(_run.tray.size()).is_equal(3 * Pack.CARD_COUNT)


## Una bustina del set base con le carte delle rarità `rarities`, nell'ordine degli slot.
static func _pack(rarities: Array, golden := false) -> Pack:
	var pack := Pack.new()
	pack.card_set = CardSets.base_set()
	pack.golden = golden
	for rarity: int in rarities:
		pack.cards.append(Card.new(pack.card_set, pack.card_set.first_index(rarity as R)))
	return pack


## Tiene premuto Spazio con nel Deposito `packs` e aspetta che la raffica si fermi.
func _burst_into(packs: Array[Pack], stop_at: R) -> void:
	await _load(0, PackOpening.BURST_LEVEL)
	_run.deposit.assign(packs)
	Settings.set_value("burst_stop", stop_at)
	_bench.sit(_player)
	Input.action_press("burst")
	# La prima carta sotto la soglia passa da sola: si aspetta quella che ferma la raffica.
	var waited := 0.0
	while not (_bench.need_release and _bench.state == Workbench.State.SHOWN) and waited < 30.0:
		await get_tree().process_frame
		waited += get_process_delta_time()
	assert_bool(_bench.need_release).is_true()
	assert_int(_bench.state).is_equal(Workbench.State.SHOWN)
	assert_bool(_bench.bursting()).is_false()
	await _frames(10)
	assert_int(_bench.state).is_equal(Workbench.State.SHOWN)


func test_the_burst_stops_on_a_card_from_the_threshold_up() -> void:
	var commons := [R.COMMON, R.COMMON, R.COMMON, R.COMMON]
	await _burst_into([_pack(commons + [R.UNCOMMON]), _pack(commons + [R.RARE]),
			_pack(commons + [R.UNCOMMON])], R.RARE)
	# La prima è passata da sola, la seconda ha fermato la raffica.
	assert_int(_run.deposit.size()).is_equal(1)
	# Lasciato e ripremuto Spazio, riparte.
	var event := InputEventAction.new()
	event.action = "burst"
	event.pressed = true
	_bench._unhandled_input(event)
	await _until(Workbench.State.EMPTY, 10.0)


func test_the_burst_always_stops_on_a_golden_pack() -> void:
	var ultra := [R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE]
	await _burst_into([_pack(ultra, true), _pack([R.COMMON, R.COMMON, R.COMMON, R.COMMON,
			R.UNCOMMON])], R.LEGENDARY)
	assert_int(_run.deposit.size()).is_equal(1)


## Finite le bustine sfuse il tavolo propone di aprire un box (§3.6): dà 12 bustine e la promo.
func test_the_table_opens_a_box_when_packs_run_out() -> void:
	await _load(1)
	_run.deposit_boxes.append(Box.new(CardSets.base_set(), 6))
	await _frames(1)
	var table := _use(_bench.get_node("Visual/Table"))
	assert_str(table.prompt_key).is_equal("OPEN_PACKS")
	_run.deposit.clear()
	await _frames(1)
	assert_bool(table.enabled).is_true()
	assert_str(table.prompt_key).is_equal("OPEN_BOX")
	table.interact(_player)
	assert_array(_run.deposit_boxes).is_empty()
	assert_int(_run.deposit.size()).is_equal(12)
	assert_int(_run.tray.size()).is_equal(1)
	await _until(Workbench.State.TEAR)


func test_with_press_once_a_tap_bursts_through_the_deposit() -> void:
	await _load(3, PackOpening.BURST_LEVEL)
	Settings.set_value("burst_stop", R.LEGENDARY)
	Settings.set_value("once_burst", true)
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	assert_bool(_bench.bursting()).is_false()
	for down: bool in [true, false]:
		var event := InputEventAction.new()
		event.action = "burst"
		event.pressed = down
		_bench._unhandled_input(event)
	assert_bool(_bench.bursting()).is_true()
	await _until(Workbench.State.EMPTY, 20.0)
	Settings.set_value("once_burst", false)
	assert_array(_run.deposit).is_empty()


func test_in_the_day_the_bench_opens_packs_and_gives_the_bundle() -> void:
	await _load_day()
	var left := _run.ticks_left
	_use(_bench.get_node("Visual/Table")).interact(_player)
	await _until(Workbench.State.TEAR)
	_bench.press()
	_bench.release()
	await _until(Workbench.State.SHOWN)
	assert_int(_run.tray.size()).is_equal(Pack.CARD_COUNT)
	# L'orologio non si ferma mentre si spacchetta.
	_run.advance_tick()
	assert_int(_run.ticks_left).is_less(left)
	_bench.stand_up()
	await _frames(3)
	assert_bool(_run.shops_open()).is_true()
	_use(_bench.get_node("Visual/Tray")).interact(_player)
	assert_int(_run.bundle.size()).is_equal(Pack.CARD_COUNT)
	# La sera ti trova col mazzetto in mano: è ancora tutto lì.
	_run.close_shops()
	await _frames(3)
	assert_bool(_run.is_evening()).is_true()
	assert_int(_run.bundle.size()).is_equal(Pack.CARD_COUNT)


func test_the_evening_finds_you_opening_and_nothing_breaks() -> void:
	await _load_day()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	_bench.press()
	_bench.release()
	await _until(Workbench.State.OPENING)
	_run.close_shops()
	await _frames(3)
	assert_bool(_run.is_evening()).is_true()
	assert_bool(_bench.is_seated()).is_true()
	assert_bool(_player.locked).is_true()
	await _until(Workbench.State.SHOWN)
	_bench.collect()
	await _until(Workbench.State.TEAR)
	_bench.press()
	_bench.release()
	await _until(Workbench.State.SHOWN)
	assert_array(_run.deposit).is_empty()
	assert_int(_run.tray.size()).is_equal(2 * Pack.CARD_COUNT)


## A inizio sera bussano gli incappucciati (§5.4) mentre sei al banco: ti alzi, si guarda l'asta e
## alla fine la camera e i comandi tornano a te.
func test_the_auction_stands_you_up_from_the_bench() -> void:
	await _load_day()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	_bench.press()
	_bench.release()
	await _until(Workbench.State.OPENING)
	_run.close_shops()
	_run.arrive_home()
	var dice := RandomNumberGenerator.new()
	dice.seed = 1
	var card := Card.new(CardSets.base_set(), CardSets.base_set().first_index(R.LEGENDARY))
	_run.auction = IllegalAuction.hold(card, _run.market.price(card), dice)
	await _frames(3)
	var stage := _city.your_shop.auction_stage
	assert_bool(stage.is_playing()).is_true()
	assert_bool(_bench.is_seated()).is_false()
	assert_bool(_player.locked).is_true()
	assert_int(_run.tray.size()).is_equal(Pack.CARD_COUNT)
	for i in 400:
		if stage.is_playing():
			stage.advance(0.5)
	assert_bool(stage.is_playing()).is_false()
	assert_bool(_player.locked).is_false()
	assert_object(_player.get_viewport().get_camera_3d()).is_same(_player.camera())


func test_shake_and_flashes_can_be_turned_down() -> void:
	await _load()
	_bench._shake(1.0)
	assert_float(_bench._shaking).is_greater(0.0)
	_bench._shaking = 0.0
	Settings.set_value("camera_shake", false)
	_bench._shake(1.0)
	Settings.set_value("camera_shake", true)
	assert_float(_bench._shaking).is_equal(0.0)


## Preme il tasto dell'apertura automatica.
func _press_auto() -> void:
	var event := InputEventAction.new()
	event.action = "auto_open"
	event.pressed = true
	_bench._unhandled_input(event)


## Il Deposito ha solo le bustine `packs`, senza la Segreta garantita del primo giorno (§2.2) che
## fermerebbe l'apertura automatica.
func _only(packs: Array[Pack]) -> void:
	_run.first_day.secret_pending = false
	_run.deposit.assign(packs)


func _click() -> void:
	_bench.press()
	_bench.release()


func test_automatic_opening_is_off_and_its_key_is_remembered() -> void:
	await _load()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	await get_tree().create_timer(PackOpening.AUTO_TEAR_SECONDS * 2.0).timeout
	assert_int(_run.deposit.size()).is_equal(2)
	assert_str(_bench.hint_text()).contains(tr("BENCH_AUTO_ON") % "R")
	_press_auto()
	await _frames(2)
	assert_str(_bench.hint_text()).contains(tr("BENCH_AUTO_OFF") % "R")
	var saved := GameSettings.new()
	saved.load(Settings.path)
	assert_bool(saved.get_value("auto_open")).is_true()
	_press_auto()
	assert_bool(Settings.get_value("auto_open")).is_false()


## Senza potenziamenti e senza toccare niente il Deposito si svuota, col ritmo di chi clicca.
func test_automatic_opening_empties_the_deposit_at_a_clickers_pace() -> void:
	await _load(0)
	var commons := [R.COMMON, R.COMMON, R.COMMON, R.COMMON, R.UNCOMMON]
	_only([_pack(commons), _pack(commons), _pack(commons)])
	Settings.set_value("auto_open", true)
	var start := Time.get_ticks_msec()
	_bench.sit(_player)
	await _until(Workbench.State.EMPTY, 20.0)
	assert_int(_run.tray.size()).is_equal(3 * Pack.CARD_COUNT)
	# 2-3 secondi a bustina a mano (§6.2), con un po' di margine per i computer lenti.
	assert_float((Time.get_ticks_msec() - start) / 3000.0).is_between(1.8, 3.8)


## Aspetta che l'apertura automatica si fermi su una carta e controlla che riparta con un clic.
func _auto_waits_for_a_click(packs: Array[Pack], stop_at: R) -> void:
	await _load(0)
	_only(packs)
	Settings.set_value("burst_stop", stop_at)
	Settings.set_value("auto_open", true)
	_bench.sit(_player)
	await _until(Workbench.State.SHOWN, 30.0)
	await get_tree().create_timer(PackOpening.AUTO_LOOK_SECONDS * 2.0).timeout
	assert_int(_bench.state).is_equal(Workbench.State.SHOWN)
	assert_str(_bench.hint_text()).contains(tr("BENCH_AUTO_STOPPED"))
	assert_int(_run.deposit.size()).is_equal(1)
	_bench.press()
	await _until(Workbench.State.EMPTY, 10.0)
	assert_bool(Settings.get_value("auto_open")).is_true()


func test_automatic_opening_waits_on_a_card_from_the_threshold_up() -> void:
	var commons := [R.COMMON, R.COMMON, R.COMMON, R.COMMON]
	await _auto_waits_for_a_click([_pack(commons + [R.RARE]), _pack(commons + [R.UNCOMMON])], R.RARE)


func test_automatic_opening_always_waits_on_a_golden_pack() -> void:
	var ultra := [R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE]
	await _auto_waits_for_a_click([_pack(ultra, true), _pack([R.COMMON, R.COMMON, R.COMMON, R.COMMON,
			R.UNCOMMON])], R.LEGENDARY)


## Un clic anticipa l'apertura automatica e non la spegne.
func test_clicking_hurries_the_automatic_opening() -> void:
	await _load()
	Settings.set_value("auto_open", true)
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	_click()
	assert_bool(_bench._tear_auto).is_true()
	assert_float(_bench._idle).is_less(PackOpening.AUTO_TEAR_SECONDS)
	assert_bool(Settings.get_value("auto_open")).is_true()


func test_standing_up_during_the_automatic_opening_keeps_the_cards() -> void:
	await _load(3)
	Settings.set_value("auto_open", true)
	_bench.sit(_player)
	await _until(Workbench.State.OPENING)
	_bench.stand_up()
	await get_tree().create_timer(1.0).timeout
	assert_int(_run.deposit.size()).is_equal(2)
	assert_int(_run.tray.size()).is_equal(Pack.CARD_COUNT)
	assert_int(_bench.tray_shown()).is_equal(Pack.CARD_COUNT)


## Con Mani da prestigiatore 3 ne apre 3 per volta.
func test_automatic_opening_follows_sleight_of_hand() -> void:
	await _load(0, 3)
	var commons := [R.COMMON, R.COMMON, R.COMMON, R.COMMON, R.UNCOMMON]
	_only([_pack(commons), _pack(commons), _pack(commons), _pack(commons)])
	Settings.set_value("auto_open", true)
	_bench.sit(_player)
	await _until(Workbench.State.OPENING)
	assert_int(_run.deposit.size()).is_equal(1)
	await _until(Workbench.State.EMPTY, 15.0)


func test_the_tip_comes_once_after_some_packs_by_hand() -> void:
	await _load(0)
	var commons := [R.COMMON, R.COMMON, R.COMMON, R.COMMON, R.UNCOMMON]
	for i in 3:
		_run.deposit.append(_pack(commons))
	_bench.sit(_player)
	_bench._by_hand = Workbench.TIP_AFTER - 2
	for shown: bool in [false, true]:
		await _until(Workbench.State.TEAR)
		_click()
		await _until(Workbench.State.SHOWN)
		assert_bool(_bench.tip_shown()).is_equal(shown)
		_bench.collect()
	_bench.stand_up()
	assert_bool(_bench.tip_shown()).is_false()
	_bench.sit(_player)
	await _until(Workbench.State.TEAR)
	_click()
	await _until(Workbench.State.SHOWN)
	assert_bool(_bench.tip_shown()).is_false()
