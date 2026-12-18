extends StaticBody3D
## Il cubo della stanza grigia: a ogni interazione cambia colore e fa un saltello,
## per vedere che l'`Interactable` funziona.

const COLORS: Array[Color] = [
	Color(0.85, 0.25, 0.2), Color(0.95, 0.75, 0.2), Color(0.3, 0.65, 0.35),
	Color(0.25, 0.45, 0.85), Color(0.6, 0.35, 0.75),
]

var uses := 0

@onready var _mesh: MeshInstance3D = $Mesh
var _material := StandardMaterial3D.new()


func _ready() -> void:
	_material.albedo_color = Color(0.75, 0.75, 0.75)
	_mesh.material_override = _material
	$Interactable.interacted.connect(_on_interacted)


func color() -> Color:
	return _material.albedo_color


func _on_interacted(_by: Node) -> void:
	_material.albedo_color = COLORS[uses % COLORS.size()]
	uses += 1
	var hop := create_tween()
	hop.tween_property(_mesh, "position:y", 0.25, 0.1).set_ease(Tween.EASE_OUT)
	hop.tween_property(_mesh, "position:y", 0.0, 0.15).set_ease(Tween.EASE_IN)
