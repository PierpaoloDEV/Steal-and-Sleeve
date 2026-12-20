class_name SetCompletedNotice
extends Control
## L'avviso a schermo quando completi un set nell'Album (SPEC §7.4): "Set completato: Mostri
## del Condominio!" su un post-it in alto, che non ferma il gioco e se ne va da solo. Arriva
## anche mentre stai rubando, perché ascolta l'EventBus (`set_completed`), a mano o col
## Raccoglitore. Più set insieme si mostrano uno dopo l'altro.

## Quanto resta a schermo ogni avviso, in secondi.
const SECONDS := 4.0

var _note: PanelContainer
var _label: Label
var _queue: Array[String] = []
var _left := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note = Cartoleria.sheet(Vector2(22, 10), Cartoleria.POST_IT, -0.02, true)
	_note.name = "Note"
	_note.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_note.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_note.offset_top = 70
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.visible = false
	add_child(_note)
	_label = Cartoleria.ink_label(28)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_note.add_child(_label)
	EventBus.set_completed.connect(show_set)


## Mostra l'avviso per il set `set_id`, dopo quelli già in coda.
func show_set(set_id: String) -> void:
	var card_set := CardSets.find(set_id)
	_queue.append(tr("SET_COMPLETED_NOTICE") % (card_set.display_name() if card_set != null else set_id))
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
	Cartoleria.drop_in([_note], 0.0)
