class_name StrikesHud
extends Control
## I richiami del negozio in cui ti trovi (SPEC §4.3, §10, Cartoleria): un foglietto con tre
## caselle a penna, barrate in rosso una per richiamo, e accanto "1 su 3", così si legge
## anche senza il colore. Compare entrando in un negozio e sparisce uscendo.
## Non dice mai se qualcuno ti sta guardando: quello si capisce dai commessi (§4.1).

const BOX := 22.0
const GAP := 6.0
const TILT_DEGREES := 1.5

var _note: PanelContainer
var _boxes: Control
var _count: Label
var _shop := -1
## Parte diverso da ogni valore, così il primo `show_strikes` disegna (o nasconde) davvero.
var _shown := -2


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	# Se cambia lo spazio (la finestra, la scala dell'interfaccia §10.2) torna al suo posto da solo.
	resized.connect(_place)
	EventBus.shop_entered.connect(_on_shop_entered)
	EventBus.shop_left.connect(_on_shop_left)
	show_strikes(-1)


func _process(_delta: float) -> void:
	var run: Run = Game.run
	if run == null or not run.has_shop(_shop):
		show_strikes(-1)
	else:
		show_strikes(run.shop_at(_shop).strikes)


## Barra `strikes` caselle su 3; con un numero negativo il foglietto è nascosto.
func show_strikes(strikes: int) -> void:
	if strikes == _shown:
		return
	# Entrando in un negozio si vedono quelli già presi: la penna scrive solo i nuovi.
	if _shown >= 0 and strikes > _shown:
		Audio.paper.pen()
	_shown = strikes
	_note.visible = strikes >= 0
	if strikes >= 0:
		_count.text = tr("STRIKES_COUNT") % [strikes, RunShop.MAX_STRIKES]
		_boxes.queue_redraw()
		_place.call_deferred()


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		var strikes := _shown
		_shown = -2
		show_strikes(strikes)


## Quello che si legge sul foglietto, "1 su 3"; vuoto se è nascosto.
func shown_text() -> String:
	return _count.text if _note.visible else ""


func _on_shop_entered(shop: int) -> void:
	_shop = shop


func _on_shop_left(shop: int) -> void:
	if shop == _shop:
		_shop = -1


func _build() -> void:
	_note = PanelContainer.new()
	_note.name = "StrikesNote"
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.rotation_degrees = TILT_DEGREES
	_note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(14, 10)))
	Cartoleria.tape(_note)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 10)
	_note.add_child(row)
	_boxes = Control.new()
	_boxes.name = "Boxes"
	_boxes.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boxes.custom_minimum_size = Vector2(RunShop.MAX_STRIKES * BOX + (RunShop.MAX_STRIKES - 1) * GAP, BOX)
	_boxes.draw.connect(_draw_boxes)
	row.add_child(_boxes)
	_count = Cartoleria.ink_label(20)
	_count.name = "Count"
	row.add_child(_count)
	add_child(_note)


func _draw_boxes() -> void:
	for i in RunShop.MAX_STRIKES:
		var rect := Rect2(Vector2(i * (BOX + GAP), 0), Vector2(BOX, BOX))
		_boxes.draw_rect(rect, Cartoleria.INK, false, 2.0)
		if i < _shown:
			var inset := rect.grow(-3.0)
			_boxes.draw_line(inset.position, inset.end, Cartoleria.STAMP_RED, 3.0)
			_boxes.draw_line(Vector2(inset.end.x, inset.position.y), Vector2(inset.position.x, inset.end.y),
					Cartoleria.STAMP_RED, 3.0)


## In alto a destra, sotto la minimappa (a sinistra c'è il post-it di orologio e soldi).
func _place() -> void:
	_note.reset_size()
	_note.pivot_offset = _note.size / 2.0
	_note.position = Vector2(size.x - _note.size.x - 28.0, 24.0 + Minimap.CARD.y + 22.0)
