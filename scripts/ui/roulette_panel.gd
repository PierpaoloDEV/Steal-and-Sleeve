class_name RoulettePanel
extends WagerPanel
## Il pannello della roulette (SPEC §3.11): accanto alla carta da puntare c'è il panno con tutte le puntate, e
## sotto si legge con quanti numeri su 37 si vince e quanto varrebbe la carta. "Punta e gira" chiede al tavolo di
## giocare (`wagered`).

## Si vuole puntare `card` su `bet` (una sigla di `Roulette`).
signal wagered(card: Card, bet: String)

const CELL := 50.0
const RED := Color("c4302c")
const BLACK := Color("24202a")
const GREEN := Color("28844e")
const FELT := Color("1c5c42")
## Le puntate che si leggono a parole; le altre sono numeri in ogni lingua.
const WORDS := {"RED": "ROULETTE_RED", "BLACK": "ROULETTE_BLACK", "EVEN": "ROULETTE_EVEN", "ODD": "ROULETTE_ODD"}
const NUMERALS := {"LOW": "1–18", "HIGH": "19–36", "DOZEN1": "1–12", "DOZEN2": "13–24", "DOZEN3": "25–36",
		"COLUMN1": "×3", "COLUMN2": "×3", "COLUMN3": "×3"}

## La puntata scelta: resta la stessa da un giro all'altro.
var bet := "RED"

var _odds: Label
var _prize: Label
var _spin: Button
## I bottoni del panno, per sigla.
var _cells := {}


## Il colore di `number` sulla ruota.
static func number_color(number: int) -> Color:
	return GREEN if number == 0 else RED if number in Roulette.REDS else BLACK


func choose(p_bet: String) -> void:
	bet = p_bet
	refresh()


## Chiede di puntare; niente se la carta non si può giocare.
func wager() -> void:
	if card() != null and run.can_wager(card()):
		wagered.emit(card(), bet)


## Le due righe in basso, come le legge il giocatore.
func info_text() -> String:
	return "%s\n%s" % [_odds.text, _prize.text]


func can_spin() -> bool:
	return not _spin.disabled


func _refresh_game(shown: Card) -> void:
	for id: String in _cells:
		(_cells[id] as Button).set_pressed_no_signal(id == bet)
	_spin.disabled = shown == null or not run.can_wager(shown)
	_odds.text = tr("ROULETTE_ODDS") % [Roulette.covered(bet), Roulette.NUMBERS]
	_prize.text = refusal(shown)
	if not _spin.disabled:
		_prize.text = prize_text(shown, Roulette.payout(bet))


func _build_game() -> void:
	_title.text = "ROULETTE_TITLE"
	right.add_child(_build_cloth())
	_odds = add_line(right, "Odds", 22)
	_prize = add_line(right, "Prize", 20)
	_prize.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	# Due righe sempre, così il foglio non cambia misura da una puntata all'altra.
	_prize.custom_minimum_size = Vector2(14 * CELL, 56)
	_spin = add_button("ROULETTE_SPIN", "Spin", wager, true)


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
