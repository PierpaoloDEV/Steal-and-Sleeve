@tool
extends EditorScenePostImport
## Script di import predefinito di ogni scena 3D (SPEC §13, guida di stile §3), impostato in
## `[importer_defaults]` di project.godot: ogni materiale che in Blender si chiama come uno della
## libreria (`res://assets/materials/<nome>.tres`) diventa quello condiviso, così nessun modello
## se ne porta dietro una copia. Un nome che non è nella libreria resta com'è e dà un avviso.

const LIBRARY_DIR := "res://assets/materials"


func _post_import(scene: Node) -> Object:
	for name in apply_library(scene):
		push_warning("%s: il materiale \"%s\" non è nella libreria %s" \
			% [get_source_file(), name, LIBRARY_DIR])
	return scene


## Percorso del materiale condiviso che si chiama `name`. Toglie il `.001` che Blender aggiunge
## ai doppioni, così `wood_light.001` è ancora `wood_light`.
static func library_path(name: String) -> String:
	var dot := name.rfind(".")
	if dot > 0 and name.substr(dot + 1).is_valid_int():
		name = name.left(dot)
	return "%s/%s.tres" % [LIBRARY_DIR, name]


## Sostituisce in tutte le mesh di `scene` i materiali con un nome della libreria con quelli
## condivisi. Restituisce i nomi sconosciuti, ognuno una volta sola.
static func apply_library(scene: Node) -> PackedStringArray:
	var unknown := PackedStringArray()
	_replace(scene, unknown)
	return unknown


static func _replace(node: Node, unknown: PackedStringArray) -> void:
	if node is MeshInstance3D and node.mesh != null:
		var mesh: Mesh = node.mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material == null:
				continue
			var path := library_path(material.resource_name)
			if material.resource_path == path:
				continue
			if ResourceLoader.exists(path, "Material"):
				mesh.surface_set_material(surface, load(path))
			elif not material.resource_name in unknown:
				unknown.append(material.resource_name)
	for child in node.get_children():
		_replace(child, unknown)
