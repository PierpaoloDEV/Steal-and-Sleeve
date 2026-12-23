class_name ThiefModel
extends CharacterModel
## L'aspetto di un ladro della Banda (guida di stile §2): un corpo con tre teste diverse, oppure il
## Capobanda.

const HEADS := 3
const SKELETON := "Model/armature/Skeleton3D/"

## Quale dei ladri è: sceglie la testa.
@export var member := 0
@export var leader := false


## Diventa il ladro `index` (le teste ricominciano dopo l'ultima), o il Capobanda.
func set_member(index: int, p_leader := false) -> void:
	member = posmod(index, HEADS)
	leader = p_leader
	_init_nodes()
	_show_parts()


func _init_nodes() -> void:
	var first := _tree == null
	super()
	if first:
		_show_parts()


func _show_parts() -> void:
	(get_node(SKELETON + "Body") as Node3D).visible = not leader
	(get_node(SKELETON + "Boss") as Node3D).visible = leader
	for i in HEADS:
		(get_node(SKELETON + "head/Look%d" % i) as Node3D).visible = not leader and i == member
