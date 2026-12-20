extends GdUnitTestSuite
## Il Radar delle rare (SPEC §9.1.2): una probabilità, mai una certezza, con un errore che
## si stringe a ogni livello; sempre la stessa lettura per la stessa bustina.

const SAMPLE := 400


func _packs(count: int) -> Array[Pack]:
	var out: Array[Pack] = []
	for i in count:
		out.append(Pack.new(CardSets.base_set(), 1000 + i))
	return out


func test_the_error_shrinks_with_the_level() -> void:
	assert_int(RareRadar.error_of(0)).is_equal(0)
	assert_int(RareRadar.error_of(2)).is_equal(15)
	assert_int(RareRadar.error_of(3)).is_equal(10)
	assert_int(RareRadar.error_of(5)).is_equal(5)


func test_readings_stay_within_the_error_of_the_level() -> void:
	for pack in _packs(SAMPLE):
		for level in range(1, 6):
			var off := RareRadar.reading(pack, level) - RareRadar.truth(pack)
			var allowed := RareRadar.error_of(level)
			# Il taglio a 1–99 può solo avvicinare la lettura agli estremi.
			if RareRadar.reading(pack, level) in [RareRadar.MIN_READING, RareRadar.MAX_READING]:
				continue
			assert_int(absi(off)).is_less_equal(allowed)


func test_the_error_is_really_there() -> void:
	var exact := 0
	for pack in _packs(SAMPLE):
		if RareRadar.reading(pack, 2) == RareRadar.truth(pack):
			exact += 1
	assert_int(exact).is_less(SAMPLE / 4)


func test_never_certain() -> void:
	for pack in _packs(SAMPLE):
		var r := RareRadar.reading(pack, 5)
		assert_int(r).is_between(RareRadar.MIN_READING, RareRadar.MAX_READING)


func test_the_same_pack_reads_the_same() -> void:
	var pack := Pack.new(CardSets.base_set(), 77)
	var again := Pack.new(CardSets.base_set(), 77)
	assert_int(RareRadar.reading(pack, 2)).is_equal(RareRadar.reading(again, 2))


func test_valuable_packs_read_higher_on_average() -> void:
	var valuable := [0, 0]
	var plain := [0, 0]
	for pack in _packs(SAMPLE * 3):
		var bucket := valuable if RareRadar.is_valuable(pack) else plain
		bucket[0] += RareRadar.reading(pack, 2)
		bucket[1] += 1
	assert_int(valuable[1]).is_greater(0)
	assert_int(plain[1]).is_greater(0)
	assert_float(float(valuable[0]) / valuable[1]).is_greater(float(plain[0]) / plain[1] + 40.0)


func test_level_1_shows_only_a_band() -> void:
	assert_int(RareRadar.band_of(10)).is_equal(RareRadar.Band.LOW)
	assert_int(RareRadar.band_of(50)).is_equal(RareRadar.Band.MEDIUM)
	assert_int(RareRadar.band_of(80)).is_equal(RareRadar.Band.HIGH)
	var pack := Pack.new(CardSets.base_set(), 5)
	assert_str(RareRadar.text(pack, 1)).not_contains("%")
	assert_str(RareRadar.text(pack, 2)).contains("%")
	assert_str(RareRadar.text(pack, 0)).is_empty()


func test_shops_from_level_3() -> void:
	assert_bool(RareRadar.works_in_shops(2)).is_false()
	assert_bool(RareRadar.works_in_shops(3)).is_true()


func test_best_of_points_at_the_highest_reading() -> void:
	var packs := _packs(8)
	var best := RareRadar.best_of(packs, 4)
	for pack in packs:
		assert_int(RareRadar.reading(pack, 4)).is_less_equal(RareRadar.reading(packs[best], 4))
	assert_int(RareRadar.best_of([] as Array[Pack], 4)).is_equal(-1)
