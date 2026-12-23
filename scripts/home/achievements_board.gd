class_name AchievementsBoard
extends Node3D
## La **Lavagnetta dei traguardi** (SPEC §2.4): l'ardesia da bar nel locale davanti, accanto alla
## Mensola dei trofei. Da lontano si leggono il conteggio e gli ultimi sbloccati, in gessetto colorato
## finché non li guardi da vicino. **E**, di giorno e di sera, avvicina la telecamera e apre
## `AchievementsPanel`.
## L'aspetto sta in `achievements_board.tscn` (§12.6): l'origine è al centro della lavagnetta, il
## fronte guarda +Z. La scena non tocca i dati: legge il Run e si rimette in pari.

const SCENE := preload("res://scenes/home/visual/achievements_board.tscn")
## Le righe che si leggono da lontano.
const ROWS := 5
const APPROACH_SECONDS := 0.35

var run: Run
var panel: AchievementsPanel

var _visual: Node3D
var _camera: Camera3D
var _player: Player
## Quello che c'è scritto adesso: se il Run dice altro, si riscrive.
var _written := []


func setup(p_run: Run) -> void:
	run = p_run
	_visual = SCENE.instantiate()
	_visual.name = "Visual"
	add_child(_visual)
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "ACHIEVEMENTS_LOOK"
	use.interacted.connect(func(by: Node) -> void:
		if by is Player:
			open_for(by as Player))
	_visual.get_node("Board").add_child(use)
	_camera = Camera3D.new()
	_camera.name = "Camera"
	add_child(_camera)
	var layer := CanvasLayer.new()
	layer.name = "PanelLayer"
	layer.layer = 6
	add_child(layer)
	panel = AchievementsPanel.new()
	panel.name = "Panel"
	layer.add_child(panel)
	panel.closed.connect(_on_closed)
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


func is_open() -> bool:
	return panel.visible


## Avvicina la telecamera e riempie lo schermo con la Lavagnetta; `player` resta fermo finché non la
## chiude.
func open_for(player: Player) -> void:
	if is_open():
		return
	_player = player
	player.lock()
	var from := player.get_viewport().get_camera_3d()
	var view := (_visual.get_node("ViewSpot") as Node3D).global_transform
	_camera.global_transform = from.global_transform if from != null else view
	_camera.fov = from.fov if from != null else 70.0
	_camera.make_current()
	create_tween().tween_property(_camera, "global_transform", view, APPROACH_SECONDS) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	panel.open(run)


func close() -> void:
	panel.close()


## Quello che si legge da lontano sulla riga `row`, dall'alto.
func row_text(row: int) -> String:
	return tr(_row(row).text)


func _on_closed(changed: bool) -> void:
	_camera.clear_current(true)
	if _player != null:
		_player.unlock()
		_player = null
	if changed:
		SaveSystem.save_now()


func _row(row: int) -> FittedSign:
	return _visual.get_node("Row%d" % row)


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED:
		_written = []


## Il conteggio e gli ultimi sbloccati, dal più recente.
func _sync() -> void:
	var state := [run.achievements.unlocked.size(), run.achievements.unseen.size()]
	if state == _written:
		return
	_written = state
	(_visual.get_node("Count") as FittedSign).show_text(AchievementsPanel.count_text(run))
	var mine := run.achievements.unlocked
	for i in ROWS:
		var row := _row(i)
		var id := mine[mine.size() - 1 - i] if i < mine.size() else ""
		row.modulate = AchievementsPanel.FADED_CHALK if id.is_empty() \
				else AchievementsPanel.FRESH_CHALK if run.achievements.unseen.has(id) \
				else AchievementsPanel.CHALK
		row.show_text("???" if id.is_empty() else "✓ " + Achievements.title(id))
