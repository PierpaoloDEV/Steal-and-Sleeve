class_name RiderPose
extends SkeletonModifier3D
## Mette il Corriere in sella (SPEC §9.5.1), sopra l'animazione: le caviglie seguono i pedali (o la
## pedana) e i polsi le manopole, piegando ginocchia e gomiti. I punti da seguire sono segnaposto
## del mezzo, così la stessa posa va bene per bicicletta e motorino.

## La caviglia sta sopra il pedale, in metri.
const ANKLE := 0.08

## I segnaposto di piedi e mani, a sinistra e a destra; li dà il mezzo.
var feet: Array[Node3D] = []
var hands: Array[Node3D] = []


func _process_modification() -> void:
	var skeleton := get_skeleton()
	if skeleton == null or feet.size() < 2 or hands.size() < 2:
		return
	var sides: Array[String] = ["l", "r"]
	for i in 2:
		_reach(skeleton, ["thigh_" + sides[i], "shin_" + sides[i], "foot_" + sides[i]], feet[i],
				Vector3(0, 0.4, 1.0), true)
		_reach(skeleton, ["upper_arm_" + sides[i], "forearm_" + sides[i], "hand_" + sides[i]], hands[i],
				Vector3(0, -1.0, -0.2), false)


## Porta l'ultimo dei tre ossi `names` su `target`, piegando la giuntura di mezzo verso `bend` (nello
## spazio dello scheletro, che guarda verso +Z). Con `flat` l'ultimo osso resta girato come a riposo.
static func _reach(skeleton: Skeleton3D, names: Array[String], target: Node3D, bend: Vector3, flat: bool) -> void:
	var bones: Array[int] = []
	var rest: Array[Transform3D] = []
	for bone in names:
		bones.append(skeleton.find_bone(bone))
		if bones.back() < 0:
			return
		rest.append(skeleton.get_bone_global_rest(bones.back()))
	var upper := rest[0].origin.distance_to(rest[1].origin)
	var lower := rest[1].origin.distance_to(rest[2].origin)
	var from := skeleton.get_bone_global_pose(bones[0]).origin
	var to := skeleton.global_transform.affine_inverse() * target.global_position
	if flat:
		to.y += ANKLE
	var way := (to - from).normalized()
	var reach := clampf(from.distance_to(to), absf(upper - lower) + 0.01, upper + lower - 0.001)
	var along := (upper * upper - lower * lower + reach * reach) / (2.0 * reach)
	var side := (bend - way * bend.dot(way)).normalized()
	var joint := from + way * along + side * sqrt(maxf(0.0, upper * upper - along * along))
	var end := from + way * reach
	var first := _turned(rest[0], rest[1].origin, joint - from)
	var second := _turned(rest[1], rest[2].origin, end - joint)
	skeleton.set_bone_global_pose(bones[0], Transform3D(first, from))
	skeleton.set_bone_global_pose(bones[1], Transform3D(second, joint))
	skeleton.set_bone_global_pose(bones[2], Transform3D(rest[2].basis if flat \
			else _turned(rest[1], rest[2].origin, end - joint) * rest[1].basis.inverse() * rest[2].basis, end))


## L'orientamento dell'osso `rest` girato perché punti verso `way` invece che verso `next`.
static func _turned(rest: Transform3D, next: Vector3, way: Vector3) -> Basis:
	return Basis(Quaternion((next - rest.origin).normalized(), way.normalized())) * rest.basis
