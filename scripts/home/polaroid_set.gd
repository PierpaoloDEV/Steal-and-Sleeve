class_name PolaroidSet
extends Node3D
## La scena in posa di una Polaroid (SPEC §2.3), vista da fuori: i personaggi e la camera vengono da
## `scenes/home/visual/polaroid/<momento>.tscn`, attorno ci sono gli elementi veri della partita: il
## negozio del suo livello, la carta trovata, il macchinario acceso, l'obiettivo di quella città.
## La monta e la fotografa `PolaroidStudio`, in un mondo tutto suo.
## In ogni posa:
## - `Camera` (`Camera3D`) guarda `Look`;
## - i personaggi sono istanze dei loro modelli; `metadata/motion`, `mood` e `gaze` (gradi della
##   testa) dicono cosa fanno, e i figli `HandL`, `HandR`, `FootL`, `FootR` dove mettono mani e piedi;
## - `CardSpot`, o `CardSpot0`…`CardSpot4` per la Bustina d'oro, è dove va la carta, col fronte a +Z;
## - `PackSpot…` è dove va una bustina, `MachineSpot` il macchinario, col davanti a +Z.
## La radice sta in un punto noto del posto: lo scaffale, la porta, il banco… (`_place`).

const POSES := "res://scenes/home/visual/polaroid/%s.tscn"
const BUILDING := preload("res://scenes/home/visual/your_shop_building.tscn")
const WORKBENCH := preload("res://scenes/home/visual/workbench.tscn")
const LECTERN := preload("res://scenes/home/visual/lectern.tscn")
const AUCTION_STAND := preload("res://scenes/home/visual/auction_stand.tscn")
const COUNTER := preload("res://scenes/city/visual/counter.tscn")
const PACK_MESH := preload("res://assets/meshes/pack.tres")
const CARD_SHADER := preload("res://assets/shaders/card_holo_3d.gdshader")
const SHOP_LIGHT: LightPreset = preload("res://assets/environments/shop_interior.tres")
const HOME_LIGHT: LightPreset = preload("res://assets/environments/your_shop.tres")
## La carta in posa è molto più grande del vero: sulla foto si deve riconoscere.
const CARD_SIZE := Vector2(0.44, 0.615)
## Sopra un macchinario è ancora più grande, perché la camera è più lontana.
const MACHINE_CARD_SCALE := 1.7
## Le cinque della Bustina d'oro stanno a ventaglio, più piccole.
const FAN_SCALE := 0.75
## Il retrobottega dietro al banco, e quello dove posano i macchinari.
const HOME_ROOM := 2
const MACHINE_ROOM := 4
## Dove posa chi sta nel retrobottega dei macchinari: la cella al centro.
const MACHINE_CELL := Vector2i(0, 5)
## La porta del negozio spalancata verso fuori, in gradi.
const DOOR_OPEN := 115.0
## Il lampo della macchina: una luce morbida sulla camera, che stacca chi è in posa dallo sfondo.
const FLASH_ENERGY := 1.1
const FLASH_RANGE := 9.0
const FIREWORK := preload("res://scenes/city/visual/firework.tscn")
const FIREWORK_COLORS: Array[Color] = [Color(1.0, 0.45, 0.4), Color(1.0, 0.85, 0.35),
		Color(0.45, 0.85, 1.0), Color(0.7, 1.0, 0.5)]

var photo: Polaroid
## La posa: personaggi, camera e segnaposto.
var pose: Node3D
var camera: Camera3D
## Le carte da avere pronte prima di scattare.
var cards: Array[Card] = []
## I set le cui bustine si vedono.
var pack_sets: Array[CardSetData] = []

var _fireworks: Array[CPUParticles3D] = []


## La scena per la foto `p_photo`. `shop_set` è il set che si vede sugli scaffali.
static func of(p_photo: Polaroid, shop_set: CardSetData = null) -> PolaroidSet:
	var out := PolaroidSet.new()
	out.photo = p_photo
	out.cards = p_photo.cards
	out._build(shop_set if shop_set != null else CardSets.base_set())
	return out


## Il nome della posa di `p_photo`: quella del momento, o per le carte quella di chi le ha trovate.
static func pose_name(p_photo: Polaroid) -> String:
	match p_photo.moment:
		Polaroid.Moment.SECRET, Polaroid.Moment.LEGENDARY, Polaroid.Moment.FULL_ART, Polaroid.Moment.GOLDEN:
			match p_photo.who:
				Polaroid.Who.UNPACKER:
					return "card_unpacker"
				Polaroid.Who.ARM, Polaroid.Who.LINE:
					return "card_machine"
			return "card_player"
	return (Polaroid.Moment.keys()[p_photo.moment] as String).to_lower()


func _ready() -> void:
	camera.look_at((pose.get_node("Look") as Node3D).global_position)
	camera.make_current()
	for burst in _fireworks:
		burst.emitting = true


func _build(shop_set: CardSetData) -> void:
	pose = (load(POSES % pose_name(photo)) as PackedScene).instantiate()
	pose.name = "Pose"
	camera = pose.get_node("Camera")
	match photo.moment:
		Polaroid.Moment.STOLEN, Polaroid.Moment.EJECTED, Polaroid.Moment.GRENADE:
			_shop(shop_set)
			_light(SHOP_LIGHT)
		Polaroid.Moment.SIREN:
			_shop(shop_set)
			_light(CityTheme.of_city(photo.city).day)
		Polaroid.Moment.GOAL:
			_goal()
			_light(CityTheme.of_city(photo.city).evening)
		_:
			_home()
			_light(HOME_LIGHT)
	add_child(pose)
	_fill_spots(shop_set)
	for node in pose.find_children("*", "CharacterModel", true, false):
		_act(node as CharacterModel)


# --- i posti ----------------------------------------------------------------------------------

## Il negozio del momento, com'è al suo livello: stanza, facciata, scaffali pieni e bancone.
func _shop(shop_set: CardSetData) -> void:
	var data := ShopData.for_level(photo.shop_level)
	if data == null:
		data = Run.FAIR_DATA
	_add(load(data.interior_scene))
	var facade := _add(load(data.facade_scene))
	facade.get_node("Door/Panel/ClosedSign").visible = false
	if photo.moment != Polaroid.Moment.STOLEN:
		(facade.get_node("Door") as Node3D).rotate_object_local(Vector3.UP, deg_to_rad(DOOR_OPEN))
	_add(COUNTER, Transform3D(Basis.IDENTITY, Shop.counter_position(data)))
	var shelves := Shop.shelves_of(data)
	var packs: Array[Transform3D] = []
	for unit in ShelfUnit.units_of(data):
		var model := _add(unit.scene(), unit.transform)
		for i in unit.shelves.size() * ShopData.PACKS_PER_SHELF:
			packs.append(unit.transform * (model.get_node("PackSpot%d" % i) as Node3D).transform)
	_packs(packs, shop_set)
	match photo.moment:
		Polaroid.Moment.STOLEN:
			# In mezzo alla fila contro il muro di fondo: davanti c'è sempre posto per la camera.
			var back := shelves.filter(func(t: Transform3D) -> bool:
				return t.basis.z.z > 0.9 and is_equal_approx(t.origin.z, shelves[0].origin.z) and t.origin.y < 0.1)
			@warning_ignore("integer_division")
			pose.transform = back[back.size() / 2]
		Polaroid.Moment.SIREN:
			pose.transform = (facade.get_node("Sidewalk") as Node3D).transform
		_:
			pose.transform = (facade.get_node("DoorInside") as Node3D).transform


## Il tuo negozio, col retrobottega dietro.
func _home() -> void:
	var building := _add(BUILDING)
	var spot := func(id: String) -> Transform3D: return (building.get_node(id) as Node3D).transform
	var level := HOME_ROOM
	var at: Transform3D = spot.call("WorkbenchSpot")
	var room: Transform3D = spot.call("BackroomSpot")
	match pose_name(photo):
		"card_unpacker", "card_machine", "machine", "unpacker":
			level = MACHINE_ROOM
			at = room * Transform3D(Basis.IDENTITY, Backroom.cell_center(MACHINE_CELL))
		"backroom":
			level = Upgrades.MAX_BACKROOM
			at = room
		"set":
			at = spot.call("LecternSpot")
		"rich", "auction":
			at = Transform3D.IDENTITY
	_add(Backroom.build(level), room)
	_add(WORKBENCH, spot.call("WorkbenchSpot"))
	_add(LECTERN, spot.call("LecternSpot"))
	if photo.moment == Polaroid.Moment.AUCTION:
		_add(AUCTION_STAND, spot.call("AuctionCardSpot")).get_node("Card").visible = false
	pose.transform = at


## L'obiettivo di quella città, coi fuochi: la posa sta sul bordo dell'acqua, al centro della piscina.
func _goal() -> void:
	var goal := _add(load(CityTheme.of_city(photo.city).goal))
	var low: Vector3 = (goal.get_node("Garden/PoolMin") as Node3D).position
	var high: Vector3 = (goal.get_node("Garden/PoolMax") as Node3D).position
	pose.position = Vector3((low.x + high.x) / 2.0, high.y, (low.z + high.z) / 2.0)
	for i in 8:
		var burst: CPUParticles3D = FIREWORK.instantiate()
		burst.color = FIREWORK_COLORS[i % FIREWORK_COLORS.size()]
		burst.position = (goal.get_node("Party/Firework%d" % i) as Node3D).position
		add_child(burst)
		_fireworks.append(burst)


## Aggiunge la scena `what` (o un nodo già fatto) in `at`.
func _add(what: Variant, at := Transform3D.IDENTITY) -> Node3D:
	var node: Node3D = what.instantiate() if what is PackedScene else what
	node.transform = at
	add_child(node)
	return node


# --- la luce ----------------------------------------------------------------------------------

## La luce di `preset`: ambiente, sole e lampade. Le lampade lasciano il loro gruppo, sennò la città
## le spegnerebbe con le sue.
func _light(preset: LightPreset) -> void:
	var world := WorldEnvironment.new()
	world.environment = preset.environment
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.light_color = preset.sun_color
	sun.light_energy = preset.sun_energy
	sun.visible = preset.sun_energy > 0.0
	sun.rotation_degrees = Vector3(-42, 35, 0)
	sun.shadow_enabled = true
	add_child(sun)
	# La telecamera del negozio il lampo non ce l'ha.
	if photo.moment != Polaroid.Moment.EJECTED:
		var flash := OmniLight3D.new()
		flash.light_energy = FLASH_ENERGY
		flash.omni_range = FLASH_RANGE
		flash.light_specular = 0.2
		camera.add_child(flash)
	for light: Light3D in find_children("*", "Light3D", true, false):
		for lamp: LampLight in SHOP_LIGHT.lamps + HOME_LIGHT.lamps + preset.lamps:
			if light.is_in_group(lamp.group):
				light.light_color = lamp.color
				light.light_energy = lamp.energy
				light.remove_from_group(lamp.group)


# --- carte, bustine, macchinari ---------------------------------------------------------------

func _fill_spots(shop_set: CardSetData) -> void:
	if photo.cards.size() > 1:
		for i in photo.cards.size():
			var spot := pose.get_node_or_null("CardSpot%d" % i) as Node3D
			_card(photo.cards[i], spot)
			if spot != null:
				spot.scale = Vector3.ONE * FAN_SCALE
	elif photo.card() != null:
		_card(photo.card(), pose.find_child("CardSpot", true, false))
	var packs: Array[Transform3D] = []
	for spot: Node3D in pose.find_children("PackSpot*", "Marker3D", true, false):
		var at := spot.transform
		var up := spot.get_parent() as Node3D
		while up != self:
			at = up.transform * at
			up = up.get_parent() as Node3D
		packs.append(at)
	_packs(packs, shop_set)
	for spot: Node3D in pose.find_children("MachineSpot*", "Marker3D", true, false):
		var machine := MachineView.build(Machines.find(_machine_at(spot)))
		# Il davanti dei macchinari è -Z: in posa guarda la camera.
		machine.rotation.y = PI
		# Il segnaposto è a terra sotto il davanti: un macchinario lungo cresce verso il fondo.
		var data := Machines.find(_machine_at(spot))
		machine.position.z = -data.footprint.y * Backroom.CELL / 2.0
		spot.add_child(machine)
		if pose_name(photo) == "card_machine":
			for held: Node3D in pose.find_children("CardSpot*", "Marker3D", false, false):
				held.position.y += data.height
				held.scale = Vector3.ONE * MACHINE_CARD_SCALE


## Il macchinario del segnaposto `spot`: il suo, se la posa ne vuole uno preciso, o quello della foto.
func _machine_at(spot: Node3D) -> String:
	if spot.has_meta("machine"):
		return spot.get_meta("machine")
	if photo.moment == Polaroid.Moment.MACHINE:
		return photo.machine
	return BackroomSim.LINE_ID if photo.who == Polaroid.Who.LINE else BackroomSim.ARM_ID


func _card(card: Card, spot: Node3D) -> void:
	if spot == null:
		return
	var face := MeshInstance3D.new()
	face.name = "Card"
	var quad := QuadMesh.new()
	quad.size = CARD_SIZE
	face.mesh = quad
	var material := ShaderMaterial.new()
	material.shader = CARD_SHADER
	material.set_shader_parameter("tex", CardArt.big_texture(card))
	CardFace.set_holo(material, card)
	face.material_override = material
	spot.add_child(face)


func _packs(at: Array[Transform3D], shop_set: CardSetData) -> void:
	if at.is_empty():
		return
	if not pack_sets.has(shop_set):
		pack_sets.append(shop_set)
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = PACK_MESH
	multi.instance_count = at.size()
	for i in at.size():
		multi.set_instance_transform(i, at[i])
	var shown := MultiMeshInstance3D.new()
	shown.multimesh = multi
	shown.material_override = CardArt.pack_material(shop_set)
	add_child(shown)


## Le immagini delle carte sono arrivate: al posto delle facce semplificate quelle vere.
func refresh_cards() -> void:
	for i in cards.size():
		var spot := pose.get_node_or_null("CardSpot%d" % i) if cards.size() > 1 \
				else pose.find_child("CardSpot", true, false)
		if spot != null:
			var face := spot.get_node("Card") as MeshInstance3D
			(face.material_override as ShaderMaterial).set_shader_parameter("tex", CardArt.big_texture(cards[i]))


# --- i personaggi -----------------------------------------------------------------------------

func _act(actor: CharacterModel) -> void:
	actor.show_phone(false)
	actor.set_motion(actor.get_meta("motion", CharacterModel.Motion.IDLE))
	actor.mood = actor.get_meta("mood", CharacterModel.Mood.CALM)
	if actor.has_meta("skin"):
		actor.set_skin(CharacterModel.SKIN_TONES[actor.get_meta("skin")])
	(actor.get_node("Head") as Node3D).rotation_degrees = actor.get_meta("gaze", Vector3.ZERO)
	var extra := actor.get_node_or_null(actor.get_meta("wears", "") as String) as Node3D \
			if actor.has_meta("wears") else null
	if extra != null:
		extra.visible = true
	var limbs := PhotoPose.new()
	limbs.name = "PhotoPose"
	limbs.follow(actor)
	(actor.find_child("Skeleton3D", true, false) as Skeleton3D).add_child(limbs)
