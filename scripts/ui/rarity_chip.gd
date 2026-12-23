class_name RarityChip
extends ColorRect
## Una carta piccola senza figura: il colore della rarità e le sue stelle, così la rarità non si
## legge solo dal colore (SPEC §10.2). Con la figura (un materiale) disegna solo quella.

const ROW := 3

## Quante stelle, da 1 a 6; 0 senza stelle.
var stars := 0:
	set(value):
		stars = value
		queue_redraw()


## Il colore e le stelle di `rarity`.
func show_rarity(rarity: CardSetData.Rarity) -> void:
	color = CardFace.RARITY_COLORS[rarity]
	stars = rarity + 1


func _draw() -> void:
	if material != null:
		return
	var radius := size.x / (ROW * 2.0) * 0.95
	for i in stars:
		var at := star_place(i, stars)
		_draw_star(Vector2(size.x / 2.0 + at.x * radius * 2.0, size.y / 2.0 + at.y * radius * 2.2), radius)


## Dove va la stella `i` di `count`, in stelle dal centro: file da tre, centrate.
static func star_place(i: int, count: int) -> Vector2:
	var rows := ceili(float(count) / ROW)
	var row := i / ROW
	var in_row := mini(ROW, count - row * ROW)
	return Vector2(i % ROW - (in_row - 1) / 2.0, row - (rows - 1) / 2.0)


func _draw_star(at: Vector2, radius: float) -> void:
	var points := PackedVector2Array()
	for i in 10:
		points.append(at + Vector2.UP.rotated(i * PI / 5.0) * radius * (1.0 if i % 2 == 0 else 0.45))
	draw_colored_polygon(points, Color.WHITE)
	points.append(points[0])
	draw_polyline(points, Color(0, 0, 0, 0.7), 1.0, true)
