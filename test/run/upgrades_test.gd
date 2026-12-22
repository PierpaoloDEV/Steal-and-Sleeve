extends GdUnitTestSuite
## I potenziamenti nei dati (SPEC §9.0, §8.2, §8.3): ordine di sblocco per retrobottega,
## prezzi del listino e, dove il listino finisce, base × 1,15^livello.


func test_every_file_in_the_folder_is_listed_and_loads() -> void:
	var files := []
	for file in DirAccess.get_files_at(Upgrades.DIR):
		if file.ends_with(".tres"):
			files.append(file.get_basename())
	assert_array(files).contains_exactly_in_any_order(Upgrades.IDS)
	for id in Upgrades.IDS:
		var data := Upgrades.find(id)
		assert_object(data).override_failure_message(id).is_not_null()
		assert_int(data.max_level()).override_failure_message(id).is_greater(0)
		assert_int(data.prices.size()).override_failure_message(id).is_equal(data.max_level())


func test_levels_unlock_in_backroom_order() -> void:
	for data in Upgrades.all():
		var last := 1
		for needed in data.unlock_levels:
			assert_int(needed).override_failure_message(data.id).is_between(last, Upgrades.MAX_BACKROOM)
			last = needed
		if data.requires.is_empty():
			continue
		# Si potenzia un altro potenziamento o un macchinario (il Duplicatore, §6.8).
		for needed in data.requirements():
			var machine := Machines.find(needed)
			if machine != null:
				assert_int(data.first_backroom()).override_failure_message(data.id) \
						.is_greater_equal(machine.backroom)
				continue
			var parent := Upgrades.find(needed)
			assert_object(parent).override_failure_message(data.id).is_not_null()
			assert_int(data.first_backroom()).is_greater_equal(parent.first_backroom())


func test_names_and_effects_are_translated() -> void:
	TranslationServer.set_locale("it")
	for data in Upgrades.all():
		assert_str(tr(data.name_key)).override_failure_message(data.id).is_not_equal(data.name_key)
		assert_str(tr(data.effect_key)).override_failure_message(data.id).is_not_equal(data.effect_key)
		for level in data.max_level():
			assert_str(data.gives(level)).override_failure_message("%s %d" % [data.id, level]) \
					.not_contains("UPG_")


## Il gruppo del retrobottega 1 e i prezzi di §8.2.
func test_first_group_matches_the_price_list() -> void:
	var first := Upgrades.all().filter(func(d: UpgradeData) -> bool: return d.first_backroom() == 1)
	var ids := first.map(func(d: UpgradeData) -> String: return d.id)
	assert_array(ids).contains_exactly_in_any_order(["jacket", "quick_hands", "shoes", "magnet_gloves"])
	assert_int(Upgrades.find("jacket").price(0)).is_equal(35_00)
	assert_int(Upgrades.find("quick_hands").price(0)).is_equal(45_00)
	assert_int(Upgrades.find("shoes").price(0)).is_equal(50_00)
	assert_int(Upgrades.find("magnet_gloves").price(0)).is_equal(130_00)


func test_later_groups_follow_the_price_list() -> void:
	# Giacca liv. 2 e 3 col retrobottega 2, 4 e 5 col 3 (§8.2), poi 3.000 € al 4 (§8.3).
	var jacket := Upgrades.find("jacket")
	assert_array(Array(jacket.unlock_levels)).is_equal([1, 2, 2, 3, 3, 4, 5, 6])
	assert_int(jacket.price(1)).is_equal(90_00)
	assert_int(jacket.price(4)).is_equal(1_200_00)
	assert_int(jacket.price(5)).is_equal(3_000_00)
	assert_int(Upgrades.find("vacuum").first_backroom()).is_equal(3)
	assert_int(Upgrades.find("vacuum").price(0)).is_equal(600_00)
	assert_int(Upgrades.find("grenade").first_backroom()).is_equal(4)
	assert_int(Upgrades.find("sleight").price(1)).is_equal(2_500_00)


func test_price_beyond_the_list_grows_15_percent_a_level() -> void:
	var data := UpgradeData.new()
	data.unlock_levels = PackedInt32Array([1, 1, 1, 1])
	data.prices = PackedInt64Array([10_00])
	data.base_price = 1_000_00
	assert_int(data.price(0)).is_equal(10_00)
	assert_int(data.price(1)).is_equal(1_150_00)
	# 1.000 € × 1,15³ = 1.520,875 €, arrotondato all'euro.
	assert_int(data.price(3)).is_equal(1_521_00)
	data.growth = 1.35
	assert_int(data.price(1)).is_equal(1_350_00)


func test_gives_reads_keys_or_format() -> void:
	TranslationServer.set_locale("it")
	assert_str(Upgrades.find("jacket").gives(0)).is_equal("6 tasche")
	assert_str(Upgrades.find("shoes").gives(1)).is_equal("Da running, 130%")
	assert_str(Upgrades.find("smooth_talk").gives(2)).is_equal("−30%")
	assert_str(Upgrades.find("lockpick").gives(0)).is_empty()


func test_backroom_expansions_cost_as_the_price_list() -> void:
	assert_int(Upgrades.expansion_price(1)).is_equal(100_00)
	assert_int(Upgrades.expansion_price(2)).is_equal(500_00)
	assert_int(Upgrades.expansion_price(3)).is_equal(15_000_00)
	assert_int(Upgrades.expansion_price(4)).is_equal(90_000_00)
	assert_int(Upgrades.expansion_price(5)).is_equal(4_000_000_00)
	# Capannone +1…: ×5 a livello (§6.1).
	assert_int(Upgrades.expansion_price(6)).is_equal(20_000_000_00)
	assert_int(Upgrades.expansion_price(7)).is_equal(100_000_000_00)
	assert_int(Upgrades.expansion_price(Upgrades.MAX_BACKROOM)).is_equal(0)


func test_arms_and_overclock_follow_the_price_list() -> void:
	var arms := Upgrades.find(Upgrades.ARM_SPEED_ID)
	assert_array(Array(arms.unlock_levels)).is_equal([5, 5])
	assert_int(arms.price(0)).is_equal(100_000_00)
	assert_int(arms.price(1)).is_equal(250_000_00)
	# 2 M €, poi ×1,5 a livello (§8.3).
	var overclock := Upgrades.find(Upgrades.OVERCLOCK_ID)
	assert_int(overclock.first_backroom()).is_equal(7)
	assert_int(overclock.price(0)).is_equal(2_000_000_00)
	for level in range(1, overclock.max_level()):
		assert_int(overclock.price(level)).is_between(roundi(overclock.price(level - 1) * 1.5) - 100,
				roundi(overclock.price(level - 1) * 1.5) + 100)
	TranslationServer.set_locale("it")
	assert_str(overclock.gives(1)).is_equal("+20% di velocità")
