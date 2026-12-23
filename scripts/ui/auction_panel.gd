class_name AuctionPanel
extends Control
## Il foglietto dell'asta illegale (SPEC §5.4): la carta contesa, il prezzo che sale a ogni
## rilancio e "VENDUTA!" alla fine. Compare quando gli incappucciati sono al bancone, così non
## copre chi entra; in basso c'è da subito il suggerimento per andare più svelti. Lo comanda
## `AuctionStage`.

const ART_SIZE := Vector2(200, 280)

var _sheet: PanelContainer
var _art: TextureRect
var _name: Label
var _price: Label
var _detail: Label
var _sold: Label
var _hint: Label
var _hint_note: PanelContainer


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_sheet = Cartoleria.sheet(Vector2(24, 18), Cartoleria.PAPER, 1.0)
	_sheet.name = "Sheet"
	_sheet.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	_sheet.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_sheet.grow_vertical = Control.GROW_DIRECTION_BOTH
	_sheet.offset_right = -36
	add_child(_sheet)
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 270
	column.add_theme_constant_override("separation", 4)
	_sheet.add_child(column)
	var title := _line(column, 30)
	title.text = "AUCTION_TITLE"
	_art = TextureRect.new()
	_art.custom_minimum_size = ART_SIZE
	_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(_art)
	_name = _line(column, 20)
	_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_price = _line(column, 40)
	_detail = _line(column, 20)
	_sold = _line(column, 34, Cartoleria.STAMP_RED)
	_sold.text = "AUCTION_SOLD"
	_hint_note = Cartoleria.sheet(Vector2(14, 6), Cartoleria.POST_IT, -1.0, false)
	_hint_note.name = "Hint"
	_hint_note.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_hint_note.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_hint_note.offset_left = 28
	_hint_note.offset_bottom = -28
	add_child(_hint_note)
	_hint = Cartoleria.ink_label(20)
	_hint_note.add_child(_hint)
	Settings.changed.connect(func(_key: String) -> void: _write_hint())


## Comincia l'asta: il foglietto è pronto ma arriva con gli incappucciati (`show_price`).
func open(auction: IllegalAuction) -> void:
	var card := auction.card
	_name.text = "%s · %s" % [card.printed_name(), tr(CardSetData.RARITY_KEYS[card.rarity()])]
	_price.text = ""
	_detail.text = ""
	# Trasparente e non nascosto: così ha già la sua misura e il suo posto quando arriva.
	_sheet.modulate.a = 0.0
	# Trasparente e non nascosta, così il foglietto non cambia altezza.
	_sold.modulate.a = 0.0
	_write_hint()
	_hint_note.visible = true
	visible = true


func _write_hint() -> void:
	_hint.text = tr("AUCTION_FASTER") % InputKeys.label_for("jump")


func show_art(texture: Texture2D) -> void:
	_art.texture = texture


## Il prezzo dopo `count` rilanci; con 0 è quello di mercato da cui si parte.
func show_price(auction: IllegalAuction, count: int) -> void:
	_price.text = MoneyText.text(auction.price_after(count))
	if count == 0:
		Cartoleria.drop_in([_sheet], 0.0)
	_detail.text = tr("AUCTION_START") if count == 0 else tr("AUCTION_RAISE") % count


func show_sold() -> void:
	_sold.modulate.a = 1.0


func show_fast() -> void:
	_hint_note.visible = false


func close() -> void:
	visible = false


## Il prezzo che si legge adesso.
func shown_price() -> String:
	return _price.text


## Dove sta il foglietto sullo schermo.
func sheet_rect() -> Rect2:
	return Rect2(_sheet.position, _sheet.size)


func is_sold() -> bool:
	return _sold.modulate.a > 0.0


func _line(column: Control, font_size: int, color := Cartoleria.INK) -> Label:
	var label := Cartoleria.ink_label(font_size, color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(label)
	return label
