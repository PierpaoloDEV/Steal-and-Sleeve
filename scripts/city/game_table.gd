class_name GameTable
extends Node3D
## Un tavolo con quattro persone che giocano a carte in mezzo a un negozio (SPEC §3.7): giocano a
## turno, una carta alla volta, e non badano a te. Ognuna ha una bustina nella tasca dietro, che le
## si può sfilare tenendo premuto il tasto d'interazione: per chi sorveglia è un furto come gli altri.
## I corpi fermano la vista, quindi dietro al tavolo ci si nasconde.
## Le regole stanno nel Run (`can_pick_pocket`, `pick_pocket`); qui solo la scena.
## Il tavolo, gli sgabelli e i posti `Seat0`…`Seat3` vengono da `game_table.tscn`, chi è seduto da
## `table_player.tscn`.

const TABLE_SCENE := preload("res://scenes/city/visual/game_table.tscn")
const PLAYER_SCENE := preload("res://scenes/npc/visual/table_player.tscn")
const CLOTH := preload("res://assets/materials/fabric_shop.tres")
## Tavolo e sgabelli occupati stanno in un quadrato con questo lato.
const FOOTPRINT := 2.5
## Il corpo seduto, quello che ferma chi cammina e la vista: raggio e altezza.
const BODY_RADIUS := 0.3
const BODY_HEIGHT := 1.3
## Un giocatore ogni tanti secondi gioca la sua carta, in tanti secondi.
const TURN_SECONDS := 2.6
const PLAY_SECONDS := 1.3
## Dove arriva la mano che gioca, rispetto al suo posto da riposo.
const PLAY_REACH := Vector3(-0.1, 0.0, -0.2)
const PLAY_LIFT := 0.12
## La testa: quanto guarda in giù le sue carte, e quanto in fretta si gira.
const LOOK_AT_CARDS := deg_to_rad(-14.0)
const HEAD_SPEED := 4.0
## I vestiti e gli accessori di chi gioca, scelti dal seed del negozio.
const CLOTHES: Array[Color] = [Color("#e4572e"), Color("#3d7fc4"), Color("#f2b134"), Color("#7b56b3"),
		Color("#4caf6e"), Color("#d9588f")]
const LOOKS: Array[String] = ["Cap", "Beanie", "", ""]

var _shop: Shop
## Il primo posto di questo tavolo nel conto di `RunShop`.
var _first_seat := 0
var _players: Array[CharacterModel] = []
var _bodies: Array[StaticBody3D] = []
## Le bustine nelle tasche.
var _pockets: Array[StaticBody3D] = []
var _hands_at: Array[Vector3] = []
var _time := 0.0

## I vestiti già tinti, per colore: gli stessi per tutti i negozi.
static var _tinted := {}


## Prepara il tavolo numero `table` del negozio `shop`.
func setup(shop: Shop, table: int) -> void:
	_shop = shop
	_first_seat = table * ShopData.PLAYERS_PER_TABLE
	var model: Node3D = TABLE_SCENE.instantiate()
	model.name = "Table"
	add_child(model)
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([shop.index, "table", table])
	_time = dice.randf() * TURN_SECONDS * ShopData.PLAYERS_PER_TABLE
	var clothes := range(CLOTHES.size())
	for i in ShopData.PLAYERS_PER_TABLE:
		var color: int = clothes.pop_at(dice.randi_range(0, clothes.size() - 1))
		_seat_player((model.get_node("Seat%d" % i) as Node3D).transform, i, CLOTHES[color], dice)


## Il giocatore al posto `seat` del negozio, o null se non è a questo tavolo.
func pocket_body(seat: int) -> StaticBody3D:
	var i := seat - _first_seat
	return _pockets[i] if i >= 0 and i < _pockets.size() else null


## Rimette il tavolo in pari col Run: `playing` se adesso c'è gente.
func sync(playing: bool) -> void:
	for i in _players.size():
		var seat := _first_seat + i
		_players[i].visible = playing
		_bodies[i].collision_layer = 1 if playing else 0
		var present := playing and _shop.run.shop_at(_shop.index).has_seat_pack(seat)
		_pockets[i].visible = present
		_pockets[i].collision_layer = Shop.PACK_LAYER if present else 0
		var pick := _pockets[i].get_node("Interactable") as Interactable
		pick.enabled = _shop.run.can_pick_pocket(_shop.index, seat)
		pick.hold_seconds = Perks.pocket_seconds(_shop.run)


func _process(delta: float) -> void:
	_time += delta
	var turn := floori(_time / TURN_SECONDS)
	var whose := turn % _players.size()
	var into := fmod(_time, TURN_SECONDS) / PLAY_SECONDS
	for i in _players.size():
		var hand := _players[i].get_node("HandR") as Node3D
		var playing := i == whose and into < 1.0
		var out := sin(into * PI) if playing else 0.0
		hand.position = _hands_at[i] + PLAY_REACH * out + Vector3.UP * PLAY_LIFT * sin(out * PI)
		# Chi aspetta guarda chi gioca, chi gioca guarda le sue carte.
		var yaw := 0.0
		if i != whose:
			var to := _players[i].to_local(_players[whose].global_position)
			yaw = atan2(-to.x, -to.z) * 0.8
		var head := _players[i].get_node("Head") as Node3D
		var pitch := LOOK_AT_CARDS if i == whose else 0.0
		var step := clampf(delta * HEAD_SPEED, 0.0, 1.0)
		head.rotation = Vector3(lerp_angle(head.rotation.x, pitch, step), lerp_angle(head.rotation.y, yaw, step), 0)


func _seat_player(at: Transform3D, i: int, color: Color, dice: RandomNumberGenerator) -> void:
	var player: CharacterModel = PLAYER_SCENE.instantiate()
	player.name = "Player%d" % i
	player.transform = at
	add_child(player)
	player.show_phone(false)
	player.set_skin(CharacterModel.SKIN_TONES[dice.randi_range(0, CharacterModel.SKIN_TONES.size() - 1)])
	var look := LOOKS[dice.randi_range(0, LOOKS.size() - 1)]
	if look != "":
		(player.get_node("Model/armature/Skeleton3D/Looks/" + look) as Node3D).visible = true
	(player.get_node("Model/armature/Skeleton3D/PhotoPose") as PhotoPose).follow(player)
	_dress(player, color)
	_players.append(player)
	_hands_at.append((player.get_node("HandR") as Node3D).position)

	var body := StaticBody3D.new()
	body.name = "Body%d" % i
	body.transform = at
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var capsule := CylinderShape3D.new()
	capsule.radius = BODY_RADIUS
	capsule.height = BODY_HEIGHT
	shape.shape = capsule
	shape.position.y = BODY_HEIGHT / 2.0
	body.add_child(shape)
	add_child(body)
	_bodies.append(body)

	var pack: StaticBody3D = Shop.PACK_SCENE.instantiate()
	pack.name = "PocketPack%d" % i
	pack.transform = at * (player.get_node("Pocket") as Node3D).transform
	(pack.get_node("Mesh") as MeshInstance3D).material_override = \
			CardArt.pack_material(_shop.run.shop_at(_shop.index).card_set)
	var pick := Interactable.new()
	pick.name = "Interactable"
	pick.prompt_key = "PICK_POCKET"
	pick.is_theft = true
	pick.by_hand = true
	pick.interacted.connect(_on_pocket_used.bind(_first_seat + i))
	pack.add_child(pick)
	add_child(pack)
	_pockets.append(pack)


func _on_pocket_used(_by: Node, seat: int) -> void:
	if _shop.run.pick_pocket(_shop.index, seat):
		EventBus.pocket_picked.emit(_shop.index, seat)
	_shop.refresh()


## Maglia e grembiule di `color` al posto dei vestiti da commesso.
static func _dress(player: Node, color: Color) -> void:
	for part: MeshInstance3D in player.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null:
			continue
		for surface in part.mesh.get_surface_count():
			var material := part.mesh.surface_get_material(surface)
			if material == null:
				continue
			if material.resource_name == "fabric_shop":
				part.set_surface_override_material(surface, _cloth(color))
			elif material.resource_name == "fabric_shirt":
				part.set_surface_override_material(surface, _cloth(color.lightened(0.25)))


static func _cloth(color: Color) -> Material:
	if not _tinted.has(color):
		var cloth := CLOTH.duplicate() as StandardMaterial3D
		cloth.albedo_color = color
		_tinted[color] = cloth
	return _tinted[color]
