extends GdUnitTestSuite
## La confezione delle bustine (SPEC §7.2): una per stile, col nome e il colore principale del
## set; la bustina 3D la prende da `CardArt.pack_material`, lo stesso materiale per set.

const SCENE := "res://scenes/ui/visual/pack_face.tscn"

var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)


func test_every_style_has_its_packaging_with_name_count_and_art() -> void:
	var face: PackFace = auto_free((load(SCENE) as PackedScene).instantiate())
	for style_name in PackFace.STYLE_NODES:
		var box := face.get_node_or_null(NodePath(style_name))
		assert_object(box).override_failure_message(style_name).is_not_null()
		for part in ["Name1", "Name2", "Count"]:
			assert_object(box.get_node_or_null(part)).override_failure_message("%s/%s" % [style_name, part]).is_instanceof(Label)
		assert_object(box.find_child("Art", true, false)).is_instanceof(TextureRect)
		assert_str(box.editor_description).is_not_empty()


func test_the_packaging_follows_the_style_of_the_set() -> void:
	var face: PackFace = auto_free((load(SCENE) as PackedScene).instantiate())
	add_child(face)
	for card_set in CardSets.first_city():
		face.show_set(card_set, null)
		var shown := face.get_children().filter(func(c: CanvasItem) -> bool: return c.visible)
		assert_int(shown.size()).is_equal(1)
		assert_str(shown[0].name).is_equal(PackFace.STYLE_NODES[card_set.style()])
	face.show_set(CardSets.find("VER"), null)
	assert_str((face.get_node("Comic/Name1") as Label).text).is_equal("VERDURE")
	assert_str((face.get_node("Comic/Count") as Label).text).is_equal("5 CARTE!")
	face.show_set(CardSets.find("SCA"), null)
	assert_str((face.get_node("Sketch/Count") as Label).text).is_equal("5 carte (giuro)")


func test_the_name_splits_into_two_even_lines() -> void:
	assert_array(Array(PackFace.split_name("SPAZIO PROFONDO LOW-COST"))).is_equal(["SPAZIO PROFONDO", "LOW-COST"])
	assert_array(Array(PackFace.split_name("VERDURE ARRABBIATE"))).is_equal(["VERDURE", "ARRABBIATE"])
	assert_array(Array(PackFace.split_name("PLOP"))).is_equal(["PLOP", ""])


func test_sets_of_the_same_level_have_different_pack_colors() -> void:
	for level in [2, 3, 4, 5, CardSetData.FAIR_LEVEL]:
		var pair := CardSets.for_level(level)
		var a := pair[0].pack_color()
		var b := pair[1].pack_color()
		var distance := Vector3(a.r - b.r, a.g - b.g, a.b - b.b).length()
		assert_float(distance).override_failure_message("livello %d" % level).is_greater(0.3)
	# al Neon i tubi devono essere ben diversi: Spazio turchese, Abissi magenta (§7.2)
	assert_str(CardSets.find("SPA").pack_color().to_html(false)).is_equal("58c9b9")
	assert_str(CardSets.find("ABI").pack_color().to_html(false)).is_equal("e84fc0")


func test_all_packs_of_a_set_share_one_material_colored_like_the_set() -> void:
	var con := CardArt.pack_material(CardSets.base_set())
	assert_object(CardArt.pack_material(CardSets.base_set())).is_same(con)
	assert_object(CardArt.pack_material(CardSets.find("VER"))).is_not_same(con)
	assert_object(con.get_shader_parameter("edge_color")).is_equal(CardSets.base_set().pack_color())
	# senza scheda video la faccia non si fotografa: resta il colore
	assert_bool(CardArt.is_pack_ready(CardSets.base_set())).is_false()


## "5 KARTEN!" e "5 CARTES !" sono più larghe di "5 CARTE!": rimpiccioliscono, ma si leggono.
func test_the_burst_of_the_comic_pack_holds_its_words_in_every_language() -> void:
	var previous := TranslationServer.get_locale()
	var comic: CardSetData
	for card_set in CardSets.of_city(7, 3) + CardSets.first_city():
		if card_set.style() == CardSetData.Style.COMIC:
			comic = card_set
	for language: String in GameSettings.LANGUAGES:
		TranslationServer.set_locale(language)
		var face: PackFace = auto_free(load("res://scenes/ui/visual/pack_face.tscn").instantiate())
		add_child(face)
		face.show_set(comic, null)
		var count := face.get_node("Comic/Count") as Label
		var font_size := count.get_theme_font_size("font_size")
		assert_int(font_size).override_failure_message(language).is_greater_equal(20)
		for word in count.text.split(" "):
			assert_float(count.get_theme_font("font").get_string_size(word, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x) \
					.override_failure_message(language).is_less_equal(count.size.x)
	TranslationServer.set_locale(previous)
