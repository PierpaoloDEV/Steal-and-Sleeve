class_name HeadTurn
extends SkeletonModifier3D
## Gira l'osso della testa come il nodo `head` (il perno al collo che muove il codice), sopra
## l'animazione: la testa che si vede guarda dove guarda il cono visivo, anche mentre il corpo
## cammina o lavora (guida di stile §2, "testa come nodo separato").

## Il nodo che il codice gira; la sua rotazione è relativa al personaggio.
@export var head: Node3D
@export var bone := &"head"


func _process_modification() -> void:
	var skeleton := get_skeleton()
	if skeleton == null or head == null:
		return
	var index := skeleton.find_bone(bone)
	if index < 0:
		return
	# La rotazione della testa, portata dallo spazio del personaggio a quello dello scheletro.
	var to_skeleton := (head.get_parent() as Node3D).global_basis.orthonormalized().inverse() \
			* skeleton.global_basis.orthonormalized()
	var turn := to_skeleton.inverse() * head.basis.orthonormalized() * to_skeleton
	var parent := skeleton.get_bone_parent(index)
	var animated := skeleton.get_bone_global_pose(index).basis
	var parent_basis := skeleton.get_bone_global_pose(parent).basis if parent >= 0 else Basis.IDENTITY
	var local := parent_basis.inverse() * turn * animated
	skeleton.set_bone_pose_rotation(index, local.get_rotation_quaternion())
