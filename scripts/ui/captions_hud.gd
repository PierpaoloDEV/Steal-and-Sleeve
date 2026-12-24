class_name CaptionsHud
extends Control
## I sottotitoli dei suoni e delle voci (SPEC §10.2), due opzioni separate: in basso a destra, una
## riga breve per suono con la direzione da cui arriva, "◀ passi", "▲ Ah!". Ascolta
## `EventBus.sound_heard` e `EventBus.voice_heard`: un suono nuovo si aggiunge emettendo uno dei due
## quando parte, e mettendo la sua chiave in `ORDER` se deve passare avanti agli altri.
## Dice solo quello che sentiresti: un suono troppo lontano non si scrive, uno che si ripete da solo
## (il ronzio, l'allarme) resta finché suona. Non è un indicatore "ti vedono" (§4.1).

## Quanto resta una riga di un suono breve, e di una voce.
const SOUND_SECONDS := 1.5
const VOICE_SECONDS := 2.5
const MAX_LINES := 4
const MARGIN := Vector2(28, 28)
## Una riga più lunga va a capo.
const MAX_WIDTH := 440.0
const FRONT := "▲"
const RIGHT := "▶"
const BEHIND := "▼"
const LEFT := "◀"
## Se le righe sono troppe restano queste, dalla più importante; poi le voci.
const ORDER: Array[String] = ["CAPTION_SIREN", "CAPTION_ALARM", "CAPTION_BEEP", "CAPTION_GASP",
		"CAPTION_KEYS", "CAPTION_RICH", "CAPTION_INFLUENCER", "CAPTION_STEPS", "CAPTION_HUM"]


## Un suono che si sta sentendo.
class Heard:
	extends RefCounted
	var key := ""
	## Le parole, se è una voce.
	var words := ""
	var source: Node3D
	var heard_from := 0.0
	var left := 0.0

	func is_voice() -> bool:
		return not words.is_empty()

	## Se si sente ancora: per un po' o, se si ripete da solo, finché suona.
	func is_alive() -> bool:
		if not is_instance_valid(source) or not source.is_inside_tree():
			return false
		return left > 0.0 or is_looping() and Audio.is_on(source)

	## Se tace perché ce ne sono di più vicini (`Audio`): torna quando si risente.
	func is_hushed() -> bool:
		return left <= 0.0 and not (source as AudioStreamPlayer3D).playing

	func is_looping() -> bool:
		var speaker := source as AudioStreamPlayer3D
		return speaker != null and SoundSpec.loops(speaker.stream)


var _heard: Array[Heard] = []
var _note: PanelContainer
var _lines: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note = Cartoleria.sheet(Vector2(14, 8), Cartoleria.PAPER, 0.0, false)
	_note.name = "Captions"
	_note.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_note.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_note.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_note.offset_right = -MARGIN.x
	_note.offset_bottom = -MARGIN.y
	_note.visible = false
	add_child(_note)
	_lines = Cartoleria.ink_label(22)
	_lines.name = "Lines"
	_lines.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_lines.add_theme_constant_override("line_spacing", -8)
	_note.add_child(_lines)
	EventBus.sound_heard.connect(_on_sound)
	EventBus.voice_heard.connect(_on_voice)


## Quello che si legge adesso, una riga per suono; vuoto se non c'è niente.
func shown_text() -> String:
	return _lines.text if _note.visible else ""


func _process(delta: float) -> void:
	for heard in _heard:
		heard.left -= delta
	_heard = _heard.filter(func(h: Heard) -> bool: return h.is_alive())
	_refresh()


func _on_sound(key: String, source: Node3D, heard_from: float) -> void:
	_hear(key, "", source, heard_from, SOUND_SECONDS)


func _on_voice(speaker: String, words: String, source: Node3D, heard_from: float) -> void:
	if not words.is_empty():
		_hear(speaker, words, source, heard_from, VOICE_SECONDS)


## Lo stesso suono dalla stessa parte (un altro passo) allunga la riga che c'è già.
func _hear(key: String, words: String, source: Node3D, heard_from: float, seconds: float) -> void:
	var found: Heard = null
	for heard in _heard:
		if heard.source == source and heard.key == key and heard.is_voice() != words.is_empty():
			found = heard
	if found == null:
		found = Heard.new()
		found.key = key
		found.source = source
		_heard.append(found)
	found.words = words
	found.heard_from = heard_from
	found.left = seconds


func _refresh() -> void:
	var camera := get_viewport().get_camera_3d()
	var shown: Array[Heard] = []
	if camera != null:
		for heard in _heard:
			var wanted: bool = Settings.get_value("voice_captions" if heard.is_voice() else "sound_captions")
			if wanted and heard.is_alive() and not heard.is_hushed() \
					and heard.source.global_position.distance_to(camera.global_position) <= heard.heard_from:
				shown.append(heard)
	shown.sort_custom(func(a: Heard, b: Heard) -> bool: return _rank(a) < _rank(b))
	var lines := PackedStringArray()
	for heard in shown:
		var line := "%s %s" % [direction(camera.global_transform, heard.source.global_position), _text(heard)]
		if lines.size() < MAX_LINES and not line in lines:
			lines.append(line)
	var text := "\n".join(lines)
	if text != _lines.text:
		_write(text)
	_note.visible = not text.is_empty()


## Scrive il foglietto. Se è troppo largo per stare accanto alle tasche ci sale sopra.
func _write(text: String) -> void:
	_lines.autowrap_mode = TextServer.AUTOWRAP_OFF
	_lines.custom_minimum_size.x = 0.0
	_lines.text = text
	var widest := minf(MAX_WIDTH, size.x * 0.55)
	if _lines.get_combined_minimum_size().x > widest:
		_lines.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_lines.custom_minimum_size.x = widest
	var beside := size.x / 2.0 - PocketsHud.HALF_WIDTH - MARGIN.x
	var up := PocketsHud.HEIGHT if _note.get_combined_minimum_size().x > beside else MARGIN.y
	_note.offset_bottom = -up
	_note.offset_top = -up
	_note.offset_left = -MARGIN.x


static func _rank(heard: Heard) -> int:
	var at := ORDER.find(heard.key)
	return at if at >= 0 else ORDER.size()


func _text(heard: Heard) -> String:
	return tr("CAPTION_VOICE") % [tr(heard.key), heard.words] if heard.is_voice() else tr(heard.key)


## La freccia verso `point` per chi guarda come `view`: davanti, a destra, dietro o a sinistra.
static func direction(view: Transform3D, point: Vector3) -> String:
	var to := point - view.origin
	var ahead := -view.basis.z
	var angle := Vector2(ahead.x, ahead.z).angle_to(Vector2(to.x, to.z))
	if absf(angle) <= PI / 4.0:
		return FRONT
	if absf(angle) >= PI * 3.0 / 4.0:
		return BEHIND
	return RIGHT if angle > 0.0 else LEFT
