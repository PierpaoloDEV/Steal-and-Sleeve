extends Node
## Avvio: carica il menu oppure la città (SPEC §12.4). Per ora c'è solo il menu.

const MENU_SCENE := "res://scenes/ui/main_menu.tscn"


func _ready() -> void:
	add_child(load(MENU_SCENE).instantiate())
