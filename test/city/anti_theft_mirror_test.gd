extends GdUnitTestSuite
## Gli specchi antitaccheggio (SPEC §4.1, §12.6): ridisegnano il negozio, quindi riprendono solo se li hai
## davanti, uno per fotogramma; un'asta li regge sullo scaffale.

const MIRROR := preload("res://scenes/city/anti_theft_mirror.tscn")
const SHELF_TOP := 1.8

var _viewer: Camera3D


func before_test() -> void:
	_viewer = auto_free(Camera3D.new())
	add_child(_viewer)
	_viewer.make_current()


func _mirror(at: Vector3) -> AntiTheftMirror:
	var mirror := auto_free(MIRROR.instantiate()) as AntiTheftMirror
	mirror.position = at
	add_child(mirror)
	return mirror


func _look(from: Vector3, to: Vector3) -> void:
	_viewer.look_at_from_position(from, to)


func test_a_mirror_is_seen_only_from_its_front_and_in_the_view() -> void:
	var mirror := _mirror(Vector3(0, 2, 0))
	_look(Vector3(0, 1.6, 4), Vector3(0, 2, 0))
	assert_bool(mirror.is_seen_by(_viewer)).is_true()
	# Di spalle allo specchio, da dietro, da troppo lontano.
	_look(Vector3(0, 1.6, 4), Vector3(0, 1.6, 9))
	assert_bool(mirror.is_seen_by(_viewer)).is_false()
	_look(Vector3(0, 1.6, -4), Vector3(0, 2, 0))
	assert_bool(mirror.is_seen_by(_viewer)).is_false()
	_look(Vector3(0, 1.6, AntiTheftMirror.SEEN_FROM + 1.0), Vector3(0, 2, 0))
	assert_bool(mirror.is_seen_by(_viewer)).is_false()
	assert_bool(mirror.is_seen_by(null)).is_false()


func test_every_mirror_in_view_gets_its_turn() -> void:
	var mirrors: Array[AntiTheftMirror] = []
	for i in 5:
		mirrors.append(_mirror(Vector3(i - 2, 2, 0)))
	var behind := _mirror(Vector3(0, 2, 12))
	_look(Vector3(0, 1.8, 5), Vector3(0, 2, 0))
	await get_tree().process_frame
	assert_int(mirrors.filter(func(m: AntiTheftMirror) -> bool: return m.has_view()).size()).is_less(5)
	for i in 12:
		await get_tree().process_frame
	for mirror in mirrors:
		assert_bool(mirror.has_view()).is_true()
	assert_bool(behind.has_view()).is_false()


func test_a_far_mirror_forgets_its_view() -> void:
	var mirror := _mirror(Vector3(0, 2, 0))
	_look(Vector3(0, 1.8, 5), Vector3(0, 2, 0))
	for i in 3:
		await get_tree().process_frame
	assert_bool(mirror.has_view()).is_true()
	_look(Vector3(0, 1.8, AntiTheftMirror.FORGOTTEN_FROM + 5.0), Vector3(0, 2, 0))
	for i in 3:
		await get_tree().process_frame
	assert_bool(mirror.has_view()).is_false()


## L'asta arriva giusta sul cielo dello scaffale: né sospesa né infilata tra le bustine.
func test_the_pole_stands_on_the_shelf() -> void:
	var at := Shop.mirror_transforms(Shop.shelf_transforms(Vector2(8, 8), 5))[0]
	var frame := (auto_free(MIRROR.instantiate()) as Node).get_node("Frame")
	var lowest := INF
	var meshes := frame.find_children("*", "MeshInstance3D", true, false)
	if frame is MeshInstance3D:
		meshes.append(frame)
	for mesh: MeshInstance3D in meshes:
		for point in mesh.mesh.get_faces():
			lowest = minf(lowest, (at * point).y)
	assert_float(lowest).is_equal_approx(SHELF_TOP, 0.01)
