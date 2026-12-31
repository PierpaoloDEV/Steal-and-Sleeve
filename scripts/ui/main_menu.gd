class_name MainMenu
extends Control
## Il menu principale nello stile Cartoleria (SPEC §10, §12.5): sopra il
## video della città (`MenuBackdrop`), a sinistra un quaderno a righe con il titolo e le voci (Continua,
## Nuova partita, Impostazioni, Esci); a destra le 3 partite su schede attaccate col nastro. Una scheda piena
## dice città, giorno, soldi, percentuale della villa e tempo di gioco, e si continua o si
## cancella (con conferma); una vuota comincia una partita nuova. All'apertura i fogli cadono
## uno dopo l'altro e si raddrizzano.
## Il menu non avvia niente da solo: chiede a chi lo mostra con i suoi segnali.

## Riprendi la partita `slot`.
signal continue_requested(slot: int)
## Comincia una partita nuova nella partita `slot`, che è vuota.
signal new_requested(slot: int)
signal quit_requested

const SLOT_COUNT := SaveFiles.SLOT_COUNT
const NOTEBOOK_SIZE := Vector2(480, 600)
const CARD_WIDTH := 500.0
const LINE_SPACING := 40.0
## Tra il quaderno e le schede: il più largo possibile, per vedere la città in mezzo, ma non oltre questi limiti
## e sempre con un po' di spazio ai lati.
const GAP_LEAST := 90.0
const GAP_MOST := 460.0
const SIDE_ROOM := 45.0

## I file delle partite; i test ne passano altri.
var files: SaveFiles

var _notebook: PanelContainer
var _cards: Array[PanelContainer] = []
var _continue: Button
var _new: Button
var _confirm: ConfirmNote
var _settings: SettingsSheet
var _erasing := 0


func _ready() -> void:
	Audio.music.listen({PlaceMusic.MENU: 0.0})
	if files == null:
		files = SaveSystem.files
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = Cartoleria.theme()
	_build()
	refresh()
	# I fogli cadono quando i contenitori li hanno già messi al loro posto.
	await get_tree().process_frame
	if is_inside_tree():
		Cartoleria.drop_in([_notebook] + _cards)


func _exit_tree() -> void:
	Audio.music.listen({})


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		refresh()


## Riscrive le schede e le voci del quaderno da quello che c'è salvato.
func refresh() -> void:
	for slot in range(1, SLOT_COUNT + 1):
		_fill_card(_cards[slot - 1], slot, files.read(slot).get("run"))
	_continue.disabled = last_played() == 0
	_new.disabled = first_empty() == 0
	_focus_first.call_deferred()


## La partita giocata per ultima, da riprendere con "Continua"; 0 se non ce n'è.
func last_played() -> int:
	var best := 0
	var best_time := -1
	for slot in range(1, SLOT_COUNT + 1):
		if files.exists(slot) and files.saved_at(slot) > best_time:
			best = slot
			best_time = files.saved_at(slot)
	return best


## La prima partita vuota, per "Nuova partita"; 0 se sono tutte piene.
func first_empty() -> int:
	for slot in range(1, SLOT_COUNT + 1):
		if not files.exists(slot):
			return slot
	return 0


## La riga in cima alla scheda: "Partita 1 — Città 1, giorno 23", o "Partita 2 — vuota".
static func card_title(slot: int, run: Run) -> String:
	if run == null:
		return TranslationServer.translate("SLOT_EMPTY") % slot
	return TranslationServer.translate("SLOT_TITLE") % [slot, run.city, run.day]


## "182.400 € · villa 0,3%".
static func card_details(run: Run) -> String:
	if run.city > 1:
		return TranslationServer.translate("SLOT_DETAILS_GOAL") % [MoneyText.text(run.money),
				TranslationServer.translate(CityTheme.of_city(run.city).goal_short_key), percent_text(run.villa_fraction())]
	return TranslationServer.translate("SLOT_DETAILS") % [MoneyText.text(run.money),
			percent_text(run.villa_fraction())]


## "giocato 6 h 12 min", o solo i minuti sotto l'ora.
static func play_time_text(seconds: int) -> String:
	var minutes := seconds / 60
	if minutes < 60:
		return TranslationServer.translate("SLOT_PLAYED_MINUTES") % minutes
	return TranslationServer.translate("SLOT_PLAYED_HOURS") % [minutes / 60, minutes % 60]


## Una frazione come percentuale con un decimale: "0,3%", "100%".
static func percent_text(fraction: float) -> String:
	var tenths := roundi(fraction * 1000.0)
	if tenths % 10 == 0:
		return NumberText.percent(str(tenths / 10))
	return NumberText.percent(NumberText.decimal("%d,%d" % [tenths / 10, tenths % 10]))


## Chiede se cancellare la partita `slot`; sì la cancella.
func ask_erase(slot: int) -> void:
	_erasing = slot
	_confirm.ask(tr("SLOT_ERASE_CONFIRM") % slot, "SLOT_ERASE", "CONFIRM_KEEP")


## Apre le impostazioni sopra il menu.
func open_settings() -> void:
	_settings.open()


func _on_erase_answered(yes: bool) -> void:
	if yes and _erasing > 0:
		files.erase(_erasing)
		refresh()
		Cartoleria.drop_in([_cards[_erasing - 1]])
	_erasing = 0
	_focus_first.call_deferred()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and _settings.visible:
		_settings.close()
		get_viewport().set_input_as_handled()


func _focus_first() -> void:
	if _confirm.visible or _settings.visible or not is_inside_tree():
		return
	for b: Button in [_continue, _new]:
		if not b.disabled:
			b.grab_focus()
			return
	var card := _cards[0]
	var first := card.find_child("New", true, false) as Button
	if first != null:
		first.grab_focus()


func _build() -> void:
	var backdrop := MenuBackdrop.new()
	backdrop.name = "Backdrop"
	add_child(backdrop)

	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", int(GAP_LEAST))
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(row)
	resized.connect(_spread.bind(row))
	_spread(row)
	UiFit.keep_inside(center, row)
	_build_notebook(row)
	var column := VBoxContainer.new()
	column.name = "Cards"
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_theme_constant_override("separation", 26)
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(column)
	for slot in range(1, SLOT_COUNT + 1):
		var card := Cartoleria.sheet(Vector2(26, 18), Cartoleria.CARD, [1.5, -1.0, 2.0][slot - 1])
		card.name = "Slot%d" % slot
		card.custom_minimum_size = Vector2(CARD_WIDTH, 150)
		column.add_child(card)
		_cards.append(card)

	_confirm = ConfirmNote.new()
	_confirm.name = "Confirm"
	add_child(_confirm)
	_confirm.answered.connect(_on_erase_answered)
	_settings = SettingsSheet.new()
	_settings.name = "Settings"
	add_child(_settings)
	_settings.closed.connect(_focus_first)


## Allontana i fogli quanto lo permette lo schermo.
func _spread(row: HBoxContainer) -> void:
	row.add_theme_constant_override("separation", int(gap_for(size.x)))


static func gap_for(width: float) -> float:
	return clampf(width - NOTEBOOK_SIZE.x - CARD_WIDTH - SIDE_ROOM * 2.0, GAP_LEAST, GAP_MOST)


## Il quaderno a righe con il margine rosso, il titolo sottolineato e le voci.
func _build_notebook(parent: Control) -> void:
	_notebook = Cartoleria.sheet(Vector2(0, 0), Cartoleria.PAPER, -1.5)
	_notebook.name = "Notebook"
	_notebook.custom_minimum_size = NOTEBOOK_SIZE
	_notebook.draw.connect(_draw_rules)
	parent.add_child(_notebook)
	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 80)
	margin.add_theme_constant_override("margin_top", 44)
	margin.add_theme_constant_override("margin_right", 30)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_notebook.add_child(margin)
	var items := VBoxContainer.new()
	items.add_theme_constant_override("separation", 14)
	items.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.add_child(items)
	var title := Cartoleria.ink_label(54)
	title.name = "Title"
	title.text = "GAME_TITLE"
	title.draw.connect(func() -> void:
		var y := title.size.y - 4.0
		title.draw_line(Vector2(0, y), Vector2(title.size.x, y - 3.0), Cartoleria.STAMP_RED, 3.0))
	items.add_child(title)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 30)
	gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	items.add_child(gap)
	_continue = _menu_button(items, "Continue", "MENU_CONTINUE")
	_continue.pressed.connect(func() -> void: continue_requested.emit(last_played()))
	_new = _menu_button(items, "NewGame", "MENU_NEW_GAME")
	_new.pressed.connect(func() -> void: new_requested.emit(first_empty()))
	_menu_button(items, "SettingsButton", "MENU_SETTINGS").pressed.connect(open_settings)
	_menu_button(items, "Quit", "MENU_QUIT").pressed.connect(quit_requested.emit)


func _menu_button(parent: Control, node_name: String, key: String) -> Button:
	var b := Cartoleria.button(key, 30)
	b.name = node_name
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	parent.add_child(b)
	return b


func _draw_rules() -> void:
	var size_now := _notebook.size
	var y := 120.0
	while y < size_now.y - 10.0:
		_notebook.draw_line(Vector2(0, y), Vector2(size_now.x, y), Cartoleria.RULE_BLUE, 1.0)
		y += LINE_SPACING
	_notebook.draw_line(Vector2(56, 0), Vector2(56, size_now.y), Cartoleria.MARGIN_RED, 1.5)


## Scrive la scheda della partita `slot`: piena se c'è un `run`, altrimenti vuota.
func _fill_card(card: PanelContainer, slot: int, run: Run) -> void:
	for child in card.get_children():
		card.remove_child(child)
		child.queue_free()
	var lines := VBoxContainer.new()
	lines.add_theme_constant_override("separation", 4)
	lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(lines)
	var title := Cartoleria.ink_label(26, Cartoleria.INK if run != null else Cartoleria.FADED_INK)
	title.name = "CardTitle"
	title.text = card_title(slot, run)
	lines.add_child(title)
	var buttons := HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 18)
	if run == null:
		var hint := Cartoleria.ink_label(18, Cartoleria.FADED_INK)
		hint.text = "SLOT_EMPTY_HINT"
		lines.add_child(hint)
		lines.add_child(buttons)
		var start := Cartoleria.button("MENU_NEW_GAME", 22)
		start.name = "New"
		start.pressed.connect(func() -> void: new_requested.emit(slot))
		buttons.add_child(start)
		return
	var details := Cartoleria.ink_label(20)
	details.name = "Details"
	details.text = card_details(run)
	lines.add_child(details)
	var played := Cartoleria.ink_label(17, Cartoleria.FADED_INK)
	played.name = "Played"
	played.text = play_time_text(run.play_seconds())
	lines.add_child(played)
	lines.add_child(buttons)
	var play := Cartoleria.button("MENU_CONTINUE", 22)
	play.name = "Play"
	play.pressed.connect(func() -> void: continue_requested.emit(slot))
	buttons.add_child(play)
	var erase := Cartoleria.button("SLOT_ERASE", 22)
	erase.name = "Erase"
	erase.add_theme_color_override("font_color", Cartoleria.STAMP_RED)
	erase.add_theme_color_override("font_hover_color", Cartoleria.STAMP_RED)
	erase.add_theme_color_override("font_focus_color", Cartoleria.STAMP_RED)
	erase.pressed.connect(ask_erase.bind(slot))
	buttons.add_child(erase)
