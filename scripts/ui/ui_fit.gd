class_name UiFit
extends RefCounted
## Tiene un foglio grande dentro lo schermo (SPEC §10.2): con testo e interfaccia al 150% in una
## finestra piccola non ci starebbe, e allora si rimpicciolisce quanto basta. Dove ci sta non cambia
## niente.

## Quanto resta libero attorno al foglio: i fogli sono un po' storti.
const MARGIN := Vector2(16, 14)


## `stage` è il contenitore a schermo intero (un `CenterContainer`) che tiene al centro `content`.
static func keep_inside(stage: Control, content: Control) -> void:
	var place := func() -> void: _place(stage, content)
	stage.set_anchors_preset(Control.PRESET_TOP_LEFT)
	stage.get_parent_control().resized.connect(place)
	content.minimum_size_changed.connect(place)
	place.call_deferred()


## Quanto va rimpicciolito un foglio grande `need` per stare in `room`; mai ingrandito.
static func scale_for(need: Vector2, room: Vector2) -> float:
	if need.x <= 0.0 or need.y <= 0.0:
		return 1.0
	return clampf(minf(room.x / need.x, room.y / need.y), 0.1, 1.0)


static func _place(stage: Control, content: Control) -> void:
	if not is_instance_valid(stage) or not is_instance_valid(content) or stage.get_parent_control() == null:
		return
	var room := stage.get_parent_control().size
	var fit := scale_for(content.get_combined_minimum_size() + MARGIN * 2.0, room)
	stage.scale = Vector2.ONE * fit
	stage.position = Vector2.ZERO
	stage.size = room / fit
