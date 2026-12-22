class_name Shutter
extends Node3D
## La saracinesca di un negozio (SPEC §3.8 B): scende con la sirena di una Granata
## risucchiatutto. Sta appena dentro la porta, arrotolata finché non serve, e non ferma nessuno:
## se sei uscito in tempo lo decide `ShopGrenade`.

const SCENE := preload("res://scenes/city/visual/shutter.tscn")
## Quanto è alta la porta che chiude, e una stecca.
const HEIGHT := 2.2
const SLAT := 0.2
## Risale più in fretta di quanto scende.
const RAISE_SECONDS := 0.8

var _slats: Node3D
var _closed := -1.0
var _tween: Tween


func _ready() -> void:
	var visual := SCENE.instantiate()
	add_child(visual)
	_slats = visual.get_node("Slats")
	set_closed(0.0)


## Quanto è scesa: 0 aperta (non si vede), 1 chiusa.
func closed() -> float:
	return _closed


## La mette subito a `amount`, da 0 a 1.
func set_closed(amount: float) -> void:
	if _tween != null:
		_tween.kill()
		_tween = null
	_place(amount)


## La porta a `amount` in `seconds`.
func slide(amount: float, seconds: float) -> void:
	set_closed(_closed)
	_tween = create_tween()
	_tween.tween_method(_place, _closed, amount, seconds).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)


## Se sta risalendo o scendendo da sola.
func is_sliding() -> bool:
	return _tween != null and _tween.is_running()


func _place(amount: float) -> void:
	if amount == _closed:
		return
	_closed = amount
	visible = amount > 0.0
	for i in _slats.get_child_count():
		var slat := _slats.get_child(i) as Node3D
		var bottom := HEIGHT * (1.0 - amount) + i * SLAT
		slat.position.y = bottom + SLAT / 2.0
		# Le stecche ancora arrotolate stanno nel cassonetto.
		slat.visible = bottom < HEIGHT
