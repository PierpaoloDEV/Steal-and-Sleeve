extends GdUnitTestSuite
## Lo scatto dura poco, si ricarica, e da svuotato aspetta un po' prima di ripartire.


func _run(stamina: SprintStamina, seconds: float, wants: bool) -> bool:
	var sprinting := false
	for i in int(round(seconds * 60.0)):
		sprinting = stamina.update(1.0 / 60.0, wants)
	return sprinting


func test_sprint_lasts_its_duration() -> void:
	var stamina := SprintStamina.new()
	assert_bool(_run(stamina, stamina.duration - 0.1, true)).is_true()
	assert_bool(_run(stamina, 0.3, true)).is_false()
	assert_bool(stamina.can_sprint()).is_false()


func test_recharges_when_released() -> void:
	var stamina := SprintStamina.new()
	_run(stamina, 1.0, true)
	_run(stamina, stamina.recharge_time, false)
	assert_float(stamina.fraction).is_equal(1.0)


func test_exhausted_waits_before_sprinting_again() -> void:
	var stamina := SprintStamina.new()
	_run(stamina, stamina.duration + 0.1, true)
	assert_bool(stamina.update(0.1, true)).is_false()
	assert_bool(stamina.can_sprint()).is_false()
	_run(stamina, stamina.recharge_time * stamina.resume_fraction + 0.05, false)
	assert_bool(stamina.can_sprint()).is_true()
	assert_bool(stamina.update(1.0 / 60.0, true)).is_true()
