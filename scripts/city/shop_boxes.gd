class_name ShopBoxes
extends Node3D
## I box di un negozio (SPEC §3.6): le vetrinette chiuse a chiave, i punti dove può essere
## nascosta la chiave e la chiave stessa, in quello di oggi.
## - **La chiave** si ruba come una bustina, ma più lentamente, e si tiene in mano fino alla
##   vetrinetta; il vetro si apre e resta aperto fino a sera.
## - **Il Grimaldello** (§9.1) apre senza chiave, con un minigioco (`LockpickGame`) che fa
##   rumore: chi lo sente si gira a guardare.
## - **Il box** passa in mano. Finché non è pagato, chi ti vede con lui ti coglie in flagrante e
##   il box torna qui.
## Non tocca i dati: chiede tutto al Run. Sta nell'origine del negozio, che lo tiene in pari.

const CABINET_SCENE := preload("res://scenes/city/visual/cabinet.tscn")
const BOX_SCENE := preload("res://scenes/city/visual/box.tscn")
const KEY_SCENE := preload("res://scenes/city/visual/key.tscn")
## Quanto si apre l'anta e in quanto tempo.
const DOOR_ANGLE := -1.9
const DOOR_SECONDS := 0.45

var _shop: Shop
var _cabinets: Array[Node3D] = []
var _boxes: Array[StaticBody3D] = []
## Dove sta la chiave in ogni punto di `ShopData.key_spots`, nello spazio del negozio.
var _key_at: Array[Transform3D] = []
var _key: StaticBody3D
var _flying := {}
var _open := false
var _doors: Tween
## Il minigioco in corso; null se non si sta scassinando.
var picking: LockpickPanel


func setup(shop: Shop) -> void:
	_shop = shop
	var data := shop.data
	if data.boxes <= 0:
		return
	_open = shop.run.shop_at(shop.index).cabinet_open
	for t in Shop.cabinet_transforms(data):
		_build_cabinet(t)
	for spot in data.key_spots:
		var hiding: Node3D = (load(spot.scene) as PackedScene).instantiate()
		hiding.transform = spot.transform()
		add_child(hiding)
		_key_at.append(hiding.transform * (hiding.get_node("KeySpot") as Node3D).transform)
	_key = KEY_SCENE.instantiate()
	add_child(_key)
	var take := _use(_key, "STEAL_KEY", _on_key_taken)
	take.is_theft = true
	take.by_hand = true


## Quello che cambia qui dentro senza che cambino i conteggi del Run: il negozio lo guarda per
## sapere quando rimettersi in pari.
func state() -> Array:
	var here := _shop.run.shop_at(_shop.index)
	return [here.box_stock(), here.cabinet_open, here.stock_seed, _shop.run.can_pick_lock(_shop.index)]


## Il corpo del box al posto `spot`.
func box_body(spot: int) -> StaticBody3D:
	return _boxes[spot]


## Il centro del box al posto `spot`, nel mondo; guarda col +Z fuori dalla vetrinetta.
func box_center(spot: int) -> Transform3D:
	var body := _boxes[spot]
	return Transform3D(body.global_basis, (body.get_node("Mesh") as Node3D).global_position)


## La chiave, dov'è nascosta oggi; null se il negozio non vende box.
func key_body() -> StaticBody3D:
	return _key


## L'anta della vetrinetta `cabinet`.
func door_body(cabinet := 0) -> StaticBody3D:
	return _cabinets[cabinet].get_node("Door")


## Rimette in pari box, ante e chiave col Run.
func sync() -> void:
	if _cabinets.is_empty():
		return
	var run := _shop.run
	var index := _shop.index
	var here := run.shop_at(index)
	for spot in _boxes.size():
		var body := _boxes[spot]
		body.visible = here.has_box(spot) and not _flying.has(spot)
		body.collision_layer = Shop.PACK_LAYER if here.has_box(spot) else 0
		var take := body.get_node("Interactable") as Interactable
		take.enabled = run.can_take_box(index, spot)
		take.hold_seconds = Perks.steal_seconds(run)
	_set_open(here.cabinet_open)
	var key_spot := here.key_spot()
	if key_spot >= 0:
		_key.transform = _key_at[key_spot]
	_key.visible = key_spot >= 0 and run.key_shop != index and not here.cabinet_open
	_key.collision_layer = Shop.PACK_LAYER if _key.visible else 0
	var steal := _key.get_node("Interactable") as Interactable
	steal.enabled = run.can_take_key(index, key_spot)
	steal.hold_seconds = Perks.key_seconds(run)
	for cabinet in _cabinets:
		var use := cabinet.get_node("Door/Interactable") as Interactable
		use.enabled = not here.cabinet_open and not run.is_banned(index) and run.shops_open()
		if run.can_unlock(index):
			use.prompt_key = "OPEN_CABINET"
		else:
			use.prompt_key = "PICK_LOCK" if run.can_pick_lock(index) else "CABINET_LOCKED"


## Il box al posto `spot` ti scappa di mano, vola al commesso e torna nella vetrinetta (§4.2).
func fly_back(spot: int, player: Player, clerk: Clerk) -> void:
	_flying[spot] = true
	_boxes[spot].visible = false
	_shop.fly_from_hand(_boxes[spot].get_node("Mesh") as MeshInstance3D, player, clerk, func() -> void:
		_flying.erase(spot)
		sync())


## Smette di scassinare, se si stava scassinando: il giocatore torna libero.
func stop_picking() -> void:
	if picking == null:
		return
	picking.queue_free()
	picking = null
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player != null:
		player.unlock()


func _physics_process(_delta: float) -> void:
	# Il negozio ha chiuso, o ti hanno cacciato: niente più serratura.
	if picking != null and not _shop.run.can_pick_lock(_shop.index):
		stop_picking()


func _on_key_taken(_by: Node) -> void:
	if _shop.run.take_key(_shop.index, _shop.run.shop_at(_shop.index).key_spot()):
		EventBus.key_stolen.emit(_shop.index)
	sync()


func _on_box_taken(_by: Node, spot: int) -> void:
	if _shop.run.take_box(_shop.index, spot):
		EventBus.box_taken.emit(_shop.index, spot)
	sync()


func _on_door_used(by: Node, cabinet: Node3D) -> void:
	var run := _shop.run
	if run.unlock_cabinet(_shop.index):
		EventBus.cabinet_opened.emit(_shop.index, false)
		sync()
	elif run.can_pick_lock(_shop.index) and by is Player:
		_start_picking(by as Player, cabinet)
	else:
		_rattle(cabinet.get_node("Door"))


## Il minigioco del Grimaldello: il giocatore sta fermo davanti alla serratura e chi lo vede lo
## vede rubare. Ogni colpo si sente, quelli sbagliati in tutto il negozio.
func _start_picking(player: Player, cabinet: Node3D) -> void:
	if picking != null or player.locked:
		return
	player.lock()
	player.picking = true
	picking = LockpickPanel.new()
	picking.name = "Lockpick"
	add_child(picking)
	var lock := (cabinet.get_node("Door/Lock") as Node3D).global_position
	picking.noise.connect(func(heard_from: float) -> void: _shop.make_noise(lock, heard_from))
	picking.gave_up.connect(stop_picking)
	picking.opened.connect(func() -> void:
		stop_picking()
		if _shop.run.pick_lock(_shop.index):
			EventBus.cabinet_opened.emit(_shop.index, true)
		sync())


func _set_open(open: bool) -> void:
	for cabinet in _cabinets:
		(cabinet.get_node("Door") as StaticBody3D).collision_layer = 0 if open else 1
	if open == _open:
		return
	_open = open
	if _doors != null:
		_doors.kill()
	_doors = create_tween().set_parallel()
	for cabinet in _cabinets:
		_doors.tween_property(cabinet.get_node("Door"), "rotation:y", DOOR_ANGLE if open else 0.0,
				DOOR_SECONDS).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


## Chiusa: l'anta sbatacchia un attimo e non si apre.
func _rattle(door: Node3D) -> void:
	if _doors != null and _doors.is_running():
		return
	_doors = create_tween()
	for angle: float in [-0.03, 0.0, -0.02, 0.0]:
		_doors.tween_property(door, "rotation:y", angle, 0.05)


func _build_cabinet(at: Transform3D) -> void:
	var cabinet: Node3D = CABINET_SCENE.instantiate()
	cabinet.transform = at
	ShopLook.dress(cabinet, _shop.data.level)
	add_child(cabinet)
	for i in ShopData.BOXES_PER_CABINET:
		var spot := _boxes.size()
		if spot >= _shop.data.boxes:
			break
		var body: StaticBody3D = BOX_SCENE.instantiate()
		body.name = "Box%d" % spot
		body.position = (cabinet.get_node("BoxSpot%d" % i) as Node3D).position
		cabinet.add_child(body)
		(body.get_node("Mesh") as MeshInstance3D).material_override = \
				CardArt.pack_material(_shop.run.shop_at(_shop.index).card_set)
		var take := _use(body, "TAKE_BOX", _on_box_taken.bind(spot))
		take.is_theft = true
		take.by_hand = true
		_boxes.append(body)
	var door := cabinet.get_node("Door") as Node3D
	door.rotation.y = DOOR_ANGLE if _open else 0.0
	_use(door, "CABINET_LOCKED", _on_door_used.bind(cabinet))
	_cabinets.append(cabinet)


static func _use(body: Node, key: String, action: Callable) -> Interactable:
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = key
	use.interacted.connect(action)
	body.add_child(use)
	return use
