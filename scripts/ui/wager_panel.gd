class_name WagerPanel
extends Control
## Quello che hanno in comune i pannelli dei tavoli del casinò (SPEC §3.11), a tutto schermo e nell'aspetto
## Cartoleria (§10): a sinistra la carta da puntare, che è quella in cima al mazzetto (la rotella o le frecce la
## cambiano), a destra il gioco, in basso i bottoni. **E** o **Esc** chiudono.
## Chi la estende riempie `right` e `buttons` in `_build_game` e si rimette in pari in `_refresh_game`.

## Il pannello è stato chiuso.
signal closed

const CARD_SIZE := Vector2(206, 288)

var run: Run
var right: VBoxContainer
var buttons: HBoxContainer

var _mouse_before := Input.MOUSE_MODE_CAPTURED
var _paper: PanelContainer
var _title: Label
var _picture: TextureRect
var _name: Label
var _value: Label
var _arrows: HBoxContainer


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	_build_game()
	var shut := Cartoleria.button("ALBUM_CLOSE", 24)
	shut.name = "Close"
	shut.pressed.connect(close)
	buttons.add_child(shut)
	visible = false
	CardArt.art_ready.connect(_on_art_ready)


func open(p_run: Run) -> void:
	run = p_run
	visible = true
	Audio.paper.sheet()
	_mouse_before = Input.mouse_mode
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	refresh()


func close() -> void:
	if not visible:
		return
	visible = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = _mouse_before
	closed.emit()


## La carta da puntare; null a mani vuote.
func card() -> Card:
	return run.bundle_in_order().top()


## Se adesso si può cambiare carta.
func can_scroll() -> bool:
	return run.bundle.size() > 1


## Passa alla carta `step` posti più in là.
func scroll(step: int) -> void:
	if can_scroll():
		run.bundle_in_order().scroll(step)
	refresh()


func refresh() -> void:
	var shown := card()
	_picture.visible = shown != null
	_arrows.visible = can_scroll()
	_name.text = shown.printed_name() if shown != null else tr("ROULETTE_NO_CARDS")
	_value.text = ""
	if shown != null:
		_picture.texture = CardArt.big_texture(shown)
		CardFace.set_holo(_picture.material as ShaderMaterial, shown)
		_value.text = MoneyText.text(run.market.price(shown))
		if run.bundle.has(shown):
			_value.text += " · %d/%d" % [run.bundle_in_order().at + 1, run.bundle.size()]
	_refresh_game(shown)


## Perché `shown` non si può puntare; vuoto se si può.
func refusal(shown: Card) -> String:
	if shown == null or run.can_wager(shown):
		return ""
	return tr("ROULETTE_NO_COPIES") if shown.is_copy \
			else tr("ROULETTE_STAMP_FULL") % NumberText.factor(shown.stamp)


## Cosa succede vincendo `multiplier` volte `shown`, e se il tetto taglia qualcosa.
func prize_text(shown: Card, multiplier: float) -> String:
	var stamp := shown.stamp_after(multiplier)
	var out := tr("ROULETTE_PRIZE") % [NumberText.factor(stamp),
			MoneyText.text(run.market.price(shown.with_stamp(stamp)))]
	if shown.stamp * multiplier > Balance.shared().stamp_cap:
		out += " " + tr("ROULETTE_CAPPED") % NumberText.factor(stamp)
	return out


## Il gioco a destra e i suoi bottoni, prima di "Chiudi".
func _build_game() -> void:
	pass


func _refresh_game(_shown: Card) -> void:
	pass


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
	_title = Cartoleria.ink_label(28)
	_title.name = "Title"
	column.add_child(_title)
	var sides := HBoxContainer.new()
	sides.add_theme_constant_override("separation", 26)
	column.add_child(sides)
	sides.add_child(_build_card())
	right = VBoxContainer.new()
	right.add_theme_constant_override("separation", 10)
	sides.add_child(right)
	buttons = HBoxContainer.new()
	buttons.add_theme_constant_override("separation", 16)
	column.add_child(buttons)


## Un bottone in basso, rosso se è quello che punta.
func add_button(key: String, node_name: String, action: Callable, red := false) -> Button:
	var out := Cartoleria.button(key, 24)
	out.name = node_name
	if red:
		out.add_theme_color_override("font_color", Cartoleria.STAMP_RED)
	out.pressed.connect(action)
	buttons.add_child(out)
	return out


func add_line(into: Control, node_name: String, font_size: int) -> Label:
	var out := Cartoleria.ink_label(font_size)
	out.name = node_name
	into.add_child(out)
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
	_name = add_line(out, "CardName", 20)
	_name.custom_minimum_size.x = CARD_SIZE.x
	_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_value = add_line(out, "CardValue", 18)
	_arrows = HBoxContainer.new()
	_arrows.name = "Arrows"
	out.add_child(_arrows)
	for step: int in [-1, 1]:
		var arrow := Cartoleria.button("←" if step < 0 else "→", 22)
		arrow.pressed.connect(scroll.bind(step))
		_arrows.add_child(arrow)
	return out
