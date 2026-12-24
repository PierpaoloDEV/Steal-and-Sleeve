class_name Road
extends RefCounted
## La strada a terra tra due punti della città, per chi va e viene senza passare attraverso gli
## edifici (corrieri e droni, SPEC §9.5.1): da una traversa si esce e si entra solo dal suo passaggio
## (§3.1), nella piazzetta dall'imbocco. Dentro una via si va dritti.


## I punti da toccare andando da `from` a `to`, compresi loro due.
static func between(from: Vector3, to: Vector3) -> PackedVector3Array:
	var points := PackedVector3Array([from])
	var square := City.on_west_square(from) != City.on_west_square(to)
	if square and City.on_west_square(from):
		points.append(_square_mouth(from))
	var a := City.street_at(from)
	var b := City.street_at(to)
	if a != b:
		if a >= 0:
			if CrossStreet.depth(a, from) > CrossStreet.START:
				points.append(_passage(a, CrossStreet.START))
			points.append(_passage(a, City.STREET_HALF))
		if b >= 0:
			points.append(_passage(b, City.STREET_HALF))
			if CrossStreet.depth(b, to) > CrossStreet.START:
				points.append(_passage(b, CrossStreet.START))
	elif a >= 0 and (CrossStreet.depth(a, from) > CrossStreet.START) \
			!= (CrossStreet.depth(b, to) > CrossStreet.START):
		points.append(_passage(a, CrossStreet.START))
	if square and City.on_west_square(to):
		points.append(_square_mouth(to))
	points.append(to)
	return points


static func length(points: PackedVector3Array) -> float:
	var total := 0.0
	for i in range(1, points.size()):
		total += points[i - 1].distance_to(points[i])
	return total


## Il punto a `distance` metri dall'inizio; l'ultimo se la strada è più corta.
static func at(points: PackedVector3Array, distance: float) -> Vector3:
	var left := maxf(0.0, distance)
	for i in range(1, points.size()):
		var piece := points[i - 1].distance_to(points[i])
		if left < piece:
			return points[i - 1].lerp(points[i], left / piece)
		left -= piece
	return points[-1]


## Dove la strada entra nella piazzetta, dalla parte di `point`: in mezzo c'è la Statua.
static func _square_mouth(point: Vector3) -> Vector3:
	return Vector3(City.WEST_X, 0, 5.0 if point.z >= 0.0 else -5.0)


static func _passage(street: int, deep: float) -> Vector3:
	return Vector3(CrossStreet.X[street], 0, CrossStreet.SIDE[street] * deep)
