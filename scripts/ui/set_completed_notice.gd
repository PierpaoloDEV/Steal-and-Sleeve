class_name SetCompletedNotice
extends PostItNotice
## L'avviso a schermo quando completi un set nell'Album (SPEC §7.4): "Set completato: Mostri
## del Condominio!" su un post-it in alto, che non ferma il gioco e se ne va da solo. Arriva
## anche mentre stai rubando, perché ascolta l'EventBus (`set_completed`), a mano o col
## Raccoglitore.


func _ready() -> void:
	super()
	EventBus.set_completed.connect(show_set)


## Mostra l'avviso per il set `set_id`, dopo quelli già in coda.
func show_set(set_id: String) -> void:
	var card_set := CardSets.find(set_id)
	say(tr("SET_COMPLETED_NOTICE") % (card_set.display_name() if card_set != null else set_id))


func _make_note() -> PanelContainer:
	var note := Cartoleria.sheet(Vector2(22, 10), Cartoleria.POST_IT, -0.02, true)
	note.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	note.grow_horizontal = Control.GROW_DIRECTION_BOTH
	note.offset_top = 70
	_label = Cartoleria.ink_label(28)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_child(_label)
	return note
