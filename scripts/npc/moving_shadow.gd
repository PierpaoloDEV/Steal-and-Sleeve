class_name MovingShadow
extends RefCounted
## L'ombra di una cosa che si muove da sola, come un personaggio o la testa di una telecamera (SPEC §10.2,
## #232). Una lampada ridisegna l'ombra di tutto il negozio appena si muove qualcosa che la fa: con le
## ombre "ridotte" queste cose non la fanno più, e le ombre di mobili e muri restano ferme.
## La tiene chi si muove, in una sua variabile: finché c'è, segue l'impostazione.

var _root: Node
## Le mesh a cui ha tolto l'ombra e come la facevano prima: chi non la faceva già resta com'è.
var _spared := {}


func _init(root: Node) -> void:
	_root = root
	Settings.changed.connect(_on_setting_changed)
	apply()


## Toglie o rimette le ombre come dice l'impostazione.
func apply() -> void:
	if Settings.get_value("shadows") != GameSettings.SHADOWS_REDUCED:
		for mesh: Variant in _spared:
			if is_instance_valid(mesh):
				mesh.cast_shadow = _spared[mesh]
		_spared.clear()
		return
	for mesh: GeometryInstance3D in _root.find_children("*", "GeometryInstance3D", true, false):
		if mesh.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			_spared[mesh] = mesh.cast_shadow
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _on_setting_changed(key: String) -> void:
	if key == "shadows" and is_instance_valid(_root):
		apply()
