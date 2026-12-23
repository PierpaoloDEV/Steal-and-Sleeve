extends GdUnitTestSuite
## La macchina a stati del commesso (SPEC §4.2): grazia e flagrante nel cono diretto,
## sospetto in periferia, Sospettoso, Indaga, e come cala il sospetto.

const DIRECT := VisionCone.Zone.DIRECT
const PERIPHERY := VisionCone.Zone.PERIPHERY
const NONE := VisionCone.Zone.NONE
const STEP := 0.05

var _brain: ClerkBrain
var _events: Array[String] = []


func before_test() -> void:
	_brain = ClerkBrain.new()
	_events.clear()
	_brain.gasped.connect(func() -> void: _events.append("gasp"))
	_brain.became_suspicious.connect(func() -> void: _events.append("hm"))
	_brain.investigation_started.connect(func() -> void: _events.append("investigate"))
	_brain.warned.connect(func() -> void: _events.append("warn"))
	_brain.investigation_ended.connect(func(gave_up: bool) -> void:
		_events.append("gave_up" if gave_up else "done"))
	_brain.caught.connect(func() -> void: _events.append("caught"))
	_brain.calmed.connect(func() -> void: _events.append("calmed"))


## Fa passare `seconds` secondi a passi da 50 ms.
func _run(seconds: float, sight: VisionCone.Zone, stealing := false, inside := true, close := false) -> void:
	for i in roundi(seconds / STEP):
		_brain.update(STEP, sight, stealing, inside, Vector3(1, 0, 2), close)


func test_starts_calm_and_unsuspicious() -> void:
	assert_int(_brain.state).is_equal(ClerkBrain.State.CALM)
	assert_float(_brain.suspicion).is_equal(0.0)


func test_stealing_in_the_direct_cone_gasps_then_catches_after_the_grace() -> void:
	_run(0.3, DIRECT, true)
	assert_array(_events).contains_exactly(["gasp"])
	assert_bool(_brain.is_alarmed()).is_true()
	assert_int(_brain.state).is_not_equal(ClerkBrain.State.CAUGHT)
	_run(0.1, DIRECT, true)
	assert_array(_events).contains_exactly(["gasp", "caught"])
	assert_int(_brain.state).is_equal(ClerkBrain.State.CAUGHT)


func test_letting_go_within_the_grace_avoids_the_catch_but_raises_suspicion() -> void:
	_run(0.3, DIRECT, true)
	_run(1.0, DIRECT, false)
	assert_array(_events).not_contains(["caught"])
	assert_int(_brain.state).is_equal(ClerkBrain.State.CALM)
	# 0,3 s a 60%/s, poi 1 s a -5%/s sotto i suoi occhi.
	assert_float(_brain.suspicion).is_equal_approx(13.0, 0.5)


func test_after_letting_go_the_grace_starts_again() -> void:
	_run(0.3, DIRECT, true)
	_run(0.1, DIRECT, false)
	_run(0.3, DIRECT, true)
	assert_array(_events).not_contains(["caught"])
	assert_array(_events).contains_exactly(["gasp", "gasp"])


func test_the_catch_lasts_then_glares_and_suspicion_stays_at_forty() -> void:
	_run(0.4, DIRECT, true)
	assert_float(_brain.suspicion).is_equal(ClerkBrain.AFTER_CAUGHT)
	# Durante la scena non si prende un altro richiamo, anche continuando a rubare.
	_run(1.4, DIRECT, true)
	assert_array(_events).contains_exactly(["gasp", "caught"])
	_run(0.15, NONE)
	assert_int(_brain.state).is_equal(ClerkBrain.State.CALM)
	assert_array(_events).contains_exactly(["gasp", "caught", "calmed"])
	assert_float(_brain.glare).is_greater(1.8)


func test_after_a_catch_suspicion_falls_at_half_speed_for_twenty_seconds() -> void:
	_run(0.4, DIRECT, true)
	_run(1.5, NONE)
	var previous := _brain.suspicion
	_run(1.0, NONE)
	assert_float(previous - _brain.suspicion).is_equal_approx(5.0, 0.01)
	_run(19.0, NONE)
	_brain.suspicion = 30.0
	previous = _brain.suspicion
	_run(1.0, NONE)
	assert_float(previous - _brain.suspicion).is_equal_approx(10.0, 0.01)


func test_stealing_in_the_periphery_raises_suspicion_by_sixty_per_second() -> void:
	_run(0.5, PERIPHERY, true)
	assert_float(_brain.suspicion).is_equal_approx(30.0, 0.01)
	assert_array(_events).is_empty()


func test_above_half_suspicion_it_becomes_suspicious() -> void:
	_run(0.85, PERIPHERY, true)
	assert_int(_brain.state).is_equal(ClerkBrain.State.SUSPICIOUS)
	assert_array(_events).contains_exactly(["hm"])
	assert_vector(_brain.last_seen).is_equal(Vector3(1, 0, 2))


func test_suspicious_looks_at_least_two_seconds_then_calms_down() -> void:
	_run(0.85, PERIPHERY, true)
	_run(1.5, NONE)
	assert_int(_brain.state).is_equal(ClerkBrain.State.SUSPICIOUS)
	_run(0.6, NONE)
	assert_int(_brain.state).is_equal(ClerkBrain.State.CALM)


func test_full_suspicion_starts_an_investigation() -> void:
	_run(1.7, PERIPHERY, true)
	assert_int(_brain.state).is_equal(ClerkBrain.State.INVESTIGATING)
	assert_array(_events).contains_exactly(["hm", "investigate"])
	assert_float(_brain.suspicion).is_equal(ClerkBrain.MAX_SUSPICION)


func test_the_investigation_watches_for_six_seconds_once_close() -> void:
	_run(1.7, PERIPHERY, true)
	_run(2.0, PERIPHERY, false, true, false) # sta ancora arrivando
	assert_bool(_brain.is_watching()).is_false()
	_run(3.5, DIRECT, false, true, true)
	assert_bool(_brain.is_watching()).is_true()
	assert_array(_events).contains(["warn"])
	_run(2.6, DIRECT, false, true, true)
	assert_int(_brain.state).is_equal(ClerkBrain.State.CALM)
	assert_array(_events).contains(["done"])
	# Poi se ne va e il sospetto scende al 25% (e da lì cala piano, sotto i suoi occhi).
	assert_float(_brain.suspicion).is_equal_approx(ClerkBrain.AFTER_INVESTIGATION, 0.5)


func test_stealing_during_the_investigation_is_caught() -> void:
	_run(1.7, PERIPHERY, true)
	_run(1.0, DIRECT, false, true, true)
	_run(0.4, DIRECT, true, true, true)
	assert_int(_brain.state).is_equal(ClerkBrain.State.CAUGHT)


func test_leaving_the_shop_ends_the_investigation() -> void:
	_run(1.7, PERIPHERY, true)
	_run(0.05, NONE, false, false)
	assert_int(_brain.state).is_equal(ClerkBrain.State.CALM)
	assert_array(_events).contains(["gave_up"])
	assert_float(_brain.suspicion).is_equal(ClerkBrain.AFTER_INVESTIGATION)


func test_out_of_the_shop_nothing_is_seen() -> void:
	_run(1.0, DIRECT, true, false)
	assert_array(_events).is_empty()
	assert_float(_brain.suspicion).is_equal(0.0)


func test_suspicion_falls_faster_out_of_sight() -> void:
	_brain.suspicion = 40.0
	_run(1.0, NONE)
	assert_float(_brain.suspicion).is_equal_approx(30.0, 0.01)
	_run(1.0, PERIPHERY)
	assert_float(_brain.suspicion).is_equal_approx(25.0, 0.01)


func _nudged(seconds: float, sight: VisionCone.Zone, nudge: float, inside := true) -> void:
	for i in roundi(seconds / STEP):
		_brain.update(STEP, sight, false, inside, Vector3(1, 0, 2), false, nudge)


func test_the_character_can_push_suspicion_up() -> void:
	_nudged(1.0, PERIPHERY, 25.0)
	assert_float(_brain.suspicion).is_equal_approx(25.0, 0.01)
	_nudged(1.2, PERIPHERY, 25.0)
	assert_int(_brain.state).is_equal(ClerkBrain.State.SUSPICIOUS)


func test_a_negative_push_makes_it_fall_faster() -> void:
	_brain.suspicion = 40.0
	_nudged(1.0, DIRECT, -20.0)
	assert_float(_brain.suspicion).is_equal_approx(20.0, 0.01)


func test_no_push_from_outside_the_shop() -> void:
	_nudged(1.0, NONE, 25.0, false)
	assert_float(_brain.suspicion).is_equal(0.0)


func test_reset_calms_everything() -> void:
	_brain.investigate()
	_brain.reset()
	assert_int(_brain.state).is_equal(ClerkBrain.State.CALM)
	assert_float(_brain.suspicion).is_equal(0.0)
	assert_bool(_brain.is_alarmed()).is_false()


func test_silent_shoes_slow_the_rise_in_the_periphery() -> void:
	_brain.periphery_rise = Perks.SILENT_PERIPHERY
	_run(0.5, PERIPHERY, true)
	assert_float(_brain.suspicion).is_equal_approx(15.0, 0.01)


func test_silent_shoes_do_not_help_in_the_direct_cone() -> void:
	_brain.periphery_rise = Perks.SILENT_PERIPHERY
	_run(0.2, DIRECT, true)
	assert_float(_brain.suspicion).is_equal_approx(12.0, 0.01)


func test_angel_face_makes_suspicion_fall_faster() -> void:
	_brain.fall_rate = Perks.ANGEL_FALL
	_brain.suspicion = 40.0
	_run(1.0, NONE)
	assert_float(_brain.suspicion).is_equal_approx(20.0, 0.01)


## "Per un pelo" (§2.4): si molla durante la grazia. Uscire dalla vista rubando ancora non basta.
func test_letting_go_during_the_grace_is_getting_away() -> void:
	var escapes := [0]
	_brain.got_away.connect(func() -> void: escapes[0] += 1)
	_brain.update(0.1, VisionCone.Zone.DIRECT, true, true, Vector3.ZERO, false)
	_brain.update(0.1, VisionCone.Zone.NONE, true, true, Vector3.ZERO, false)
	_brain.update(0.1, VisionCone.Zone.NONE, false, true, Vector3.ZERO, false)
	assert_int(escapes[0]).is_equal(0)
	_brain.update(0.1, VisionCone.Zone.DIRECT, true, true, Vector3.ZERO, false)
	_brain.update(0.1, VisionCone.Zone.DIRECT, false, true, Vector3.ZERO, false)
	_brain.update(0.1, VisionCone.Zone.DIRECT, false, true, Vector3.ZERO, false)
	assert_int(escapes[0]).is_equal(1)
	_brain.update(1.0, VisionCone.Zone.DIRECT, true, true, Vector3.ZERO, false)
	_brain.update(2.0, VisionCone.Zone.DIRECT, false, true, Vector3.ZERO, false)
	assert_int(escapes[0]).is_equal(1)
