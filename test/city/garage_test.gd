extends GdUnitTestSuite
## Il pickup sulla stradina dietro il retrobottega (SPEC §5.2): dal varco si carica dal mazzetto e
## dal Deposito, "[E] Manda a vendere" apre la conferma con riepilogo e valore stimato, confermato
## i soldi arrivano subito e il pickup va via per il viaggio, poi torna in retromarcia.

const CITY := "res://scenes/city/city.tscn"

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run
var _garage: Garage


## La città di sera, resoconto già strappato, con `count` bustine nel Deposito.
func _load(count := 2) -> void:
	_run = Run.new_game(2468)
	for spot in count:
		_run.steal_pack(0, spot)
	_run.empty_pockets()
	_run.close_shops()
	_run.arrive_home()
	_run.report = null
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	_garage = _city.your_shop.garage
	await _frames(3)


func after_test() -> void:
	Input.action_release("interact")
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _use(path: String, use_name: String) -> Interactable:
	return _garage.pickup.get_node(path).get_node(use_name) as Interactable


## L'azione col prompt, mirando il cassone.
func _shown() -> String:
	var use := Interactable.find_on(_garage.pickup.get_node("Bed"))
	return String(use.name) if use != null else ""


func test_the_pickup_waits_outside_behind_the_backroom() -> void:
	await _load()
	var home := _city.your_shop
	assert_bool(home.contains(_garage.pickup.global_position)).is_false()
	var from := _garage.to_local(home.backroom.get_node("BackWall").global_position)
	assert_float(from.z).is_greater(0.0)
	assert_bool(home.contains(home.workbench.global_position)).is_true()
	assert_bool(_garage.pickup.visible).is_true()
	assert_str(_garage.status_text()).is_equal("0/40")


func test_the_bed_loads_the_bundle_first_then_a_pack_from_the_deposit() -> void:
	await _load(2)
	var bundle := _use("Bed", "LoadBundle")
	var pack := _use("Bed", "LoadPack")
	var depart := _use("Bed", "Depart")
	assert_bool(bundle.enabled).is_false()
	assert_bool(pack.enabled).is_true()
	assert_object(Interactable.find_on(_garage.pickup.get_node("Bed"))).is_same(pack)
	_run.bundle.append(Card.new(CardSets.base_set(), 3))
	await _frames(1)
	assert_object(Interactable.find_on(_garage.pickup.get_node("Bed"))).is_same(bundle)
	bundle.interact(_player)
	await _frames(1)
	assert_int(_run.vehicle.cards.size()).is_equal(1)
	# A mani vuote E vende, e F carica ancora.
	assert_object(Interactable.find_on(_garage.pickup.get_node("Bed"))).is_same(depart)
	assert_bool(pack.enabled and not pack.show_prompt).is_true()
	pack.interact(_player)
	await _frames(1)
	assert_int(_run.vehicle.packs.size()).is_equal(1)
	assert_int(_run.deposit.size()).is_equal(1)
	assert_str(_garage.status_text()).is_equal("2/40")


func test_departing_asks_with_a_summary_and_pays_at_once() -> void:
	await _load(1)
	var depart := _use("Cab", "Depart")
	assert_bool(depart.enabled).is_false()
	_run.load_deposit_pack()
	await _frames(1)
	assert_bool(depart.enabled).is_true()
	depart.interact(_player)
	await _frames(1)
	assert_bool(_city.confirm.visible).is_true()
	assert_str(_city.confirm.shown_text()).contains(MoneyText.text(160))
	_city.confirm.answer(true)
	await _frames(2)
	assert_int(_run.money).is_equal(160)
	assert_bool(_run.vehicle.is_away()).is_true()
	# Prima la partenza buffa, poi il pickup sparisce fino al ritorno.
	assert_bool(_garage.is_leaving(0)).is_true()
	assert_bool(_garage.pickup.visible).is_true()
	_garage.finish_departures()
	await _frames(1)
	assert_bool(_garage.pickup.visible).is_false()
	assert_bool(depart.enabled).is_false()
	assert_str(_garage.status_text()).is_equal(tr("VEHICLE_AWAY") % 8)


## Anche di giorno, con l'orologio che corre (§2).
func test_by_day_the_pickup_loads_and_sells() -> void:
	await _load(1)
	_run.open_shop()
	_run.bundle.append(Card.new(CardSets.base_set(), 3))
	await _frames(1)
	assert_str(_shown()).is_equal("LoadBundle")
	_use("Bed", "LoadBundle").interact(_player)
	await _frames(1)
	_use("Bed", "Depart").interact(_player)
	assert_bool(_city.confirm.visible).is_true()
	_city.confirm.answer(true)
	assert_int(_run.money).is_greater(0)
	assert_bool(_run.vehicle.is_away()).is_true()
	assert_bool(_player.locked).is_false()


func test_saying_no_keeps_the_load() -> void:
	await _load(1)
	_run.load_deposit_pack()
	await _frames(1)
	_use("Cab", "Depart").interact(_player)
	await _frames(1)
	_city.confirm.answer(false)
	await _frames(1)
	assert_int(_run.money).is_equal(0)
	assert_int(_run.vehicle.packs.size()).is_equal(1)
	assert_bool(_run.vehicle.is_away()).is_false()


func test_the_flip_sign_question_still_opens_the_shop() -> void:
	await _load(0)
	_city.your_shop.open_sign.get_node("Interactable").interact(_player)
	await _frames(1)
	_city.confirm.answer(true)
	await _frames(1)
	assert_int(_run.phase).is_equal(Run.Phase.DAY)


## Col mazzetto in mano E carica finché c'è posto; quando il pickup è pieno vende lo stesso.
func test_with_cards_in_hand_it_sells_only_when_full() -> void:
	await _load(0)
	for i in 41:
		_run.bundle.append(Card.new(CardSets.base_set(), 3))
	_run.vehicle.cards.append(_run.bundle.pop_back())
	await _frames(1)
	assert_str(_shown()).is_equal("LoadBundle")
	_use("Bed", "LoadBundle").interact(_player)
	await _frames(1)
	assert_int(_run.bundle.size()).is_equal(1)
	assert_str(_shown()).is_equal("Depart")


func test_taking_the_load_back_puts_the_cards_in_hand() -> void:
	await _load(0)
	_run.bundle.append(Card.new(CardSets.base_set(), 3))
	_run.load_bundle()
	await _frames(1)
	_use("Cab", "TakeBack").interact(_player)
	await _frames(1)
	assert_int(_run.bundle.size()).is_equal(1)
	assert_bool(_run.vehicle.is_empty()).is_true()
	assert_str(_shown()).is_equal("LoadBundle")


## Con un pezzo da costruire in mano R e Q servono a quello: il veicolo non risponde.
func test_with_a_piece_in_hand_the_pickup_does_not_answer() -> void:
	await _load(1)
	assert_str(_shown()).is_equal("LoadPack")
	_garage.hands_busy = func() -> bool: return true
	await _frames(1)
	assert_str(_shown()).is_empty()


## Se ne va a destra per la stradina e torna in retromarcia, col retro dov'era.
func test_every_wheeled_vehicle_drives_off_to_the_right_and_backs_in() -> void:
	await _load(0)
	for tier in Garage.LAST_ON_WHEELS + 1:
		_run.fleet.set_tier(tier)
		_run.vehicle.cards.append(Card.new(CardSets.base_set(), 3))
		await _frames(2)
		var home := _garage.pickup.position
		_garage._drive_away(_garage._way_out(0), 0)
		assert_float(_garage.pickup.position.x).is_equal_approx(home.x + Garage.OUT_OF_SIGHT, 0.01)
		assert_vector(-_garage.pickup.basis.z).is_equal_approx(Vector3.RIGHT, Vector3.ONE * 0.01)
		_run.depart_vehicle()
		await _frames(1)
		assert_bool(_garage.is_leaving(0)).is_true()
		_garage.finish_departures()
		_run.vehicle.away_ticks = int(Garage.RETURN_SECONDS[tier] * TickClock.TICKS_PER_SECOND)
		await _frames(1)
		assert_bool(_garage.is_arriving(0) and _garage.pickup.visible).is_true()
		assert_float(_garage.pickup.position.x).is_greater(home.x + 5.0)
		_garage.finish_departures()
		assert_vector(_garage.pickup.position).is_equal_approx(home, Vector3.ONE * 0.01)
		assert_vector(-_garage.pickup.basis.z).is_equal_approx(Vector3.FORWARD, Vector3.ONE * 0.01)
		_run.vehicle.away_ticks = 0
		await _frames(1)
		assert_bool(_garage.is_arriving(0)).is_false()


## Partenza e ritorno ci stanno nel viaggio di ogni veicolo.
func test_the_trip_is_long_enough_to_see_it_leave_and_come_back() -> void:
	for tier in Garage.SCENES.size():
		assert_float(Garage.DEPARTURE_SECONDS[tier] + Garage.RETURN_SECONDS[tier]) \
				.is_less_equal(Vehicle.trip_ticks_for(tier) / float(TickClock.TICKS_PER_SECOND))


## Il varco si vede e ci si allunga la mano, ma non si esce.
func test_the_player_cannot_walk_out_to_the_road() -> void:
	await _load(1)
	var gap := _city.your_shop.backroom.get_node("BackWall") as Node3D
	_player.global_transform = Transform3D(gap.global_basis, gap.to_global(Vector3(0, 0, 1.2)))
	(_player.get_node("Head") as Node3D).rotation.x = -0.45
	await _frames(2)
	Input.action_press("move_forward")
	await _frames(60)
	Input.action_release("move_forward")
	assert_float(gap.to_local(_player.global_position).z).is_between(0.0, 0.6)
	assert_object(_player.focused).is_not_null()


## I box si caricano sigillati (§3.6) con R, le bustine con F.
func test_the_bed_loads_sealed_boxes() -> void:
	await _load(1)
	for i in 2:
		_run.deposit_boxes.append(Box.new(CardSets.base_set(), i))
	await _frames(1)
	var bed := _garage.pickup.get_node("Bed")
	var main := _use("Bed", "LoadBox")
	assert_bool(main.enabled and not main.show_prompt).is_true()
	assert_str(_use("Bed", "LoadPack").prompt_note.call()).is_not_empty()
	main.interact(_player)
	_run.load_deposit_pack()
	await _frames(1)
	assert_bool(main.enabled).is_true()
	assert_str(String(Interactable.find_on(bed).name)).is_equal("Depart")
	main.interact(_player)
	await _frames(1)
	assert_str(_garage.status_text()).is_equal("11/40")
	_use("Cab", "Depart").interact(_player)
	await _frames(1)
	assert_str(_city.confirm.shown_text()).contains(tr("DEPART_CONFIRM_BOXES").split("%s")[0] % [0, 1, 2])
	_city.confirm.answer(true)
	await _frames(1)
	# Una bustina al 40% e due box al 45% di 40 €.
	assert_int(_run.money).is_equal(160 + 2 * 1800)
