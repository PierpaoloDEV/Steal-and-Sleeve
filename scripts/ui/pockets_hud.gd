class_name PocketsHud
extends Control
## Le tasche in basso nell'HUD (SPEC §3.3, §10, Cartoleria): un solo sacchetto di carta, vuoto o
## con la bustina che spunta, e accanto quante ce ne sono su quante ce ne stanno ("3/10"). Quando
## ne entra una la si vede scendere nel sacchetto, se lo scuotimento non è spento (§10.2). A tasche
## piene compare un foglietto con un timbro rosso che dice di tornare al tuo negozio (§3.4).
## Accanto, il Carrello e il Borsone quando c'è dentro qualcosa (§9.1), e il sacco dell'Aspiratore se
## ce l'hai (§3.8 A): le tasche si riempiono per prime.
## Se Corriere e droni sono tutti in viaggio, anche tra quanto torna il primo (§9.5.1).
## Legge lo stato dal Run in corso; senza un Run è nascosto.

const KRAFT := Color(0.78, 0.64, 0.45)
const BAG_SIZE := Vector2(44, 52)
## Quanto spunta la bustina dal sacchetto, da quanto più in alto ci cade e in quanto tempo.
const PEEK := 12.0
const DROP := 26.0
const DROP_SECONDS := 0.25
## Quanto spazio prendono le tasche da ogni parte del centro, e dal basso: chi sta accanto ne resta fuori.
const HALF_WIDTH := 112.0
const HEIGHT := 92.0

## Il sacchetto col numero accanto.
var _pouch: HBoxContainer
var _bag: StyleBoxFlat
## La bustina che spunta, e il suo movimento quando ne entra una.
var _pack: ColorRect
var _dropping: Tween
var _count: Label
var _full_note: PanelContainer
## Accanto alle tasche, sacco, Carrello e Borsone: quanti oggetti ci sono su quanti.
var _cart: Label
var _shown_filled := -1
var _shown_slots := -1
var _shown_full := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	# Se cambia lo spazio (la finestra, la scala dell'interfaccia §10.2) torna al suo posto da solo.
	resized.connect(_place)
	show_pockets(0, 0)


func _process(_delta: float) -> void:
	var run: Run = Game.run
	if run == null:
		show_pockets(0, 0)
		_cart.visible = false
	else:
		show_pockets(mini(run.pockets.size() + run.pocket_cards.size(), run.pocket_slots), run.pocket_slots, run.pockets_full())
		var carried := run.hands_used()
		var lines: Array[String] = []
		if run.bag_slots() > 0:
			lines.append(tr("BAG_COUNT") % [run.bag_used(), run.bag_slots()])
		if Perks.hands(run) > 1 and carried > 0:
			lines.append(tr("CART_COUNT") % [carried, Perks.hands(run)])
		var hidden := run.boxes.size() - run.boxes_in_hand().size()
		if hidden > 0:
			lines.append(tr("DUFFEL_COUNT") % [hidden, Perks.hidden_boxes(run)])
		# In viaggio tutti: tra quanto torna il primo (§9.5.1).
		if run.couriers.ticks_to_next() > 0:
			lines.append(tr("COURIER_BACK") % ceili(run.couriers.ticks_to_next() * TickClock.TICK_SECONDS))
		_cart.visible = not lines.is_empty()
		if _cart.visible:
			_cart.text = "\n".join(lines)
			_cart.reset_size()
			_cart.position = Vector2(_pouch.position.x + _pouch.size.x + 16.0,
					_pouch.position.y + (_pouch.size.y - _cart.size.y) / 2.0)


## Il testo di sacco, Carrello e Borsone accanto alle tasche; vuoto se non si vede.
func cart_text() -> String:
	return _cart.text if _cart.visible else ""


## Scrive `filled` bustine su `slots` posti; con 0 posti le tasche sono nascoste. `full` se non c'è
## più posto nemmeno nel sacco.
func show_pockets(filled: int, slots: int, full := false) -> void:
	if filled == _shown_filled and slots == _shown_slots and full == _shown_full:
		return
	if full and not _shown_full:
		Audio.paper.tape()
	# La prima volta si mostra quello che c'è già: non è entrato niente.
	var entered := _shown_slots > 0 and filled > _shown_filled
	_shown_full = full
	_shown_filled = filled
	_shown_slots = slots
	_pouch.visible = slots > 0
	_count.text = "%d/%d" % [filled, slots]
	_bag.bg_color = KRAFT if filled > 0 else Color(KRAFT, 0.45)
	_pack.visible = filled > 0
	if entered:
		_drop_pack()
	_full_note.visible = slots > 0 and full
	_place.call_deferred()


## Il numero accanto al sacchetto, "3/10"; vuoto se le tasche non si vedono.
func count_text() -> String:
	return _count.text if _pouch.visible else ""


## Quante bustine dice il numero.
func shown_filled() -> int:
	return maxi(_shown_filled, 0) if _pouch.visible else 0


## Se si vede l'avviso delle tasche piene.
func shows_full() -> bool:
	return _full_note.visible


func _build() -> void:
	_pouch = HBoxContainer.new()
	_pouch.name = "Pouch"
	_pouch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pouch.add_theme_constant_override("separation", 10)
	add_child(_pouch)
	_pouch.add_child(_build_bag())
	_count = _outlined(30)
	_count.name = "Count"
	_count.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_pouch.add_child(_count)

	_full_note = PanelContainer.new()
	_full_note.name = "FullNote"
	_full_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_full_note.rotation_degrees = 2.0
	var paper := Cartoleria.paper(Vector2(10, 6))
	paper.border_color = Cartoleria.STAMP_RED
	paper.set_border_width_all(2)
	_full_note.add_theme_stylebox_override("panel", paper)
	var text := Cartoleria.ink_label(20, Cartoleria.STAMP_RED)
	text.name = "Text"
	text.text = "POCKETS_FULL"
	_full_note.add_child(text)
	add_child(_full_note)

	_cart = _outlined(20)
	_cart.name = "Cart"
	_cart.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cart.visible = false
	add_child(_cart)


## Una scritta a penna col bordo di carta: si legge sopra qualunque cosa ci sia dietro.
static func _outlined(font_size: int) -> Label:
	var label := Cartoleria.ink_label(font_size)
	label.add_theme_color_override("font_outline_color", Cartoleria.PAPER)
	label.add_theme_constant_override("outline_size", 8)
	return label


## Il sacchetto di carta con la bustina che spunta.
func _build_bag() -> Control:
	var bag := Panel.new()
	bag.name = "Bag"
	bag.custom_minimum_size = BAG_SIZE
	bag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bag = StyleBoxFlat.new()
	_bag.border_color = Cartoleria.INK
	_bag.set_border_width_all(2)
	_bag.corner_radius_bottom_left = 4
	_bag.corner_radius_bottom_right = 4
	bag.add_theme_stylebox_override("panel", _bag)
	# Dietro la carta del sacchetto: se ne vede solo la cima.
	_pack = ColorRect.new()
	_pack.name = "Pack"
	_pack.color = Color(0.25, 0.45, 0.85)
	_pack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pack.show_behind_parent = true
	_pack.size = Vector2(BAG_SIZE.x - 16, BAG_SIZE.y - 6)
	_pack.position = Vector2(8, -PEEK)
	_pack.rotation_degrees = -4.0
	bag.add_child(_pack)
	return bag


## La bustina appena presa scende nel sacchetto. Con lo scuotimento spento (§10.2) cambia solo il numero.
func _drop_pack() -> void:
	if _dropping != null:
		_dropping.kill()
	_pack.position.y = -PEEK
	if not Settings.get_value("camera_shake"):
		return
	_pack.position.y = -PEEK - DROP
	_dropping = create_tween()
	_dropping.tween_property(_pack, "position:y", -PEEK, DROP_SECONDS) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## In basso al centro, con l'avviso appena sopra.
func _place() -> void:
	_pouch.reset_size()
	_pouch.position = Vector2((size.x - _pouch.size.x) / 2.0, size.y - _pouch.size.y - 24.0)
	_full_note.reset_size()
	_full_note.pivot_offset = _full_note.size / 2.0
	_full_note.position = Vector2((size.x - _full_note.size.x) / 2.0, _pouch.position.y - _full_note.size.y - PEEK - 8.0)
