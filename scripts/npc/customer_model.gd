class_name CustomerModel
extends CharacterModel
## L'aspetto di un cliente o di chi gioca ai tavoli (guida di stile §2): dodici persone fatte con
## quattro corporature, facce, stature e vestiti diversi. Il codice accende un accessorio sotto
## `Looks`: con `Cap` e `Beanie` spariscono i capelli in cima, `TopHat` lo fa diventare il Riccone
## e `Shades` l'Influencer, che hanno il loro corpo.
## Oltre `FAR` metri si vede la versione leggera di ogni pezzo (`…Far`, la folla della Fiera).

## Di ogni persona corporatura, colore dei capelli, della maglia, dei dettagli e dei pantaloni, e
## statura. La faccia è `Look<i>`, i capelli in cima `Top<i>`: l'ordine è quello di `LOOKS` in
## `blender/models/customer.py`. Vicini di elenco si somigliano poco: chi entra uno dopo l'altro
## prende persone una dopo l'altra.
const PEOPLE: Array[Array] = [
	[0, Color("#4a3024"), Color("#d8503a"), Color("#f3e3c8"), Color("#3a4668"), 1.02],
	[1, Color("#6b6560"), Color("#3f7f66"), Color("#efe0bd"), Color("#7a6248"), 0.95],
	[2, Color("#221a1c"), Color("#e0a030"), Color("#f4ead8"), Color("#39405a"), 1.12],
	[3, Color("#a4522a"), Color("#4a6fb5"), Color("#f2dfc6"), Color("#4b3a4d"), 0.90],
	[1, Color("#b9b4ad"), Color("#7d4f8f"), Color("#e9d7ef"), Color("#454b57"), 1.08],
	[0, Color("#d8b36a"), Color("#5aa7a0"), Color("#fbeed2"), Color("#5a4a3c"), 0.94],
	[3, Color("#2b2020"), Color("#c9546f"), Color("#f7dcd3"), Color("#2f3b52"), 0.98],
	[2, Color("#c79a55"), Color("#5b7f3a"), Color("#efe7c9"), Color("#6b5744"), 0.88],
	[0, Color("#1d1819"), Color("#6a5bb0"), Color("#f0c95a"), Color("#36384a"), 1.10],
	[1, Color("#5c3423"), Color("#d98a3d"), Color("#fff0d6"), Color("#3f5a6e"), 0.87],
	[3, Color("#3a251b"), Color("#e3b23c"), Color("#fdf1d8"), Color("#6d3f3a"), 1.04],
	[2, Color("#8a3d1f"), Color("#3b5d86"), Color("#dfe9ee"), Color("#4d4a42"), 1.06],
]
const BODIES := 4
## Chi si siede ai tavoli: senza la tunica, che coprirebbe la bustina nella tasca dietro.
const SEATED: Array[int] = [0, 1, 2, 4, 5, 7, 8, 9, 11]
## I capelli del Riccone e dell'Influencer.
const GUEST_HAIR := {"Rich": Color("#8f8780"), "Influencer": Color("#7a3b26")}
const FAR := 12.0
const SKELETON := "Model/armature/Skeleton3D/"

## Quale delle persone di `PEOPLE` è.
@export var person := 0

## I vestiti già tinti, per materiale e colore: gli stessi per tutti.
static var _tinted := {}


## Diventa la persona `index` (il giro ricomincia dopo l'ultima).
func set_person(index: int) -> void:
	person = posmod(index, PEOPLE.size())
	_init_nodes()
	_dress()


## Butta i corpi, le facce e i capelli delle altre persone, anche se nascosti: ognuno occupa i parametri
## d'istanza degli shader, che con una folla finiscono. Da qui in poi la persona non cambia più.
func keep_only_person() -> void:
	_init_nodes()
	var unused: Array[String] = ["Rich", "Influencer"]
	for i in BODIES:
		if i != PEOPLE[person][0]:
			unused.append("Body%d" % i)
	for i in PEOPLE.size():
		if i != person:
			unused.append_array(["head/Look%d" % i, "head/Top%d" % i])
	for part in unused:
		for path: String in [SKELETON + part, SKELETON + part + "Far"]:
			if has_node(path):
				get_node(path).free()
	_faces = _with_material(self, "skin")
	_hairs = _with_material(self, "hair")


## La maglia di `color`, coi dettagli più chiari, al posto di quella della persona.
func set_clothes(color: Color) -> void:
	_init_nodes()
	_tint("fabric_shop", color)
	_tint("fabric_shirt", color.lightened(0.55))


## Quanto è alto rispetto a un commesso; Riccone e Influencer sono sempre uguali.
func stature() -> float:
	return PEOPLE[person][5] if _guest() == "" else 1.0


func _init_nodes() -> void:
	var first := _tree == null
	super()
	if not first:
		return
	for part: GeometryInstance3D in get_node(SKELETON).find_children("*", "MeshInstance3D", true, false):
		if part.name.ends_with("Far"):
			part.visibility_range_begin = FAR
			# Da lontano la sua ombra non si nota, e le lampade la ridisegnerebbero a ogni passo.
			part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif has_node(_path_of(part) + "Far"):
			part.visibility_range_end = FAR
	for look: Node3D in get_node(SKELETON + "Looks").get_children():
		look.visibility_changed.connect(_show_parts)
	_dress()


func _ready() -> void:
	super()
	# Fuori dall'albero `visibility_changed` non parte: un accessorio può essere già acceso.
	_show_parts()


func _dress() -> void:
	_tint("fabric_shop", PEOPLE[person][2])
	_tint("fabric_shirt", PEOPLE[person][3])
	_tint("fabric_pants", PEOPLE[person][4])
	_show_parts()


## Il corpo e la faccia giusti, da vicino e da lontano.
func _show_parts() -> void:
	var guest := _guest()
	set_hair(GUEST_HAIR.get(guest, PEOPLE[person][1]))
	var hat := _wears("Cap") or _wears("Beanie")
	for i in BODIES:
		_show("Body%d" % i, guest == "" and i == PEOPLE[person][0])
	_show("Rich", guest == "Rich")
	_show("Influencer", guest == "Influencer")
	for i in PEOPLE.size():
		_show("head/Look%d" % i, guest == "" and i == person)
		_show("head/Top%d" % i, guest == "" and i == person and not hat)


func _show(part: String, shown: bool) -> void:
	for path: String in [SKELETON + part, SKELETON + part + "Far"]:
		if has_node(path):
			(get_node(path) as Node3D).visible = shown


func _guest() -> String:
	return "Rich" if _wears("TopHat") else "Influencer" if _wears("Shades") else ""


func _wears(look: String) -> bool:
	return (get_node(SKELETON + "Looks/" + look) as Node3D).visible


func _path_of(part: Node) -> String:
	return String(get_path_to(part))


## Tinge di `color` le parti col materiale `cloth`. Riccone e Influencer hanno stoffe loro.
func _tint(cloth: String, color: Color) -> void:
	for part: MeshInstance3D in get_node(SKELETON).find_children("*", "MeshInstance3D", true, false):
		if part.name.begins_with("Rich") or part.name.begins_with("Influencer"):
			continue
		for surface in part.mesh.get_surface_count():
			var material := part.mesh.surface_get_material(surface)
			if material != null and material.resource_name == cloth:
				part.set_surface_override_material(surface, _cloth(material, color))


static func _cloth(material: Material, color: Color) -> Material:
	var key := [material.resource_name, color]
	if not _tinted.has(key):
		var cloth := material.duplicate() as StandardMaterial3D
		cloth.albedo_color = color
		_tinted[key] = cloth
	return _tinted[key]
