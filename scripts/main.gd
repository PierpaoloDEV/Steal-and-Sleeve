extends Node
## Avvio: il menu principale oppure la città (SPEC §12.4). Il menu ha le 3 partite (§12.5):
## una vuota ne comincia una nuova, una salvata riprende da dove era rimasta. Mentre si gioca
## c'è il menu di pausa (Esc), che riporta qui o chiude il gioco.

const MENU_SCENE := "res://scenes/ui/main_menu.tscn"
const CITY_SCENE := "res://scenes/city/city.tscn"
## Quanto resta a schermo l'avviso del salvataggio rovinato.
const NOTICE_SECONDS := 5.0

var _shown: Node
var _pause_layer: CanvasLayer
var pause_menu: PauseMenu


func _ready() -> void:
	_build_pause()
	show_menu()


func show_menu() -> void:
	get_tree().paused = false
	var menu := load(MENU_SCENE).instantiate() as MainMenu
	menu.continue_requested.connect(play)
	menu.new_requested.connect(new_game)
	menu.quit_requested.connect(quit)
	_show(menu)
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


## Gioca la partita `slot`: la riprende se c'è, altrimenti ne comincia una nuova.
func play(slot: int) -> void:
	var found := SaveSystem.load_game(slot)
	if found.is_empty():
		SaveSystem.new_game(slot)
	_show_city()
	if found.get("recovered", false):
		_notice(tr("SAVE_RECOVERED") % Game.run.day)


## Una partita nuova nella partita `slot`.
func new_game(slot: int) -> void:
	SaveSystem.new_game(slot)
	_show_city()


## "Parti" (§9.8): la nuova città si salva subito alla sua prima mattina, poi il viaggio sulla cartina.
## La partita resta ferma finché non si arriva.
func travel(next: Run) -> void:
	var from := Game.run.city_name()
	Game.start(next)
	Game.paused = true
	SaveSystem.save_morning()
	var map := JourneyMap.new()
	map.name = "Journey"
	map.setup(from, next.city_name())
	map.finished.connect(_arrive, CONNECT_DEFERRED)
	_show(map)


func _arrive() -> void:
	Game.paused = false
	_show_city()


func _show_city() -> void:
	var city := load(CITY_SCENE).instantiate() as City
	# Rimandato: la città è ancora nel mezzo del suo clic.
	city.city_left.connect(travel, CONNECT_DEFERRED)
	_show(city)


## Dalla pausa al menu: di sera si è appena salvato, di giorno vale la mattina.
func back_to_menu() -> void:
	pause_menu.resume()
	SaveSystem.close_game()
	show_menu()


func quit() -> void:
	SaveSystem.close_game()
	get_tree().quit()


func _build_pause() -> void:
	# Prima della città tra i figli: Esc arriva prima ai suoi foglietti (vedi PauseMenu).
	_pause_layer = CanvasLayer.new()
	_pause_layer.name = "PauseLayer"
	_pause_layer.layer = 30
	_pause_layer.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_pause_layer)
	pause_menu = PauseMenu.new()
	pause_menu.name = "PauseMenu"
	_pause_layer.add_child(pause_menu)
	pause_menu.quit_to_menu_requested.connect(back_to_menu)
	pause_menu.quit_game_requested.connect(quit)


## Un foglietto in alto per qualche secondo.
func _notice(message: String) -> void:
	var layer := CanvasLayer.new()
	layer.name = "Notice"
	layer.layer = 20
	add_child(layer)
	var note := Cartoleria.sheet(Vector2(20, 12), Cartoleria.PAPER, -1.0)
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
		# Via subito dall'albero: due scene insieme avrebbero due giocatori.
		remove_child(_shown)
		_shown.queue_free()
	_shown = scene
	add_child(scene)
