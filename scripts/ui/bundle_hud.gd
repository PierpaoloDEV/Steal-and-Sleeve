class_name BundleHud
extends Control
## Il mazzetto che hai in mano, contato (SPEC §7.4, §10, Cartoleria): un foglietto a sinistra,
## sotto l'orologio, con quante carte sono e quante per rarità, dalla più rara. Per restare piccolo
## le rarità stanno su due colonne e senza nome: le dicono le stelle e il colore, come sulle carte. Se lì sotto il Foglietto (§2.2) non gli lascia posto, sta accanto all'orologio. Le rarità che non hai non si leggono; a mani vuote non c'è niente.
## Gli errori di stampa non li dice nessuno: se ne deve accorgere il giocatore (§7.2).
## In fondo la carta in cima, quella che la rotella sceglie: nome, valore e che posto ha dalla più
## cara, così si vede che si scorre anche tra carte uguali.
## Legge il Run in corso e riconta solo quando il mazzetto cambia: può avere migliaia di carte.

const MARGIN := 24.0
## Sotto il post-it dell'orologio.
const TOP := 160.0
## Accanto al post-it dell'orologio, quando sotto non c'è posto.
const BESIDE := Vector2(236, 24)
const TOP_WIDTH := 190.0

var _sheet: PanelContainer
var _title: Label
var _rows: GridContainer
var _top_name: Label
var _top_value: Label
## Il mazzetto già contato: di quale Run e quante carte.
var _shown_run: Run
var _shown_count := -1
## La carta in cima già scritta: quale, quanto vale e che posto ha.
var _shown_top := []
## Se adesso sta accanto all'orologio.
var _beside := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	# Se cambia lo spazio (la finestra, la scala dell'interfaccia §10.2) torna al suo posto da solo.
	resized.connect(_place)
	_sheet.resized.connect(_place)
	show_run(null)


## Cambiata la lingua si riscrive.
func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_shown_count = -1


func _process(_delta: float) -> void:
	show_run(Game.run)
	if _sheet.visible and _wants_beside() != _beside:
		_place()


## Mostra il mazzetto di `run`; senza Run, a mani vuote o costruendo (§6.1) il foglietto è nascosto.
func show_run(run: Run) -> void:
	var count := run.bundle.size() if run != null and not run.building else 0
	var order := run.bundle_in_order() if count > 0 else null
	var top := [order.top(), order.top_price(), order.at] if count > 0 else []
	if run == _shown_run and count == _shown_count and top == _shown_top:
		return
	var recount := run != _shown_run or count != _shown_count
	_shown_run = run
	_shown_count = count
	_shown_top = top
	_sheet.visible = count > 0
	if count == 0:
		return
	if recount:
		_write(run.bundle)
	var card := order.top()
	_top_name.text = card.printed_name()
	_top_value.text = "%s · %d/%d" % [MoneyText.text(order.top_price()), order.at + 1, count]
	_place.call_deferred()


## Quante carte di `cards` ci sono per ogni rarità, dalla Comune alla Leggendaria.
static func count_rarities(cards: Array[Card]) -> Array[int]:
	var out: Array[int] = []
	out.resize(CardSetData.RARITY_KEYS.size())
	for card in cards:
		out[card.rarity()] += 1
	return out


## Le righe che si leggono, col totale per primo; vuoto a mani vuote.
func shown_lines() -> Array[String]:
	var out: Array[String] = []
	if not _sheet.visible:
		return out
	out.append(_title.text)
	for entry in _rows.get_children():
		out.append("%s %s" % [(entry.get_child(0) as Label).text, (entry.get_child(1) as Label).text])
	return out


## La carta in cima come si legge, nome e valore; vuoto a mani vuote.
func top_text() -> String:
	return "%s %s" % [_top_name.text, _top_value.text] if _sheet.visible else ""


func _write(cards: Array[Card]) -> void:
	_title.text = tr("ALBUM_BUNDLE") % cards.size()
	for child in _rows.get_children():
		_rows.remove_child(child)
		child.queue_free()
	var counts := count_rarities(cards)
	for rarity in range(counts.size() - 1, -1, -1):
		if counts[rarity] == 0:
			continue
		var entry := HBoxContainer.new()
		entry.mouse_filter = Control.MOUSE_FILTER_IGNORE
		entry.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		entry.add_theme_constant_override("separation", 6)
		_rows.add_child(entry)
		var stars := Cartoleria.ink_label(14, CardFace.RARITY_COLORS[rarity])
		# Il bordo d'inchiostro: oro e grigio sulla carta crema si leggerebbero male.
		stars.add_theme_color_override("font_outline_color", Cartoleria.INK)
		stars.add_theme_constant_override("outline_size", 4)
		stars.text = CardFace.stars_text(rarity)
		entry.add_child(stars)
		var number := Cartoleria.ink_label(18)
		number.text = str(counts[rarity])
		number.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		number.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		entry.add_child(number)


## Se il Foglietto in mano arriva a coprirlo.
func _wants_beside() -> bool:
	var note := get_tree().get_first_node_in_group(TodoNote.GROUP) as TodoNote
	return note != null and note.visible and TOP + _sheet.size.y > note.top()


## A sinistra sotto l'orologio, o accanto; se in basso non c'è posto si rimpicciolisce.
func _place() -> void:
	_sheet.size = _sheet.get_combined_minimum_size()
	_beside = _wants_beside()
	var corner := BESIDE if _beside else Vector2(MARGIN, TOP)
	var fit := UiFit.scale_for(_sheet.size, Vector2(size.x / 2.0, size.y - corner.y - MARGIN))
	_sheet.scale = Vector2.ONE * fit
	# Si rimpicciolisce attorno al centro: lo si riporta nell'angolo.
	_sheet.position = corner - _sheet.size * (1.0 - fit) / 2.0


func _build() -> void:
	_sheet = Cartoleria.sheet(Vector2(14, 7), Cartoleria.PAPER, 1.5)
	_sheet.name = "Sheet"
	add_child(_sheet)
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 2)
	_sheet.add_child(column)
	_title = Cartoleria.ink_label(20)
	_title.name = "Title"
	column.add_child(_title)
	_rows = GridContainer.new()
	_rows.name = "Rows"
	_rows.columns = 2
	_rows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rows.add_theme_constant_override("h_separation", 18)
	_rows.add_theme_constant_override("v_separation", -2)
	column.add_child(_rows)
	_top_name = Cartoleria.ink_label(16)
	_top_name.name = "TopName"
	_top_name.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	# Larghezza fissa: scorrendo il foglietto non balla, e un nome lungo si tronca.
	_top_name.custom_minimum_size = Vector2(TOP_WIDTH, 0)
	_top_name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	column.add_child(_top_name)
	_top_value = Cartoleria.ink_label(16)
	_top_value.name = "TopValue"
	_top_value.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	column.add_child(_top_value)
