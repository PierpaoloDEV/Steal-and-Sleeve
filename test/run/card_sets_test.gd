extends GdUnitTestSuite
## Gli 11 set della prima città (SPEC §7.1, §7.2, §12.3): sigle, livelli, palette, chi e
## dove, stili, titoli e frasi buffe tradotti, e gli abbinamenti per le altre città.

const Rarity := CardSetData.Rarity
const Style := CardSetData.Style
const LANGUAGES := ["it", "en", "es", "fr", "de", "pt_BR"]

## La tabella di §7.1: sigla, livello, colori della creatura, colori dello sfondo.
const TABLE := [
	["CON", 1, ["c4563f", "7a6bb0", "d9a441", "5f8f86", "b5657c"], ["f2c9a0", "d9906a"]],
	["VER", 2, ["e0662f", "c8333a", "6a9a3a", "7d4a8c", "e3c04a"], ["dcecae", "8fbf5a"]],
	["PAR", 2, ["e2574c", "3f78b5", "e8b63a", "50585f", "58a87a"], ["c3cbd6", "7d8aa0"]],
	["ELE", 3, ["7fcfb0", "f3e6c4", "d8453e", "e79a4b", "5b6770"], ["bfe3f2", "79b6d6"]],
	["OLT", 3, ["7f9183", "8c2f3f", "e6dcc3", "4d4a57", "c99b3f"], ["d9692b", "7a2d1a"]],
	["SPA", 4, ["58c9b9", "e06fa8", "8fd14f", "f09a3e", "7fa5f0"], ["4a3f86", "1f1b46"]],
	["ABI", 4, ["3fd6e8", "e84fc0", "f5dc4a", "7d6cf0", "4fe0a0"], ["1b3a6b", "0b1a38"]],
	["DIV", 5, ["f1e9d8", "d9b24a", "9cc9e6", "c9a9c9", "a9b88a"], ["d6ecf8", "93c4e8"]],
	["NOB", 5, ["7c2f6b", "e8c4c4", "b59a55", "4a5a86", "9a3d3d"], ["3f6b54", "213d30"]],
	["SCA", CardSetData.FAIR_LEVEL, ["2f55b5", "d83a3a", "f2c93a", "4f9a5a", "6b6b6b"], ["fbfaf2", "c9d8ea"]],
	["INV", CardSetData.FAIR_LEVEL, ["c0723f", "5fb8a8", "9a4a2a", "d8b04a", "6f7a85"], ["3f6fae", "234678"]],
]

var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)


func _same_colors(colors: PackedColorArray, hex: Array) -> bool:
	if colors.size() != hex.size():
		return false
	for i in hex.size():
		var want := Color(hex[i] as String)
		var have := colors[i]
		if maxf(maxf(absf(have.r - want.r), absf(have.g - want.g)), absf(have.b - want.b)) > 0.5 / 255.0:
			return false
	return true


func test_the_first_city_has_the_11_sets_of_the_table() -> void:
	var sets := CardSets.first_city()
	assert_int(sets.size()).is_equal(11)
	for i in TABLE.size():
		var row: Array = TABLE[i]
		var card_set := sets[i]
		assert_object(card_set).override_failure_message(row[0]).is_not_null()
		assert_str(card_set.id).is_equal(row[0])
		assert_int(card_set.level).override_failure_message(row[0]).is_equal(row[1])
		assert_bool(card_set.first_city).is_true()
		assert_bool(_same_colors(card_set.subject.creature_colors, row[2])) \
				.override_failure_message("colori della creatura di %s" % row[0]).is_true()
		assert_bool(_same_colors(card_set.place.background_colors, row[3])) \
				.override_failure_message("colori dello sfondo di %s" % row[0]).is_true()


func test_one_set_at_level_one_two_per_level_after_and_two_at_the_fair() -> void:
	assert_int(CardSets.for_level(1).size()).is_equal(1)
	for level in [2, 3, 4, 5, CardSetData.FAIR_LEVEL]:
		assert_int(CardSets.for_level(level).size()).override_failure_message("livello %d" % level).is_equal(2)


func test_each_set_splits_into_who_and_where() -> void:
	for card_set in CardSets.first_city():
		assert_object(card_set.subject).is_instanceof(SetSubject)
		assert_object(card_set.place).is_instanceof(SetPlace)
		# nella prima città chi e dove vengono dallo stesso set, e la sigla è quella del chi
		assert_str(card_set.subject.id).is_equal(card_set.id)
		assert_str(card_set.place.id).is_equal(card_set.id)
		assert_int(card_set.subject.creature_colors.size()).is_equal(5)
		assert_int(card_set.place.background_colors.size()).is_equal(2)


func test_every_set_has_its_own_seed() -> void:
	var seeds := {}
	for card_set in CardSets.first_city():
		seeds[card_set.card_seed] = true
	assert_int(seeds.size()).is_equal(11)
	# il set base non cambia: le carte già nei salvataggi restano le stesse
	assert_int(CardSets.base_set().card_seed).is_equal(1129270785)


func test_style_depends_only_on_the_level() -> void:
	var expected := {1: Style.CLASSIC, 2: Style.COMIC, 3: Style.PIXEL, 4: Style.NEON,
			5: Style.MUSEUM, CardSetData.FAIR_LEVEL: Style.SKETCH}
	for card_set in CardSets.first_city():
		assert_int(card_set.style()).override_failure_message(card_set.id).is_equal(expected[card_set.level])


func test_titles_come_five_from_who_and_five_from_where() -> void:
	var card_set := CardSets.find("VER")
	assert_str(card_set.title_key(0)).is_equal("CARD_TITLE_VER_0")
	assert_str(card_set.title_key(9)).is_equal("CARD_TITLE_VER_9")
	var mixed := CardSetData.combine(card_set.subject, CardSets.find("CON").place, 3, 77)
	for title in 5:
		assert_str(mixed.title_key(title)).is_equal("CARD_TITLE_VER_%d" % title)
	for title in range(5, 10):
		assert_str(mixed.title_key(title)).is_equal("CARD_TITLE_CON_%d" % title)


func test_names_titles_and_parts_are_translated_in_every_language() -> void:
	for code: String in LANGUAGES:
		TranslationServer.set_locale(code)
		var seen := {}
		for card_set in CardSets.first_city():
			var keys: Array[String] = ["SET_NAME_%s" % card_set.id, card_set.subject.name_key(),
					card_set.place.name_key()]
			for title in CardSetData.TITLE_COUNT:
				keys.append(card_set.title_key(title))
			for key in keys:
				var text := tr(key)
				assert_str(text).override_failure_message("%s in %s" % [key, code]).is_not_equal(key)
				assert_str(text).is_not_empty()
			for title in CardSetData.TITLE_COUNT:
				seen[tr(card_set.title_key(title))] = true
		# 110 titoli in tutto (§7.2); qualcuno può coincidere tra lingue, non dentro una
		assert_int(seen.size()).override_failure_message("titoli in %s" % code).is_greater(100)


func test_the_hand_written_name_and_the_combined_one() -> void:
	TranslationServer.set_locale("it")
	assert_str(CardSets.base_set().display_name()).is_equal("Mostri del Condominio")
	var vegetables := CardSets.find("VER").subject
	var building := CardSets.base_set().place
	var mixed := CardSetData.combine(vegetables, building, 2, 1)
	assert_str(mixed.display_name()).is_equal("Verdure del Condominio")
	assert_str(mixed.id).is_equal("VER")
	assert_bool(mixed.first_city).is_false()


func test_122_quips_only_for_secrets_and_legendaries_of_the_first_city() -> void:
	TranslationServer.set_locale("it")
	var total := 0
	for card_set in CardSets.first_city():
		var first_secret := card_set.first_index(Rarity.SECRET)
		for index in CardSetData.CARD_COUNT:
			var key := card_set.quip_key(index)
			if index < first_secret:
				assert_str(key).override_failure_message("%s %d" % [card_set.id, index]).is_empty()
				continue
			total += 1
			for code: String in LANGUAGES:
				TranslationServer.set_locale(code)
				assert_str(tr(key)).override_failure_message("%s in %s" % [key, code]).is_not_equal(key)
		assert_int(card_set.quip_count()).is_equal(CardSetData.CARD_COUNT - first_secret)
	assert_int(total).is_equal(122)
	var elsewhere := CardSetData.combine(CardSets.find("VER").subject, CardSets.base_set().place, 2, 1)
	assert_str(elsewhere.quip_key(119)).is_empty()
	assert_int(elsewhere.quip_count()).is_equal(0)


func test_each_set_names_five_accessories_and_a_background() -> void:
	var names := {}
	for card_set in CardSets.first_city():
		for accessory in SetSubject.ACCESSORY_COUNT:
			names[card_set.subject.accessory_part(accessory)] = true
		names[card_set.place.background_part()] = true
	assert_int(names.size()).is_equal(66)
	assert_str(CardSets.base_set().subject.accessory_part(4)).is_equal("accessory_con_4")
	assert_str(CardSets.base_set().place.background_part()).is_equal("background_con")


func test_other_cities_pair_who_and_where_by_shift() -> void:
	# §7.1: il chi i va col dove (i + s) mod 11; ogni chi e ogni dove una volta sola
	var sets := CardSets.first_city()
	for shift in range(1, 11):
		var places := {}
		for i in sets.size():
			var mixed := CardSetData.combine(sets[i].subject, sets[(i + shift) % 11].place, sets[i].level, i)
			assert_str(mixed.id).is_equal(sets[i].id)
			assert_str(mixed.place.id).is_not_equal(mixed.subject.id)
			places[mixed.place.id] = true
		assert_int(places.size()).is_equal(11)
