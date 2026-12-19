extends GdUnitTestSuite
## Cosa insospettisce il Curioso (SPEC §4.4, §10.1): corri o vai accovacciato davanti a lui
## (+25%/s), sparisci dietro uno scaffale per più di 7 s (+9%/s); guardare le bustine senza
## rubare lo calma (−20%/s).

var _eye: CuriousEye


func before_test() -> void:
	_eye = CuriousEye.new()


func test_nothing_odd_nothing_changes() -> void:
	assert_float(_eye.update(0.1, true, false, false, false, false)).is_equal(0.0)


func test_running_or_crouching_in_sight() -> void:
	assert_float(_eye.update(0.1, true, true, false, false, false)).is_equal(25.0)
	assert_float(_eye.update(0.1, true, false, true, false, false)).is_equal(25.0)
	# Senza vederti non se ne accorge.
	assert_float(_eye.update(0.1, false, true, true, false, false)).is_equal(0.0)


func test_hiding_counts_only_after_seven_seconds() -> void:
	for i in 69:
		assert_float(_eye.update(0.1, false, false, false, true, false)).is_equal(0.0)
	assert_float(_eye.update(0.2, false, false, false, true, false)).is_equal(9.0)
	# Rivisto, si ricomincia a contare.
	_eye.update(0.1, true, false, false, false, false)
	assert_float(_eye.update(0.1, false, false, false, true, false)).is_equal(0.0)


func test_browsing_calms_him_down() -> void:
	assert_float(_eye.update(0.1, true, false, false, false, true)).is_equal(-20.0)
	# Accovacciato anche guardando le bustine: non è da cliente.
	assert_float(_eye.update(0.1, true, false, true, false, true)).is_equal(25.0)
