class_name StreetFront
extends Node3D
## Quello che sporge dalla facciata di un negozio della strada principale (SPEC §3.1): insegna col
## nome, tende e arredo del marciapiede. Solo estetica. La scena del livello
## (`shop_front_l<n>.tscn`) ha tre varianti di ognuno: qui se ne tiene una, secondo il lotto, così
## due negozi vicini dello stesso livello non sono uguali (guida di stile §5).
## L'origine è a terra al centro della facciata, verso la strada (+Z).

const KINDS: Array[String] = ["Sign", "Awning", "Decor"]
const VARIANTS := 3


## Veste il negozio `shop`, che sta nella colonna `column` della strada, sul lato nord o sud.
func setup(shop: Shop, column: int, north: bool) -> void:
	position = Vector3(0, 0, shop.data.size.y / 2.0 + Shop.WALL_THICKNESS)
	(get_node("Words") as FittedSign).show_text(shop.run.shop_at(shop.index).shop_name)
	dress(look_of(column, north))


## Le varianti di insegna, tende e arredo di un lotto: diverse tutte e tre da quelle dei lotti accanto e di
## fronte, almeno una da quelle in diagonale.
static func look_of(column: int, north: bool) -> Vector3i:
	var side := int(north)
	return Vector3i((column + side) % VARIANTS, (column + 2 * side) % VARIANTS, (2 * column + side) % VARIANTS)


## Tiene le varianti `look` (insegna, tende, arredo) e toglie le altre, collisioni comprese.
func dress(look: Vector3i) -> void:
	for kind in KINDS.size():
		for variant in VARIANTS:
			if variant != look[kind]:
				get_node("Model/%s%d" % [KINDS[kind], variant]).free()
