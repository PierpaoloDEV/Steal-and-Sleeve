class_name RoulettePanel
extends Control
## Il pannello della roulette (SPEC §3.11), a tutto schermo e nell'aspetto Cartoleria (§10): a sinistra la carta
## da puntare, che è quella in cima al mazzetto (la rotella o le frecce la cambiano), a destra il panno con tutte
## le puntate. Sotto si legge con quanti numeri su 37 si vince e quanto varrebbe la carta. "Punta e gira" chiede
## al tavolo di giocare (`wagered`); **E** o **Esc** chiudono.

## Si vuole puntare `card` su `bet` (una sigla di `Roulette`).
signal wagered(card: Card, bet: String)
## Il pannello è stato chiuso.
signal closed

const CELL := 50.0
const CARD_SIZE := Vector2(206, 288)
const RED := Color("c4302c")
const BLACK := Color("24202a")
const GREEN := Color("28844e")
const FELT := Color("1c5c42")
## Le puntate che si leggono a parole; le altre sono numeri in ogni lingua.
const WORDS := {"RED": "ROULETTE_RED", "BLACK": "ROULETTE_BLACK", "EVEN": "ROULETTE_EVEN", "ODD": "ROULETTE_ODD"}
const NUMERALS := {"LOW": "1–18", "HIGH": "19–36", "DOZEN1": "1–12", "DOZEN2": "13–24", "DOZEN3": "25–36",
		"COLUMN1": "×3", "COLUMN2": "×3", "COLUMN3": "×3"}

var run: Run
## La puntata scelta: resta la stessa da un giro all'altro.
var bet := "RED"

var _mouse_before := Input.MOUSE_MODE_CAPTURED
var _paper: PanelContainer
var _picture: TextureRect
var _name: Label
var _value: Label
var _arrows: HBoxContainer
var _odds: Label
var _prize: Label
var _spin: Button
## I bottoni del panno, per sigla.
var _cells := {}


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
	Audio.paper.sheet()
	_mouse_before = Input.mouse_mode
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()


func close() -> void:
	if not visible:
		return
	visible = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	closed.emit()


## Il colore di `number` sulla ruota.
static func number_color(number: int) -> Color:
	return GREEN if number == 0 else RED if number in Roulette.REDS else BLACK


## La carta da puntare; null a mani vuote.
func card() -> Card:
	return run.bundle_in_order().top()


## Passa alla carta `step` posti più in là.
func scroll(step: int) -> void:
	run.bundle_in_order().scroll(step)
	_refresh()


func choose(p_bet: String) -> void:
	bet = p_bet
	_refresh()


## Chiede di puntare; niente se la carta non si può giocare.
func wager() -> void:
	if card() != null and run.can_wager(card()):
		wagered.emit(card(), bet)


## Le due righe in basso, come le legge il giocatore.
func info_text() -> String:
	return "%s\n%s" % [_odds.text, _prize.text]


func can_spin() -> bool:
	return not _spin.disabled


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("interact") or event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		close()
	elif event is InputEventMouseButton and event.pressed:
		var wheel := (event as InputEventMouseButton).button_index
		if wheel == MOUSE_BUTTON_WHEEL_DOWN or wheel == MOUSE_BUTTON_WHEEL_UP:
			get_viewport().set_input_as_handled()
			scroll(1 if wheel == MOUSE_BUTTON_WHEEL_DOWN else -1)


func _refresh() -> void:
	for id: String in _cells:
		(_cells[id] as Button).set_pressed_no_signal(id == bet)
	var shown := card()
	_picture.visible = shown != null
	_arrows.visible = run.bundle.size() > 1
	_spin.disabled = shown == null or not run.can_wager(shown)
	_odds.text = tr("ROULETTE_ODDS") % [Roulette.covered(bet), Roulette.NUMBERS]
	if shown == null:
		_name.text = tr("ROULETTE_NO_CARDS")
		_value.text = ""
		_prize.text = ""
		return
	_picture.texture = CardArt.big_texture(shown)
	CardFace.set_holo(_picture.material as ShaderMaterial, shown)
	_name.text = shown.printed_name()
	_value.text = "%s · %d/%d" % [MoneyText.text(run.market.price(shown)), run.bundle_in_order().at + 1,
			run.bundle.size()]
	if shown.is_copy:
		_prize.text = tr("ROULETTE_NO_COPIES")
	elif not run.can_wager(shown):
		_prize.text = tr("ROULETTE_STAMP_FULL") % shown.stamp
	else:
		var stamp := Roulette.stamp_after(shown, bet)
		_prize.text = tr("ROULETTE_PRIZE") % [stamp, MoneyText.text(run.market.price(shown.with_stamp(stamp)))]
		if stamp < shown.stamp * Roulette.payout(bet):
			_prize.text += " " + tr("ROULETTE_CAPPED") % stamp


func _on_art_ready(key: String) -> void:
	if visible and card() != null and card().art_key() == key:
		_picture.texture = CardArt.big_texture(card())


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
	_paper.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(22, 16)))
	center.add_child(_paper)
	UiFit.keep_inside(center, _paper)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	_paper.add_child(column)
	var title := Cartoleria.ink_label(28)
	title.name = "Title"
	title.text = "ROULETTE_TITLE"
	column.add_child(title)
	var sides := HBoxContainer.new()
	sides.add_theme_constant_override("separation", 26)
	column.add_child(sides)
	sides.add_child(_build_card())
	var right := VBoxContainer.new()
	right.add_theme_constant_override("separation", 10)
	sides.add_child(right)
	right.add_child(_build_cloth())
	_odds = _line("Odds", 22)
	right.add_child(_odds)
	_prize = _line("Prize", 20)
	_prize.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	# Due righe sempre, così il foglio non cambia misura da una puntata all'altra.
	_prize.custom_minimum_size = Vector2(14 * CELL, 56)
	right.add_child(_prize)
	var buttons := HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 16)
	column.add_child(buttons)
	_spin = Cartoleria.button("ROULETTE_SPIN", 24)
	_spin.name = "Spin"
	_spin.add_theme_color_override("font_color", Cartoleria.STAMP_RED)
	_spin.pressed.connect(wager)
	buttons.add_child(_spin)
	var shut := Cartoleria.button("ALBUM_CLOSE", 24)
	shut.name = "Close"
	shut.pressed.connect(close)
	buttons.add_child(shut)


func _line(node_name: String, font_size: int) -> Label:
	var out := Cartoleria.ink_label(font_size)
	out.name = node_name
	return out


func _build_card() -> Control:
	var out := VBoxContainer.new()
	out.add_theme_constant_override("separation", 6)
	# La cornice tiene il posto anche a mani vuote.
	var frame := Control.new()
	frame.custom_minimum_size = CARD_SIZE
	out.add_child(frame)
	_picture = TextureRect.new()
	_picture.name = "Picture"
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://assets/shaders/card_holo.gdshader")
	_picture.material = paint
	frame.add_child(_picture)
	_name = _line("CardName", 20)
	_name.custom_minimum_size.x = CARD_SIZE.x
	_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	out.add_child(_name)
	_value = _line("CardValue", 18)
	out.add_child(_value)
	_arrows = HBoxContainer.new()
	_arrows.name = "Arrows"
	out.add_child(_arrows)
	for step: int in [-1, 1]:
		var arrow := Cartoleria.button("←" if step < 0 else "→", 22)
		arrow.pressed.connect(scroll.bind(step))
		_arrows.add_child(arrow)
	return out


## Il panno, come sul tavolo: lo zero, tre righe di numeri con le colonne in fondo, le dozzine e le altre.
func _build_cloth() -> Control:
	var cloth := ColorRect.new()
	cloth.name = "Cloth"
	cloth.color = FELT
	cloth.custom_minimum_size = Vector2(14, 5) * CELL
	_add_cell(cloth, "0", Rect2(0, 0, 1, 3), GREEN)
	for number in range(1, Roulette.NUMBERS):
		@warning_ignore("integer_division")
		var spot := Vector2(1 + (number - 1) / 3, 2 - (number - 1) % 3)
		_add_cell(cloth, str(number), Rect2(spot, Vector2.ONE), number_color(number))
	for i in 3:
		_add_cell(cloth, "COLUMN%d" % (i + 1), Rect2(13, 2 - i, 1, 1), FELT)
		_add_cell(cloth, "DOZEN%d" % (i + 1), Rect2(1 + 4 * i, 3, 4, 1), FELT)
	var row := ["LOW", "EVEN", "RED", "BLACK", "ODD", "HIGH"]
	for i in row.size():
		_add_cell(cloth, row[i], Rect2(1 + 2 * i, 4, 2, 1), {"RED": RED, "BLACK": BLACK}.get(row[i], FELT))
	return cloth


func _add_cell(cloth: Control, id: String, place: Rect2, color: Color) -> void:
	var cell := Button.new()
	cell.name = id
	cell.toggle_mode = true
	cell.focus_mode = Control.FOCUS_NONE
	cell.text = WORDS.get(id, NUMERALS.get(id, id))
	cell.position = place.position * CELL
	cell.size = place.size * CELL
	cell.add_theme_font_size_override("font_size", 19)
	for state: String in ["normal", "hover", "pressed", "hover_pressed"]:
		var box := StyleBoxFlat.new()
		box.bg_color = color.lightened(0.15) if state == "hover" else color
		box.border_color = CardFace.RARITY_COLORS[CardSetData.Rarity.LEGENDARY] if state.ends_with("pressed") else Cartoleria.PAPER
		box.set_border_width_all(4 if state.ends_with("pressed") else 1)
		cell.add_theme_stylebox_override(state, box)
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		cell.add_theme_color_override(state, Color.WHITE)
	cell.pressed.connect(choose.bind(id))
	cloth.add_child(cell)
	_cells[id] = cell
