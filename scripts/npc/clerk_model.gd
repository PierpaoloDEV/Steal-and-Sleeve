class_name ClerkModel
extends CharacterModel
## L'aspetto di un commesso (guida di stile §2): dodici persone fatte con tre corporature, facce
## diverse (capelli, baffi, barbe, occhiali) e un colore di capelli. `person` sceglie chi è,
## `uniform` di che stoffa sono grembiule e cappellino.

## Di ogni persona la corporatura e il colore dei capelli. La faccia è `Look<i>`: capelli e baffi
## sono modellati sulla testa di quella corporatura, quindi l'ordine è quello di
## `LOOKS` in `blender/models/clerk.py`.
const LOOKS: Array[Array] = [
	[0, Color("#4a3024")], [2, Color("#8a3d1f")], [1, Color("#6b6560")], [0, Color("#221a1c")],
	[2, Color("#2b2020")], [1, Color("#3a251b")], [0, Color("#a4622f")], [2, Color("#1d1819")],
	[1, Color("#c79a55")], [0, Color("#d8b36a")], [2, Color("#b9b4ad")], [1, Color("#5c3423")],
]
const BODIES := 3
const SKELETON := "Model/armature/Skeleton3D/"

## Quale delle persone di `LOOKS` è.
@export var person := 0
## La stoffa della divisa; vuota è quella del modello (`fabric_shop`).
@export var uniform: Material
@export var bowtie := false


## Diventa la persona `index` (il giro ricomincia dopo l'ultima).
func set_person(index: int) -> void:
	person = posmod(index, LOOKS.size())
	_init_nodes()
	_dress()


func _init_nodes() -> void:
	var first := _tree == null
	super()
	if first:
		_dress()


func _dress() -> void:
	for i in BODIES:
		(get_node(SKELETON + "Body%d" % i) as Node3D).visible = i == LOOKS[person][0]
	for i in LOOKS.size():
		(get_node(SKELETON + "head/Look%d" % i) as Node3D).visible = i == person
	(get_node(SKELETON + "spine/Bowtie") as Node3D).visible = bowtie
	set_hair(LOOKS[person][1])
	if uniform == null:
		return
	for part: MeshInstance3D in get_node(SKELETON).find_children("*", "MeshInstance3D", true, false):
		for surface in part.mesh.get_surface_count():
			var material := part.mesh.surface_get_material(surface)
			if material != null and material.resource_name == "fabric_shop":
				part.set_surface_override_material(surface, uniform)
