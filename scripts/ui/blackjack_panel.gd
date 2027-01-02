class_name BlackjackPanel
extends WagerPanel
## Il pannello del blackjack (SPEC §3.11): accanto alla carta puntata ci sono la mano del banco e la tua, fatte
## con le Comuni del set base. Su ogni carta un bollino ne dice il valore. Le carte arrivano una alla volta; a
## mano finita il banco scopre la sua e si legge com'è andata. Le mosse le fa il tavolo (`asked`), che salva
## prima di farle vedere; quando è tutto scoperto il pannello lo avvisa (`shown`).

## Le mosse: punta la carta mostrata, "carta", "sto".
enum Move { DEAL, HIT, STAND }

signal asked(move: Move)
## La mano finita è tutta sul tavolo: si può chiudere.
signal shown

const ROW := Vector2(700, 150)
const CARD := Vector2(104, 145.4)
const GAP := 8.0
const BADGE := 38.0
## Quanto passa tra una carta e l'altra.
const STEP_SECONDS := 0.45
const BACK := Color("2a1c3c")

var _hand: BlackjackHand
## Quante carte si vedono già, di tutti e due, e se il banco ha scoperto la sua seconda.
var _mine := 0
var _theirs := 0
var _hole_open := false
var _ended := false
var _wait := 0.0
var _rules: Label
var _dealer_total: Label
var _your_total: Label
var _dealer_row: Control
var _your_row: Control
var _message: Label
var _deal: Button
var _hit: Button
var _stand: Button


func open(p_run: Run) -> void:
	_hand = p_run.blackjack
	_ended = false
	_hole_open = false
	# Una mano lasciata a metà si ritrova com'era, senza ridare le carte.
	_mine = _hand.player().size() if _hand != null else 0
	_theirs = 2 if _hand != null else 0
	_wait = STEP_SECONDS
	super(p_run)


func close() -> void:
	# Chi se ne va mentre il banco scopre le carte prende subito il risultato.
	if visible and _hand != null and not _ended and _hand.is_over():
		_finish()
	super()


func card() -> Card:
	return run.blackjack.card if run.blackjack != null else super()


func can_scroll() -> bool:
	return run.blackjack == null and super()


## Mostra la mano appena cominciata.
func show_deal() -> void:
	_hand = run.blackjack
	_mine = 0
	_theirs = 0
	_hole_open = false
	_ended = false
	_wait = 0.0
	# Pronte prima che si vedano.
	var first: Array[Card] = []
	for index: int in _hand.deck.slice(0, 8):
		first.append(_common(index))
	CardArt.prepare(first)
	refresh()


func can_ask(move: Move) -> bool:
	return not ({Move.DEAL: _deal, Move.HIT: _hit, Move.STAND: _stand}[move] as Button).disabled


func ask(move: Move) -> void:
	if can_ask(move):
		asked.emit(move)


## Quello che si legge: punteggi e messaggio.
func texts() -> Array[String]:
	return [_dealer_total.text, _your_total.text, _message.text]


## I bollini delle carte scoperte, del banco e tue.
func badges() -> Array:
	var out := []
	for row: Control in [_dealer_row, _your_row]:
		out.append(row.get_children().filter(func(c: Node) -> bool: return c.has_node("Badge")).map(
				func(c: Node) -> String: return (c.get_node("Badge/Value") as Label).text))
	return out


func _process(delta: float) -> void:
	if not visible or _hand == null or _ended:
		return
	_wait -= delta
	if _wait <= 0.0 and _step():
		_wait = STEP_SECONDS
		if not _ended:
			refresh()


## Fa vedere la prossima carta; false se per ora non c'è altro.
func _step() -> bool:
	# All'inizio una a te e una al banco, due volte.
	if _mine < 2 and _mine <= _theirs:
		_mine += 1
	elif _theirs < 2:
		_theirs += 1
	elif _mine < _hand.player().size():
		_mine += 1
	elif not _hand.is_over():
		return false
	elif not _hole_open:
		_hole_open = true
	elif _theirs < _hand.dealer().size():
		_theirs += 1
	else:
		_finish()
		return true
	Audio.paper.sheet()
	return true


func _finish() -> void:
	_mine = _hand.player().size()
	_theirs = _hand.dealer().size()
	_hole_open = true
	_ended = true
	shown.emit()
	refresh()


## Se si aspetta che il giocatore scelga.
func _your_turn() -> bool:
	return _hand != null and not _ended and not _hand.is_over() and _theirs >= 2 \
			and _mine == _hand.player().size()


func _refresh_game(bet: Card) -> void:
	_rules.text = tr("BLACKJACK_RULES") % NumberText.factor(BlackjackHand.PAYOUTS[BlackjackHand.Outcome.BLACKJACK])
	var mine: Array[int] = []
	var theirs: Array[int] = []
	if _hand != null:
		mine = _hand.player().slice(0, _mine)
		theirs = _hand.dealer().slice(0, _theirs)
	_fill(_your_row, mine, -1)
	_fill(_dealer_row, theirs, 1 if not _hole_open else -1)
	_your_total.text = tr("BLACKJACK_YOU") % (str(BlackjackHand.total(mine)) if not mine.is_empty() else "")
	var open: Array[int] = theirs if _hole_open else theirs.slice(0, 1)
	_dealer_total.text = tr("BLACKJACK_DEALER") % (str(BlackjackHand.total(open)) if not open.is_empty() else "")
	var playing := run.blackjack != null
	_deal.visible = not playing
	_deal.disabled = bet == null or not run.can_wager(bet)
	_hit.visible = playing
	_stand.visible = playing
	_hit.disabled = not _your_turn()
	_stand.disabled = _hit.disabled
	if _ended:
		_message.text = _result()
	elif playing or bet == null:
		_message.text = ""
	else:
		_message.text = refusal(bet) if _deal.disabled else prize_text(bet, 2.0)


func _result() -> String:
	var outcome := _hand.outcome()
	var stamp := NumberText.factor(_hand.card.stamp_after(BlackjackHand.PAYOUTS[outcome]))
	match outcome:
		BlackjackHand.Outcome.WON:
			return tr("BLACKJACK_WON") % stamp
		BlackjackHand.Outcome.BLACKJACK:
			return tr("BLACKJACK_NATURAL") % stamp
		BlackjackHand.Outcome.PUSH:
			return tr("BLACKJACK_PUSH")
	return tr("ROULETTE_LOST")


## Mette in `row` le carte `cards`; quella al posto `covered` è girata. Se sono tante si sovrappongono.
func _fill(row: Control, cards: Array[int], covered: int) -> void:
	for child in row.get_children():
		row.remove_child(child)
		child.queue_free()
	var step := CARD.x + GAP
	if cards.size() > 1:
		step = minf(step, (ROW.x - CARD.x) / (cards.size() - 1))
	for i in cards.size():
		var node := _back() if i == covered else _face(cards[i])
		node.size = CARD
		node.position = Vector2(i * step, (ROW.y - CARD.y) / 2.0)
		row.add_child(node)


func _face(index: int) -> Control:
	var shown_card := _common(index)
	var out := TextureRect.new()
	out.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	out.texture = CardArt.big_texture(shown_card)
	out.set_meta("art", shown_card.art_key())
	var badge := Panel.new()
	badge.name = "Badge"
	badge.size = Vector2.ONE * BADGE
	# In alto a sinistra, sopra il simbolo del tipo: si legge anche quando le carte si sovrappongono.
	badge.position = Vector2(-3, -3)
	var disc := StyleBoxFlat.new()
	disc.bg_color = Color.WHITE
	disc.border_color = Cartoleria.INK
	disc.set_border_width_all(3)
	disc.set_corner_radius_all(int(BADGE / 2.0))
	badge.add_theme_stylebox_override("panel", disc)
	out.add_child(badge)
	var value := Cartoleria.ink_label(24, Color.BLACK)
	value.name = "Value"
	value.text = BlackjackHand.badge(index)
	value.add_theme_font_override("font", preload("res://assets/fonts/card.tres"))
	value.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	value.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	badge.add_child(value)
	return out


func _back() -> Control:
	var out := Panel.new()
	var box := StyleBoxFlat.new()
	box.bg_color = BACK
	box.border_color = Cartoleria.PAPER
	box.set_border_width_all(4)
	box.set_corner_radius_all(6)
	out.add_theme_stylebox_override("panel", box)
	return out


static func _common(index: int) -> Card:
	return Card.new(CardSets.base_set(), index)


func _on_art_ready(key: String) -> void:
	super(key)
	for face in _dealer_row.get_children() + _your_row.get_children():
		if face.get_meta("art", "") == key:
			refresh()
			return


func _build_game() -> void:
	_title.text = "BLACKJACK_TITLE"
	_rules = add_line(right, "Rules", 18)
	_dealer_total = add_line(right, "DealerTotal", 22)
	_dealer_row = _add_row("DealerRow")
	_your_total = add_line(right, "YourTotal", 22)
	_your_row = _add_row("YourRow")
	_message = add_line(right, "Message", 24)
	_message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_message.custom_minimum_size = Vector2(ROW.x, 56)
	_deal = add_button("BLACKJACK_DEAL", "Deal", ask.bind(Move.DEAL), true)
	_hit = add_button("BLACKJACK_HIT", "Hit", ask.bind(Move.HIT), true)
	_stand = add_button("BLACKJACK_STAND", "Stand", ask.bind(Move.STAND))


func _add_row(node_name: String) -> Control:
	var cloth := ColorRect.new()
	cloth.color = RoulettePanel.FELT
	cloth.custom_minimum_size = ROW + Vector2(20, 16)
	right.add_child(cloth)
	var row := Control.new()
	row.name = node_name
	row.position = Vector2(10, 8)
	row.size = ROW
	cloth.add_child(row)
	return row
