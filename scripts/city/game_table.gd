class_name GameTable
extends Node3D
## Un tavolo con due duelli di carte in mezzo a un negozio (SPEC §3.7): il giocatore 0 sfida l'1, il 2
## sfida il 3. Ognuno ha un mostro in campo; a turno lo fanno attaccare, e non badano a te. Ognuno ha
## una bustina, nella tasca dietro o sul tavolo, e certe mattine uno dei mostri è una carta rara: si
## prendono tenendo premuto il tasto d'interazione, e per chi sorveglia è un furto come gli altri.
## I corpi fermano la vista, quindi dietro al tavolo ci si nasconde.
## Le regole stanno nel Run (`pick_pocket`, `steal_table_card`); qui solo la scena.
## Il tavolo, gli sgabelli e i segnaposto `Seat`, `Monster` e `TablePack` (da 0 a 3) vengono da
## `game_table.tscn`, chi è seduto da `table_player.tscn`.

const TABLE_SCENE := preload("res://scenes/city/visual/game_table.tscn")
const PLAYER_SCENE := preload("res://scenes/npc/visual/table_player.tscn")
const CARD_SHADER := preload("res://assets/shaders/card_holo_3d.gdshader")
## Tavolo e sgabelli occupati stanno in un rettangolo così (x, z).
const FOOTPRINT := Vector2(2.1, 2.5)
const CARD_SIZE := Vector2(0.12, 0.168)
## La cornice dorata sotto la carta rara: si nota passando accanto al tavolo.
const RARE_FRAME := Vector3(0.156, 0.003, 0.206)
const GOLD := preload("res://assets/materials/plastic_glossy_yellow.tres")
## Quanto si mira attorno alla carta rara.
const CARD_GRIP := Vector3(0.16, 0.06, 0.21)
## La bustina sul tavolo sta appena sopra il piano, coricata.
const LYING := Basis(Vector3.RIGHT, -PI / 2.0)
## Il corpo seduto, quello che ferma chi cammina e la vista: raggio e altezza.
const BODY_RADIUS := 0.3
const BODY_HEIGHT := 1.3
## In ogni duello, ogni tanti secondi un mostro attacca l'altro, in tanti secondi.
const TURN_SECONDS := 2.6
const PLAY_SECONDS := 1.3
## Dove arriva la mano che gioca, rispetto al suo posto da riposo: sul suo mostro.
const PLAY_REACH := Vector3(-0.14, -0.04, -0.2)
const PLAY_LIFT := 0.12
## Quanto avanza il mostro che attacca, e quanto si alza dal tavolo.
const ATTACK_REACH := 0.13
const ATTACK_LIFT := 0.03
## La testa: quanto guarda in giù le sue carte, e quanto in fretta si gira.
const LOOK_AT_CARDS := deg_to_rad(-14.0)
const HEAD_SPEED := 4.0
## I vestiti e gli accessori di chi gioca, scelti dal seed del negozio.
const CLOTHES: Array[Color] = [Color("#e4572e"), Color("#3d7fc4"), Color("#f2b134"), Color("#7b56b3"),
		Color("#4caf6e"), Color("#d9588f")]
const LOOKS: Array[String] = ["Cap", "Beanie", "", ""]

var _shop: Shop
var _table := 0
## Il primo posto di questo tavolo nel conto di `RunShop`.
var _first_seat := 0
var _players: Array[CharacterModel] = []
var _bodies: Array[StaticBody3D] = []
## Le bustine nelle tasche o sul tavolo, e dove stanno nei due casi.
var _pockets: Array[StaticBody3D] = []
var _in_pocket: Array[Transform3D] = []
var _on_table: Array[Transform3D] = []
var _hands_at: Array[Vector3] = []
## I mostri in campo, dove stanno e quali carte mostrano.
var _monsters: Array[MeshInstance3D] = []
var _monsters_at: Array[Transform3D] = []
var _monster_cards: Array[Card] = []
## La mattina di cui sono i mostri: il seed della scorta e il set.
var _dealt := []
## Quello che si mira per rubare la carta rara.
var _rare: StaticBody3D
var _time := 0.0


## Prepara il tavolo numero `table` del negozio `shop`.
func setup(shop: Shop, table: int) -> void:
	_shop = shop
	_table = table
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
		_on_table.append((model.get_node("TablePack%d" % i) as Node3D).transform \
				* Transform3D(LYING, Vector3(0, Shop.PACK_SIZE.z / 2.0, Shop.PACK_SIZE.y / 2.0)))
		_seat_player((model.get_node("Seat%d" % i) as Node3D).transform, i, CLOTHES[color], dice)
		_build_monster((model.get_node("Monster%d" % i) as Node3D).transform, i)
	_build_rare()
	CardArt.art_ready.connect(_on_art_ready)


## Il giocatore al posto `seat` del negozio, o null se non è a questo tavolo.
func pocket_body(seat: int) -> StaticBody3D:
	var i := seat - _first_seat
	return _pockets[i] if i >= 0 and i < _pockets.size() else null


## Quello che si mira per rubare la carta rara; non si vede e non si mira se oggi non c'è.
func rare_body() -> StaticBody3D:
	return _rare


## Rimette il tavolo in pari col Run: `playing` se adesso c'è gente.
func sync(playing: bool) -> void:
	var here := _shop.run.shop_at(_shop.index)
	if playing:
		_deal(here)
	var rare_seat := here.rare_seat(_table)
	var rare_here := playing and here.has_table_card(_table)
	for i in _monsters.size():
		_monsters[i].visible = playing and (_first_seat + i != rare_seat or rare_here)
	_rare.visible = rare_here
	_rare.collision_layer = Shop.PACK_LAYER if rare_here else 0
	if rare_here:
		_rare.transform = _monsters_at[rare_seat - _first_seat]
	var steal := _rare.get_node("Interactable") as Interactable
	steal.enabled = _shop.run.can_steal_table_card(_shop.index, _table)
	steal.hold_seconds = Perks.pocket_seconds(_shop.run)
	for i in _players.size():
		var seat := _first_seat + i
		_players[i].visible = playing
		_bodies[i].collision_layer = 1 if playing else 0
		var present := playing and here.has_seat_pack(seat)
		var lying := here.is_seat_pack_on_table(seat)
		_pockets[i].transform = _on_table[i] if lying else _in_pocket[i]
		_pockets[i].visible = present
		_pockets[i].collision_layer = Shop.PACK_LAYER if present else 0
		var pick := _pockets[i].get_node("Interactable") as Interactable
		pick.prompt_key = "STEAL_TABLE_PACK" if lying else "PICK_POCKET"
		pick.enabled = _shop.run.can_pick_pocket(_shop.index, seat)
		pick.hold_seconds = Perks.pocket_seconds(_shop.run)


func _process(delta: float) -> void:
	_time += delta
	for i in _players.size():
		# I due duelli non vanno a tempo: il secondo è avanti di mezzo turno.
		@warning_ignore("integer_division")
		var duel := i / 2
		var time := _time + duel * TURN_SECONDS / 2.0
		var whose := duel * 2 + floori(time / TURN_SECONDS) % 2
		var into := fmod(time, TURN_SECONDS) / PLAY_SECONDS
		var hand := _players[i].get_node("HandR") as Node3D
		var playing := i == whose and into < 1.0
		var out := sin(into * PI) if playing else 0.0
		hand.position = _hands_at[i] + PLAY_REACH * out + Vector3.UP * PLAY_LIFT * sin(out * PI)
		_monsters[i].transform = _monsters_at[i].translated_local(
				Vector3(0, ATTACK_LIFT * out, -ATTACK_REACH * out)) * Transform3D(LYING, Vector3.ZERO)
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
	var player: CustomerModel = PLAYER_SCENE.instantiate()
	player.name = "Player%d" % i
	player.transform = at
	# Persone di fila: allo stesso tavolo non ce ne sono due uguali.
	player.set_person(CustomerModel.SEATED[posmod(hash([_shop.index, "people", _first_seat]) + i, CustomerModel.SEATED.size())])
	player.keep_only_person()
	add_child(player)
	player.show_phone(false)
	player.set_skin(CharacterModel.SKIN_TONES[dice.randi_range(0, CharacterModel.SKIN_TONES.size() - 1)])
	var look := LOOKS[dice.randi_range(0, LOOKS.size() - 1)]
	if look != "":
		(player.get_node("Model/armature/Skeleton3D/Looks/" + look) as Node3D).visible = true
	(player.get_node("Model/armature/Skeleton3D/PhotoPose") as PhotoPose).follow(player)
	player.set_clothes(color)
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
	_in_pocket.append(at * (player.get_node("Pocket") as Node3D).transform)
	pack.transform = _in_pocket.back()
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


## La carta in campo del giocatore `i`, coricata su `at`.
func _build_monster(at: Transform3D, i: int) -> void:
	var monster := MeshInstance3D.new()
	monster.name = "Monster%d" % i
	var quad := QuadMesh.new()
	quad.size = CARD_SIZE
	monster.mesh = quad
	var paint := ShaderMaterial.new()
	paint.shader = CARD_SHADER
	monster.material_override = paint
	monster.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	monster.transform = at * Transform3D(LYING, Vector3.ZERO)
	add_child(monster)
	_monsters.append(monster)
	_monsters_at.append(at)


func _build_rare() -> void:
	_rare = StaticBody3D.new()
	_rare.name = "RareCard"
	_rare.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = CARD_GRIP
	shape.shape = box
	_rare.add_child(shape)
	var frame := MeshInstance3D.new()
	frame.name = "Frame"
	var gold := BoxMesh.new()
	gold.size = RARE_FRAME
	gold.material = GOLD
	frame.mesh = gold
	frame.position.y = -RARE_FRAME.y / 2.0 - 0.0005
	_rare.add_child(frame)
	var steal := Interactable.new()
	steal.name = "Interactable"
	steal.prompt_key = "STEAL_TABLE_CARD"
	steal.prompt_note = func() -> String:
		var seat := _shop.run.shop_at(_shop.index).rare_seat(_table)
		return tr(CardSetData.RARITY_KEYS[_shop.run.shop_at(_shop.index).monster_of(seat).rarity()]) if seat >= 0 else ""
	steal.is_theft = true
	steal.by_hand = true
	steal.interacted.connect(_on_rare_used)
	_rare.add_child(steal)
	add_child(_rare)


## Mette in campo i mostri di stamattina, se non ci sono già.
func _deal(here: RunShop) -> void:
	if _dealt == [here.stock_seed, here.card_set]:
		return
	_dealt = [here.stock_seed, here.card_set]
	_monster_cards.clear()
	for i in _monsters.size():
		var card := here.monster_of(_first_seat + i)
		_monster_cards.append(card)
		var paint := _monsters[i].material_override as ShaderMaterial
		paint.set_shader_parameter("tex", CardArt.big_texture(card))
		CardFace.set_holo(paint, card)


## Una carta è pronta: i mostri con la faccia semplificata prendono quella vera.
func _on_art_ready(key: String) -> void:
	for i in _monster_cards.size():
		if _monster_cards[i].art_key() == key:
			(_monsters[i].material_override as ShaderMaterial).set_shader_parameter("tex",
					CardArt.big_texture(_monster_cards[i]))


func _on_rare_used(_by: Node) -> void:
	_shop.run.steal_table_card(_shop.index, _table)
	_shop.refresh()
