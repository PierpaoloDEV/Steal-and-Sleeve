class_name DisplayPanel
extends Control
## Il pannello degli espositori del tuo negozio (SPEC §5.4), a tutto schermo e nell'aspetto
## Cartoleria (§10). Si apre da un espositore, di giorno e di sera: di giorno i clienti intanto comprano.
## - **A sinistra la griglia del mazzetto**, dalla carta più cara: passando il mouse se ne legge
##   il valore, un clic la mette negli espositori.
## - **A destra la griglia delle carte in mostra**, anche lei dalla più cara: un clic la riprende
##   in mano, in cima al mazzetto. Se intanto un cliente ne compra una, sparisce da sola.
## - **"Riempi con le più care"** mette le più care finché c'è posto.
## - Con lo Scaffale sigillati (dal livello 3), **"Metti una bustina"** e **"Metti un box"**
##   prendono dal Deposito.
## In alto quanti posti dello scaffale sono presi, e sopra ogni griglia quante carte ci sono.
## Le carte entrano ed escono chiedendolo al Run (`Run.show_card` e gli altri). **F**, **E** o **Esc** chiudono.

## Il pannello è stato chiuso.
signal closed

const THUMB_SHADER := preload("res://assets/shaders/card_layer.gdshader")
const CARD_RATIO := 716.0 / 512.0
## Le colonne di ognuna delle due griglie.
const COLUMNS := 7
const CELL_WIDTH := 64.0

var run: Run

var _shown: Array[Card] = []
var _cells: Array[Control] = []
var _displayed: Array[Card] = []
var _displayed_cells: Array[Control] = []
var _mouse_before := Input.MOUSE_MODE_CAPTURED
var _paper: PanelContainer
var _cards_count: Label
var _sealed_count: Label
var _bundle_count: Label
var _grid: GridContainer
var _displayed_grid: GridContainer
var _hover: Label
var _fill: Button
var _add_pack: Button
var _add_box: Button
## Quanto c'era in mostra e nel Deposito all'ultima scritta: di giorno cambia anche da solo.
var _seen: Array[int] = []
## Le carte in mostra all'ultima volta che si è fatta la loro griglia, nell'ordine del negozio.
var _seen_cards: Array[Card] = []


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false
	CardArt.art_ready.connect(_on_art_ready)


func open(p_run: Run) -> void:
	run = p_run
	visible = true
	_mouse_before = Input.mouse_mode
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()
	# Alla prima apertura il foglio va al suo posto solo dopo un fotogramma.
	await get_tree().process_frame
	if is_inside_tree() and visible:
		Cartoleria.drop_in([_paper], 0.0)


func close() -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	closed.emit()


## Le carte del mazzetto nell'ordine della griglia: dalla più cara.
func bundle_shown() -> Array[Card]:
	return _shown


## Le carte in mostra nell'ordine della loro griglia: dalla più cara.
func displayed_shown() -> Array[Card]:
	return _displayed


## Riprende in mano la carta in mostra `card`; false se intanto l'ha comprata un cliente.
func take_back(card: Card) -> bool:
	var done := run.take_from_display(card)
	_refresh()
	return done


## Mette `card` negli espositori; false se non c'è posto o non si può.
func pick(card: Card) -> bool:
	var done := run.show_card(card)
	if done:
		_refresh()
	return done


func fill_priciest() -> int:
	var count := run.fill_displays_with_priciest()
	_refresh()
	return count


func add_pack() -> bool:
	var done := run.show_deposit_pack()
	_refresh()
	return done


func add_box() -> bool:
	var done := run.show_deposit_box()
	_refresh()
	return done


## Le scritte in alto, come le legge il giocatore.
func cards_count_text() -> String:
	return _cards_count.text


func sealed_count_text() -> String:
	return _sealed_count.text if _sealed_count.visible else ""


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("grab") or event.is_action_pressed("interact") or event.is_action_pressed("ui_cancel") \
			or event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		close()


func _process(_delta: float) -> void:
	if not visible or run == null:
		return
	if _stock() != _seen:
		_refresh_counts()
	if run.your_shop.cards != _seen_cards:
		_refresh_displayed()


func _stock() -> Array[int]:
	var shop := run.your_shop
	return [shop.cards.size(), shop.sealed_room(), run.deposit.size(), run.deposit_boxes.size()]


## Le scritte in alto e quali bottoni si possono premere.
func _refresh_counts() -> void:
	_seen = _stock()
	var shop := run.your_shop
	_cards_count.text = tr("DISPLAYS_CARDS") % [shop.cards.size(), shop.card_capacity()]
	var sealed := shop.has_sealed_shelf()
	_sealed_count.visible = sealed
	_add_pack.visible = sealed
	_add_box.visible = sealed
	if sealed:
		_sealed_count.text = tr("DISPLAYS_SEALED") % [
				YourShopSales.SEALED_SLOTS - shop.sealed_room(), YourShopSales.SEALED_SLOTS]
		_add_pack.text = tr("DISPLAYS_ADD_PACK") % run.deposit.size()
		_add_box.text = tr("DISPLAYS_ADD_BOX") % run.deposit_boxes.size()
		_add_pack.disabled = run.deposit.is_empty() or shop.sealed_room() < 1
		_add_box.disabled = run.deposit_boxes.is_empty() \
				or shop.sealed_room() < YourShopSales.BOX_SLOTS
	_fill.disabled = run.bundle.is_empty() or shop.card_room() == 0


func _refresh() -> void:
	_refresh_counts()
	_shown = run.bundle_in_order().cards.duplicate()
	_bundle_count.text = tr("DISPLAYS_BUNDLE") % _shown.size()
	_fill_grid(_grid, _cells, _shown, "", pick)
	_refresh_displayed()


## La griglia delle carte in mostra: di giorno cambia anche da sola.
func _refresh_displayed() -> void:
	_seen_cards = run.your_shop.cards.duplicate()
	var order := BundleOrder.new()
	order.sync(_seen_cards, run.market)
	_displayed = order.cards
	_fill_grid(_displayed_grid, _displayed_cells, _displayed, "DISPLAYS_TAKE_BACK", take_back)
	_hover.text = _idle_text()


## Rifà le caselle `cells` di `grid` con `cards`; un clic su una carta chiama `use`.
func _fill_grid(grid: GridContainer, cells: Array[Control], cards: Array[Card], note_key: String,
		use: Callable) -> void:
	for cell in cells:
		cell.queue_free()
	cells.clear()
	for card in cards:
		var cell := _make_cell(card, note_key, use)
		grid.add_child(cell)
		cells.append(cell)


## Quello che si legge in basso senza una carta sotto il mouse.
func _idle_text() -> String:
	return "" if not _shown.is_empty() else tr("DISPLAYS_NO_BUNDLE")


func _make_cell(card: Card, note_key: String, use: Callable) -> Control:
	var cell := Control.new()
	cell.custom_minimum_size = Vector2(CELL_WIDTH, CELL_WIDTH * CARD_RATIO)
	var thumb := RarityChip.new()
	thumb.name = "Thumb"
	thumb.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	thumb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cell.add_child(thumb)
	_paint(thumb, card)
	cell.mouse_entered.connect(func() -> void:
		_hover.text = "%s  %s" % [CardFace.stars_text(card.rarity()),
				tr("ALBUM_VALUE") % MoneyText.text(run.market.price(card))]
		if not note_key.is_empty():
			_hover.text += " · " + tr(note_key))
	cell.mouse_exited.connect(func() -> void: _hover.text = _idle_text())
	cell.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.pressed \
				and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			use.call(card))
	return cell


func _paint(thumb: RarityChip, card: Card) -> void:
	thumb.set_meta("card", card)
	if CardArt.small_cards == null:
		thumb.material = null
		thumb.show_rarity(card.rarity())
		return
	var paint := thumb.material as ShaderMaterial
	if paint == null:
		paint = ShaderMaterial.new()
		paint.shader = THUMB_SHADER
		paint.set_shader_parameter("cards", CardArt.small_cards)
		thumb.material = paint
	thumb.color = Color.WHITE
	paint.set_shader_parameter("layer", float(CardArt.small_layer(card)))
	paint.set_shader_parameter("grey", 0.0)


func _on_art_ready(key: String) -> void:
	if not visible:
		return
	for cell in _cells + _displayed_cells:
		var thumb := cell.get_node("Thumb") as ColorRect
		if (thumb.get_meta("card") as Card).art_key() == key:
			_paint(thumb, thumb.get_meta("card"))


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
	_paper = PanelContainer.new()
	_paper.name = "Paper"
	_paper.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(18, 14)))
	_paper.resized.connect(func() -> void: _paper.pivot_offset = _paper.size / 2.0)
	center.add_child(_paper)
	UiFit.keep_inside(center, _paper)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	_paper.add_child(column)
	var title := Cartoleria.ink_label(28)
	title.name = "Title"
	title.text = "DISPLAYS_TITLE"
	column.add_child(title)
	_sealed_count = Cartoleria.ink_label(20)
	_sealed_count.name = "SealedCount"
	column.add_child(_sealed_count)
	var sides := HBoxContainer.new()
	sides.add_theme_constant_override("separation", 28)
	column.add_child(sides)
	_bundle_count = Cartoleria.ink_label(20)
	_bundle_count.name = "BundleCount"
	_grid = _build_side(sides, _bundle_count, "Grid")
	_cards_count = Cartoleria.ink_label(20)
	_cards_count.name = "CardsCount"
	_displayed_grid = _build_side(sides, _cards_count, "DisplayedGrid")
	_hover = Cartoleria.ink_label(18, Cartoleria.FADED_INK)
	_hover.name = "Hover"
	_hover.custom_minimum_size = Vector2(0, 26)
	column.add_child(_hover)
	var buttons := HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 16)
	column.add_child(buttons)
	_fill = Cartoleria.button("DISPLAYS_FILL_PRICIEST", 22)
	_fill.name = "Fill"
	_fill.add_theme_color_override("font_color", Cartoleria.STAMP_RED)
	_fill.pressed.connect(fill_priciest)
	buttons.add_child(_fill)
	_add_pack = Cartoleria.button("DISPLAYS_ADD_PACK", 22)
	_add_pack.name = "AddPack"
	_add_pack.pressed.connect(add_pack)
	buttons.add_child(_add_pack)
	_add_box = Cartoleria.button("DISPLAYS_ADD_BOX", 22)
	_add_box.name = "AddBox"
	_add_box.pressed.connect(add_box)
	buttons.add_child(_add_box)
	var shut := Cartoleria.button("ALBUM_CLOSE", 22)
	shut.name = "Close"
	shut.pressed.connect(close)
	buttons.add_child(shut)


## Una metà del foglio: il conto `heading` e sotto la griglia, che scorre.
func _build_side(sides: HBoxContainer, heading: Label, grid_name: String) -> GridContainer:
	var side := VBoxContainer.new()
	side.add_theme_constant_override("separation", 6)
	sides.add_child(side)
	side.add_child(heading)
	var scroll := ScrollContainer.new()
	scroll.name = "Scroll"
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.custom_minimum_size = Vector2(COLUMNS * (CELL_WIDTH + 6) + 12, 380)
	side.add_child(scroll)
	var grid := GridContainer.new()
	grid.name = grid_name
	grid.columns = COLUMNS
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 10)
	scroll.add_child(grid)
	return grid
