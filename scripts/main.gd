extends Node
## Avvio: carica il menu oppure la città (SPEC §12.4). Il menu ha le 3 partite (§12.5): una
## vuota ne comincia una nuova, una salvata riprende da dove era rimasta. Il menu vero, nello
## stile Cartoleria, arriverà col suo ticket.

const MENU_SCENE := "res://scenes/ui/main_menu.tscn"
const CITY_SCENE := "res://scenes/city/city.tscn"
## Quanto resta a schermo l'avviso del salvataggio rovinato.
const NOTICE_SECONDS := 5.0

var _shown: Node


func _ready() -> void:
	show_menu()


func show_menu() -> void:
	_show(load(MENU_SCENE).instantiate())
	for slot in range(1, SaveSystem.SLOT_COUNT + 1):
		var button := _shown.get_node("Column/Slot%d" % slot) as Button
		button.text = slot_label(slot)
		button.pressed.connect(play.bind(slot))


## Cosa dice il bottone della partita `slot`: vuota, oppure il giorno e i soldi.
func slot_label(slot: int) -> String:
	var found := SaveSystem.files.read(slot)
	if found.is_empty():
		return tr("SLOT_EMPTY") % slot
	var run: Run = found.run
	return tr("SLOT_SAVED") % [slot, run.day, MoneyText.text(run.money)]


## Gioca la partita `slot`: la riprende se c'è, altrimenti ne comincia una nuova.
func play(slot: int) -> void:
	var found := SaveSystem.load_game(slot)
	if found.is_empty():
		SaveSystem.new_game(slot)
	_show(load(CITY_SCENE).instantiate())
	if found.get("recovered", false):
		_notice(tr("SAVE_RECOVERED") % Game.run.day)


## Un foglietto in alto per qualche secondo.
func _notice(message: String) -> void:
	var layer := CanvasLayer.new()
	layer.name = "Notice"
	layer.layer = 20
	add_child(layer)
	var note := PanelContainer.new()
	note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(20, 12)))
	note.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	note.offset_top = 40.0
	note.grow_horizontal = Control.GROW_DIRECTION_BOTH
	var label := Cartoleria.ink_label(24)
	label.text = message
	note.add_child(label)
	layer.add_child(note)
	get_tree().create_timer(NOTICE_SECONDS).timeout.connect(layer.queue_free)


func _show(scene: Node) -> void:
	if _shown != null:
		_shown.queue_free()
	_shown = scene
	add_child(scene)
