extends GdUnitTestSuite
## La Granata risucchiatutto nel negozio (SPEC §3.8 B): la mira, il vortice dopo 1,5 s, chi la sente,
## la sirena da cui si scappa e il negozio che chiude. Il tempo lo fa scorrere il test.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
const STEP := 1.0 / 60.0

var _player: Player
var _shop: Shop
var _hud: GrenadeHud
var _runner: GdUnitSceneRunner
var _facts: Array = []
var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_facts = []
	EventBus.vortex_opened.connect(_on_vortex)
	EventBus.siren_started.connect(_on_siren)
	EventBus.siren_ended.connect(_on_siren_end)
	EventBus.closed_by_grenade.connect(_on_closed)


func after_test() -> void:
	EventBus.vortex_opened.disconnect(_on_vortex)
	EventBus.siren_started.disconnect(_on_siren)
	EventBus.siren_ended.disconnect(_on_siren_end)
	EventBus.closed_by_grenade.disconnect(_on_closed)
	for action in ["grenade", "put_away"]:
		Input.action_release(action)
	TranslationServer.set_locale(_previous_locale)
	Game.run = null


func _on_vortex(_index: int, packs: int, boxes: int) -> void:
	_facts.append(["vortice", packs, boxes])


func _on_siren(_index: int) -> void:
	_facts.append(["sirena"])


func _on_siren_end(_index: int, escaped: bool) -> void:
	_facts.append(["fine sirena", escaped])


func _on_closed(index: int) -> void:
	_facts.append(["chiuso", index])


func _open(level: int, owned := {}) -> void:
	var root: Node3D = auto_free(Node3D.new())
	var street := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(60, 0.2, 80)
	shape.shape = box
	shape.position.y = -0.1
	street.add_child(shape)
	root.add_child(street)
	_shop = SHOP_SCENE.instantiate()
	root.add_child(_shop)
	_player = PLAYER_SCENE.instantiate()
	var data := ShopData.for_level(level)
	_player.position = Vector3(0, 0, data.size.y / 2.0 + 4.0)
	root.add_child(_player)
	_runner = scene_runner(root)
	var run := Run.new()
	run.upgrades = {"grenade": 1}
	run.upgrades.merge(owned, true)
	Game.start(run)
	_shop.setup(run, run.add_shop(data))
	_shop.set_physics_process(false)
	_shop.grenade.set_physics_process(false)
	_player.set_physics_process(false)
	for watcher: Node in _shop.staff() + _shop.cameras:
		watcher.set_physics_process(false)
	_hud = _player.get_node("Hud/GrenadeHud")
	await _frames(3)


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


## Il giocatore in `at` (nello spazio del negozio), guardando un po' in basso verso `toward`.
func _stand(at: Vector3, toward: Vector3) -> void:
	_player.global_position = _shop.to_global(at)
	_player.face(_shop.to_global(toward))
	await _frames(2)


func _middle() -> void:
	await _stand(Vector3(0, 0, _shop.data.size.y / 2.0 - 2.0), Vector3(0, 0.5, 0))


func _pass(seconds: float, who: Array = [], until := Callable()) -> bool:
	for i in roundi(seconds / STEP):
		_shop.grenade._physics_process(STEP)
		for one: Node in who:
			one._physics_process(STEP)
		if until.is_valid() and until.call():
			return true
	return false


func _throw() -> bool:
	_player.grenade_aim.aim()
	return _player.grenade_aim.release()


func _blind_everyone() -> void:
	for clerk in _shop.staff():
		clerk.cone.direct_range = 0.0


# --- La mira ---

func test_holding_the_key_aims_and_releasing_throws() -> void:
	await _open(1)
	await _middle()
	_blind_everyone()
	_player.set_physics_process(true)
	Input.action_press("grenade")
	await _frames(3)
	assert_bool(_player.grenade_aim.aiming).is_true()
	assert_bool(_player.grenade_aim.visible).is_true()
	assert_bool(_shop.contains(_player.grenade_aim.landing)).is_true()
	assert_float(_player.grenade_aim.landing.y).is_equal_approx(0.0, 0.01)
	Input.action_release("grenade")
	await _frames(3)
	assert_bool(_player.grenade_aim.aiming).is_false()
	assert_bool(_shop.grenade.is_busy()).is_true()
	assert_int(Game.run.grenades_left()).is_equal(0)


func test_you_can_change_your_mind() -> void:
	await _open(1)
	await _middle()
	_player.set_physics_process(true)
	Input.action_press("grenade")
	await _frames(3)
	Input.action_press("put_away")
	await _frames(3)
	assert_bool(_player.grenade_aim.aiming).is_false()
	Input.action_release("grenade")
	await _frames(3)
	assert_bool(_shop.grenade.is_busy()).is_false()
	_player.grenade_aim.aim()
	_player.lock()
	assert_bool(_player.grenade_aim.aiming).is_false()
	assert_int(Game.run.grenades_left()).is_equal(1)


func test_the_wall_stops_the_grenade_inside() -> void:
	await _open(1)
	await _stand(Vector3(0, 0, 0), Vector3(-10, 1.6, 0))
	_player.grenade_aim.aim()
	assert_bool(_shop.contains(_player.grenade_aim.landing)).is_true()


func test_while_aiming_you_read_the_packs_and_the_ears() -> void:
	await _open(3, {"grenade_silent": 0})
	await _middle()
	_player.grenade_aim.aim()
	_hud.refresh()
	var staff := _shop.staff().size()
	var haul := Game.run.grenade_haul(_shop.index).total()
	assert_str(_hud.shown_text()).contains("Bustine: %d" % haul)
	assert_str(_hud.shown_text()).contains("Ti sentiranno: %d su %d" % [staff, staff])
	# Quello che si legge mirando è quello che si prende.
	assert_bool(_player.grenade_aim.release()).is_true()
	_pass(1.6)
	assert_array(_facts[0]).is_equal(["vortice", haul, 0])
	Game.run.upgrades["grenade_silent"] = 4
	Game.run.upgrades["grenade_charges"] = 1
	Game.run.shops[_shop.index].grenaded = false
	_shop.grenade.end_siren(true)
	_shop.grenade.vortex.time = Vortex.SECONDS
	_shop.grenade._process(STEP)
	_player.grenade_aim.aim()
	_hud.refresh()
	assert_str(_hud.shown_text()).contains("Non ti sentirà nessuno")


func test_the_note_says_why_you_cannot_throw() -> void:
	await _open(1)
	_player.grenade_aim.aim()
	_hud.refresh()
	assert_str(_hud.shown_text()).contains("Lanciala dentro un negozio")
	await _middle()
	Game.run.grenades_used_today = 1
	_player.grenade_aim.aim()
	_hud.refresh()
	assert_str(_hud.shown_text()).contains("Granate finite")
	assert_bool(_player.grenade_aim.release()).is_false()
	Game.run.upgrades["grenade_charges"] = 1
	Game.run.shops[_shop.index].grenaded = true
	_player.grenade_aim.aim()
	_hud.refresh()
	assert_str(_hud.shown_text()).contains("Qui l'hai già lanciata oggi")


# --- Il vortice ---

func test_the_vortex_opens_after_a_second_and_a_half_and_lasts_three() -> void:
	await _open(1, {"grenade_silent": 4})
	_blind_everyone()
	await _middle()
	var before := _shop.visible_packs()
	var haul := Game.run.grenade_haul(_shop.index).packs
	assert_bool(_throw()).is_true()
	_pass(1.4)
	assert_object(_shop.grenade.vortex).is_null()
	assert_int(_shop.visible_packs()).is_equal(before)
	_pass(0.15)
	var vortex := _shop.grenade.vortex
	assert_object(vortex).is_not_null()
	assert_int(_shop.visible_packs()).is_equal(before - haul)
	assert_int(Game.run.deposit.size()).is_equal(haul)
	assert_int(vortex.count()).is_greater_equal(haul)
	vortex.time = 2.9
	_shop.grenade._process(0.0)
	assert_object(_shop.grenade.vortex).is_not_null()
	vortex.time = 3.0
	_shop.grenade._process(0.0)
	assert_object(_shop.grenade.vortex).is_null()
	# Nessuno l'ha sentita: niente sirena, a bocca aperta davanti agli scaffali vuoti.
	assert_array(_facts).is_equal([["vortice", haul, 0]])
	assert_str(_shop.clerks[0].bubble_text()).is_equal(Clerk.HUH)
	assert_bool(_shop.clerks[0].is_distracted_by_noise()).is_true()


func test_the_look_of_the_vortex_follows_its_radius() -> void:
	var kinds := [Vortex.Kind.TORNADO, Vortex.Kind.TORNADO, Vortex.Kind.DRAIN, Vortex.Kind.DRAIN,
			Vortex.Kind.BLACK_HOLE]
	for level in kinds.size():
		assert_int(Vortex.kind_for(Balance.shared().grenade_radii[level])).is_equal(kinds[level])


func test_everything_is_swallowed_before_the_vortex_closes() -> void:
	for radius: float in [3.0, 12.0, 18.0]:
		var vortex: Vortex = auto_free(Vortex.new())
		add_child(vortex)
		vortex.set_process(false)
		vortex.open(radius)
		var from: Array[Transform3D] = []
		for i in 30:
			from.append(Transform3D(Basis.IDENTITY, Vector3(i * radius / 30.0, 1.0, 0)))
		vortex.swallow(BoxMesh.new(), null, from)
		for i in 30:
			vortex.time = 0.0
			assert_vector(vortex._pull(i).origin).is_equal(from[i].origin)
			vortex.time = Vortex.SECONDS
			assert_float(vortex._pull(i).basis.x.length()) \
					.override_failure_message("raggio %s, bustina %d" % [radius, i]).is_less(0.05)


func test_the_guard_loses_his_hat_until_morning() -> void:
	await _open(3, {"grenade_radius": 4, "grenade_silent": 4})
	_blind_everyone()
	await _middle()
	_throw()
	_pass(1.6)
	var guard := _shop.guards[0]
	assert_object(guard.lose_hat()).is_null()
	guard.new_round(guard.tour.stops)
	assert_object(auto_free(guard.lose_hat())).is_not_null()


# --- La sirena ---

func test_only_who_is_near_enough_hears_it() -> void:
	await _open(3)
	var clerk := _shop.clerks[0]
	for level in 5:
		Game.run.upgrades["grenade_silent"] = level
		var limit: float = [INF, 12.0, 8.0, 4.0, 0.0][level]
		for distance: float in [1.0, 3.9, 4.1, 7.9, 8.1, 11.9, 12.1]:
			var center := clerk.global_position + Vector3(distance, 0, 0)
			assert_bool(_shop.grenade.hearers(center).has(clerk)) \
					.override_failure_message("livello %d a %s m" % [level, distance]).is_equal(distance < limit)


func test_escaping_the_siren_keeps_the_shop_open() -> void:
	await _open(1)
	await _middle()
	_throw()
	_pass(1.6)
	assert_array(_facts[1]).is_equal(["sirena"])
	assert_bool(_shop.grenade.siren_on()).is_true()
	_pass(3.0)
	assert_float(_shop.grenade.shutter.closed()).is_greater(0.2)
	_hud.refresh()
	assert_str(_hud.shown_text()).contains("Scappa! La saracinesca chiude tra 4 s")
	_player.global_position = _shop.sidewalk()
	_pass(0.1)
	assert_array(_facts[2]).is_equal(["fine sirena", true])
	assert_int(_facts.size()).is_equal(3)
	assert_bool(Game.run.is_banned(_shop.index)).is_false()
	assert_bool(_shop.is_door_closed()).is_false()
	assert_bool(_shop.clerks[0].chasing).is_false()
	await get_tree().create_timer(Shutter.RAISE_SECONDS + 0.3).timeout
	assert_float(_shop.grenade.shutter.closed()).is_equal(0.0)


func test_who_hears_freezes_for_a_second_and_then_chases() -> void:
	await _open(1)
	await _middle()
	var clerk := _shop.clerks[0]
	_throw()
	_pass(1.52)
	var at := clerk.global_position
	assert_bool(clerk.is_stunned()).is_true()
	_pass(0.9, [clerk])
	assert_vector(clerk.global_position).is_equal(at)
	_pass(0.3, [clerk])
	assert_bool(clerk.is_stunned()).is_false()
	assert_vector(clerk.global_position).is_not_equal(at)


func test_being_caught_closes_the_shop_for_the_grenade() -> void:
	await _open(1)
	await _middle()
	Game.run.steal_pack(_shop.index, 0)
	_throw()
	_pass(1.6)
	var clerk := _shop.clerks[0]
	assert_bool(_pass(5.0, [clerk], func() -> bool: return Game.run.is_banned(_shop.index))).is_true()
	assert_array(_facts.slice(2)).is_equal([["fine sirena", false], ["chiuso", _shop.index]])
	assert_int(Game.run.shops[_shop.index].strikes).is_equal(0)
	assert_int(Game.run.pockets.size()).is_equal(1)
	assert_object(_shop.ejection).is_not_null()
	assert_bool(_shop.ejection.escorted).is_false()


func test_the_shutter_closing_on_you_closes_the_shop() -> void:
	await _open(1)
	await _middle()
	_throw()
	# Chi insegue sta fermo: conta solo la saracinesca.
	_pass(1.5 + 6.9)
	assert_bool(Game.run.is_banned(_shop.index)).is_false()
	_pass(0.2)
	assert_bool(Game.run.is_banned(_shop.index)).is_true()
	assert_array(_facts[-1]).is_equal(["chiuso", _shop.index])
	await get_tree().create_timer(3.5).timeout
	# Fuori, con porta e saracinesca chiuse; la mattina dopo si riapre.
	assert_bool(_shop.contains(_player.global_position)).is_false()
	assert_bool(_shop.is_door_closed()).is_true()
	assert_float(_shop.grenade.shutter.closed()).is_equal(1.0)
	Game.run.begin_day()
	await _runner.simulate_frames(3)
	await get_tree().create_timer(Shutter.RAISE_SECONDS + 0.3).timeout
	assert_float(_shop.grenade.shutter.closed()).is_equal(0.0)


func test_who_sees_you_throw_notices_even_the_silent_one() -> void:
	await _open(1, {"grenade_silent": 4})
	await _middle()
	var clerk := _shop.clerks[0]
	clerk.look_down = 0.0
	var toward := _player.global_position - clerk.global_position
	clerk.head_yaw = Clerk._yaw_of(toward)
	clerk.body_yaw = clerk.head_yaw
	clerk._animate(0.0)
	assert_bool(clerk.sees(_player)).is_true()
	_throw()
	_pass(1.6)
	assert_bool(_shop.grenade.is_chasing(clerk)).is_true()


func test_out_before_it_opens_there_is_no_siren() -> void:
	await _open(1)
	await _middle()
	_throw()
	_player.global_position = _shop.sidewalk()
	_pass(1.6)
	assert_int(_facts.size()).is_equal(1)
	assert_bool(_shop.grenade.siren_on()).is_false()


func test_with_press_once_a_tap_aims_and_another_throws() -> void:
	var old_path: String = Settings.path
	Settings.path = "user://test_settings/grenade.cfg"
	Settings.set_value("once_grenade", true)
	await _open(1)
	await _middle()
	_player.set_physics_process(true)
	Input.action_press("grenade")
	await _frames(3)
	Input.action_release("grenade")
	await _frames(3)
	var aiming := _player.grenade_aim.aiming
	Input.action_press("grenade")
	await _frames(3)
	Settings.set_value("once_grenade", false)
	Settings.path = old_path
	assert_bool(aiming).is_true()
	assert_bool(_shop.grenade.is_busy()).is_true()


func test_the_ticking_rises_until_it_goes_off() -> void:
	await _open(1)
	await _middle()
	var here := _shop.to_global(Vector3(0, 0.5, 0))
	assert_bool(_shop.grenade.throw_along(PackedVector3Array([here, here]), 0.1, _player)).is_true()
	var tick := _shop.grenade.get_node("Sounds/Tick") as AudioStreamPlayer3D
	_pass(STEP * 2.0)
	assert_float(tick.pitch_scale).is_less(1.05)
	_pass(ShopGrenade.FUSE_SECONDS - STEP * 6.0)
	assert_float(tick.pitch_scale).is_greater(1.4)
