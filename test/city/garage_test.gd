extends GdUnitTestSuite
## Il garage dietro il retrobottega (SPEC §5.2): il pickup si carica dal mazzetto e dal
## Deposito, "[E] Parti a vendere" apre la conferma con riepilogo e valore stimato, confermato
## i soldi arrivano subito e il pickup sparisce per il viaggio.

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


func test_the_pickup_is_in_the_garage_behind_the_backroom() -> void:
	await _load()
	var home := _city.your_shop
	assert_bool(home.contains(_garage.global_position)).is_true()
	assert_bool(home.contains(home.workbench.global_position)).is_true()
	assert_bool(_garage.pickup.visible).is_true()
	assert_str(_garage.status_text()).is_equal("0/40")


func test_the_bed_loads_the_bundle_first_then_a_pack_from_the_deposit() -> void:
	await _load(2)
	var bundle := _use("Bed", "LoadBundle")
	var pack := _use("Bed", "LoadPack")
	assert_bool(bundle.enabled).is_false()
	assert_bool(pack.enabled).is_true()
	assert_object(Interactable.find_on(_garage.pickup.get_node("Bed"))).is_same(pack)
	_run.bundle.append(Card.new(CardSets.base_set(), 3))
	await _frames(1)
	assert_object(Interactable.find_on(_garage.pickup.get_node("Bed"))).is_same(bundle)
	bundle.interact(_player)
	await _frames(1)
	assert_int(_run.vehicle.cards.size()).is_equal(1)
	assert_object(Interactable.find_on(_garage.pickup.get_node("Bed"))).is_same(pack)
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
	assert_str(_garage.status_text()).is_equal(tr("VEHICLE_AWAY") % 30)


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


## I box si caricano sigillati (§3.6): con F finché ci sono bustine sfuse, poi con E.
func test_the_bed_loads_sealed_boxes() -> void:
	await _load(1)
	for i in 2:
		_run.deposit_boxes.append(Box.new(CardSets.base_set(), i))
	await _frames(1)
	var bed := _garage.pickup.get_node("Bed")
	var main := _use("Bed", "LoadBox")
	var too := _use("Bed", "LoadBoxToo")
	assert_bool(main.enabled).is_false()
	assert_bool(too.enabled).is_true()
	assert_str(_use("Bed", "LoadPack").prompt_note.call()).is_not_empty()
	too.interact(_player)
	_run.load_deposit_pack()
	await _frames(1)
	assert_bool(too.enabled).is_false()
	assert_object(Interactable.find_on(bed)).is_same(main)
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
