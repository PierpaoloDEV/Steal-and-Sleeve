extends Node3D
## Piccolo esempio: un cubo che ruota. Cliccalo per guadagnare punti.

@onready var cube: StaticBody3D = $Cube
@onready var score_label: Label = $UI/ScoreLabel

var score: int = 0


func _ready() -> void:
	cube.input_event.connect(_on_cube_input_event)
	_update_label()


func _process(delta: float) -> void:
	cube.rotate_y(delta * 0.8)


func _on_cube_input_event(_camera: Node, event: InputEvent, _pos: Vector3, _normal: Vector3, _shape: int) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		score += 1
		_update_label()
		_bounce()


func _bounce() -> void:
	var tween := create_tween()
	cube.scale = Vector3.ONE * 1.25
	tween.tween_property(cube, "scale", Vector3.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _update_label() -> void:
	score_label.text = "Punti: %d" % score
