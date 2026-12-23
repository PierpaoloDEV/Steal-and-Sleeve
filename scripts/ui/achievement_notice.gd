class_name AchievementNotice
extends PostItNotice
## Il post-it di un traguardo sbloccato (SPEC §2.4): "Traguardo: Cliente onesto", storto
## nell'angolo in alto a sinistra, sotto l'orologio (a destra ci sono la mappa e i richiami), col colpo del timbro. Arriva ovunque tu sia, perché ascolta l'EventBus
## (`achievement_unlocked`), non ferma il gioco e se ne va da solo.

const WIDTH := 230.0
const TILT := -4.0
const MARGIN := Vector2(28, 188)

var _sound: AudioStreamPlayer


func _ready() -> void:
	super()
	_sound = AudioStreamPlayer.new()
	_sound.name = "Stamp"
	_sound.bus = &"Effects"
	add_child(_sound)
	EventBus.achievement_unlocked.connect(show_achievement)


## Mostra il traguardo `id`, dopo quelli già in coda.
func show_achievement(id: String) -> void:
	say(tr("ACHIEVEMENT_NOTICE") % Achievements.title(id))


func _make_note() -> PanelContainer:
	var note := Cartoleria.sheet(Vector2(18, 16), Cartoleria.POST_IT, TILT, true)
	note.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	note.offset_left = MARGIN.x
	note.offset_top = MARGIN.y
	_label = Cartoleria.ink_label(26)
	_label.custom_minimum_size.x = WIDTH
	_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_child(_label)
	return note


func _shown() -> void:
	if DisplayServer.get_name() == "headless":
		return
	_sound.stream = PartySounds.stamp()
	_sound.play()
