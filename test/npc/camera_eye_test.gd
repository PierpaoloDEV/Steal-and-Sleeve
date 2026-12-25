extends GdUnitTestSuite
## Il ritmo e l'avviso della telecamera (SPEC §4.4), senza scene.

const STEP := 0.05


func test_it_sweeps_right_holds_sweeps_left_and_holds() -> void:
	assert_float(CameraEye.angle_at(0.0)).is_equal_approx(-30.0, 0.01)
	assert_float(CameraEye.angle_at(2.0)).is_equal_approx(0.0, 0.01)
	assert_float(CameraEye.angle_at(4.0)).is_equal_approx(30.0, 0.01)
	assert_float(CameraEye.angle_at(5.4)).is_equal_approx(30.0, 0.01)
	assert_float(CameraEye.angle_at(7.5)).is_equal_approx(0.0, 0.01)
	assert_float(CameraEye.angle_at(9.6)).is_equal_approx(-30.0, 0.01)
	# Lo stesso ritmo, giro dopo giro.
	assert_float(CameraEye.angle_at(2.0 + 5 * CameraEye.PERIOD)).is_equal_approx(0.0, 0.01)
	assert_float(CameraEye.PERIOD).is_equal_approx(11.0, 0.001)


func test_stopping_in_time_does_nothing() -> void:
	var eye := CameraEye.new()
	var heard: Array[String] = []
	eye.warned.connect(func() -> void: heard.append("avviso"))
	eye.relented.connect(func() -> void: heard.append("ok"))
	eye.tripped.connect(func() -> void: heard.append("allarme"))
	for i in 14:
		eye.update(STEP, true)
	assert_bool(eye.is_warning()).is_true()
	eye.update(STEP, false)
	# Ricominciare riparte da zero: i secondi non si sommano.
	for i in 14:
		eye.update(STEP, true)
	assert_array(heard).is_equal(["avviso", "ok", "avviso"])


func test_going_on_for_long_trips_the_alarm() -> void:
	var eye := CameraEye.new()
	var trips := [0]
	eye.tripped.connect(func() -> void: trips[0] += 1)
	for i in 15:
		eye.update(STEP, true)
	assert_int(trips[0]).is_equal(0)
	eye.update(STEP, true)
	assert_int(trips[0]).is_equal(1)
