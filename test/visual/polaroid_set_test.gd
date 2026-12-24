extends GdUnitTestSuite
## Le scene in posa delle Polaroid (SPEC §2.3): ogni momento ha la sua, si monta con gli elementi
## veri della partita e ha la sua scritta in tutte le lingue.

const Gallery := preload("res://scripts/sandbox/polaroid_gallery.gd")
const LOCALES: Array[String] = ["it", "en", "es", "fr", "de", "pt_BR"]


func after_test() -> void:
	TranslationServer.set_locale("it")


func _set_of(photo: Polaroid) -> PolaroidSet:
	var out: PolaroidSet = PolaroidSet.of(photo, null)
	add_child(auto_free(out))
	return out


func test_every_moment_has_a_pose_that_can_be_built() -> void:
	var seen := {}
	for photo: Polaroid in Gallery.samples():
		seen[photo.moment] = true
		var built := _set_of(photo)
		assert_object(built.camera).is_not_null()
		assert_object(built.pose.get_node_or_null("Look")) \
				.override_failure_message("%s senza Look" % PolaroidSet.pose_name(photo)).is_not_null()
		for i in photo.cards.size():
			var spot := "CardSpot%d" % i if photo.cards.size() > 1 else "CardSpot"
			var held := built.pose.get_node_or_null(spot)
			assert_object(held).override_failure_message("%s senza %s" % [
					PolaroidSet.pose_name(photo), spot]).is_not_null()
			assert_int(held.get_child_count()).is_greater(0)
	# Leggendaria e full art si vedono come la Segreta.
	for moment: Polaroid.Moment in [Polaroid.Moment.LEGENDARY, Polaroid.Moment.FULL_ART]:
		seen[moment] = true
		assert_str(PolaroidSet.pose_name(Polaroid.with_cards(moment, [Card.new(CardSets.base_set(), 0)]))) \
				.is_equal("card_player")
	assert_int(seen.size()).is_equal(Polaroid.Moment.size())


func test_the_fair_can_be_photographed_too() -> void:
	for moment: Polaroid.Moment in Polaroid.IN_SHOP:
		var photo := Polaroid.in_shop(moment, 0, Run.FAIR_DATA.level)
		assert_object(_set_of(photo).camera).is_not_null()


func test_captions_carry_the_day_in_every_language() -> void:
	for locale in LOCALES:
		TranslationServer.set_locale(locale)
		for moment: Polaroid.Moment in Polaroid.Moment.values():
			for city in [1, 2]:
				var photo := Polaroid.new(moment)
				photo.day = 47
				photo.city = city
				assert_str(photo.caption()).contains("47").not_contains("POLAROID_")


func test_the_captions_of_the_design() -> void:
	TranslationServer.set_locale("it")
	var ejected := Polaroid.in_shop(Polaroid.Moment.EJECTED, 0, 1)
	ejected.day = 6
	assert_str(ejected.caption()).is_equal("Giorno 6, non volevano farmi uscire")
	var goal := Polaroid.new(Polaroid.Moment.GOAL)
	goal.day = 98
	goal.city = 1
	assert_str(goal.caption()).is_equal("Giorno 98, è tutta mia")
	goal.city = 2
	assert_str(goal.caption()).is_equal("Giorno 98, è tutto mio")


## La villa è solo dei temi uguali a quello della prima città, anche oltre l'ultimo tema.
func test_the_goal_caption_follows_the_theme() -> void:
	TranslationServer.set_locale("it")
	var villa := CityTheme.of_city(1)
	for city in range(1, 7):
		var theme := CityTheme.of_city(city)
		assert_str(CityTheme.id_of(city)).is_equal(theme.id)
		var goal := Polaroid.new(Polaroid.Moment.GOAL)
		goal.city = city
		assert_bool(goal.caption().ends_with("mia")).is_equal(theme == villa)
