class_name MeshCutter
extends RefCounted
## Divide una mesh in quello che sta fuori e quello che sta dentro una scatola: serve ad aprire un varco
## nelle decorazioni dei muri (boiserie, cornici), che sono un pezzo solo per tutto l'interno.

## Di ogni vertice nuovo, quanto viene dai tre vertici del triangolo tagliato.
const CORNERS: Array[Vector3] = [Vector3.RIGHT, Vector3.UP, Vector3.BACK]


## Le due parti di `mesh`, coi suoi materiali: quella fuori da `box` e quella dentro. I triangoli che
## non toccano la scatola restano com'erano.
static func split(mesh: Mesh, box: AABB) -> Array[ArrayMesh]:
	var out: Array[ArrayMesh] = [ArrayMesh.new(), ArrayMesh.new()]
	for surface in mesh.get_surface_count():
		var parts := _cut(mesh.surface_get_arrays(surface), box)
		for side in 2:
			var arrays: Array = parts[side]
			if (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).is_empty():
				continue
			out[side].add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			out[side].surface_set_material(out[side].get_surface_count() - 1, mesh.surface_get_material(surface))
	return out


## I dati di una superficie divisi in fuori e dentro: gli stessi vertici, con indici diversi.
static func _cut(from: Array, box: AABB) -> Array[Array]:
	var points: PackedVector3Array = from[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = from[Mesh.ARRAY_NORMAL]
	var uvs := PackedVector2Array()
	if from[Mesh.ARRAY_TEX_UV] != null:
		uvs = from[Mesh.ARRAY_TEX_UV]
	var index := PackedInt32Array()
	if from[Mesh.ARRAY_INDEX] != null:
		index = from[Mesh.ARRAY_INDEX]
	else:
		index = PackedInt32Array(range(points.size()))
	var outside := PackedInt32Array()
	var inside := PackedInt32Array()
	for t in range(0, index.size(), 3):
		var a := index[t]
		var b := index[t + 1]
		var c := index[t + 2]
		var around := AABB(points[a], Vector3.ZERO).expand(points[b]).expand(points[c])
		if not around.intersects(box):
			outside.append_array([a, b, c])
			continue
		var pieces := _pieces([points[a], points[b], points[c]], box)
		for p in pieces.size():
			var piece := pieces[p]
			var first := points.size()
			for weight in piece:
				points.append(points[a] * weight.x + points[b] * weight.y + points[c] * weight.z)
				normals.append((normals[a] * weight.x + normals[b] * weight.y + normals[c] * weight.z).normalized())
				if not uvs.is_empty():
					uvs.append(uvs[a] * weight.x + uvs[b] * weight.y + uvs[c] * weight.z)
			for i in range(1, piece.size() - 1):
				var triangle := PackedInt32Array([first, first + i, first + i + 1])
				if p == pieces.size() - 1:
					inside.append_array(triangle)
				else:
					outside.append_array(triangle)
	var out: Array[Array] = []
	for kept: PackedInt32Array in [outside, inside]:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		if not uvs.is_empty():
			arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_INDEX] = kept
		out.append(arrays)
	return out


## I pezzi del triangolo `corners`, ognuno coi pesi dei suoi vertici: una faccia della scatola alla
## volta stacca quello che sta fuori; l'ultimo, anche vuoto, è quello che avanza dentro.
static func _pieces(corners: Array, box: AABB) -> Array[PackedVector3Array]:
	var out: Array[PackedVector3Array] = []
	var left := PackedVector3Array(CORNERS)
	for axis in 3:
		for side: float in [-1.0, 1.0]:
			var edge: float = box.position[axis] if side < 0.0 else box.end[axis]
			# Quanto ogni vertice sta fuori da questa faccia.
			var beyond := Vector3.ZERO
			for i in 3:
				beyond[i] = (corners[i][axis] - edge) * side
			var piece := _half(left, beyond, 1.0)
			if piece.size() >= 3:
				out.append(piece)
			left = _half(left, beyond, -1.0)
			if left.size() < 3:
				left.clear()
				break
		if left.is_empty():
			break
	out.append(left)
	return out


## La parte del poligono `polygon` dalla parte `side` della faccia.
static func _half(polygon: PackedVector3Array, beyond: Vector3, side: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in polygon.size():
		var here := polygon[i]
		var next := polygon[(i + 1) % polygon.size()]
		var a := here.dot(beyond) * side
		var b := next.dot(beyond) * side
		if a > 0.0 or (a == 0.0 and side < 0.0):
			out.append(here)
		if (a > 0.0 and b < 0.0) or (a < 0.0 and b > 0.0):
			out.append(here.lerp(next, a / (a - b)))
	return out
