class_name PhotoPose
extends SkeletonModifier3D
## Mette in posa un personaggio delle Polaroid (SPEC §2.3), sopra la sua animazione: mani e piedi
## vanno sui segnaposto `HandL`, `HandR`, `FootL` e `FootR` figli del personaggio, piegando gomiti e
## ginocchia. Chi non ha il segnaposto segue l'animazione.

const LIMBS := {
	"HandL": ["upper_arm_l", "forearm_l", "hand_l"], "HandR": ["upper_arm_r", "forearm_r", "hand_r"],
	"FootL": ["thigh_l", "shin_l", "foot_l"], "FootR": ["thigh_r", "shin_r", "foot_r"],
}
## Da che parte si piegano i gomiti e le ginocchia, nello spazio dello scheletro.
const ELBOW := Vector3(0, -1.0, -0.2)
const KNEE := Vector3(0, 0.4, 1.0)

var _targets := {}


## Prende i segnaposto di `actor`.
func follow(actor: Node3D) -> void:
	for limb: String in LIMBS:
		var spot := actor.get_node_or_null(limb) as Node3D
		if spot != null:
			_targets[limb] = spot


func _process_modification() -> void:
	var skeleton := get_skeleton()
	if skeleton == null:
		return
	for limb: String in _targets:
		var bones: Array[String] = []
		bones.assign(LIMBS[limb])
		var foot := limb.begins_with("Foot")
		RiderPose.reach(skeleton, bones, _targets[limb], KNEE if foot else ELBOW, foot)
