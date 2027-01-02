class_name AlbumBook
extends Control
## Il librone dell'Album aperto sul leggio (SPEC §7.4), a tutto schermo e nell'aspetto
## Cartoleria (§10).
## - **A sinistra la pagina del set:** un posto per numero (120), vuoto col numero scritto a
##   matita o con la carta più preziosa che ci hai messo; ◀ ▶ girano tra gli 11 set. Un clic su
##   un posto lo mostra in basso, più grande, e un altro clic sfoglia le sue carte. Lì si
##   leggono l'etichetta **"ERRORE DI STAMPA"** con tipo e valore, solo per le errate messe, e
##   la **frase buffa** delle Segrete e Leggendarie della prima città. Un set completo ha il
##   timbro dorato **"COMPLETO"**. Le Leggendarie uniche (§7.5) hanno una pagina speciale con cinque
##   posti grandi, che si vede solo quando se ne ha una e non si completa.
## - **A destra la griglia del mazzetto:** prima le "NUOVA!", poi le altre dalla più preziosa;
##   passando il mouse se ne legge il valore e la si vede ingrandita sopra la pagina del set.
##   Un'errata si vede col suo errore e vale di conseguenza, ma nessuna scritta lo dice (§7.4).
##   Doppioni e copie sono grigi e non entrano. Un clic manda la carta al suo posto: il libro
##   gira alla pagina giusta e la carta ci vola. **"Metti tutte le nuove"** mette in un colpo
##   quelle col numero mancante.
## Le carte entrano chiedendolo al Run (`Run.put_in_album`); il fatto si dice sull'EventBus
## (`card_put_in_album`, `set_completed`). **E** o **Esc** chiudono il libro.

## Il libro è stato chiuso.
signal closed

const THUMB_SHADER := preload("res://assets/shaders/card_layer.gdshader")
## Il rapporto tra altezza e larghezza di una carta (512×716).
const CARD_RATIO := 716.0 / 512.0
## La griglia della pagina del set: 15 colonne per 8 righe fanno i 120 posti.
const SLOT_COLUMNS := 15
const SLOT_WIDTH := 36.0
## I posti della pagina speciale, tutti in una riga larga quanto la griglia.
const UNIQUE_SLOT_WIDTH := 112.0
const BUNDLE_COLUMNS := 7
const BUNDLE_WIDTH := 64.0
## La carta ingrandita passando il mouse sul mazzetto: quanto è larga e quanto sta staccata.
const ZOOM_WIDTH := 300.0
const ZOOM_MARGIN := 16.0
const FLY_SECONDS := 0.35
const GOLD := Color(0.83, 0.62, 0.16)

var run: Run

## I set che si sfogliano, nell'ordine delle pagine, e la pagina aperta.
var _sets: Array[CardSetData] = []
var _page := -1
## Il posto mostrato in basso (-1 nessuno) e quale delle sue carte.
var _selected := -1
var _browse := 0
## Le carte del mazzetto nell'ordine della griglia, e i loro riquadri.
var _shown_bundle: Array[Card] = []
var _bundle_cells: Array[Control] = []
## I posti della pagina aperta: quelli di un set o quelli delle Leggendarie uniche.
var _slot_cells: Array[Control] = []
var _set_cells: Array[Control] = []
var _unique_cells: Array[Control] = []
var _mouse_before := Input.MOUSE_MODE_CAPTURED

var _set_name: Label
var _set_grid: Control
var _unique_grid: Control
var _progress: Label
var _stamp: Label
var _detail_art: TextureRect
var _detail_name: Label
var _misprint: Label
var _quip: Label
var _browse_label: Label
var _bundle_title: Label
var _bundle_grid: GridContainer
var _hover: Label
var _zoom: TextureRect
## La carta ingrandita; null se nessuna.
var _zoomed: Card
var _put_all: Button
var _flyers: Control
var _book_panel: PanelContainer


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_sets = CardSets.all()
	_build()
	visible = false
	CardArt.art_ready.connect(_on_art_ready)


## Apre il libro sul Run `p_run`: alla pagina del set della prima carta nuova del mazzetto,
## altrimenti all'ultima aperta.
func open(p_run: Run) -> void:
	run = p_run
	_sets = run.known_sets()
	# Le pagine dei set rimescolati spariscono quando non se ne ha più nessuna carta.
	_page = clampi(_page, 0, _sets.size() - 1)
	var news := run.album.new_cards(run.bundle)
	if not news.is_empty():
		_page = maxi(_sets.find(news[0].card_set), 0)
	_selected = -1
	visible = true
	_mouse_before = Input.mouse_mode
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()
	# Alla prima apertura il foglio va al suo posto solo dopo un fotogramma.
	await get_tree().process_frame
	if is_inside_tree() and visible:
		Cartoleria.drop_in([_book_panel], 0.0)


## Chiude il libro. Le carte che avanzano restano nel mazzetto.
func close() -> void:
	if not visible:
		return
	visible = false
	_unhover()
	Audio.paper.sheet()
	for flyer in _flyers.get_children():
		flyer.queue_free()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	closed.emit()


## Il set della pagina aperta.
func shown_set() -> CardSetData:
	return _sets[_page]


## Apre la pagina del set `card_set`.
func turn_to(card_set: CardSetData) -> void:
	var page := _sets.find(card_set)
	if page < 0 or page == _page:
		return
	_page = page
	_selected = -1
	Audio.paper.sheet()
	_refresh_page()


## Gira di `step` pagine, avanti o indietro, ricominciando dall'altra parte.
func turn(step: int) -> void:
	_page = posmod(_page + step, _sets.size())
	Audio.paper.sheet()
	_selected = -1
	_refresh_page()


## Le carte del mazzetto come le mostra la griglia, nell'ordine.
func bundle_shown() -> Array[Card]:
	return _shown_bundle.duplicate()


## Se nella griglia `card` è grigia, perché non può entrare: un doppione o una copia.
func is_grey(card: Card) -> bool:
	return not run.album.can_add(card)


## Se sulla griglia `card` ha la scritta "NUOVA!".
func is_new(card: Card) -> bool:
	return not card.is_copy and run.album.is_missing(card)


## Il valore che la griglia mostra per `card`, errore di stampa compreso.
func shown_value(card: Card) -> int:
	return run.market.price(card)


## La carta del mazzetto ingrandita sotto il mouse; null se nessuna.
func zoomed() -> Card:
	return _zoomed


## Clic su una carta del mazzetto: se porta qualcosa che manca, il libro gira alla sua pagina
## e la carta vola al suo posto. False se non è entrata.
func pick(card: Card) -> bool:
	var from := _cell_rect(card)
	var result := run.put_in_album(card)
	if result == Run.AlbumResult.REFUSED:
		_wiggle(card)
		return false
	turn_to(card.card_set)
	_refresh()
	_announce(card, result)
	_fly(card, from)
	return true


## "Metti tutte le nuove": tutte le carte del mazzetto col numero mancante, dalla più preziosa.
## Restituisce quante ne sono entrate.
func put_all_new() -> int:
	var news := run.album.new_cards(run.bundle)
	var rects := news.map(func(c: Card) -> Rect2: return _cell_rect(c))
	var results: Array[Run.AlbumResult] = []
	for card in news:
		results.append(run.put_in_album(card))
	if not news.is_empty():
		# Il libro gira alla pagina della più preziosa.
		_page = _sets.find(news[0].card_set)
		_selected = -1
	_refresh()
	var count := 0
	for i in news.size():
		if results[i] == Run.AlbumResult.REFUSED:
			continue
		count += 1
		_announce(news[i], results[i])
		if news[i].card_set == shown_set():
			_fly(news[i], rects[i], count * 0.04)
	return count


## Clic su un posto della pagina: lo mostra in basso; se era già mostrato, sfoglia le sue carte.
func click_slot(index: int) -> void:
	var count := run.album.cards_at(shown_set().id, index).size()
	if index == _selected and count > 1:
		_browse = (_browse + 1) % count
	elif index != _selected:
		_selected = index
		_browse = 0
	_refresh_detail()


## La carta mostrata in basso; null se nessuna.
func detail_card() -> Card:
	if _selected < 0:
		return null
	var cards := run.album.cards_at(shown_set().id, _selected)
	return cards[_browse] if _browse < cards.size() else null


## Quello che si legge in basso per il posto mostrato: etichetta dell'errore e frase buffa.
func misprint_text() -> String:
	return _misprint.text if _misprint.visible else ""


func quip_text() -> String:
	return _quip.text if _quip.visible else ""


## Se la pagina aperta ha il timbro "COMPLETO".
func stamp_shown() -> bool:
	return _stamp.visible


## L'etichetta di un'errata messa (§7.4): "ERRORE DI STAMPA · nome storpiato ×3".
static func misprint_label(card: Card) -> String:
	if card.misprint == Card.Misprint.NONE:
		return ""
	var kind: String = ["", "MISPRINT_NAME", "MISPRINT_STATS", "MISPRINT_ART"][card.misprint]
	return "%s · %s ×%d" % [TranslationServer.translate("MISPRINT_LABEL"),
			TranslationServer.translate(kind), int(Card.MISPRINT_MULTIPLIERS[card.misprint])]


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("interact") or event.is_action_pressed("ui_cancel") \
			or event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		close()


## Il fatto sull'EventBus e, se il set si è completato sulla pagina aperta, il timbro che ci
## sbatte sopra.
func _announce(card: Card, result: Run.AlbumResult) -> void:
	EventBus.card_put_in_album.emit(card.card_set.id, card.index)
	if result != Run.AlbumResult.SET_COMPLETED:
		return
	EventBus.set_completed.emit(card.card_set.id)
	if card.card_set == shown_set():
		_stamp.visible = true
		_stamp.scale = Vector2(2.2, 2.2)
		_stamp.modulate.a = 0.0
		var tween := _stamp.create_tween().set_parallel()
		tween.tween_callback(Audio.paper.stamp).set_delay(FLY_SECONDS + 0.2)
		tween.tween_property(_stamp, "scale", Vector2.ONE, 0.25).set_delay(FLY_SECONDS) \
				.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
		tween.tween_property(_stamp, "modulate:a", 1.0, 0.15).set_delay(FLY_SECONDS)


# --- rimettersi in pari col Run ---------------------------------------------------------

func _refresh() -> void:
	_refresh_page()
	_refresh_bundle()


func _refresh_page() -> void:
	if run == null:
		return
	var card_set := shown_set()
	_set_name.text = "%s  (%s)" % [card_set.display_name(), card_set.code()]
	_progress.text = "%d/%d" % [run.album.filled(card_set), card_set.card_count()]
	_slot_cells = _unique_cells if card_set.is_unique() else _set_cells
	_set_grid.visible = not card_set.is_unique()
	_unique_grid.visible = card_set.is_unique()
	_stamp.visible = run.album.is_complete(card_set)
	_stamp.scale = Vector2.ONE
	_stamp.modulate.a = 1.0
	for index in _slot_cells.size():
		var cards := run.album.cards_at(card_set.id, index)
		_show_slot(_slot_cells[index], cards[0] if not cards.is_empty() else null, index)
	_refresh_detail()


func _refresh_bundle() -> void:
	if run == null:
		return
	_shown_bundle = run.album.book_order(run.bundle)
	for cell in _bundle_cells:
		cell.queue_free()
	_bundle_cells.clear()
	for card in _shown_bundle:
		var cell := _make_bundle_cell(card)
		_bundle_grid.add_child(cell)
		_bundle_cells.append(cell)
	_bundle_title.text = tr("ALBUM_BUNDLE") % _shown_bundle.size() if not _shown_bundle.is_empty() \
			else tr("ALBUM_EMPTY_BUNDLE")
	_put_all.disabled = run.album.new_cards(run.bundle).is_empty()
	_unhover()


func _refresh_detail() -> void:
	var card := detail_card()
	var parts := [_detail_art, _detail_name, _misprint, _quip, _browse_label]
	for part: Control in parts:
		part.visible = card != null
	if card == null:
		return
	_detail_art.texture = CardArt.big_texture(card)
	_detail_name.text = "%s · %s · %d/%d" % [card.printed_name(), tr(CardSetData.RARITY_KEYS[card.rarity()]),
			card.index + 1, card.card_set.card_count()]
	if card.holo:
		_detail_name.text += "  ✦ " + tr("HOLO_CARD")
	if card.stamp > 1:
		_detail_name.text += "  ✦ " + tr("GOLD_STAMP") % NumberText.factor(card.stamp)
	_misprint.text = misprint_label(card)
	_misprint.visible = not _misprint.text.is_empty()
	var quip := card.card_set.quip_key(card.index)
	_quip.text = tr(quip) if not quip.is_empty() else ""
	_quip.visible = not _quip.text.is_empty()
	var count := run.album.cards_at(card.card_set.id, card.index).size()
	_browse_label.text = tr("ALBUM_BROWSE") % [_browse + 1, count] if count > 1 else ""
	_browse_label.visible = count > 1


## Un posto della pagina: il numero a matita se è vuoto, la carta più preziosa se è pieno.
func _show_slot(cell: Control, card: Card, index: int) -> void:
	var thumb := cell.get_node("Thumb") as ColorRect
	var number := cell.get_node("Number") as Label
	number.visible = card == null
	thumb.visible = card != null
	cell.tooltip_text = ""
	if card != null:
		_paint(thumb, card, false)
		(cell.get_node("Holo") as Label).visible = card.holo
	else:
		number.text = str(index + 1)
		(cell.get_node("Holo") as Label).visible = false


## Dipinge la carta piccola `card` sul riquadro `thumb`: lo strato della pila delle carte
## piccole, o il colore della rarità senza scheda video.
func _paint(thumb: RarityChip, card: Card, grey: bool) -> void:
	thumb.set_meta("card", card)
	if CardArt.small_cards == null:
		thumb.material = null
		thumb.show_rarity(card.rarity())
		if grey:
			thumb.color = thumb.color.lerp(Color(0.8, 0.8, 0.8), 0.6)
		return
	var paint := thumb.material as ShaderMaterial
	if paint == null:
		paint = ShaderMaterial.new()
		paint.shader = THUMB_SHADER
		paint.set_shader_parameter("cards", CardArt.small_cards)
		thumb.material = paint
	thumb.color = Color.WHITE
	paint.set_shader_parameter("layer", float(CardArt.small_layer(card)))
	paint.set_shader_parameter("grey", 1.0 if grey else 0.0)


## Un'immagine è pronta: le miniature che mostravano la faccia semplificata prendono la vera.
func _on_art_ready(key: String) -> void:
	if not visible:
		return
	for cell in _slot_cells + _bundle_cells:
		var thumb := cell.get_node_or_null("Thumb") as ColorRect
		if thumb != null and thumb.visible and thumb.has_meta("card") \
				and (thumb.get_meta("card") as Card).art_key() == key:
			_paint(thumb, thumb.get_meta("card"), cell.has_meta("grey"))
	var card := detail_card()
	if card != null and card.art_key() == key:
		_detail_art.texture = CardArt.big_texture(card)
	if _zoomed != null and _zoomed.art_key() == key:
		_zoom.texture = CardArt.big_texture(_zoomed)


# --- costruzione ------------------------------------------------------------------------

func _build() -> void:
	var shade := ColorRect.new()
	shade.name = "Shade"
	shade.color = Color(0, 0, 0, 0.55)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var book := PanelContainer.new()
	book.name = "Book"
	var cover := StyleBoxFlat.new()
	cover.bg_color = Color(0.45, 0.13, 0.12)
	cover.set_corner_radius_all(10)
	cover.set_content_margin_all(10)
	cover.shadow_color = Color(0, 0, 0, 0.5)
	cover.shadow_size = 12
	book.add_theme_stylebox_override("panel", cover)
	book.resized.connect(func() -> void: book.pivot_offset = book.size / 2.0)
	center.add_child(book)
	UiFit.keep_inside(center, book)
	_book_panel = book
	var spread := HBoxContainer.new()
	spread.add_theme_constant_override("separation", 4)
	book.add_child(spread)
	spread.add_child(_build_set_page())
	spread.add_child(_build_bundle_page())
	_flyers = Control.new()
	_flyers.name = "Flyers"
	_flyers.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_flyers.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_flyers)
	_zoom = TextureRect.new()
	_zoom.name = "Zoom"
	_zoom.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_zoom.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_zoom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_zoom.visible = false
	add_child(_zoom)


func _page_panel(page_name: String) -> PanelContainer:
	var page := PanelContainer.new()
	page.name = page_name
	page.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(14, 10)))
	return page


func _build_set_page() -> Control:
	var page := _page_panel("SetPage")
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	page.add_child(column)
	var header := HBoxContainer.new()
	column.add_child(header)
	var back := _small_button("◀")
	back.name = "Back"
	back.pressed.connect(turn.bind(-1))
	header.add_child(back)
	_set_name = Cartoleria.ink_label(22)
	_set_name.name = "SetName"
	_set_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_set_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_set_name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	header.add_child(_set_name)
	_progress = Cartoleria.ink_label(20, Cartoleria.FADED_INK)
	_progress.name = "Progress"
	header.add_child(_progress)
	var forward := _small_button("▶")
	forward.name = "Forward"
	forward.pressed.connect(turn.bind(1))
	header.add_child(forward)
	var grid := GridContainer.new()
	grid.name = "Slots"
	grid.columns = SLOT_COLUMNS
	grid.add_theme_constant_override("h_separation", 3)
	grid.add_theme_constant_override("v_separation", 3)
	column.add_child(grid)
	_set_grid = grid
	for index in CardSetData.CARD_COUNT:
		var cell := _make_slot_cell(index, SLOT_WIDTH)
		grid.add_child(cell)
		_set_cells.append(cell)
	var row := HBoxContainer.new()
	row.name = "UniqueSlots"
	row.add_theme_constant_override("separation", 5)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	# Alta quanto la griglia, così girando pagina il libro non cambia misura.
	row.custom_minimum_size = grid.get_combined_minimum_size()
	row.visible = false
	column.add_child(row)
	_unique_grid = row
	for index in CardSets.unique_set().card_count():
		var cell := _make_slot_cell(index, UNIQUE_SLOT_WIDTH)
		cell.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(cell)
		_unique_cells.append(cell)
	_slot_cells = _set_cells
	var detail := HBoxContainer.new()
	detail.name = "Detail"
	detail.custom_minimum_size = Vector2(0, 116)
	detail.add_theme_constant_override("separation", 12)
	column.add_child(detail)
	_detail_art = TextureRect.new()
	_detail_art.name = "Art"
	_detail_art.custom_minimum_size = Vector2(116 / CARD_RATIO, 116)
	_detail_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_detail_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_detail_art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	detail.add_child(_detail_art)
	var words := VBoxContainer.new()
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.custom_minimum_size = Vector2(420, 0)
	detail.add_child(words)
	_detail_name = Cartoleria.ink_label(18)
	_detail_name.name = "Name"
	words.add_child(_detail_name)
	_misprint = Cartoleria.ink_label(18, Cartoleria.STAMP_RED)
	_misprint.name = "Misprint"
	words.add_child(_misprint)
	_quip = Cartoleria.ink_label(16, Cartoleria.FADED_INK)
	_quip.name = "Quip"
	_quip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	words.add_child(_quip)
	_browse_label = Cartoleria.ink_label(14, Cartoleria.FADED_INK)
	_browse_label.name = "Browse"
	words.add_child(_browse_label)
	# Il timbro "COMPLETO" sta sopra la pagina, storto, senza spostare niente.
	_stamp = Cartoleria.ink_label(54, GOLD)
	_stamp.name = "Stamp"
	_stamp.text = "ALBUM_COMPLETE_STAMP"
	_stamp.add_theme_color_override("font_outline_color", Color(0.45, 0.3, 0.05))
	_stamp.add_theme_constant_override("outline_size", 6)
	_stamp.rotation_degrees = -14.0
	_stamp.visible = false
	_stamp.resized.connect(func() -> void: _stamp.pivot_offset = _stamp.size / 2.0)
	page.add_child(_stamp)
	_stamp.size_flags_horizontal = Control.SIZE_SHRINK_END
	_stamp.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	return page


func _build_bundle_page() -> Control:
	var page := _page_panel("BundlePage")
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	page.add_child(column)
	_bundle_title = Cartoleria.ink_label(22)
	_bundle_title.name = "Title"
	column.add_child(_bundle_title)
	var scroll := ScrollContainer.new()
	scroll.name = "Scroll"
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.custom_minimum_size = Vector2(BUNDLE_COLUMNS * (BUNDLE_WIDTH + 6) + 12, 0)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(scroll)
	_bundle_grid = GridContainer.new()
	_bundle_grid.name = "Grid"
	_bundle_grid.columns = BUNDLE_COLUMNS
	_bundle_grid.add_theme_constant_override("h_separation", 6)
	_bundle_grid.add_theme_constant_override("v_separation", 14)
	scroll.add_child(_bundle_grid)
	_hover = Cartoleria.ink_label(18, Cartoleria.FADED_INK)
	_hover.name = "Hover"
	_hover.custom_minimum_size = Vector2(0, 26)
	column.add_child(_hover)
	var buttons := HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 16)
	column.add_child(buttons)
	_put_all = Cartoleria.button("ALBUM_PUT_ALL_NEW", 22)
	_put_all.name = "PutAll"
	_put_all.add_theme_color_override("font_color", Cartoleria.STAMP_RED)
	_put_all.pressed.connect(put_all_new)
	buttons.add_child(_put_all)
	var shut := Cartoleria.button("ALBUM_CLOSE", 22)
	shut.name = "Close"
	shut.pressed.connect(close)
	buttons.add_child(shut)
	return page


func _make_slot_cell(index: int, width: float) -> Control:
	var cell := Panel.new()
	cell.name = "Slot%d" % index
	cell.custom_minimum_size = Vector2(width, width * CARD_RATIO)
	var pencil := StyleBoxFlat.new()
	pencil.bg_color = Color(0, 0, 0, 0.04)
	pencil.border_color = Cartoleria.FADED_INK
	pencil.set_border_width_all(1)
	pencil.set_corner_radius_all(3)
	cell.add_theme_stylebox_override("panel", pencil)
	var number := Cartoleria.ink_label(13, Cartoleria.FADED_INK)
	number.name = "Number"
	number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	number.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cell.add_child(number)
	var thumb := RarityChip.new()
	thumb.name = "Thumb"
	thumb.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	thumb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	thumb.visible = false
	cell.add_child(thumb)
	cell.add_child(_holo_mark())
	cell.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed \
				and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT \
				and not run.album.cards_at(shown_set().id, index).is_empty():
			click_slot(index))
	return cell


func _make_bundle_cell(card: Card) -> Control:
	var cell := Control.new()
	cell.custom_minimum_size = Vector2(BUNDLE_WIDTH, BUNDLE_WIDTH * CARD_RATIO)
	cell.set_meta("card", card)
	var grey := is_grey(card)
	if grey:
		cell.set_meta("grey", true)
	var thumb := RarityChip.new()
	thumb.name = "Thumb"
	thumb.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	thumb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cell.add_child(thumb)
	_paint(thumb, card, grey)
	var mark := _holo_mark()
	mark.visible = card.holo
	cell.add_child(mark)
	if is_new(card):
		var badge := Cartoleria.ink_label(15, Cartoleria.STAMP_RED)
		badge.name = "New"
		badge.text = "NEW_CARD"
		badge.rotation_degrees = -12.0
		badge.position = Vector2(2, 4)
		badge.add_theme_color_override("font_outline_color", Color.WHITE)
		badge.add_theme_constant_override("outline_size", 5)
		cell.add_child(badge)
	cell.mouse_entered.connect(_hover_card.bind(card))
	cell.mouse_exited.connect(func() -> void:
		if _zoomed == card:
			_unhover())
	cell.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed \
				and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			pick(card))
	return cell


func _holo_mark() -> Label:
	var mark := Cartoleria.ink_label(14, Color.WHITE)
	mark.name = "Holo"
	mark.text = "✦"
	mark.add_theme_color_override("font_outline_color", Cartoleria.INK)
	mark.add_theme_constant_override("outline_size", 4)
	mark.position = Vector2(2, -2)
	mark.visible = false
	return mark


func _small_button(text: String) -> Button:
	var button := Cartoleria.button(text, 22)
	button.alignment = HORIZONTAL_ALIGNMENT_CENTER
	button.custom_minimum_size = Vector2(36, 0)
	return button


# --- la carta sotto il mouse ------------------------------------------------------------

## Il mouse è su `card` nella griglia: se ne legge il valore e la si vede ingrandita accanto
## alla griglia, sopra la pagina del set, così non copre le altre carte del mazzetto.
func _hover_card(card: Card) -> void:
	_hover.text = "%s  %s" % [CardFace.stars_text(card.rarity()),
			tr("ALBUM_VALUE") % MoneyText.text(shown_value(card))]
	_zoomed = card
	_zoom.texture = CardArt.big_texture(card)
	var cell := _cell_rect(card)
	var grid_left := (_bundle_grid.get_parent() as Control).get_global_rect().position.x
	var room := Vector2(grid_left, size.y) - Vector2.ONE * ZOOM_MARGIN * 2.0
	var width := maxf(minf(ZOOM_WIDTH, minf(room.x, room.y / CARD_RATIO)), 0.0)
	_zoom.size = Vector2(width, width * CARD_RATIO)
	_zoom.position = Vector2(grid_left - ZOOM_MARGIN - width,
			clampf(cell.get_center().y - _zoom.size.y / 2.0, ZOOM_MARGIN,
					maxf(size.y - _zoom.size.y - ZOOM_MARGIN, ZOOM_MARGIN)))
	_zoom.visible = true


func _unhover() -> void:
	_hover.text = ""
	_zoomed = null
	_zoom.visible = false


# --- piccoli movimenti ------------------------------------------------------------------

## Dove sta a schermo la carta `card` nella griglia del mazzetto; vuoto se non c'è.
func _cell_rect(card: Card) -> Rect2:
	for cell in _bundle_cells:
		if cell.get_meta("card") == card:
			return cell.get_global_rect()
	return Rect2()


## La carta vola da `from` al suo posto sulla pagina, poi sparisce: il posto la mostra già.
func _fly(card: Card, from: Rect2, delay := 0.0) -> void:
	if from.size == Vector2.ZERO or card.index >= _slot_cells.size():
		return
	var slot := _slot_cells[card.index]
	var flyer := RarityChip.new()
	flyer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flyers.add_child(flyer)
	_paint(flyer, card, false)
	flyer.position = from.position
	flyer.size = from.size
	var thumb := slot.get_node("Thumb") as CanvasItem
	thumb.modulate.a = 0.0
	var to := slot.get_global_rect()
	var tween := flyer.create_tween().set_parallel()
	tween.tween_property(flyer, "position", to.position, FLY_SECONDS).set_delay(delay) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	tween.tween_property(flyer, "size", to.size, FLY_SECONDS).set_delay(delay) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	tween.chain().tween_callback(func() -> void:
		thumb.modulate.a = 1.0
		flyer.queue_free())


## Una carta che non può entrare trema un attimo al suo posto nella griglia.
func _wiggle(card: Card) -> void:
	for cell in _bundle_cells:
		if cell.get_meta("card") == card:
			cell.pivot_offset = cell.size / 2.0
			var tween := cell.create_tween()
			tween.tween_property(cell, "rotation_degrees", 6.0, 0.05)
			tween.tween_property(cell, "rotation_degrees", -6.0, 0.08)
			tween.tween_property(cell, "rotation_degrees", 0.0, 0.06)
			return
