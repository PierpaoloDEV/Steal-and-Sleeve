class_name ShopLook
extends RefCounted
## I materiali dei mobili di un negozio, livello per livello (guida di stile §5): scaffali, bancone,
## vetrinette, specchi e serranda sono modelli soli, fatti coi materiali del livello 1; salendo di livello
## prendono il colore del negozio e materiali più ricchi. Forma e ingombro non cambiano mai, quindi
## neanche coni visivi, nascondigli e percorsi.

const MATERIAL := "res://assets/materials/%s.tres"
## Per ogni livello, quale materiale della libreria va al posto di quale. Quello che non c'è resta com'è:
## il livello 1 e la Fiera non cambiano niente.
const SWAPS := {
	2: {"paint_shop": "paint_shop_2", "wood_dark": "wood_light", "paint_cream": "plastic_glossy_cream"},
	3: {"paint_shop": "paint_shop_3", "wood_light": "wood_dark"},
	4: {"paint_shop": "paint_shop_4", "wood_light": "plastic_white", "wood_dark": "paint_steel",
			"paint_cream": "paint_steel", "paint_gold": "paint_steel"},
	5: {"paint_shop": "paint_shop_5", "wood_light": "wood_dark", "paint_cream": "paint_gold"},
	6: {"paint_shop": "paint_shop_6", "wood_light": "paint_night", "wood_dark": "paint_night",
			"paint_cream": "paint_steel", "paint_gold": "paint_steel"},
}


## Veste `furniture` (una scena visiva appena istanziata) coi materiali del livello `level`.
static func dress(furniture: Node, level: int) -> void:
	var swaps: Dictionary = SWAPS.get(level, {})
	if swaps.is_empty():
		return
	for part: MeshInstance3D in furniture.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null:
			continue
		for surface in part.mesh.get_surface_count():
			var material := part.mesh.surface_get_material(surface)
			if material != null and swaps.has(material.resource_name):
				part.set_surface_override_material(surface, load(MATERIAL % swaps[material.resource_name]))
