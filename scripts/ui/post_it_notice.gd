class_name PostItNotice
extends Control
## Un post-it che si appiccica sullo schermo, dice una cosa e se ne va da solo, senza fermare il
## gioco. Più avvisi insieme si mostrano uno dopo l'altro. Chi lo estende dice dove sta (`_place`) e
## quando parla (`say`).

## Quanto resta a schermo ogni avviso, in secondi.
const SECONDS := 4.0

var _note: PanelContainer
var _label: Label
var _queue: Array[String] = []
var _left := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note = _make_note()
	_note.name = "Note"
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.visible = false
	add_child(_note)


## Il foglietto, già al suo posto, con dentro `_label`.
func _make_note() -> PanelContainer:
	return null


## Compare un avviso.
func _shown() -> void:
	pass


## Mostra `text`, dopo gli avvisi già in coda. Lo stesso avviso non si ripete finché si vede.
func say(text: String) -> void:
	if text == shown_text() or text in _queue:
		return
	_queue.append(text)
	if not _note.visible:
		_next()


## Quello che dice l'avviso adesso; vuoto se non c'è.
func shown_text() -> String:
	return _label.text if _note.visible else ""


func _process(delta: float) -> void:
	if not _note.visible:
		return
	_left -= delta
	if _left <= 0.0:
		_note.visible = false
		if not _queue.is_empty():
			_next()


func _next() -> void:
	_label.text = _queue.pop_front()
	_note.visible = true
	_left = SECONDS
	# Prima la misura delle parole nuove, poi la caduta: parte da dov'è adesso.
	_note.reset_size()
	Cartoleria.drop_in([_note], 0.0, false)
	Audio.paper.tape()
	_shown()
