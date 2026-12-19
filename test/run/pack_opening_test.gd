extends GdUnitTestSuite
## Le regole dell'apertura al banco da lavoro (SPEC §6.2): quali carte arrivano scoperte e
## quali coperte, i giri delle scalate, i tempi delle stelle e quando la raffica si ferma.

const R := CardSetData.Rarity


## Una bustina del set base con le carte delle rarità `rarities`, nell'ordine degli slot.
static func _pack(rarities: Array, golden := false) -> Pack:
	var pack := Pack.new()
	pack.card_set = CardSets.base_set()
	pack.golden = golden
	for rarity: int in rarities:
		pack.cards.append(Card.new(pack.card_set, pack.card_set.first_index(rarity as R)))
	return pack


static func _rarities(cards: Array) -> Array:
	return cards.map(func(c: Card) -> int: return c.rarity())


func test_commons_and_a_low_wildcard_arrive_face_up() -> void:
	var pack := _pack([R.COMMON, R.COMMON, R.COMMON, R.UNCOMMON, R.RARE])
	assert_array(PackOpening.dealt(pack)).is_equal(pack.cards.slice(0, 4))
	assert_array(PackOpening.climbs(pack)).is_equal([pack.cards[4]])


func test_a_rare_wildcard_climbs_before_the_rare_slot() -> void:
	var pack := _pack([R.COMMON, R.COMMON, R.COMMON, R.SECRET, R.UNCOMMON])
	assert_array(PackOpening.dealt(pack)).is_equal(pack.cards.slice(0, 3))
	assert_array(PackOpening.climbs(pack)).is_equal([pack.cards[3], pack.cards[4]])


func test_a_golden_pack_climbs_all_five_from_the_least_rare() -> void:
	var pack := _pack([R.SECRET, R.ULTRA_RARE, R.LEGENDARY, R.ULTRA_RARE, R.SECRET], true)
	assert_array(PackOpening.dealt(pack)).is_empty()
	assert_array(_rarities(PackOpening.climbs(pack))) \
			.is_equal([R.ULTRA_RARE, R.ULTRA_RARE, R.SECRET, R.SECRET, R.LEGENDARY])


func test_one_pack_climbs_one_card_at_a_time() -> void:
	var pack := _pack([R.COMMON, R.COMMON, R.COMMON, R.RARE, R.ULTRA_RARE])
	var rounds := PackOpening.new([pack]).rounds()
	assert_int(rounds.size()).is_equal(2)
	assert_array(rounds[0]).is_equal([pack.cards[3]])
	assert_array(rounds[1]).is_equal([pack.cards[4]])


func test_with_many_packs_the_rare_slots_climb_together_last() -> void:
	var plain := _pack([R.COMMON, R.COMMON, R.COMMON, R.COMMON, R.UNCOMMON])
	var wild := _pack([R.COMMON, R.COMMON, R.COMMON, R.RARE, R.RARE])
	var other := _pack([R.COMMON, R.COMMON, R.COMMON, R.UNCOMMON, R.SECRET])
	var opening := PackOpening.new([plain, wild, other], 3)
	assert_bool(opening.is_many()).is_true()
	var rounds := opening.rounds()
	assert_int(rounds.size()).is_equal(2)
	assert_array(rounds[0]).is_equal([wild.cards[3]])
	assert_array(rounds[1]).is_equal([plain.cards[4], wild.cards[4], other.cards[4]])


func test_sleight_of_hand_sets_speed_packs_and_burst() -> void:
	assert_array([0, 1, 2, 3, 4].map(PackOpening.packs_at_once)).is_equal([1, 1, 1, 3, 5])
	assert_bool(PackOpening.can_burst(1)).is_false()
	assert_bool(PackOpening.can_burst(2)).is_true()
	assert_float(PackOpening.speed(0)).is_equal(1.0)
	assert_float(PackOpening.speed(4)).is_greater(PackOpening.speed(3))
	assert_float(PackOpening.speed(2, true)).is_greater(PackOpening.speed(2))


func test_the_climb_stays_short_for_an_uncommon_and_long_for_a_legendary() -> void:
	var opening := PackOpening.new([])
	assert_float(opening.climb_seconds(R.UNCOMMON)).is_less(0.5)
	assert_float(opening.climb_seconds(R.LEGENDARY)).is_between(3.0, 3.6)
	# Ogni stella aspetta più della precedente.
	for star in range(1, 6):
		assert_float(opening.star_seconds(star)).is_greater(opening.star_seconds(star - 1))


func test_from_ultra_rare_up_the_climb_runs_at_normal_speed() -> void:
	var fast := PackOpening.new([], 4)
	assert_float(fast.star_seconds(R.COMMON, true)).is_less(PackOpening.STAR_SECONDS[R.COMMON])
	for star in range(R.ULTRA_RARE, R.LEGENDARY + 1):
		assert_float(fast.star_seconds(star, true)).is_equal(PackOpening.STAR_SECONDS[star])


func test_the_burst_stops_from_the_threshold_up_and_always_on_gold() -> void:
	var rare := PackOpening.new([_pack([R.COMMON, R.COMMON, R.COMMON, R.COMMON, R.RARE])])
	assert_bool(rare.stops_burst(R.ULTRA_RARE)).is_false()
	assert_bool(rare.stops_burst(R.RARE)).is_true()
	var ultra := PackOpening.new([_pack([R.COMMON, R.COMMON, R.COMMON, R.ULTRA_RARE, R.RARE])])
	assert_bool(ultra.stops_burst(PackOpening.DEFAULT_BURST_STOP)).is_true()
	assert_bool(ultra.stops_burst(R.SECRET)).is_false()
	var golden := PackOpening.new([_pack([R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE, R.ULTRA_RARE,
			R.ULTRA_RARE], true)])
	assert_bool(golden.has_golden()).is_true()
	assert_bool(golden.stops_burst(R.LEGENDARY)).is_true()
