class_name SecretRoom
extends Node3D
## La stanza segreta di un negozio (SPEC §3.10): dietro uno scaffale del muro di fondo c'è un varco, e
## dietro una stanza piccola con una teca. Lo scaffale si apre tirando una **leva camuffata da
## bustina**: sta in mezzo alle altre, ha lo stesso prompt e finché non la trovi niente la tradisce.
## Gli indizi sono nel negozio: graffi e luce sotto lo scaffale, e una bustina di troppo che
## Aspiratore e Granata non portano via.
## Tirare la leva è un furto come gli altri: chi ti vede ti dà un richiamo e il passaggio resta chiuso.
## Nella teca c'è una **Leggendaria unica** (§7.5). Prenderla è un furto lento, e se lo lasci a metà la
## teca suona: il commesso più vicino ti corre incontro come per una telecamera.
## Non tocca i dati: chiede al Run (`open_secret`, `steal_unique`). L'aspetto è in `secret_room.tscn`, con l'origine al
## centro del varco; il muro di fondo e le sue decorazioni si tagliano qui, perché il varco cambia posto.

const ROOM_SCENE := preload("res://scenes/city/visual/secret_room.tscn")
const CARD_SHADER := preload("res://assets/shaders/card_holo_3d.gdshader")
## Da quanto lontano si sente la teca che suona.
const ALARM_HEARD_FROM := 60.0
## Il varco: metà larghezza e altezza. Lo scaffale è più basso, quindi dietro porta un pannello.
const HALF_DOOR := 0.62
const DOOR_HEIGHT := 1.95
const PANEL_DEPTH := 0.05
## Dove si cammina nella stanza (x e z dall'origine della scena), varco compreso.
const INSIDE := Rect2(-0.95, -1.7, 2.9, 1.7)
## Quanto sporge al massimo quello che è appeso al muro (`shop_interiors_test.gd`).
const WALL_DECOR := 0.12
## Come si apre: lo scaffale entra, poi scorre di lato dietro al muro.
const PUSH := Vector3(0, 0, -0.66)
const SLIDE := Vector3(1.3, 0, 0)
const PUSH_SECONDS := 0.7
const SLIDE_SECONDS := 1.1
## I punti da cui passa chi entra, dall'origine della scena: davanti allo scaffale e dentro.
const STEP_OUT := Vector3(0, 0, 0.85)
const STEP_IN := Vector3(0, 0, -0.5)
## Gli scaffali in fondo al muro non vanno bene: la stanza uscirebbe dai lati del negozio.
const MARGIN := 1

## Lo scaffale che copre il varco, in `Shop.shelves_of`.
var shelf := -1

var _shop: Shop
var _model: Node3D
var _home := Vector3.ZERO
var _lever: StaticBody3D
var _scene: Node3D
var _open := false
var _moving: Tween
## La carta che si vede nella teca; null se è vuota.
var _card: Card
var _card_view: MeshInstance3D
var _take: Interactable
var _alarm: AudioStreamPlayer3D
var _read: Interactable


## Quale scaffale nasconde il varco: uno del muro di fondo al piano terra, non agli estremi.
static func shelf_for(data: ShopData, p_seed: int) -> int:
	var count := Shop.back_shelves(data)
	return MARGIN + posmod(p_seed, count - 2 * MARGIN)


## `model` è il mobile dello scaffale `p_shelf`, piccolo e tutto suo (`ShelfUnit.units_of`).
func setup(shop: Shop, p_shelf: int, model: Node3D) -> void:
	_shop = shop
	shelf = p_shelf
	_model = model
	_home = model.position
	position = Vector3(_home.x, 0, -shop.data.size.y / 2.0)
	_scene = ROOM_SCENE.instantiate()
	add_child(_scene)
	_build_panel()
	_open_wall()
	_build_lever()
	_build_case()
	_build_note()
	_open = _shop.run.shop_at(_shop.index).secret_open
	if _open:
		_model.position = _home + PUSH + SLIDE
	_show_room()


## Quello che cambia qui: il negozio lo guarda per sapere quando rimettersi in pari.
func state() -> Array:
	var here := _shop.run.shop_at(_shop.index)
	return [here.secret_found, here.secret_open, here.unique_taken, _shop.run.casino_password]


func lever_body() -> StaticBody3D:
	return _lever


func is_moving() -> bool:
	return _moving != null and _moving.is_running()


## Il vetro della teca, che è quello che si mira per rubare la carta.
func case_body() -> StaticBody3D:
	return _scene.get_node("Room/Case/Glass")


## La teca suona, o smette: lo decide il negozio (`Shop.start_alarm`).
func ring(on: bool) -> void:
	if on:
		Audio.play(_alarm)
		EventBus.sound_heard.emit("CAPTION_ALARM", _alarm, ALARM_HEARD_FROM)
	else:
		Audio.stop(_alarm)


## Se `local` (nello spazio del negozio) è nella stanza o nel varco.
func holds(local: Vector3) -> bool:
	var here := local - position
	return here.y < DOOR_HEIGHT and INSIDE.has_point(Vector2(here.x, here.z))


## I due punti del passaggio, nello spazio del negozio, da fuori a dentro.
func way_in() -> PackedVector3Array:
	return [position + STEP_OUT, position + STEP_IN]


## Rimette in pari leva, teca e scaffale col Run.
func sync() -> void:
	var run := _shop.run
	var here := run.shop_at(_shop.index)
	var pull := _lever.get_node("Interactable") as Interactable
	pull.enabled = run.can_open_secret(_shop.index)
	pull.hold_seconds = Perks.steal_seconds(run)
	pull.prompt_key = "OPEN_SECRET" if here.secret_found else "STEAL"
	_sync_case()
	_read.enabled = run.can_read_password(_shop.index)
	if here.secret_open == _open:
		return
	_open = here.secret_open
	if _moving != null:
		_moving.kill()
	if not _open:
		# Si richiude solo di notte, quando non guarda nessuno.
		_move_shelf(_home)
		_show_room()
		return
	_show_room()
	_moving = create_tween()
	_moving.tween_method(_move_shelf, _model.position, _home + PUSH, PUSH_SECONDS) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	_moving.tween_method(_move_shelf, _home + PUSH, _home + PUSH + SLIDE, SLIDE_SECONDS) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)


func _on_pulled(_by: Node) -> void:
	if _shop.run.open_secret(_shop.index):
		EventBus.secret_opened.emit(_shop.index)
	_shop.refresh()


func _move_shelf(at: Vector3) -> void:
	_model.position = at
	_shop.shelf_moved(shelf)


## La stanza si disegna solo a passaggio aperto; la luce sotto lo scaffale solo a passaggio chiuso.
func _show_room() -> void:
	(_scene.get_node("Room") as Node3D).visible = _open
	(_scene.get_node("Clues/Leak") as Node3D).visible = not _open


## La leva: una bustina vera in mezzo alle due di un ripiano, uguale a loro.
func _build_lever() -> void:
	_lever = Shop.PACK_SCENE.instantiate()
	_lever.name = "Lever"
	_lever.collision_layer = Shop.PACK_LAYER
	# I due ripiani di mezzo: lì l'occhio ci cade senza chinarsi.
	var row := 1 + posmod(_shop.run.secret_seed(_shop.index) >> 8, 2)
	var left := (_model.get_node("PackSpot%d" % (row * 2)) as Node3D).transform
	var right := (_model.get_node("PackSpot%d" % (row * 2 + 1)) as Node3D).transform
	_lever.transform = Transform3D(left.basis, (left.origin + right.origin) / 2.0)
	(_lever.get_node("Mesh") as MeshInstance3D).material_override = \
			CardArt.pack_material(_shop.run.shop_at(_shop.index).card_set)
	var pull := Interactable.new()
	pull.name = "Interactable"
	pull.is_theft = true
	pull.interacted.connect(_on_pulled)
	_lever.add_child(pull)
	_model.add_child(_lever)


func _build_case() -> void:
	_card_view = _scene.get_node("Room/Case/Card")
	var paint := ShaderMaterial.new()
	paint.shader = CARD_SHADER
	_card_view.material_override = paint
	_take = Interactable.new()
	_take.name = "Interactable"
	_take.prompt_key = "STEAL_UNIQUE"
	_take.is_theft = true
	_take.by_hand = true
	_take.interacted.connect(_on_taken)
	_take.given_up.connect(func(_by: Node) -> void: _shop.start_alarm(self))
	case_body().add_child(_take)
	_alarm = Audio.speaker(case_body(), "Alarm", &"alarm", ALARM_HEARD_FROM)
	CardArt.art_ready.connect(_on_art_ready)
	_sync_case()


func _sync_case() -> void:
	var run := _shop.run
	_take.enabled = run.can_steal_unique(_shop.index)
	_take.hold_seconds = Perks.unique_seconds(run)
	_card = run.unique_in_case(_shop.index)
	_card_view.visible = _card != null
	if _card != null:
		(_card_view.material_override as ShaderMaterial).set_shader_parameter("tex", CardArt.big_texture(_card))


## La carta è pronta: prende il posto della faccia semplificata.
func _on_art_ready(key: String) -> void:
	if _card != null and _card.art_key() == key:
		_sync_case()


func _on_taken(_by: Node) -> void:
	_shop.run.steal_unique(_shop.index)
	_shop.refresh()


## Il biglietto con la parola d'ordine del casinò (§3.11), solo nella stanza che ce l'ha. Letto una volta resta
## lì, per chi se la dimentica.
func _build_note() -> void:
	var note := note_body()
	_read = Interactable.new()
	_read.name = "Interactable"
	_read.prompt_key = "READ_NOTE"
	_read.by_hand = true
	_read.enabled = _shop.run.can_read_password(_shop.index)
	_read.interacted.connect(_on_read)
	note.add_child(_read)
	var here := _shop.run.password_shop() == _shop.index
	note.visible = here
	(note.get_node("Shape") as CollisionShape3D).disabled = not here
	(note.get_node("Words") as Label3D).text = note_text()


func note_body() -> StaticBody3D:
	return _scene.get_node("Room/Note")


## Quello che c'è scritto sul biglietto: dove bussare, quando e la parola d'ordine.
func note_text() -> String:
	return tr("CASINO_NOTE") % [tr("COMICS_STREET"), tr("CASINO_PASSWORD")]


func _on_read(_by: Node) -> void:
	if _shop.run.read_password(_shop.index):
		EventBus.password_read.emit()
	_shop.refresh()


## Il pannello dietro lo scaffale: chiude il varco col colore del muro e si muove con lui.
func _build_panel() -> void:
	var size := Vector3(HALF_DOOR * 2.0, DOOR_HEIGHT, PANEL_DEPTH)
	var at := Vector3(0, DOOR_HEIGHT / 2.0, -_shop.data.size.y / 2.0 - PANEL_DEPTH / 2.0 - _home.z)
	_model.add_child(_block("Panel", size, at, _wall_material()))


func _wall() -> StaticBody3D:
	return _shop.interior().get_node("BackWall")


func _wall_material() -> Material:
	return ((_wall().get_node("Mesh") as MeshInstance3D).mesh as BoxMesh).material


## Apre il varco: al posto del muro di fondo intero, il pezzo a sinistra, quello a destra e quello
## sopra. Le decorazioni che ci passavano davanti si staccano e vanno col pannello, così a passaggio
## chiuso il muro sembra intero.
func _open_wall() -> void:
	var wall := _wall()
	var whole := wall.get_node("Mesh") as MeshInstance3D
	var size := (whole.mesh as BoxMesh).size
	var material := _wall_material()
	whole.visible = false
	(wall.get_node("Shape") as CollisionShape3D).disabled = true
	(_shop.interior().get_node("OccluderBack") as Node3D).visible = false
	var from := position.x - HALF_DOOR
	var to := position.x + HALF_DOOR
	var half := size.x / 2.0
	var middle := wall.position
	var add := func(piece: String, x0: float, x1: float, y0: float, y1: float) -> void:
		wall.add_child(_block(piece, Vector3(x1 - x0, y1 - y0, size.z),
				Vector3((x0 + x1) / 2.0, (y0 + y1) / 2.0 - middle.y, 0), material))
	add.call("LeftOfDoor", -half, from, 0.0, size.y)
	add.call("RightOfDoor", to, half, 0.0, size.y)
	add.call("AboveDoor", from, to, DOOR_HEIGHT, size.y)
	var kit := _shop.interior().get_node("Model/Kit") as MeshInstance3D
	var parts := MeshCutter.split(kit.mesh, AABB(Vector3(from, -0.1, position.z - size.z),
			Vector3(to - from, DOOR_HEIGHT + 0.1, size.z + WALL_DECOR)))
	kit.mesh = parts[0]
	var decor := MeshInstance3D.new()
	decor.name = "Decor"
	decor.mesh = parts[1]
	decor.position = -_home
	_model.add_child(decor)


static func _block(block_name: String, size: Vector3, at: Vector3, material: Material) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = block_name
	body.position = at
	var shown := MeshInstance3D.new()
	shown.name = "Mesh"
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	shown.mesh = mesh
	body.add_child(shown)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	return body
