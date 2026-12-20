extends GdUnitTestSuite
## Cosa danno al giocatore i potenziamenti comprati (SPEC §9.1, §9.3): ogni effetto è un numero
## letto dal livello del Run.

var _run: Run


func before_test() -> void:
	_run = Run.new()


func _with(id: String, level: int) -> void:
	_run.upgrades[id] = level


func test_without_upgrades_everything_is_as_at_the_start() -> void:
	assert_float(Perks.steal_seconds(_run)).is_equal_approx(0.8, 1e-6)
	assert_int(Perks.pocket_slots(_run)).is_equal(4)
	assert_float(Perks.speed_factor(_run)).is_equal(1.0)
	assert_float(Perks.magnet_range(_run)).is_equal(0.0)
	assert_float(Perks.periphery_rise(_run)).is_equal(1.0)
	assert_float(Perks.suspicion_fall(_run)).is_equal(1.0)
	assert_float(Perks.counter_discount(_run)).is_equal(0.0)
	assert_int(Perks.hands(_run)).is_equal(1)
	assert_int(Perks.hidden_boxes(_run)).is_equal(0)
	assert_float(Perks.receipt_chance(_run)).is_equal(0.0)


func test_quick_hands_take_off_fifteen_percent_a_level() -> void:
	# 0,68 · 0,58 · 0,49 · 0,42 · 0,35 s, come nel tablet (§9.0).
	var expected := [0.68, 0.578, 0.4913, 0.4176, 0.355]
	for level in expected.size():
		_with("quick_hands", level + 1)
		assert_float(Perks.steal_seconds(_run)).is_equal_approx(expected[level], 0.001)


func test_each_jacket_level_adds_two_pockets_up_to_twenty() -> void:
	_with("jacket", 1)
	assert_int(Perks.pocket_slots(_run)).is_equal(6)
	_with("jacket", 8)
	assert_int(Perks.pocket_slots(_run)).is_equal(20)


func test_shoes_raise_the_speed_tier_by_tier() -> void:
	var expected := [1.15, 1.30, 1.50, 1.75, 2.0]
	for tier in expected.size():
		_with("shoes", tier + 1)
		assert_float(Perks.speed_factor(_run)).is_equal_approx(expected[tier], 1e-6)


func test_pro_racing_shoes_lengthen_the_sprint_and_springs_the_jump() -> void:
	_with("shoes", 2)
	assert_float(Perks.sprint_seconds(_run)).is_equal(Perks.BASE_SPRINT_SECONDS)
	assert_float(Perks.jump_velocity(_run)).is_equal(Perks.BASE_JUMP)
	_with("shoes", 3)
	assert_float(Perks.sprint_seconds(_run)).is_greater(Perks.BASE_SPRINT_SECONDS)
	_with("shoes", 4)
	assert_float(Perks.jump_velocity(_run)).is_greater(Perks.BASE_JUMP)


func test_magnet_gloves_reach_three_five_and_eight_meters() -> void:
	for pair in [[1, 3.0], [2, 5.0], [3, 8.0]]:
		_with("magnet_gloves", pair[0])
		assert_float(Perks.magnet_range(_run)).is_equal(pair[1])


func test_silent_shoes_and_angel_face_soften_suspicion() -> void:
	_with("silent_shoes", 1)
	_with("angel_face", 1)
	assert_float(Perks.periphery_rise(_run)).is_less(1.0)
	assert_float(Perks.suspicion_fall(_run)).is_greater(1.0)


func test_smooth_talk_is_ten_percent_a_level() -> void:
	_with("smooth_talk", 3)
	assert_float(Perks.counter_discount(_run)).is_equal_approx(0.3, 1e-6)
	assert_int(Perks.counter_price(_run, 400)).is_equal(280)


func test_thursday_sale_adds_thirty_percent_only_on_thursday() -> void:
	_with("smooth_talk", 3)
	_with("thursday_sale", 1)
	_run.day = 3  # mercoledì
	assert_float(Perks.counter_discount(_run)).is_equal_approx(0.3, 1e-6)
	_run.day = 4  # giovedì
	assert_float(Perks.counter_discount(_run)).is_equal_approx(0.6, 1e-6)
	assert_int(Perks.counter_price(_run, 400)).is_equal(160)
	_run.day = 11  # il giovedì dopo
	assert_float(Perks.counter_discount(_run)).is_equal_approx(0.6, 1e-6)


func test_without_the_sale_thursday_is_a_normal_day() -> void:
	_run.day = 4
	assert_float(Perks.counter_discount(_run)).is_equal(0.0)


func test_the_cart_carries_ten_things_and_the_duffel_hides_a_box() -> void:
	_with("shopping_cart", 1)
	_with("duffel_bag", 1)
	assert_int(Perks.hands(_run)).is_equal(10)
	assert_int(Perks.hidden_boxes(_run)).is_equal(1)


func test_fake_receipt_saves_you_half_the_times() -> void:
	_with("fake_receipt", 1)
	assert_float(Perks.receipt_chance(_run)).is_equal(0.5)
