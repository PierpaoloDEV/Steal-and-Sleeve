extends GdUnitTestSuite
## Le illustrazioni delle carte (SPEC §7.2, §12.4): la stessa carta ha sempre la stessa
## creatura, gli errori di stampa non si annunciano, la cache tiene 64 grandi e la pila delle
## piccole, la bustina in mano passa davanti a tutto, la memoria sta nei limiti.

const FACE := "res://scenes/ui/visual/card_face.tscn"
const STUDIO := "res://scenes/ui/visual/creature_studio.tscn"
const PARTS := "res://assets/models/creature_parts.glb"
const SET_PARTS := "res://assets/models/set_parts.glb"
const MB := 1024.0 * 1024.0


func _base() -> CardSetData:
	return CardSets.base_set()


func _card(index: int, variants := {}) -> Card:
	var card := Card.new(_base(), index)
	for key: String in variants:
		card.set(key, variants[key])
	return card


func test_the_same_card_always_has_the_same_creature() -> void:
	for index in [0, 37, 119]:
		var first := CreatureRecipe.for_card(_base(), index).to_array()
		var again := CreatureRecipe.for_card(_base(), index).to_array()
		assert_array(again).is_equal(first)
	# un set caricato a parte, con lo stesso seed, dà le stesse creature
	var copy := CardSetData.new()
	copy.id = _base().id
	copy.card_seed = _base().card_seed
	copy.subject = _base().subject
	copy.place = _base().place
	assert_array(CreatureRecipe.for_card(copy, 12).to_array()) \
			.is_equal(CreatureRecipe.for_card(_base(), 12).to_array())


func test_creatures_differ_across_the_set() -> void:
	var seen := {}
	var bodies := {}
	for index in CardSetData.CARD_COUNT:
		var recipe := CreatureRecipe.for_card(_base(), index)
		seen[recipe.to_array()] = true
		bodies[recipe.body] = true
	assert_int(seen.size()).is_equal(CardSetData.CARD_COUNT)
	assert_int(bodies.size()).is_equal(CreatureRecipe.PART_COUNT)


func test_creatures_use_the_set_palette() -> void:
	var palette := _base().subject.creature_colors
	assert_bool(palette.is_empty()).is_false()
	for index in 20:
		assert_bool(palette.has(CreatureRecipe.for_card(_base(), index).body_color)).is_true()


## Le copie del Duplicatore hanno il timbro "COPIA" (§6.8): un'immagine loro.
func test_holo_shares_the_image_full_art_misprints_and_copies_do_not() -> void:
	var plain := _card(5)
	assert_str(_card(5, {"holo": true}).art_key()).is_equal(plain.art_key())
	assert_str(_card(5).art_key()).is_equal(plain.art_key())
	var others := [_card(5, {"full_art": true}), _card(5, {"misprint": Card.Misprint.NAME}),
			_card(5, {"misprint": Card.Misprint.ART}), _card(6), _card(5, {"is_copy": true})]
	for other: Card in others:
		assert_str(other.art_key()).is_not_equal(plain.art_key())


func test_a_name_misprint_swaps_two_letters_and_nothing_else() -> void:
	for index in CardSetData.CARD_COUNT:
		var card := _card(index, {"misprint": Card.Misprint.NAME})
		var real := card.info().name
		var printed := card.printed_name()
		assert_str(printed).is_not_equal(real)
		assert_int(printed.length()).is_equal(real.length())
		var a := printed.split("")
		var b := real.split("")
		a.sort()
		b.sort()
		assert_array(a).is_equal(b)
		assert_str(card.printed_name()).is_equal(printed)
	assert_str(_card(3).printed_name()).is_equal(_card(3).info().name)


func test_a_stats_misprint_prints_impossible_numbers() -> void:
	var card := _card(40, {"misprint": Card.Misprint.STATS})
	assert_bool(Card.ABSURD_STATS.has(card.printed_stats())).is_true()
	assert_object(card.printed_stats()).is_equal(card.printed_stats())
	var plain := _card(40)
	assert_object(plain.printed_stats()).is_equal(Vector2i(plain.info().attack, plain.info().defense))


func test_holo_lights_only_the_illustration() -> void:
	var area := CardFace.art_area(_card(0))
	var art := Rect2(CardFace.ART_RECT.position / CardFace.SIZE, CardFace.ART_RECT.size / CardFace.SIZE)
	assert_vector(area.position).is_equal_approx(art.position, Vector2.ONE * 0.001)
	assert_vector(area.size).is_equal_approx(art.size, Vector2.ONE * 0.001)
	# Full art: tutta la larghezza tranne il bordo, ma non nome e titolo
	var full := CardFace.art_area(_card(0, {"full_art": true}))
	assert_float(full.size.x).is_greater(0.95)
	assert_float(full.end.y).is_less(0.8)


## La stella dell'Attacco sporge sull'illustrazione: lì i riflessi non devono arrivare (§7.2).
func test_holo_goes_around_the_attack_star() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	add_child(face)
	for variants: Dictionary in [{}, {"full_art": true}]:
		var card := _card(119, variants)
		face.show_card(card)
		var material := ShaderMaterial.new()
		CardFace.set_holo(material, card)
		var badge: Vector3 = material.get_shader_parameter("badge")
		var star: Control = face.get_node("Stats/Attack/Shape")
		var rect := Rect2((star.get_parent() as Node2D).position + (star.get_parent().get_parent() as Node2D).position
				+ star.position, star.size)
		assert_vector(Vector2(badge.x, badge.y)).is_equal_approx(rect.get_center(), Vector2.ONE * 0.5)
		assert_float(badge.z).is_greater_equal(rect.size.x / 2.0)


func test_the_cache_keeps_64_big_images_dropping_the_least_recent() -> void:
	var cache := CardArtCache.new()
	var texture := ImageTexture.new()
	for i in CardArtCache.BIG_LIMIT:
		assert_str(cache.store_big("k%d" % i, texture)).is_empty()
	assert_object(cache.big("k0")).is_not_null()  # k0 ora è la più recente
	assert_str(cache.store_big("new", texture)).is_equal("k1")
	assert_object(cache.big("k1")).is_null()
	assert_object(cache.big("k0")).is_not_null()
	assert_object(cache.big("new")).is_not_null()


func test_small_layers_start_after_the_placeholders_and_are_reused_when_full() -> void:
	var cache := CardArtCache.new()
	assert_int(cache.take_layer("a")).is_equal(CardArtCache.PLACEHOLDER_LAYERS)
	assert_int(cache.take_layer("a")).is_equal(CardArtCache.PLACEHOLDER_LAYERS)
	for i in CardArtCache.SMALL_LIMIT - 1:
		cache.take_layer("k%d" % i)
	assert_int(cache.layers_used()).is_equal(CardArtCache.PLACEHOLDER_LAYERS + CardArtCache.SMALL_LIMIT)
	assert_int(cache.small_layer("a")).is_equal(CardArtCache.PLACEHOLDER_LAYERS)  # "a" è recente
	# la pila è piena: si riusa lo strato della carta vista meno di recente, "k0"
	var k0 := cache.small_layer("k0")
	cache.small_layer("a")
	for i in range(1, CardArtCache.SMALL_LIMIT - 1):
		cache.small_layer("k%d" % i)
	assert_int(cache.take_layer("b")).is_equal(k0)
	assert_int(cache.small_layer("k0")).is_equal(-1)
	assert_int(cache.layers_used()).is_equal(CardArtCache.PLACEHOLDER_LAYERS + CardArtCache.SMALL_LIMIT)


func test_the_pack_in_hand_goes_before_everything() -> void:
	var cache := CardArtCache.new()
	cache.request(_card(1), false)
	cache.request(_card(2), false)
	cache.request(_card(3), true)  # le grandi passano davanti alle piccole
	cache.request(_card(2), false)  # chiesta di nuovo: nessun doppione
	assert_int(cache.pending()).is_equal(3)
	var pack := [_card(10), _card(11), _card(12)]
	for i in range(pack.size() - 1, -1, -1):  # come fa CardArt.prepare
		cache.request(pack[i], true, true)
	var order: Array[String] = []
	while cache.pending() > 0:
		var job := cache.next_job()
		order.append(job.key)
		if job.key == _card(10).art_key():
			assert_bool(job.big).is_true()
	assert_array(order).is_equal([_card(10).art_key(), _card(11).art_key(), _card(12).art_key(),
			_card(3).art_key(), _card(1).art_key(), _card(2).art_key()])
	assert_object(cache.next_job()).is_null()


func test_a_ready_card_is_not_requested_again() -> void:
	var cache := CardArtCache.new()
	var card := _card(7)
	cache.take_layer(card.art_key())
	cache.request(card, false)
	assert_int(cache.pending()).is_equal(0)
	cache.request(card, true)  # la grande manca ancora
	assert_int(cache.pending()).is_equal(1)


func test_memory_stays_in_budget() -> void:
	# RGBA8 con le mipmap: un terzo in più
	var big := CardArtCache.BIG_LIMIT * CardArt.BIG_SIZE.x * CardArt.BIG_SIZE.y * 4 * 4.0 / 3.0 / MB
	var small := (CardArtCache.PLACEHOLDER_LAYERS + CardArtCache.SMALL_LIMIT) \
			* CardArt.SMALL_SIZE.x * CardArt.SMALL_SIZE.y * 4 * 4.0 / 3.0 / MB
	assert_float(big).is_less_equal(128.0 + 0.5)
	assert_float(small).is_between(150.0, 165.0)


func test_card_art_waits_without_a_video_card() -> void:
	# nei test (headless) non si fotografa: le richieste restano in coda e si ha null
	var card := _card(99)
	assert_object(CardArt.big_texture(card)).is_null()
	assert_bool(CardArt.is_ready(card)).is_false()
	assert_int(CardArt.pending()).is_greater(0)


func test_the_card_face_has_its_named_nodes() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	for path in ["Window/Art", "Window/ArtBlank", "Frame", "FullArtShade", "Name", "Type/Disc", "Stats/Attack/Value",
			"Stats/Defense/Value", "Stars", "BigStars", "Number", "Title", "FullArtStatsSpot", "CopyStamp"]:
		assert_object(face.get_node_or_null(path)).override_failure_message("manca " + path).is_not_null()
	for element in CardSetData.Element.size():
		assert_object(face.get_node_or_null("Type/Glyph%d" % element)).is_not_null()
	for marker in face.find_children("*", "Marker2D", true, false):
		assert_str(marker.editor_description).is_not_empty()
	assert_object(face.size).is_equal(Vector2(CardFace.SIZE))


func test_the_card_face_prints_what_the_card_says() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	add_child(face)
	var card := _card(63, {"misprint": Card.Misprint.STATS})
	face.show_card(card)
	assert_str((face.get_node("Name") as Label).text).is_equal(card.printed_name())
	assert_str((face.get_node("Stats/Attack/Value") as Label).text).is_equal(str(card.printed_stats().x))
	assert_str((face.get_node("Number") as Label).text).is_equal("CON 64/120")
	var visible_stars := (face.get_node("Stars") as Node).get_children() \
			.filter(func(s: CanvasItem) -> bool: return s.visible).size()
	assert_int(visible_stars).is_equal(card.rarity() + 1)
	face.show_card(_card(63, {"full_art": true}))
	assert_bool((face.get_node("Frame") as CanvasItem).visible).is_false()
	assert_bool((face.get_node("BigStars") as CanvasItem).visible).is_true()
	# Il timbro "COPIA" solo sulle copie del Duplicatore (§6.8).
	var stamp := face.get_node("CopyStamp") as Label
	assert_bool(stamp.visible).is_false()
	face.show_card(_card(63, {"is_copy": true}))
	assert_bool(stamp.visible).is_true()
	face.show_placeholder(card.rarity())
	assert_bool(stamp.visible).is_false()


func test_creature_parts_stay_under_the_triangle_budget() -> void:
	# art-style §7: al massimo 3.000 triangoli per creatura; la più pesante è fatta con le
	# parti più pesanti di ogni tipo
	var parts: Node = auto_free((load(PARTS) as PackedScene).instantiate())
	var heaviest := 0
	for kind in ["body", "eyes", "mouth", "horn"]:
		var worst := 0
		for i in CreatureRecipe.PART_COUNT:
			worst = maxi(worst, _triangles(parts.get_node("%s_%d" % [kind, i])))
		heaviest += worst * (2 if kind == "horn" else 1)
	for part in ["arm", "arm", "foot", "foot", "brow", "brow", "belly"]:
		heaviest += _triangles(parts.get_node(part))
	assert_int(heaviest).is_less_equal(3000)


func test_the_studio_builds_a_creature_from_shared_parts() -> void:
	var studio: CreatureStudio = auto_free((load(STUDIO) as PackedScene).instantiate())
	add_child(studio)
	var recipe := CreatureRecipe.for_card(_base(), 9)
	studio.show_recipe(recipe, false, float(CardFace.SIZE.y) / CardFace.SIZE.x)
	var creature := studio.get_node("Creature")
	var meshes := creature.find_children("*", "MeshInstance3D", true, false)
	assert_int(meshes.size()).is_greater(5)
	var parts := studio.get_node("Parts")
	var body := parts.get_node("body_%d" % recipe.body) as MeshInstance3D
	assert_bool(meshes.any(func(m: MeshInstance3D) -> bool: return m.mesh == body.mesh)).is_true()
	# rifatta, non si accumulano parti
	studio.show_recipe(recipe, true, float(CardFace.SIZE.y) / CardFace.SIZE.x)
	assert_int(creature.find_children("*", "MeshInstance3D", true, false).size()).is_equal(meshes.size())


func _triangles(node: Node) -> int:
	var mesh := (node as MeshInstance3D).mesh
	var count := 0
	for surface in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(surface)
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		count += indices.size() / 3 if not indices.is_empty() else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
	return count


func test_every_set_has_its_five_accessories_and_background_modeled() -> void:
	var parts: Node3D = (load(SET_PARTS) as PackedScene).instantiate()
	for card_set in CardSets.all():
		var names: Array[String] = [card_set.place.background_part()]
		for accessory in SetSubject.ACCESSORY_COUNT:
			names.append(card_set.subject.accessory_part(accessory))
		for part_name in names:
			assert_object(parts.get_node_or_null(part_name)).override_failure_message(part_name).is_instanceof(MeshInstance3D)
	parts.free()


func test_a_creature_wears_an_accessory_of_its_set_over_its_background() -> void:
	var card_set := CardSets.find("PAR")
	var worn := {}
	for index in 40:
		var recipe := CreatureRecipe.for_card(card_set, index)
		assert_str(recipe.accessory_part).starts_with("accessory_par_")
		assert_str(recipe.background_part).is_equal("background_par")
		worn[recipe.accessory_part] = true
	assert_int(worn.size()).is_equal(SetSubject.ACCESSORY_COUNT)


func test_the_frame_is_the_same_for_every_set_and_takes_the_rarity_color() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	add_child(face)
	for card_set in CardSets.all():
		var card := Card.new(card_set, 10)
		face.show_card(card)
		assert_bool((face.get_node("Frame") as CanvasItem).visible).is_true()
		assert_bool((face.get_node("FullArtShade") as CanvasItem).visible).is_false()
		var panel := face.get_theme_stylebox("panel") as StyleBoxFlat
		assert_object(panel.bg_color).is_equal(CardFace.RARITY_COLORS[card.rarity()])


## Una Leggendaria unica si riconosce a colpo d'occhio: color notte coi testi d'oro (§7.5).
func test_a_unique_legendary_does_not_look_like_a_legendary() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	add_child(face)
	var panel := face.get_theme_stylebox("panel") as StyleBoxFlat
	face.show_card(Card.new(CardSets.unique_set(), 0))
	assert_object(panel.bg_color).is_equal(CardFace.UNIQUE_COLOR)
	assert_str((face.get_node("Number") as Label).text).is_equal("UNI 1/5")
	face.show_card(_card(118))
	assert_object(panel.bg_color).is_equal(CardFace.RARITY_COLORS[CardSetData.Rarity.LEGENDARY])
	assert_object((face.get_node("Name") as Label).get_theme_color("font_color")).is_equal(Color.WHITE)


## Il testo si rimpicciolisce finché ci sta, ma resta leggibile (§7.2).
func test_the_longest_names_and_titles_fit_in_every_language() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	add_child(face)
	var before := TranslationServer.get_locale()
	for locale: String in ["it", "en", "es", "fr", "de", "pt_BR"]:
		TranslationServer.set_locale(locale)
		for card_set in CardSets.all() + [CardSets.unique_set()]:
			for index in range(0, card_set.card_count(), 1 if card_set.is_unique() else 3):
				face.show_card(Card.new(card_set, index))
				for path: String in ["Name", "Title", "Number"]:
					var label := face.get_node(path) as Label
					var size := label.get_theme_font_size("font_size")
					var width := label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
					assert_float(width).override_failure_message("%s: %s" % [locale, label.text]).is_less_equal(label.size.x)
					assert_int(size).override_failure_message("%s: %s" % [locale, label.text]) \
							.is_greater_equal(44 if path == "Name" else 18)
	TranslationServer.set_locale(before)


func test_the_illustration_always_covers_the_window() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	add_child(face)
	for drawn: bool in [false, true]:
		face.drawn = drawn
		for variants: Dictionary in [{}, {"full_art": true}, {"misprint": Card.Misprint.ART},
				{"full_art": true, "misprint": Card.Misprint.ART}]:
			face.show_card(_card(118, variants))
			var art := face.get_node("Window/Art") as Control
			var window := face.get_node("Window") as Control
			assert_bool(art.get_rect().encloses(Rect2(Vector2.ZERO, window.size))) \
					.override_failure_message("%s %s" % [drawn, variants]).is_true()


## Dalla Rara in su, e mai sopra la colonna con tipo, stelle, Attacco e Difesa (§7.2).
func test_the_creature_leaves_the_window_only_where_it_may() -> void:
	var face: CardFace = auto_free((load(FACE) as PackedScene).instantiate())
	add_child(face)
	face.drawn = true
	face.overflow = PlaceholderTexture2D.new()
	var overflow := face.get_node("Frame/Overflow") as Control
	var creature := overflow.get_node("Creature") as Control
	face.show_card(_card(0))
	assert_bool(overflow.visible).is_false()
	face.show_card(_card(82))
	assert_bool(overflow.is_visible_in_tree()).is_true()
	assert_bool(overflow.clip_contents).is_true()
	assert_float(overflow.position.x).is_greater_equal(CardFace.ART_RECT.position.x)
	# la creatura che esce combacia con quella dentro la finestra
	assert_object(Rect2(overflow.position + creature.position, creature.size)).is_equal(CardFace.PICTURE_RECT)
	for variants: Dictionary in [{"misprint": Card.Misprint.ART}]:
		face.show_card(_card(82, variants))
		assert_bool(overflow.visible).is_false()
	face.show_card(_card(118, {"full_art": true}))
	assert_bool(overflow.is_visible_in_tree()).is_false()


func test_every_illustration_belongs_to_a_card_and_has_its_proportions() -> void:
	var found := 0
	for card_set in CardSets.all() + [CardSets.unique_set()]:
		for index in card_set.card_count():
			for overflow: bool in [false, true]:
				var path := CardArt.illustration_path(card_set, index, overflow)
				if not ResourceLoader.exists(path):
					continue
				found += 1
				if overflow:
					assert_bool(ResourceLoader.exists(CardArt.illustration_path(card_set, index))) \
							.override_failure_message(path).is_true()
				var size := (load(path) as Texture2D).get_size()
				assert_float(size.y / size.x).override_failure_message(path) \
						.is_equal_approx(CardFace.SIZE.y / CardFace.SIZE.x, 0.01)
	var files := 0
	for folder in DirAccess.get_directories_at(CardArt.ILLUSTRATIONS):
		for file in DirAccess.get_files_at(CardArt.ILLUSTRATIONS + folder):
			files += int(file.get_extension() == "webp")
	assert_int(found).is_equal(files)
	assert_int(found).is_greater(0)


func test_the_style_changes_how_the_creature_is_photographed() -> void:
	var studio: CreatureStudio = auto_free((load(STUDIO) as PackedScene).instantiate())
	add_child(studio)
	var filter := studio.get_node("StyleFilter") as MeshInstance3D
	studio.show_recipe(CreatureRecipe.for_card(CardSets.base_set(), 3), false, 1.4)
	assert_bool(filter.visible).is_false()
	studio.show_recipe(CreatureRecipe.for_card(CardSets.find("ELE"), 3), false, 1.4)
	assert_bool(filter.visible).is_true()
	assert_int((filter.get_surface_override_material(0) as ShaderMaterial).get_shader_parameter("style")) \
			.is_equal(CardSetData.Style.PIXEL)
	# il Museo non filtra: rifà la creatura in marmo, con corna e accessorio d'oro
	studio.show_recipe(CreatureRecipe.for_card(CardSets.find("DIV"), 3), false, 1.4)
	assert_bool(filter.visible).is_false()
	var materials := {}
	for part: MeshInstance3D in studio.get_node("Creature").get_children():
		var part_name: String = part.get_meta("part")
		if part_name.begins_with("accessory_") or part_name.begins_with("horn_"):
			assert_object(part.material_override).is_equal(CreatureStudio.GOLD)
		elif part_name.begins_with("body_"):
			assert_object(part.material_override).is_equal(CreatureStudio.MARBLE)
		materials[part.material_override] = true
	assert_bool(materials.has(CreatureStudio.GOLD)).is_true()
