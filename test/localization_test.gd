extends GdUnitTestSuite
## Le sei lingue del lancio (SPEC §11): i file sono completi, nessun testo è scritto fuori da lì,
## i caratteri hanno tutte le lettere e la lingua si cambia mentre si gioca.

const LANGUAGES := ["it", "en", "es", "fr", "de", "pt_BR"]
const FONTS: Array[String] = [
	"res://assets/fonts/hand.tres", "res://assets/fonts/receipt.tres", "res://assets/fonts/card.tres",
	"res://assets/fonts/pack_comic.tres", "res://assets/fonts/pack_pixel.tres",
	"res://assets/fonts/pack_museum.tres",
]
## Le lettere con segni di ogni lingua, anche quelle che nessun testo usa ancora.
const ALPHABETS := {
	"it": "àèéìíîòóùúÀÈÉÌÒÙ", "es": "áéíóúüñÁÉÍÓÚÜÑ¿¡«»ºª", "fr": "àâæçéèêëîïôœùûüÿÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸ«»’°",
	"de": "äöüßÄÖÜ„“”–", "pt_BR": "áâãàçéêíóôõúÁÂÃÀÇÉÊÍÓÔÕÚºª",
}
## Testi di prova nelle scene, riscritti dagli script prima di vedersi, e il nome del gioco.
const SCENE_SAMPLES: Array[String] = ["Steal&Sleeve", "Nome", "Name", "Value", "Number", "Title",
	"5 CARTE", "5 CARTE!", "5 carte (giuro)"]

var _previous_locale := ""
var _all_texts := {}


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)


func test_text_changes_between_italian_and_english() -> void:
	TranslationServer.set_locale("it")
	assert_str(tr("MENU_PLACEHOLDER")).is_equal("Il gioco è in costruzione")
	TranslationServer.set_locale("en")
	assert_str(tr("MENU_PLACEHOLDER")).is_equal("The game is under construction")


func test_every_launch_language_has_the_placeholder() -> void:
	for code in ["it", "en", "es", "fr", "de", "pt_BR"]:
		TranslationServer.set_locale(code)
		assert_str(tr("MENU_PLACEHOLDER")).override_failure_message(code).is_not_equal("MENU_PLACEHOLDER")


func test_system_language_is_picked_for_the_game() -> void:
	var pick := func(l: String) -> String: return load("res://scripts/autoload/settings.gd").pick_language(l)
	assert_str(pick.call("it_IT")).is_equal("it")
	assert_str(pick.call("pt_BR")).is_equal("pt_BR")
	assert_str(pick.call("pt_PT")).is_equal("pt_BR")
	assert_str(pick.call("de")).is_equal("de")
	assert_str(pick.call("ja_JP")).is_equal("en")


# --- I file delle lingue ---


func test_every_key_has_a_text_in_every_language() -> void:
	var seen := {}
	var wrong: Array[String] = []
	for path in _csv_paths():
		var file := FileAccess.open(path, FileAccess.READ)
		assert_array(Array(file.get_csv_line())).override_failure_message(path) \
				.is_equal(["keys"] + LANGUAGES)
		while not file.eof_reached():
			var row := file.get_csv_line()
			if row.size() == 1 and row[0].is_empty():
				continue
			if row.size() != LANGUAGES.size() + 1:
				wrong.append("%s: %s ha %d colonne" % [path.get_file(), row[0], row.size()])
				continue
			if seen.has(row[0]):
				wrong.append("%s: %s è doppia" % [path.get_file(), row[0]])
			seen[row[0]] = true
			for i in LANGUAGES.size():
				var text := row[i + 1]
				if text.strip_edges().is_empty():
					wrong.append("%s: manca in %s" % [row[0], LANGUAGES[i]])
				elif text != text.strip_edges() or text.contains("  "):
					wrong.append("%s: spazi di troppo in %s" % [row[0], LANGUAGES[i]])
	assert_array(wrong).is_empty()
	assert_int(seen.size()).is_greater(900)


func test_placeholders_are_the_same_in_every_language() -> void:
	var wrong: Array[String] = []
	for key: String in _texts():
		var texts: Dictionary = _texts()[key]
		for language: String in LANGUAGES:
			if _placeholders(texts[language]) != _placeholders(texts["it"]):
				wrong.append("%s in %s: %s" % [key, language, texts[language]])
	assert_array(wrong).is_empty()


func test_every_key_used_in_the_game_is_in_the_files() -> void:
	var keys := _texts()
	var literal := RegEx.create_from_string('"([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)"')
	var missing := {}
	var found := 0
	for path in _files("res://scripts", ["gd"]) + _files("res://scenes", ["tscn"]) + _files("res://data", ["tres"]):
		for hit in literal.search_all(_without_comments(path)):
			found += 1
			if not keys.has(hit.get_string(1)):
				missing[hit.get_string(1)] = path
	assert_dict(missing).is_empty()
	assert_int(found).is_greater(500)


func test_keys_built_from_a_set_are_in_the_files() -> void:
	var missing := {}
	var check := func(key: String) -> void:
		if not _texts().has(key):
			missing[key] = true
	for card_set in _all_sets():
		if card_set.place == null:
			check.call("SET_NAME_%s" % card_set.id)
		else:
			check.call(card_set.subject.name_key())
			check.call(card_set.place.name_key())
		for title in mini(10, card_set.card_count()):
			check.call(card_set.title_key(title))
		for index in card_set.card_count():
			var quip := card_set.quip_key(index)
			if not quip.is_empty():
				check.call(quip)
	for id in Achievements.all():
		if not id.begins_with(Achievements.SET_PREFIX):
			check.call("ACHIEVEMENT_" + id.to_upper())
		check.call("ACHIEVEMENT_%s_JOKE" % id.to_upper())
	for key: String in GameSettings.FIELDS:
		if GameSettings.FIELDS[key].tab == GameSettings.HIDDEN:
			continue
		check.call("SETTING_" + key.to_upper())
	assert_dict(missing).is_empty()


func test_no_text_is_written_outside_the_files() -> void:
	var wrong: Array[String] = []
	var in_scene := RegEx.create_from_string('(?m)^(?:text|tooltip_text|placeholder_text|title) = "((?:[^"\\\\]|\\\\.)*)"')
	for path in _files("res://scenes", ["tscn"]):
		for hit in in_scene.search_all(FileAccess.get_file_as_string(path)):
			if _is_untranslated(hit.get_string(1)) and not hit.get_string(1) in SCENE_SAMPLES:
				wrong.append("%s: %s" % [path.get_file(), hit.get_string(1)])
	var set_text := RegEx.create_from_string('\\b(?:text|tooltip_text|placeholder_text)(?: as \\w+\\))? *\\+?= .*')
	var node_path := RegEx.create_from_string('(?:get|get_node|find_child|label_for|is_action_\\w+)\\("[^"]*"|\\["\\w+"\\]')
	var literal := RegEx.create_from_string('"((?:[^"\\\\]|\\\\.)*)"')
	for path in _files("res://scripts", ["gd"]):
		if path.begins_with("res://scripts/sandbox/"):
			continue
		for line in set_text.search_all(_without_comments(path)):
			for hit in literal.search_all(node_path.sub(line.get_string(), "", true)):
				if _is_untranslated(hit.get_string(1)):
					wrong.append("%s: %s" % [path.get_file(), hit.get_string(1)])
	assert_array(wrong).is_empty()


# --- I nomi inventati ---


func test_invented_names_are_the_same_in_every_language() -> void:
	var names := {}
	for language: String in LANGUAGES:
		TranslationServer.set_locale(language)
		var here: Array[String] = [CityNames.name_of(1, 7), CityNames.name_of(2, 7), CityNames.name_of(5, 99)]
		for card_set in _all_sets():
			for index in card_set.card_count():
				here.append(card_set.card(index).name)
		names[language] = here
	for language: String in LANGUAGES:
		assert_array(names[language]).override_failure_message(language).is_equal(names["it"])


# --- I caratteri ---


## Senza chiedere niente al sistema: su un altro computer il carattere di riserva non c'è.
func test_every_font_has_every_letter() -> void:
	var letters := {}
	for key: String in _texts():
		for language: String in LANGUAGES:
			for letter: String in _texts()[key][language]:
				letters[letter] = true
	for letter in "0123456789.,:;+-−×·/%€°★▲▼◀▶⚠✦✗✓\u00a0" + "".join(ALPHABETS.values()):
		letters[letter] = true
	for path in FONTS:
		var font := load(path) as Font
		var missing := ""
		for letter: String in letters:
			if letter != "\n" and not font.has_char(letter.unicode_at(0)):
				missing += letter
		assert_str(missing).override_failure_message("%s non ha: %s" % [path, missing]).is_empty()


func test_no_scene_uses_a_font_of_the_system() -> void:
	for path in _files("res://scenes", ["tscn"]) + _files("res://scripts", ["gd"]) + _files("res://assets", ["tres"]):
		assert_bool(FileAccess.get_file_as_string(path).contains("SystemFont")) \
				.override_failure_message(path).is_false()


# --- Numeri e tasti ---


func test_numbers_follow_the_language() -> void:
	var expected := {
		"it": ["12.500", "2,5", "80%", "×0,85"], "en": ["12,500", "2.5", "80%", "×0.85"],
		"es": ["12.500", "2,5", "80%", "×0,85"], "fr": ["12\u00a0500", "2,5", "80\u00a0%", "×0,85"],
		"de": ["12.500", "2,5", "80\u00a0%", "×0,85"], "pt_BR": ["12.500", "2,5", "80%", "×0,85"],
	}
	for language: String in LANGUAGES:
		TranslationServer.set_locale(language)
		assert_array([NumberText.thousands(12500), NumberText.decimal("2.5"), NumberText.percent("80"),
				NumberText.factor(0.85)]).override_failure_message(language).is_equal(expected[language])


func test_key_names_follow_the_language() -> void:
	TranslationServer.set_locale("de")
	assert_str(_key(KEY_SPACE)).is_equal("Leertaste")
	assert_str(_key(KEY_E)).is_equal("E")
	assert_str(_mouse(MOUSE_BUTTON_LEFT)).is_equal("Linksklick")
	assert_str(_key(KEY_UP)).is_equal("Pfeil hoch")
	assert_str(_mouse(MOUSE_BUTTON_XBUTTON1)).is_equal("Maus 4")
	assert_str(_mouse(MOUSE_BUTTON_WHEEL_UP)).is_equal("Mausrad hoch")
	TranslationServer.set_locale("it")
	assert_str(_key(KEY_SPACE)).is_equal("Spazio")


func _key(code: Key) -> String:
	var event := InputEventKey.new()
	event.physical_keycode = code
	return InputKeys.event_label(event)


func _mouse(button: MouseButton) -> String:
	var event := InputEventMouseButton.new()
	event.button_index = button
	return InputKeys.event_label(event)


# --- Il testo ci sta ---


func test_signs_never_leave_their_board() -> void:
	var texts := {
		"cutout_base.tscn": PartyGuests.LIST.values().map(func(entry: Array) -> String: return entry[3]),
		"sign.tscn": ["SIGN_OPEN", "SHOP_CLOSED"],
	}
	var wrong: Array[String] = []
	var found := 0
	for path in _files("res://scenes", ["tscn"]):
		if not FileAccess.get_file_as_string(path).contains("fitted_sign.gd"):
			continue
		var scene: Node = auto_free((load(path) as PackedScene).instantiate())
		add_child(scene)
		for sign_text: FittedSign in scene.find_children("*", "FittedSign", true, false):
			found += 1
			for language: String in LANGUAGES:
				TranslationServer.set_locale(language)
				var shown: Array = texts.get(path.get_file(), [sign_text.text])
				if path.get_file().begins_with("trophy_"):
					shown = [tr("TROPHY_PLATE") % ["Mirtavento", 1234]]
				for text: String in shown:
					sign_text.show_text(text)
					if not sign_text.fits():
						wrong.append("%s in %s: %s" % [path.get_file(), language, tr(text)])
	assert_array(wrong).is_empty()
	assert_int(found).is_greater(10)


func test_a_sign_is_written_big_again_when_the_language_allows_it() -> void:
	TranslationServer.set_locale("it")
	var board: Node = auto_free((load("res://scenes/city/visual/shop_door.tscn") as PackedScene).instantiate())
	add_child(board)
	var words := board.get_node("Panel/ClosedSign/Words") as FittedSign
	var full := words.font_size
	TranslationServer.set_locale("de")
	assert_int(words.font_size).is_less(full)
	TranslationServer.set_locale("it")
	assert_int(words.font_size).is_equal(full)


func test_the_screens_have_room_for_every_language() -> void:
	var wrong: Array[String] = []
	for language: String in LANGUAGES:
		TranslationServer.set_locale(language)
		var settings: SettingsSheet = auto_free(SettingsSheet.new())
		add_child(settings)
		for tab in GameSettings.TABS:
			settings.open(tab)
			await _settle()
			wrong.append_array(_cut_texts(settings, "%s, impostazioni %s" % [language, tab]))
		settings.close()
		var menu: Node = auto_free((load("res://scenes/ui/main_menu.tscn") as PackedScene).instantiate())
		add_child(menu)
		await _settle()
		wrong.append_array(_cut_texts(menu, language + ", menu"))
		var tablet: Tablet = auto_free(Tablet.new())
		add_child(tablet)
		var run := Run.new_game(61)
		run.close_shops()
		run.arrive_home()
		run.close_report()
		run.money = 80_000_000_00
		run.backroom_level = 4
		for tab: int in Tablet.Tab.values():
			tablet.open(run, tab, true)
			await _settle()
			wrong.append_array(_cut_texts(tablet, "%s, tablet %d" % [language, tab]))
		var deed_sheet: DeedSheet = auto_free(DeedSheet.new())
		add_child(deed_sheet)
		var deed := Deed.new()
		deed.day = 98
		deed.stats.money_earned = 91_234_567_00
		deed_sheet.show_deed(deed, DeedSheet.Mode.CHOICE)
		deed_sheet.press()
		await _settle()
		wrong.append_array(_cut_texts(deed_sheet, language + ", rogito"))
	assert_array(wrong).is_empty()


## Sullo scontrino nome e valore stanno sulla stessa riga, uno per lato: non si toccano.
func test_names_and_values_do_not_touch_on_the_receipt() -> void:
	var report := DayReport.new()
	report.day = 23
	report.packs_home = 1430
	report.boxes_home = 12
	report.gang_packs = 1200
	report.thieves_caught = 3
	report.vehicle_income = 9_342_000_00
	report.customers_income = 9_061_200_00
	report.auction_income = 1_185_000_00
	report.spent_at_counter = 80_000_00
	report.ejected_from.assign(["Bottega delle Carte"])
	var wrong: Array[String] = []
	for language: String in LANGUAGES:
		TranslationServer.set_locale(language)
		var receipt: DayReceipt = auto_free(DayReceipt.new())
		add_child(receipt)
		receipt.show_report(report)
		receipt.print_all()
		await _settle()
		for row: Control in receipt.find_children("*", "Control", true, false):
			if row.get_class() != "Control" or row.get_child_count() < 2 or not row.get_child(1) is Label:
				continue
			var both := 0.0
			for label: Label in row.get_children().slice(0, 2):
				both += _written_width(label)
			if row.size.x > 0.0 and both > row.size.x:
				wrong.append("%s: %s %s" % [language, row.get_child(0).text, row.get_child(1).text])
	assert_array(wrong).is_empty()


## Le Polaroid (§2.3): la scritta a penna sta sul bordo bianco, sulla Bacheca e in primo piano.
func test_polaroid_captions_stay_on_the_white_edge() -> void:
	var sheet: Node3D = auto_free((load("res://scenes/home/visual/polaroid.tscn") as PackedScene).instantiate())
	var hung := sheet.get_node("Caption") as Label3D
	var wrong: Array[String] = []
	for language: String in LANGUAGES:
		TranslationServer.set_locale(language)
		for moment: Polaroid.Moment in Polaroid.CAPTIONS:
			for city in [1, 2]:
				var photo := Polaroid.new(moment)
				photo.day = 128
				photo.city = city
				var lines := Cartoleria.hand_font().get_multiline_string_size(photo.caption(),
						HORIZONTAL_ALIGNMENT_CENTER, hung.width, hung.font_size)
				if lines.x > hung.width or lines.y > Cartoleria.hand_font().get_height(hung.font_size) * 2.5:
					wrong.append("%s, appesa: %s" % [language, photo.caption()])
				for width: float in [PinBoardPanel.BOX_PRINT_WIDTH, PinBoardPanel.PRINT_WIDTH, PinBoardPanel.ZOOM_WIDTH]:
					var shown: PolaroidPrint = auto_free(PolaroidPrint.of(photo, null, width))
					add_child(shown)
					var words := shown.get_node("Caption") as Label
					if words.get_line_count() > 2 or words.get_minimum_size().y > width * 0.27:
						wrong.append("%s, larga %d: %s" % [language, width, photo.caption()])
	assert_array(wrong).is_empty()


## La scheda dell'accessibilità e i tasti, anche col testo al 150% in una finestra piccola.
func test_new_settings_fit_in_every_language() -> void:
	var wrong: Array[String] = []
	for stage_size: Vector2 in [Vector2(1280, 720), Vector2(853, 480)]:
		var stage: Control = auto_free(Control.new())
		add_child(stage)
		stage.size = stage_size
		for language: String in LANGUAGES:
			TranslationServer.set_locale(language)
			var settings: SettingsSheet = auto_free(SettingsSheet.new())
			stage.add_child(settings)
			for tab in ["accessibility", "controls"]:
				settings.open(tab)
				if tab == "controls":
					settings.key_list.wait_for("coin")
				await _settle()
				wrong.append_array(_cut_texts(settings, "%s, %s, %s" % [language, tab, stage_size]))
			settings.close()
	assert_array(wrong).is_empty()


func _settle() -> void:
	for i in 3:
		await get_tree().process_frame


func _written_width(label: Control) -> float:
	var text: String = label.atr(label.get("text"))
	return label.get_theme_font("font").get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1,
			label.get_theme_font_size("font_size")).x


## Le scritte più larghe del loro posto, o che escono di lato dal foglio che le contiene.
func _cut_texts(root: Node, where: String) -> Array[String]:
	var out: Array[String] = []
	for label: Label in root.find_children("*", "Label", true, false):
		if not label.is_visible_in_tree() or label.text.is_empty():
			continue
		var line := "%s: %s" % [where, label.atr(label.text)]
		if label.autowrap_mode == TextServer.AUTOWRAP_OFF and _written_width(label) > label.size.x + 2.0:
			out.append(line)
			continue
		var sheet := label.get_parent()
		while sheet is Control and not (sheet is PanelContainer or sheet is ScrollContainer or sheet.clip_contents):
			sheet = sheet.get_parent()
		if sheet is Control:
			var inside: Rect2 = sheet.get_global_transform().affine_inverse() * label.get_global_transform() \
					* Rect2(Vector2.ZERO, label.size)
			if inside.position.x < -2.0 or inside.end.x > sheet.size.x + 2.0:
				out.append(line)
	return out


# --- Cambiare lingua mentre si gioca ---


func test_settings_are_rewritten_when_the_language_changes() -> void:
	TranslationServer.set_locale("it")
	var sheet: SettingsSheet = auto_free(SettingsSheet.new())
	add_child(sheet)
	sheet.open("audio")
	var value := func() -> String: return (sheet.control("master_volume").get_node("Value") as Label).text
	assert_str(value.call()).not_contains("\u00a0")
	TranslationServer.set_locale("fr")
	await await_idle_frame()
	await await_idle_frame()
	assert_str(value.call()).ends_with("\u00a0%")
	assert_str(sheet.current_tab()).is_equal("audio")


func test_settings_stay_where_they_were_scrolled() -> void:
	TranslationServer.set_locale("it")
	var sheet: SettingsSheet = auto_free(SettingsSheet.new())
	add_child(sheet)
	sheet.open("controls")
	await _settle()
	var scroll := sheet.find_child("Scroll", true, false) as ScrollContainer
	scroll.scroll_vertical = 200
	assert_int(scroll.scroll_vertical).is_equal(200)
	TranslationServer.set_locale("de")
	await _settle()
	assert_int(scroll.scroll_vertical).is_equal(200)


func test_big_cards_are_made_again_in_the_new_language() -> void:
	var cache := CardArtCache.new()
	var set_data := CardSets.base_set()
	var cards: Array[Card] = []
	for index in 2:
		var card := Card.new()
		card.card_set = set_data
		card.index = index
		cards.append(card)
		cache.store_big(card.art_key(), PlaceholderTexture2D.new(), card)
	cache.redo_big()
	assert_int(cache.pending()).is_equal(2)
	var job := cache.next_job()
	assert_bool(job.big).is_true()
	# per prima l'ultima usata: è quella che si sta guardando, e intanto resta quella di prima
	assert_object(job.card).is_same(cards[1])
	assert_object(cache.big(cards[1].art_key())).is_not_null()


# --- Attrezzi ---


func _csv_paths() -> PackedStringArray:
	return _files("res://localization", ["csv"])


## Chiave → lingua → testo, da tutti i file.
func _texts() -> Dictionary:
	if _all_texts.is_empty():
		for path in _csv_paths():
			var file := FileAccess.open(path, FileAccess.READ)
			file.get_csv_line()
			while not file.eof_reached():
				var row := file.get_csv_line()
				if row.size() != LANGUAGES.size() + 1:
					continue
				var texts := {}
				for i in LANGUAGES.size():
					texts[LANGUAGES[i]] = row[i + 1]
				_all_texts[row[0]] = texts
	return _all_texts


## I segnaposto di un testo, in ordine: "%d", "%s", "%02d", "%%".
func _placeholders(text: String) -> Array[String]:
	var out: Array[String] = []
	for hit in RegEx.create_from_string("%[-+0-9.]*[a-zA-Z%]").search_all(text):
		out.append(hit.get_string())
	return out


## Vero se `text` ha una parola e non è una chiave dei file, né l'inizio di una ("SETTING_").
func _is_untranslated(text: String) -> bool:
	if text.ends_with("_") and _texts().keys().any(func(key: String) -> bool: return key.begins_with(text)):
		return false
	var words := RegEx.create_from_string("%[-+0-9.]*[a-zA-Z%]|\\\\.").sub(text, " ", true)
	return RegEx.create_from_string("\\p{L}{2,}").search(words) != null and not _texts().has(text)


## Il testo di un file, senza le righe di commento degli script.
func _without_comments(path: String) -> String:
	return RegEx.create_from_string("(?m)^\\s*#.*$").sub(FileAccess.get_file_as_string(path), "", true)


func _files(dir: String, extensions: Array) -> PackedStringArray:
	var out := PackedStringArray()
	for name in DirAccess.get_files_at(dir):
		if name.get_extension() in extensions:
			out.append(dir.path_join(name))
	for name in DirAccess.get_directories_at(dir):
		out.append_array(_files(dir.path_join(name), extensions))
	return out


## Gli 11 set e uno rimescolato per ogni chi e ogni dove, come nei salvataggi vecchi.
func _all_sets() -> Array[CardSetData]:
	var out := CardSets.all()
	out.append(CardSets.unique_set())
	for i in CardSets.IDS.size():
		out.append(CardSets.find(CardSets.city_id(CardSets.IDS[i], 2, CardSets.IDS[(i + 3) % 11], 1, i)))
	return out
