class_name MenuBackdrop
extends Control
## Lo sfondo del menu principale (SPEC §10): il video della città (`tools/menu_video` lo registra) che si
## ripete senza stacchi, sotto una velatura che fa leggere i fogli. Riempie lo schermo in ogni formato
## tagliando quello che avanza. Con "Sfondo del menu animato" spento (§10.2) resta l'immagine ferma, che è
## anche il primo fotogramma: si vede finché il video non è partito.

const VIDEO := preload("res://assets/video/menu_city.ogv")
const STILL := preload("res://assets/video/menu_city.webp")
const SETTING := "menu_motion"
const VEIL := Color(0.12, 0.08, 0.05, 0.22)

var still: TextureRect
## C'è solo con lo sfondo animato.
var video: VideoStreamPlayer


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	still = TextureRect.new()
	still.name = "Still"
	still.texture = STILL
	still.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	still.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(still)
	var veil := ColorRect.new()
	veil.name = "Veil"
	veil.color = VEIL
	veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(veil)
	resized.connect(_fit)
	Settings.changed.connect(_on_setting_changed)
	_sync()


## Dove va un'immagine grande `image` per coprire tutto `room` senza deformarsi, centrata.
static func cover(image: Vector2, room: Vector2) -> Rect2:
	var fitted := image * maxf(room.x / image.x, room.y / image.y)
	return Rect2((room - fitted) / 2.0, fitted)


func _on_setting_changed(key: String) -> void:
	if key == SETTING:
		_sync()


## Accende o toglie il video: spento non deve costare niente.
func _sync() -> void:
	var moving: bool = Settings.get_value(SETTING)
	if moving and video == null:
		video = VideoStreamPlayer.new()
		video.name = "Video"
		video.stream = VIDEO
		video.expand = true
		video.loop = true
		video.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(video)
		move_child(video, still.get_index() + 1)
		video.play()
	elif not moving and video != null:
		video.queue_free()
		video = null
	_fit()


func _fit() -> void:
	var place := cover(STILL.get_size(), size)
	for picture: Control in [still, video]:
		if picture != null:
			picture.position = place.position
			picture.size = place.size
