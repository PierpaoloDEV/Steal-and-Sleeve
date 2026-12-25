extends GdUnitTestSuite
## L'Aspiratore nel negozio (SPEC §3.8 A): cono, raggio e ritmo, rumore in periferia, flagrante e
## motore sotto i suoni delle telecamere. Chi sorveglia lo fa avanzare il test, passo per passo.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
const STEP := 1.0 / 60.0

var _runner: GdUnitSceneRunner
var _player: Player
var _shop: Shop
var _run: Run


func after_test() -> void:
	Input.action_release("vacuum")
	Game.run = null


func _open(level := 1, upgrades := {"vacuum": 1}) -> void:
	var root: Node3D = auto_free(Node3D.new())
	_shop = SHOP_SCENE.instantiate()
	root.add_child(_shop)
	_player = PLAYER_SCENE.instantiate()
	root.add_child(_player)
	_runner = scene_runner(root)
	_run = Run.new()
	for id: String in upgrades:
		_run.upgrades[id] = upgrades[id]
	Game.start(_run)
	_shop.setup(_run, _run.add_shop(ShopData.for_level(level)))
	_shop.set_physics_process(false)
	_player.set_physics_process(false)
	for watcher: Node in _shop.staff() + _shop.cameras:
		watcher.set_physics_process(false)
	await _frames(3)


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


## Davanti allo scaffale della bustina `spot`, a `distance` metri, con lo sguardo su di lei.
func _face_pack(spot: int, distance := 1.0) -> void:
	var pack := _shop.pack_body(spot).global_transform * Vector3(0, 0.11, 0)
	var out := _shop.pack_body(spot).global_basis.z
	_player.global_position = Vector3(pack.x, _shop.ground_at(pack), pack.z) + out * distance
	_player.face(pack)
	await _frames(2)


## Tiene il tasto per `seconds` di gioco.
func _suck(seconds: float) -> void:
	Input.action_press("vacuum")
	for i in roundi(seconds / STEP):
		_player.vacuum.update(STEP, _player)


func test_it_sucks_one_pack_after_another_at_a_steady_pace() -> void:
	await _open()
	await _face_pack(2)
	_suck(0.45)
	assert_int(_run.pockets.size()).is_equal(0)
	_suck(0.1)
	assert_int(_run.pockets.size()).is_equal(1)
	_suck(1.0)
	assert_int(_run.pockets.size()).is_equal(3)
	Input.action_release("vacuum")
	_player.vacuum.update(STEP, _player)
	assert_bool(_player.vacuum.is_on()).is_false()
	assert_int(_shop.visible_packs()).is_equal(37)
	assert_int(_run.shops[0].stock()).is_equal(37)


func test_only_packs_in_the_cone_and_in_range() -> void:
	await _open(1, {"vacuum": 1, "vacuum_power": 3, "vacuum_bag": 4})
	await _face_pack(2)
	var eyes := _player.eyes()
	var look := _player.look_direction()
	var before := _run.shops[0].filled_spots()
	_suck(4.0)
	var taken := 0
	for spot in before:
		if _run.shops[0].has_pack(spot):
			continue
		taken += 1
		var to := _shop.pack_body(spot).global_transform * Vector3(0, 0.11, 0) - eyes
		assert_float(to.length()).is_less_equal(1.5)
		assert_float(rad_to_deg(to.angle_to(look))).is_less_equal(30.01)
	assert_int(taken).is_between(1, 8)
	# Più lontano di 1,5 m non arriva; col raggio potenziato sì.
	await _face_pack(12, 2.2)
	var stock := _run.shops[0].stock()
	_suck(1.0)
	assert_int(_run.shops[0].stock()).is_equal(stock)
	_run.upgrades["vacuum_range"] = 1
	_suck(1.0)
	assert_int(_run.shops[0].stock()).is_less(stock)


func test_shelves_stop_the_air() -> void:
	await _open(4, {"vacuum": 1, "vacuum_range": 4, "vacuum_power": 3, "vacuum_bag": 4})
	# Dietro una fila di isole: dall'altra faccia dello scaffale le bustine non si prendono.
	for spot in range(0, _shop.data.packs, ShopData.PACKS_PER_SHELF):
		var body := _shop.pack_body(spot)
		if body.global_basis.z.z > -0.5:
			continue
		var middle := body.global_position - body.global_basis.z * 1.2
		_player.global_position = Vector3(middle.x, 0, middle.z)
		_player.face(body.global_position)
		await _frames(2)
		var target := body.global_transform * Vector3(0, 0.11, Shop.SUCK_CLEAR)
		assert_bool(_shop._is_clear(_player.eyes(), target, _player)).is_false()
		return
	fail("Nel negozio di livello 4 non ci sono isole")


func test_packs_fly_to_the_mouth_without_turning() -> void:
	await _open()
	await _face_pack(2)
	_suck(0.55)
	Input.action_release("vacuum")
	var ghost := _shop.get_node("SuckedPack") as MeshInstance3D
	var basis := ghost.global_basis.orthonormalized()
	var far := ghost.global_position.distance_to(_player.vacuum.mouth())
	await _runner.simulate_frames(8)
	if is_instance_valid(ghost):
		assert_bool(ghost.global_basis.orthonormalized().is_equal_approx(basis)).is_true()
		assert_float(ghost.global_position.distance_to(_player.vacuum.mouth())).is_less(far)
	await get_tree().create_timer(0.6).timeout
	assert_object(_shop.get_node_or_null("SuckedPack")).is_null()


func test_a_full_bag_stops_the_packs_but_not_the_engine() -> void:
	await _open(1, {"vacuum": 1, "vacuum_power": 3})
	for spot in range(26, 40):
		_run.vacuum_pack(0, spot)
	await _face_pack(2)
	_suck(1.0)
	assert_int(_run.pockets.size()).is_equal(14)
	assert_bool(_player.vacuum.is_on()).is_true()
	assert_bool(_player.is_stealing()).is_true()


func test_it_runs_only_inside_a_shop_and_only_if_you_have_it() -> void:
	await _open()
	_player.global_position = Vector3(0, 0, 20)
	_suck(0.1)
	assert_bool(_player.vacuum.is_on()).is_false()
	await _face_pack(2)
	_run.upgrades.clear()
	_suck(0.1)
	assert_bool(_player.vacuum.is_on()).is_false()


func test_the_wide_nozzle_sucks_boxes_from_an_open_cabinet() -> void:
	await _open(2, {"vacuum": 1, "vacuum_wide": 1})
	_run.shops[0].cabinet_open = true
	await _runner.simulate_frames(2)
	var box := _shop.boxes.box_center(0)
	_player.global_position = Vector3(box.origin.x, 0, box.origin.z) + box.basis.z
	_player.face(box.origin)
	await _frames(2)
	_suck(4.0)
	assert_int(_run.bag_boxes.size()).is_equal(1)
	assert_bool(_shop.boxes.box_body(0).visible).is_false()


# --- rumore e flagrante -------------------------------------------------------------------

## Quanto è salito il sospetto del commesso in mezzo secondo con te in periferia.
func _periphery_rise(clerk: Clerk) -> float:
	clerk.brain.reset()
	for i in 6:
		# Fermo a guardare dritto: tu stai di lato, nell'anello di periferia.
		clerk.head_yaw = clerk._post_yaw
		clerk._target_yaw = clerk._post_yaw
		clerk.look_down = 0.0
		clerk._physics_process(STEP)
	return clerk.brain.suspicion


func test_suspicion_in_the_periphery_rises_three_times_faster() -> void:
	await _open()
	var clerk := _shop.clerks[0]
	var side := Basis(Vector3.UP, clerk._post_yaw + deg_to_rad(-50.0)) * Vector3.FORWARD
	_player.global_position = clerk.global_position + side * 3.0
	await _frames(2)
	_player.picking = true
	var by_hand := _periphery_rise(clerk)
	_player.picking = false
	assert_float(by_hand).is_greater(0.0)
	Input.action_press("vacuum")
	for expected: Array in [[0, 3.0], [1, 2.0], [2, 1.5]]:
		_run.upgrades["vacuum_silencer"] = expected[0]
		_player.vacuum.update(STEP, _player)
		assert_float(_periphery_rise(clerk)).is_equal_approx(by_hand * expected[1], 0.01)


func test_being_seen_costs_a_strike_and_the_packs_stay_yours() -> void:
	await _open()
	await _face_pack(2)
	_suck(1.1)
	assert_int(_run.pockets.size()).is_equal(2)
	# Miri una bustina che è ancora lì: non è quella che ti scappa di mano.
	for spot in ShopData.PACKS_PER_SHELF:
		if _run.shops[0].has_pack(spot):
			_player.face(_shop.pack_body(spot).global_transform * Vector3(0, 0.11, 0))
			break
	_player._update_focus()
	assert_object(_player.focused).is_not_null()
	var clerk := _shop.clerks[0]
	clerk.brain.catch_now()
	assert_int(_run.shops[0].strikes).is_equal(1)
	assert_int(_run.pockets.size()).is_equal(2)
	assert_int(_run.shops[0].stock()).is_equal(38)
	# Niente torna sullo scaffale: in mano non avevi niente.
	assert_object(_shop.get_node_or_null("FlyingPack")).is_null()
	# Il motore si spegne, e col tasto ancora giù non riparte.
	_suck(1.0)
	assert_bool(_player.vacuum.is_on()).is_false()
	Input.action_release("vacuum")
	_player.vacuum.update(STEP, _player)
	_suck(0.6)
	assert_int(_run.pockets.size()).is_equal(3)


func test_a_camera_records_you_while_you_suck() -> void:
	await _open(4)
	_player.global_position = Vector3(0, 0, 0)
	assert_bool(_shop.sees_theft(_player)).is_false()
	_suck(STEP)
	assert_bool(_shop.sees_theft(_player)).is_true()
	assert_bool(_shop.is_onto_you()).is_false()
	_shop.cameras[0].eye.update(STEP, true)
	assert_bool(_shop.is_onto_you()).is_true()


# --- il motore ----------------------------------------------------------------------------

func _peak(sound: AudioStreamWAV) -> float:
	var peak := 0
	for i in range(0, sound.data.size(), 2):
		peak = maxi(peak, absi(sound.data.decode_s16(i)))
	return peak / 32768.0


## Quanto arriva di un suono 3D a `distance` metri (`AudioStreamPlayer3D`, distanza inversa).
func _heard(speaker: AudioStreamPlayer3D, distance: float) -> float:
	return _peak(speaker.stream) * db_to_linear(speaker.volume_db) \
			* minf(1.0, speaker.unit_size / distance) * (1.0 - distance / speaker.max_distance)


func test_the_engine_stays_under_the_cameras() -> void:
	await _open(4)
	var camera := _shop.cameras[0]
	var engine := _peak(SoundBook.stream(&"vacuum")) * db_to_linear(Vacuum.motor_db(Balance.shared().vacuum_noises[0]))
	# Il più lontano possibile dalla telecamera che ti riprende.
	var beep := _heard(camera.get_node("Beep"), CameraEye.CONE_RANGE)
	var alarm := _heard(camera.get_node("Alarm"), CameraEye.CONE_RANGE)
	assert_float(engine).is_less(beep)
	assert_float(engine * db_to_linear(Vacuum.DUCK_DB)).is_less(minf(beep, alarm) * 0.7)
	assert_float(Vacuum.motor_db(1.5)).is_less(Vacuum.motor_db(3.0))


func test_the_engine_ducks_when_someone_is_onto_you() -> void:
	await _open(4)
	_player.global_position = Vector3(0, 0, 0)
	_suck(STEP)
	await _runner.simulate_frames(40)
	var motor := _player.vacuum.get_node("Motor") as AudioStreamPlayer
	assert_bool(motor.playing).is_true()
	var normal := motor.volume_db
	assert_float(normal).is_equal_approx(Vacuum.motor_db(3.0), 0.1)
	_shop.cameras[0].eye.update(STEP, true)
	await _runner.simulate_frames(15)
	assert_float(motor.volume_db).is_equal_approx(normal + Vacuum.DUCK_DB, 0.1)


# --- l'HUD --------------------------------------------------------------------------------

func test_the_hud_shows_the_bag_beside_the_pockets() -> void:
	await _open()
	var locale := TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	var hud := _player.get_node("Hud/PocketsHud") as PocketsHud
	for spot in 6:
		_run.vacuum_pack(0, spot)
	await _runner.simulate_frames(2)
	assert_int(hud.shown_filled()).is_equal(4)
	assert_str(hud.cart_text()).is_equal("Sacco: 2/10")
	assert_bool(hud.shows_full()).is_false()
	for spot in range(6, 14):
		_run.vacuum_pack(0, spot)
	await _runner.simulate_frames(2)
	assert_bool(hud.shows_full()).is_true()
	TranslationServer.set_locale(locale)


## Aspirare non rimette in pari tutto il negozio a ogni bustina; se però un ladro della Banda ne
## prende una nello stesso momento (§3.8 C), il negozio se ne accorge.
func test_a_thief_taking_a_pack_while_you_suck_is_still_noticed() -> void:
	await _open()
	await _face_pack(2)
	# Il negozio si accorge di chi entra nel suo `_process`.
	await get_tree().process_frame
	await get_tree().process_frame
	_suck(0.55)
	assert_int(_run.pockets.size()).is_equal(1)
	assert_array(_shop._shown_state).is_equal(_shop._run_state())
	var far := _run.shops[0].filled_spots()[-1]
	_run.shops[0].take(far)
	_suck(0.5)
	assert_int(_run.pockets.size()).is_equal(2)
	assert_array(_shop._shown_state).is_not_equal(_shop._run_state())
	await get_tree().process_frame
	await get_tree().process_frame
	assert_bool(_shop.pack_body(far).visible).is_false()
	assert_int(_shop.visible_packs()).is_equal(_run.shops[0].stock())


func test_with_press_once_a_tap_turns_it_on_and_another_off() -> void:
	var old_path: String = Settings.path
	Settings.path = "user://test_settings/vacuum.cfg"
	Settings.set_value("once_vacuum", true)
	await _open()
	await _face_pack(12)
	var on := []
	for held: bool in [true, false, true, false]:
		if held:
			Input.action_press("vacuum")
		else:
			Input.action_release("vacuum")
		# Il gioco vede la pressione dal passo dopo.
		await _frames(1)
		_player.vacuum.update(STEP, _player)
		on.append(_player.vacuum.is_on())
	Settings.set_value("once_vacuum", false)
	Settings.path = old_path
	assert_array(on).is_equal([true, true, false, false])
