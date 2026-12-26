class_name TipNote
extends Control
## Il foglietto della Soffiata (SPEC §9.3): tutto il giorno dice in quale negozio e dove è
## nascosta la chiave della vetrinetta. Sparisce quando non serve più. Legge il Run.

var run: Run

var _note: PanelContainer
var _label: Label


func setup(p_run: Run) -> void:
	run = p_run


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note = Cartoleria.sheet(Vector2(16, 10), Cartoleria.POST_IT, 0.02, true)
	_note.name = "Note"
	_note.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	_note.offset_left = 28
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.visible = false
	add_child(_note)
	_label = Cartoleria.ink_label(18)
	_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_label.custom_minimum_size = Vector2(230, 0)
	_note.add_child(_label)


func _process(_delta: float) -> void:
	var shop := run.tipped_shop() if run != null else -1
	if shop >= 0 and not _note.visible:
		Audio.paper.tape()
	_note.visible = shop >= 0
	if shop < 0:
		return
	var here := run.shop_at(shop)
	var text := tr("TIP_OFF_NOTE") % [tr(here.shop_name), tr(here.data.key_spots[here.key_spot()].name_key)]
	if _label.text != text:
		_label.text = text


## Quello che dice il foglietto adesso; vuoto se non c'è.
func shown_text() -> String:
	return _label.text if _note.visible else ""
