extends Node
## Avvio: carica il menu oppure la città (SPEC §12.4). "Nuova partita" comincia un Run
## nuovo e apre la città, tutta in un'unica scena.

const MENU_SCENE := "res://scenes/ui/main_menu.tscn"
const CITY_SCENE := "res://scenes/city/city.tscn"

var _shown: Node


func _ready() -> void:
	show_menu()


func show_menu() -> void:
	_show(load(MENU_SCENE).instantiate())
	_shown.get_node("Column/NewGame").pressed.connect(new_game)


## Una partita nuova: il Run comincia e si va in città.
func new_game() -> void:
	Game.start(Run.new_game())
	_show(load(CITY_SCENE).instantiate())


func _show(scene: Node) -> void:
	if _shown != null:
		_shown.queue_free()
	_shown = scene
	add_child(scene)
