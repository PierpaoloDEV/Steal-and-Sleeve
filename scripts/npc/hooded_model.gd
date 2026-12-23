class_name HoodedModel
extends CharacterModel
## L'aspetto di un incappucciato dell'asta (guida di stile §2): sotto il cappuccio la pelle è sempre
## in ombra e gli occhi brillano, così non si sa mai chi è.

const SHADOW := Color("#3a2f49")
const GLOW := 1.6


func _init_nodes() -> void:
	var first := _tree == null
	super()
	if not first:
		return
	set_hair(SHADOW.darkened(0.6))
	set_skin(SHADOW)
	for face in _faces:
		face.set_instance_shader_parameter(&"glow", GLOW)


## Il tono vero non si vede: resta quello dell'ombra.
func set_skin(_color: Color) -> void:
	super(SHADOW)
