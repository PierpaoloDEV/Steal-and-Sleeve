class_name PartyGuests
extends RefCounted
## Chi applaude alla festa in villa (SPEC §2.1): i cartonati dei personaggi incontrati nella
## partita. Quali li dice il Run: i commessi e i controllori dei negozi della strada, i clienti del
## tuo negozio, gli incappucciati dell'asta, la Banda e il corriere.

enum Guest { CLERK, WANDERER, CURIOUS, GUARD, CUSTOMER, RICH, INFLUENCER, HOODED, THIEF, COURIER }

const BASE_SCENE := preload("res://scenes/city/visual/cutout_base.tscn")
const CLERK := "res://scenes/npc/visual/clerk_model.tscn"
const CUSTOMER := "res://scenes/npc/visual/customer_model.tscn"
const LOOKS := "Model/armature/Skeleton3D/Looks/"
## Modello, accessorio da accendere, posa e nome (chiave di traduzione) di ognuno.
const LIST := {
	Guest.CLERK: [CLERK, "", CharacterModel.Motion.PHONE, "GUEST_CLERK"],
	Guest.WANDERER: [CLERK, "", CharacterModel.Motion.WALK, "GUEST_WANDERER"],
	Guest.CURIOUS: [CLERK, "", CharacterModel.Motion.WORK, "GUEST_CURIOUS"],
	Guest.GUARD: ["res://scenes/npc/visual/guard_model.tscn", "", CharacterModel.Motion.GRAB, "GUEST_GUARD"],
	Guest.CUSTOMER: [CUSTOMER, LOOKS + "Cap", CharacterModel.Motion.IDLE, "GUEST_CUSTOMER"],
	Guest.RICH: [CUSTOMER, LOOKS + "TopHat", CharacterModel.Motion.IDLE, "GUEST_RICH"],
	Guest.INFLUENCER: [CUSTOMER, LOOKS + "Shades", CharacterModel.Motion.PHONE, "GUEST_INFLUENCER"],
	Guest.HOODED: ["res://scenes/npc/visual/hooded_model.tscn", "Model/armature/Skeleton3D/Hood/Rim0",
			CharacterModel.Motion.IDLE, "GUEST_HOODED"],
	Guest.THIEF: ["res://scenes/npc/visual/thief_model.tscn", "", CharacterModel.Motion.WALK, "GUEST_THIEF"],
	Guest.COURIER: ["res://scenes/npc/visual/courier_model.tscn", "", CharacterModel.Motion.IDLE, "GUEST_COURIER"],
}
## Quanto è piatta la sagoma.
const FLAT := 0.06
## Quanto la si lascia mettere in posa prima di fermarla.
const POSE_SECONDS := 0.4


## I personaggi incontrati in `run`, ognuno una volta.
static func met(run: Run) -> Array[Guest]:
	var out: Array[Guest] = []
	var kinds := {}
	var guards := 0
	for shop in run.shops:
		for kind in shop.data.clerks:
			kinds[kind] = true
		guards += shop.data.guards
	if kinds.has(ShopData.ClerkKind.DISTRACTED):
		out.append(Guest.CLERK)
	if kinds.has(ShopData.ClerkKind.WANDERER):
		out.append(Guest.WANDERER)
	if kinds.has(ShopData.ClerkKind.CURIOUS):
		out.append(Guest.CURIOUS)
	if guards > 0:
		out.append(Guest.GUARD)
	if run.your_shop.level > 0:
		out.append_array([Guest.CUSTOMER, Guest.RICH, Guest.INFLUENCER, Guest.HOODED])
	if Perks.thieves(run) > 0:
		out.append(Guest.THIEF)
	if Perks.courier_tier(run) > 0:
		out.append(Guest.COURIER)
	return out


## I cartonati per `places` posti: tutti quelli incontrati e poi si ricomincia, con altre facce.
static func line_up(run: Run, places: int) -> Array[Guest]:
	var all := met(run)
	var out: Array[Guest] = []
	for i in places:
		if not all.is_empty():
			out.append(all[i % all.size()])
	return out


## Il cartonato di `guest`: la base col suo nome e la sagoma piatta, che si mette in posa e resta
## ferma. `index` sceglie la faccia.
static func cutout(guest: Guest, index: int) -> Node3D:
	var entry: Array = LIST[guest]
	var out: Node3D = BASE_SCENE.instantiate()
	var model: CharacterModel = (load(entry[0]) as PackedScene).instantiate()
	model.name = "Figure"
	model.position = (out.get_node("FigureSpot") as Marker3D).position
	model.scale = Vector3(1, 1, FLAT)
	model.set_skin(CharacterModel.SKIN_TONES[index * 5 % CharacterModel.SKIN_TONES.size()])
	if model is ClerkModel:
		(model as ClerkModel).set_person(index * 5)
	if model is CustomerModel:
		(model as CustomerModel).set_person(index * 5)
	if model is ThiefModel:
		(model as ThiefModel).set_member(index)
	model.motion = entry[2]
	if entry[1] != "":
		(model.get_node(entry[1]) as Node3D).visible = true
	model.show_phone(entry[2] == CharacterModel.Motion.PHONE)
	out.add_child(model)
	(out.get_node("Name") as FittedSign).show_text(entry[3])
	model.ready.connect(func() -> void:
		# Il tween è del cartonato: se la festa finisce prima, sparisce con lui.
		var pose := model.create_tween()
		pose.tween_interval(POSE_SECONDS + 0.07 * index)
		pose.tween_callback(model.set.bind("process_mode", Node.PROCESS_MODE_DISABLED)))
	return out
