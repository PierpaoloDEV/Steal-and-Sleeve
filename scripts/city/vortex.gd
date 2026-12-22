class_name Vortex
extends Node3D
## Il vortice di una Granata risucchiatutto (SPEC §3.8 B): dura 3 s e si mangia bustine, box,
## cartacce e cappelli. **L'aspetto cambia col raggio**, così ogni potenziamento si vede: Tromba
## d'aria (3 e 5 m), Sciacquone (8 e 12 m), Buco nero (18 m).
## È solo da vedere: quando si apre il bottino è già nel Deposito (`Run.open_vortex`). Le bustine
## sono copie disegnate tutte insieme, una `MultiMesh` per confezione, perché al Megastore ne
## volano 1.600.

enum Kind { TORNADO, DRAIN, BLACK_HOLE }

const SECONDS := 3.0
const SCENES: Array[PackedScene] = [preload("res://scenes/city/visual/vortex_tornado.tscn"),
		preload("res://scenes/city/visual/vortex_drain.tscn"),
		preload("res://scenes/city/visual/vortex_black_hole.tscn")]
## Quanto ci mette una cosa a farsi inghiottire, una volta staccata: Tromba d'aria e Sciacquone.
const TORNADO_SECONDS := 1.6
const DRAIN_SECONDS := 1.65
## In cima alla Tromba d'aria, e il centro del Buco nero.
const TORNADO_TOP := 2.75
const HOLE_HEIGHT := 1.5
## Il Buco nero tiene tutto sospeso fino a questa parte della sua durata, poi implode.
const HANG := 0.78
const PAPERS := 50
const PAPER_SIZE := Vector2(0.1, 0.14)

var kind := Kind.TORNADO
var time := 0.0

var _visual: Node3D
var _radius := 1.0
var _drawn: Array[MultiMesh] = []
## Una riga per cosa che vola. Le prime stanno nelle `MultiMesh` (`_slots`: quale, e a che posto),
## le altre sono nodi (`_nodes`).
var _from: Array[Transform3D] = []
var _slots: Array[Vector2i] = []
var _nodes: Array[Node3D] = []
var _delay := PackedFloat32Array()
var _distance := PackedFloat32Array()
var _angle := PackedFloat32Array()
var _spin := PackedVector3Array()
var _spread := 0.0


## L'aspetto di un vortice di raggio `radius` metri.
static func kind_for(radius: float) -> Kind:
	if radius <= 5.0:
		return Kind.TORNADO
	return Kind.DRAIN if radius <= 12.0 else Kind.BLACK_HOLE


## Apre un vortice di raggio `radius`. Va già messo al suo posto, col centro a terra.
func open(radius: float) -> void:
	kind = kind_for(radius)
	_radius = radius
	_visual = SCENES[kind].instantiate()
	add_child(_visual)
	_pose_visual()


## Si mangia tante copie di `mesh` quante sono le trasformazioni `from` (nel mondo).
func swallow(mesh: Mesh, material: Material, from: Array[Transform3D]) -> void:
	if from.is_empty():
		return
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = mesh
	multi.instance_count = from.size()
	var shown := MultiMeshInstance3D.new()
	shown.multimesh = multi
	shown.material_override = material
	shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shown.top_level = true
	add_child(shown)
	shown.global_transform = Transform3D.IDENTITY
	for i in from.size():
		_slots.append(Vector2i(_drawn.size(), i))
		_nodes.append(null)
		_add(from[i])
		multi.set_instance_transform(i, from[i])
	_drawn.append(multi)


## Si mangia `node`, che da qui è suo: parte da dove si trova.
func swallow_node(node: Node3D, from: Transform3D) -> void:
	node.top_level = true
	add_child(node)
	node.global_transform = from
	_slots.append(Vector2i(-1, -1))
	_nodes.append(node)
	_add(from)


## Cartacce da terra, sparse in un quadrato che sta tutto nel raggio; `keep` dice se in un punto
## ci possono stare.
func swallow_papers(keep: Callable) -> void:
	var paper := QuadMesh.new()
	paper.size = PAPER_SIZE
	var material := preload("res://assets/materials/paper_cream.tres").duplicate() as StandardMaterial3D
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var from: Array[Transform3D] = []
	for i in PAPERS:
		var angle := randf() * TAU
		var at := global_position + Vector3(cos(angle), 0, sin(angle)) * sqrt(randf()) * minf(_radius, 8.0)
		if keep.call(at):
			from.append(Transform3D(Basis(Vector3.RIGHT, -PI / 2.0).rotated(Vector3.UP, randf() * TAU),
					at + Vector3(0, 0.02, 0)))
	swallow(paper, material, from)


## Quante cose stanno volando, o devono ancora partire.
func count() -> int:
	return _from.size()


func _add(from: Transform3D) -> void:
	var to := from.origin - global_position
	var distance := Vector2(to.x, to.z).length()
	_from.append(from)
	_distance.append(distance)
	_angle.append(atan2(to.z, to.x))
	_spin.append(Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9)))
	_spread = maxf(_spread, distance)
	# Prima quelle vicine: il vortice si allarga. `_pull` lo misura su `_spread`.
	_delay.append(randf() * 0.25)


func _process(delta: float) -> void:
	time += delta
	_pose_visual()
	for i in _from.size():
		var at := _pull(i)
		if _nodes[i] != null:
			_nodes[i].global_transform = at
		else:
			_drawn[_slots[i].x].set_instance_transform(_slots[i].y, at)


## Quando si stacca la cosa `i`: prima quelle vicine, e tutte in tempo per farsi inghiottire.
func _start_of(i: int) -> float:
	var latest := SECONDS - (TORNADO_SECONDS if kind == Kind.TORNADO else DRAIN_SECONDS)
	if kind == Kind.BLACK_HOLE:
		latest = SECONDS * HANG - 1.0
	return latest * (0.75 * _distance[i] / maxf(_spread, 0.01) + _delay[i])


## Dov'è adesso la cosa `i`; inghiottita, è grande zero.
func _pull(i: int) -> Transform3D:
	var from := _from[i]
	var t := time - _start_of(i)
	if t <= 0.0:
		return from
	var center := global_position
	var r := _distance[i]
	var a := _angle[i]
	var y := from.origin.y
	var size := 1.0
	var turned := t
	match kind:
		Kind.TORNADO:
			var u := t / TORNADO_SECONDS
			r = lerpf(r, 0.25 + 0.7 * u, 1.0 - pow(maxf(0.0, 1.0 - u), 2.2))
			a += 11.0 * u * u + 2.0 * u
			y = lerpf(y, center.y + TORNADO_TOP, minf(1.0, u * 1.15))
			size = minf(1.0, (1.0 - u) * 4.0)
		Kind.DRAIN:
			var u := t / DRAIN_SECONDS
			var fall := minf(1.0, u * 3.5)
			r = r * pow(maxf(0.0, 1.0 - u), 1.2) + 0.1
			a += 14.0 * u * u + 2.5 * u
			y = lerpf(y, center.y + 0.12, fall * fall)
			size = minf(1.0, (1.0 - u) * 5.0)
		Kind.BLACK_HOLE:
			var float_up := smoothstep(0.0, 1.0, t)
			a += 0.35 * t * float_up
			r = lerpf(r, r * 0.75, float_up)
			y = lerpf(y, center.y + 1.1 + fmod(_spin[i].x + 9.0, 1.5), float_up)
			turned = t * 0.1
			var u := (time - SECONDS * HANG) / (SECONDS * (1.0 - HANG))
			if u > 0.0:
				u = minf(1.0, u)
				r *= 1.0 - u * u * u
				y = lerpf(y, center.y + HOLE_HEIGHT, u * u * u)
				size = 1.0 - u * u * u
	size = maxf(0.0, size)
	var spin := _spin[i] * turned
	return Transform3D((from.basis * Basis.from_euler(spin)).scaled(Vector3.ONE * size),
			Vector3(center.x + cos(a) * r, y, center.z + sin(a) * r))


func _pose_visual() -> void:
	var k := clampf(time / SECONDS, 0.0, 1.0)
	var grow := clampf(k * 8.0, 0.02, 1.0) * clampf((1.0 - k) * 12.0, 0.02, 1.0)
	match kind:
		Kind.TORNADO:
			_visual.scale = Vector3(grow, 1.0, grow) * (1.0 + 0.05 * sin(time * 20.0))
		Kind.DRAIN:
			_visual.scale = Vector3.ONE * grow * (1.0 + _radius * 0.18 * sin(k * PI))
		Kind.BLACK_HOLE:
			_visual.position.y = HOLE_HEIGHT
			var size := lerpf(0.3, 1.1, k / HANG)
			if k > HANG:
				size = lerpf(1.1, 0.02, pow((k - HANG) / (1.0 - HANG), 3.0))
			_visual.scale = Vector3.ONE * size
