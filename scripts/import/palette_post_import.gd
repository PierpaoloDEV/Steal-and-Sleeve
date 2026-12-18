@tool
extends EditorScenePostImport
## Script di import predefinito di ogni scena 3D (SPEC §13), impostato in `[importer_defaults]`
## di project.godot: ogni materiale chiamato `palette` diventa `palette.tres`, così tutti i
## modelli condividono una sola texture e un solo materiale.

const PALETTE_NAME := "palette"
const PALETTE_PATH := "res://assets/materials/palette.tres"


func _post_import(scene: Node) -> Object:
	_replace(scene, load(PALETTE_PATH))
	return scene


func _replace(node: Node, shared: Material) -> void:
	if node is MeshInstance3D and node.mesh != null:
		var mesh: Mesh = node.mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material != null and material.resource_name == PALETTE_NAME:
				mesh.surface_set_material(surface, shared)
	for child in node.get_children():
		_replace(child, shared)
