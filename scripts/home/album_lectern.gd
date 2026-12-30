class_name AlbumLectern
extends Node3D
## Il leggio a muro col librone dell'Album (SPEC §7.4), accanto al banco da lavoro. Non
## occupa celle. Di sera "[E] Apri l'Album" apre il libro (`AlbumBook`) a tutto schermo: il
## giocatore resta fermo finché non lo chiude con **E** o **Esc**. Le carte si mettono dal
## mazzetto, preso dal vassoio del banco.
## L'aspetto sta nella scena visiva `lectern.tscn` (§12.6). La scena non tocca i dati: le
## carte entrano chiedendolo al Run.

const SCENE := preload("res://scenes/home/visual/lectern.tscn")

var run: Run
var book: AlbumBook

var _visual: Node3D
var _use: Interactable
var _player: Player


func setup(p_run: Run) -> void:
	run = p_run
	_visual = SCENE.instantiate()
	_visual.name = "Visual"
	add_child(_visual)
	_use = Interactable.new()
	_use.name = "Interactable"
	_use.prompt_key = "OPEN_ALBUM"
	_use.interacted.connect(_on_used)
	_visual.get_node("Stand").add_child(_use)
	var layer := CanvasLayer.new()
	layer.name = "BookLayer"
	layer.layer = 6
	add_child(layer)
	book = AlbumBook.new()
	book.name = "Book"
	layer.add_child(book)
	book.closed.connect(_on_closed)
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


## Se il libro è aperto.
func is_open() -> bool:
	return book.visible


## Apre il libro per `player`, che resta fermo finché non lo chiude.
func open_for(player: Player) -> void:
	if is_open() or not _can_open():
		return
	_player = player
	player.lock()
	book.open(run)


func _sync() -> void:
	_use.enabled = _can_open() and not is_open()


## Di sera, e non mentre si costruisce (§6.1).
func _can_open() -> bool:
	return run.is_evening() and not run.building


func _on_used(by: Node) -> void:
	if by is Player:
		open_for(by as Player)


func _on_closed() -> void:
	if _player != null:
		_player.unlock()
		_player = null
