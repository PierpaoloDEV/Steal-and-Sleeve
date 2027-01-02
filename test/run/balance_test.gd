extends GdUnitTestSuite
## Le leve del bilanciamento (SPEC §8.1) stanno in `data/balance.tres`: si cambiano lì, non nel codice.


func test_the_levers_of_the_spec() -> void:
	var balance := Balance.shared()
	assert_int(balance.villa_price).is_equal(60_000_000_00)
	assert_dict(balance.backroom_prices).is_equal(
			{2: 100_00, 3: 500_00, 4: 15_000_00, 5: 90_000_00, 6: 4_000_000_00} as Dictionary[int, int])
	assert_int(balance.day_seconds).is_equal(4 * 60)
	assert_dict(balance.set_multipliers).is_equal(
			{0: 1.0, 1: 1.0, 2: 2.5, 3: 6.0, 4: 15.0, 5: 40.0, 7: 100.0} as Dictionary[int, float])


func test_every_list_is_filled() -> void:
	# Una lista vuota nel file vorrebbe dire una leva persa.
	var balance := Balance.shared()
	for property in balance.get_property_list():
		if property.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and property.usage & PROPERTY_USAGE_STORAGE:
			var value: Variant = balance.get(property.name)
			if value is Array or value is Dictionary:
				assert_bool(value.is_empty()).override_failure_message(
						"\"%s\" è vuota in data/balance.tres" % property.name).is_false()


func test_every_level_is_at_least_as_good_as_the_one_before() -> void:
	var balance := Balance.shared()
	for list: Array in [balance.shoe_speeds, balance.magnet_ranges, balance.vacuum_ranges, balance.vacuum_rates,
			balance.vacuum_bags, balance.grenade_radii, balance.grenade_charges, balance.thief_rates,
			balance.unpack_rates, balance.arm_rates, balance.duplicator_chances, balance.duplicator_qualities,
			balance.duplicator_rates, balance.vehicle_slots, balance.displays, balance.customers_per_minute,
			balance.rarity_values]:
		for i in range(1, list.size()):
			assert_float(float(list[i])).is_greater(float(list[i - 1]))


func test_after_the_last_level_the_lever_stays_put() -> void:
	assert_int(Balance.at([1, 2, 3] as Array[int], 1)).is_equal(2)
	assert_int(Balance.at([1, 2, 3] as Array[int], 9)).is_equal(3)
