class_name PocketsHud
extends Control
## Le tasche in basso nell'HUD (SPEC §3.3, §10, Cartoleria): un sacchetto di carta per posto,
## con dentro la bustina quando è pieno. A tasche piene compare un foglietto con un timbro
## rosso che dice di tornare al tuo negozio (§3.4): la scritta dice la stessa cosa del colore.
## Accanto, il Carrello e il Borsone quando c'è dentro qualcosa (§9.1), e il sacco dell'Aspiratore se
## ce l'hai (§3.8 A): le tasche si riempiono per prime.
## Se Corriere e droni sono tutti in viaggio, anche tra quanto torna il primo (§9.5.1).
## Legge lo stato dal Run in corso; senza un Run è nascosto.

const KRAFT := Color(0.78, 0.64, 0.45)
const SLOT_SIZE := Vector2(44, 56)
## Quanto spazio prendono le tasche da ogni parte del centro, e dal basso: chi sta accanto ne resta fuori.
const HALF_WIDTH := 112.0
const HEIGHT := 92.0

var _slots: HBoxContainer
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
			_cart.position = Vector2(_slots.position.x + _slots.size.x + 16.0,
					_slots.position.y + (_slots.size.y - _cart.size.y) / 2.0)


## Il testo di sacco, Carrello e Borsone accanto alle tasche; vuoto se non si vede.
func cart_text() -> String:
	return _cart.text if _cart.visible else ""


## Disegna `filled` bustine in `slots` posti; con 0 posti le tasche sono nascoste. `full` se non c'è
## più posto nemmeno nel sacco.
func show_pockets(filled: int, slots: int, full := false) -> void:
	if filled == _shown_filled and slots == _shown_slots and full == _shown_full:
		return
	if full and not _shown_full:
		Audio.paper.tape()
	_shown_full = full
	_shown_filled = filled
	_shown_slots = slots
	for child in _slots.get_children():
		_slots.remove_child(child)
		child.queue_free()
	for i in slots:
		_slots.add_child(_slot(i < filled))
	_slots.visible = slots > 0
	_full_note.visible = slots > 0 and full
	_place.call_deferred()


## Quante bustine si vedono in tasca.
func shown_filled() -> int:
	return maxi(_shown_filled, 0) if _slots.visible else 0


## Se si vede l'avviso delle tasche piene.
func shows_full() -> bool:
	return _full_note.visible


func _build() -> void:
	_slots = HBoxContainer.new()
	_slots.name = "Slots"
	_slots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_slots.add_theme_constant_override("separation", 8)
	add_child(_slots)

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

	_cart = Cartoleria.ink_label(20)
	_cart.name = "Cart"
	_cart.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cart.visible = false
	add_child(_cart)


func _slot(filled: bool) -> Control:
	var bag := Panel.new()
	bag.custom_minimum_size = SLOT_SIZE
	bag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = KRAFT if filled else Color(KRAFT, 0.45)
	style.border_color = Cartoleria.INK
	style.set_border_width_all(2)
	style.corner_radius_bottom_left = 4
	style.corner_radius_bottom_right = 4
	bag.add_theme_stylebox_override("panel", style)
	if filled:
		# La bustina che spunta dal sacchetto.
		var pack := ColorRect.new()
		pack.name = "Pack"
		pack.color = Color(0.25, 0.45, 0.85)
		pack.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pack.size = Vector2(SLOT_SIZE.x - 16, SLOT_SIZE.y - 14)
		pack.position = Vector2(8, -6)
		pack.rotation_degrees = -4.0
		bag.add_child(pack)
	return bag


## In basso al centro, con l'avviso appena sopra.
func _place() -> void:
	_slots.reset_size()
	_slots.position = Vector2((size.x - _slots.size.x) / 2.0, size.y - _slots.size.y - 24.0)
	_full_note.reset_size()
	_full_note.pivot_offset = _full_note.size / 2.0
	_full_note.position = Vector2((size.x - _full_note.size.x) / 2.0, _slots.position.y - _full_note.size.y - 14.0)
