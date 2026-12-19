class_name HeldPack
extends MeshInstance3D
## La bustina afferrata per comprarla, in mano davanti alla camera (SPEC §3.5 A).
## Si vede quando nel Run in corso c'è una bustina in mano; non ha collisioni, quindi il
## raggio d'interazione ci passa attraverso.


func _ready() -> void:
	var box := BoxMesh.new()
	box.size = Shop.PACK_SIZE
	var material := StandardMaterial3D.new()
	material.albedo_color = Shop.PACK_COLORS[0]
	material.roughness = 0.4
	box.material = material
	mesh = box
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_refresh()


func _process(_delta: float) -> void:
	_refresh()


func _refresh() -> void:
	visible = Game.run != null and Game.run.held != null
