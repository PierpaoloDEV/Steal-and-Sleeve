class_name ShopFront
extends Node3D
## La facciata a tema di un negozio delle traverse (SPEC §3.1): solo estetica. Sta sopra la facciata
## del suo livello, ne ridipinge il muro e le mette tenda e insegna, larghe quanto il negozio.
## L'origine è a terra al centro della facciata, verso la strada (+Z).

## I colori del muro e della tenda, uno per lotto: negozi vicini non sono mai uguali.
@export var wall_colors: Array[Color] = []
@export var awning_colors: Array[Color] = []


## Veste il negozio `shop`, il numero `n` (da 0) della sua via.
func setup(shop: Shop, n: int) -> void:
	position = Vector3(0, 0, shop.data.size.y / 2.0 + Shop.WALL_THICKNESS)
	(get_node("Wide") as Node3D).scale.x = shop.data.size.x
	(get_node("Sign/Words") as Label3D).text = shop.run.shop_at(shop.index).shop_name
	var wall := _paint(wall_colors, n)
	for part in ["FrontWall", "FrontWallRight", "Lintel"]:
		(shop.facade().get_node(part + "/Mesh") as MeshInstance3D).material_override = wall
	(get_node("Wide/Awning") as MeshInstance3D).material_override = _paint(awning_colors, n)


static func _paint(colors: Array[Color], n: int) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colors[n % colors.size()]
	return paint
