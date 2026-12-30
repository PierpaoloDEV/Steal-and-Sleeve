class_name YourShopFloor
extends Node3D
## Il locale del tuo negozio quando vende (SPEC §5.4), nello spazio dell'edificio: origine al
## centro della porta, il negozio va verso -Z.
## - Gli **espositori** (`display_case.tscn`) ai segnaposto `DisplaySpot<n>`, tanti quanti ne dà
##   il livello: ognuno mostra le sue 20 carte colorate per rarità. **E** espone la carta in
##   cima al mazzetto, **F** apre il pannello (`DisplayPanel`): il giocatore resta fermo finché non
##   lo chiude.
## - Lo **Scaffale sigillati** (`sealed_shelf.tscn`, dal livello 3) al `SealedSpot`, coi box e
##   le bustine messe in mostra.
## - Il **tuo commesso** dietro il bancone (`ClerkSpot`), con la targhetta del suo nome: il nome
##   viene dal seed della partita ed è uguale in tutte le lingue, come le interiezioni (§10.3).
## - I **clienti** (`ShopCustomer`): ogni visita decisa dal Run entra dalla porta, guarda,
##   paga e se ne va. Al massimo `MAX_CUSTOMERS` insieme: le altre visite si saltano (i soldi
##   sono già contati). Il Riccone entra con la cassa che fa "ka-ching", l'Influencer con gli
##   scatti della fotocamera.
## - L'**arredo dei livelli** (`your_shop_decor.tscn`): insegna luminosa dal 2, arredo di lusso
##   dal 4, la targa Boutique al 5.
## - Senza il negozio (livello 0) i posti dei primi espositori hanno le **teche coperte**
##   (`covered_display.tscn`): un telo e un cartellino che dice come sbloccarle. Non si usano.
## La scena non tocca i dati: chiede le
## azioni al Run e si rimette in pari leggendolo.

const DISPLAY_SCENE := preload("res://scenes/home/visual/display_case.tscn")
const COVERED_SCENE := preload("res://scenes/home/visual/covered_display.tscn")
const SEALED_SCENE := preload("res://scenes/home/visual/sealed_shelf.tscn")
const DECOR_SCENE := preload("res://scenes/home/visual/your_shop_decor.tscn")
const NAME_PLATE_SCENE := preload("res://scenes/home/visual/name_plate.tscn")
const CLERK_SCENE := preload("res://scenes/npc/visual/your_clerk_model.tscn")
const PACK_SCENE := preload("res://scenes/city/visual/pack.tscn")
const BOX_SCENE := preload("res://scenes/city/visual/box.tscn")
const MAX_CUSTOMERS := 8
## Da quale livello si accende ogni gruppo dell'arredo.
## Fin dove si sente entrare un cliente speciale, in metri.
const GUEST_HEARD_FROM := 25.0
const DECOR_FROM := {"NeonSign": 2, "Luxury": 4, "Boutique": 5}
## I nomi buffi del tuo commesso: uno per partita, dal seed.
const CLERK_NAMES: Array[String] = ["Gino Bustina", "Rita Rara", "Ugo Olografico",
		"Tina Doppione", "Carlo Cartone", "Pina Promo", "Dario Mazzetto", "Lea Leggendaria"]
## Dove passa il corridoio in mezzo al locale, e la riga lungo cui si va al bancone.
const AISLE_X := 0.0

var run: Run
var level := -1
var displays: Array[Node3D] = []
## Le teche sotto il telo, finché non compri "Apri il bancone".
var covered: Array[Node3D] = []
var sealed_shelf: Node3D
var decor: Node3D
var clerk: CharacterModel
var clerk_name := ""
var panel: DisplayPanel

var _building: Node3D
var _shown := []
## Il retrobottega per cui sono scritti i cartellini delle teche coperte.
var _tags_for := 0
var _customers: Node3D
var _dice := RandomNumberGenerator.new()
var _sound: AudioStreamPlayer3D
var _player: Player
## Il tasto che ha chiuso il pannello è ancora giù: finché non lo si lascia non fa altro.
var _wait_release := false
## Per quanto il commesso batte ancora lo scontrino.
var _working := 0.0
## Quale persona è il prossimo cliente (`CustomerModel.PEOPLE`).
var _next_person := 0


func setup(p_run: Run, building: Node3D) -> void:
	run = p_run
	_building = building
	_dice.seed = hash([run.game_seed, "customers"])
	_next_person = posmod(hash([run.game_seed, "people"]), CustomerModel.PEOPLE.size())
	clerk_name = CLERK_NAMES[posmod(hash([run.game_seed, "clerk"]), CLERK_NAMES.size())]
	_customers = Node3D.new()
	_customers.name = "Customers"
	add_child(_customers)
	_sound = Audio.speaker(self, "Sound", &"guest_rich")
	_sound.position = _marker("DoorInside").position + Vector3(0, 1.6, 0)
	decor = DECOR_SCENE.instantiate()
	decor.name = "Decor"
	decor.transform = _marker("DecorSpot").transform
	add_child(decor)
	var layer := CanvasLayer.new()
	layer.name = "PanelLayer"
	layer.layer = 6
	add_child(layer)
	panel = DisplayPanel.new()
	panel.name = "Panel"
	layer.add_child(panel)
	panel.closed.connect(_on_closed)
	_sync()


func _process(delta: float) -> void:
	if run == null:
		return
	_sync()
	if _working > 0.0:
		_working -= delta
		if _working <= 0.0 and clerk != null:
			clerk.set_motion(CharacterModel.Motion.IDLE)


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and run != null:
		_write_tags()


## Quanti clienti sono dentro adesso.
func customer_count() -> int:
	return _customers.get_child_count()


## I clienti dentro adesso.
func customers() -> Array[ShopCustomer]:
	var out: Array[ShopCustomer] = []
	for child in _customers.get_children():
		out.append(child as ShopCustomer)
	return out


## Il locale si svuota di colpo: arrivano gli incappucciati (§5.4) e la camera stacca.
func send_customers_away() -> void:
	for customer in customers():
		_customers.remove_child(customer)
		customer.queue_free()


## Se il pannello degli espositori è aperto.
func is_open() -> bool:
	return panel.visible


## Apre il pannello per `player`, che resta fermo finché non lo chiude.
func open_for(player: Player) -> void:
	if is_open() or not _can_fill():
		return
	_player = player
	player.lock()
	panel.open(run)


## Quante carte mostra l'espositore `index`.
func cards_shown(index: int) -> int:
	return ((displays[index].get_node("Cards") as MultiMeshInstance3D).multimesh
			.visible_instance_count)


## Quante bustine e quanti box ci sono sullo Scaffale sigillati.
func sealed_shown() -> Vector2i:
	if sealed_shelf == null:
		return Vector2i.ZERO
	var goods := sealed_shelf.get_node("Goods")
	var out := Vector2i.ZERO
	for child in goods.get_children():
		if child.name.begins_with("Box"):
			out.y += 1
		else:
			out.x += 1
	return out


func _sync() -> void:
	var shop := run.your_shop
	if shop.level != level:
		_rebuild(shop.level)
	if run.backroom_level != _tags_for:
		_write_tags()
	var shown := [shop.cards.size(), shop.packs.size(), shop.boxes.size()]
	if shown != _shown:
		_shown = shown
		_show_cards()
		_show_sealed()
	if _wait_release and not Input.is_action_pressed("grab") and not Input.is_action_pressed("interact"):
		_wait_release = false
	for display in displays:
		var fill := display.get_node("Stand/Interactable") as Interactable
		var top := display.get_node("Stand/ShowTop") as Interactable
		fill.enabled = _can_fill() and not is_open() and not _wait_release
		top.enabled = fill.enabled and run.can_show_top_card()
		# Finché c'è una carta da esporre si legge E, e F sta nella sua nota.
		fill.show_prompt = not top.enabled
	for visit in shop.take_visits():
		_arrive(visit)


## Il negozio è passato al livello `p_level`: gli espositori, lo scaffale, il commesso e
## l'arredo che ci vanno.
func _rebuild(p_level: int) -> void:
	level = p_level
	for display in displays:
		display.queue_free()
	displays.clear()
	for i in YourShopSales.displays_at(level):
		var display: Node3D = DISPLAY_SCENE.instantiate()
		display.name = "Display%d" % i
		display.transform = _marker("DisplaySpot%d" % i).transform
		add_child(display)
		var cards := display.get_node("Cards") as MultiMeshInstance3D
		# Ognuno coi suoi posti: la scena ne ha zero, il codice ne fa 20.
		cards.multimesh = cards.multimesh.duplicate()
		cards.multimesh.instance_count = YourShopSales.DISPLAY_SLOTS
		cards.multimesh.visible_instance_count = 0
		var use := Interactable.new()
		use.name = "Interactable"
		use.prompt_key = "FILL_DISPLAYS"
		use.input_action = "grab"
		use.interacted.connect(_on_used)
		display.get_node("Stand").add_child(use)
		var top := Interactable.new()
		top.name = "ShowTop"
		top.prompt_key = "SHOW_TOP_CARD"
		top.prompt_note = func() -> String: return tr("FILL_DISPLAYS_NOTE") % use.key_label()
		top.interacted.connect(_on_show_top)
		display.get_node("Stand").add_child(top)
		displays.append(display)
	for cover in covered:
		cover.queue_free()
	covered.clear()
	if level == 0:
		for i in YourShopSales.displays_at(1):
			var cover: Node3D = COVERED_SCENE.instantiate()
			cover.name = "Covered%d" % i
			cover.transform = _marker("DisplaySpot%d" % i).transform
			add_child(cover)
			covered.append(cover)
		_write_tags()
	var wants_shelf := level >= YourShopSales.SEALED_FROM
	if wants_shelf and sealed_shelf == null:
		sealed_shelf = SEALED_SCENE.instantiate()
		sealed_shelf.name = "SealedShelf"
		sealed_shelf.transform = _marker("SealedSpot").transform
		add_child(sealed_shelf)
		var goods := Node3D.new()
		goods.name = "Goods"
		sealed_shelf.add_child(goods)
	elif not wants_shelf and sealed_shelf != null:
		sealed_shelf.queue_free()
		sealed_shelf = null
	if level > 0 and clerk == null:
		_build_clerk()
	elif level == 0 and clerk != null:
		clerk.queue_free()
		get_node("NamePlate").queue_free()
		clerk = null
	for group: String in DECOR_FROM:
		(decor.get_node(group) as Node3D).visible = level >= int(DECOR_FROM[group])
	_shown = []


## I cartellini delle teche coperte: come si sbloccano e, finché manca, quale retrobottega serve.
func _write_tags() -> void:
	_tags_for = run.backroom_level
	var upgrade := Upgrades.find(Upgrades.YOUR_SHOP_ID)
	var words := tr("DISPLAY_COVERED") % tr(upgrade.gives_keys[0])
	if upgrade.first_backroom() > run.backroom_level:
		words += "\n" + tr("TABLET_SECTION_NEXT") % upgrade.first_backroom()
	for cover in covered:
		(cover.get_node("Words") as FittedSign).show_text(words)


func _build_clerk() -> void:
	clerk = CLERK_SCENE.instantiate()
	clerk.name = "Clerk"
	clerk.transform = _marker("ClerkSpot").transform
	add_child(clerk)
	var tones := CharacterModel.SKIN_TONES
	clerk.set_skin(tones[posmod(hash([run.game_seed, "clerk skin"]), tones.size())])
	clerk.set_motion(CharacterModel.Motion.IDLE)
	var plate: Node3D = NAME_PLATE_SCENE.instantiate()
	plate.name = "NamePlate"
	plate.transform = _marker("NamePlateSpot").transform
	add_child(plate)
	(plate.get_node("Words") as Label3D).text = clerk_name


## Le carte negli espositori: la carta `i` sta nell'espositore `i / 20`, al posto `i % 20`.
func _show_cards() -> void:
	var cards := run.your_shop.cards
	for d in displays.size():
		var case := displays[d]
		var multimesh := (case.get_node("Cards") as MultiMeshInstance3D).multimesh
		var count := clampi(cards.size() - d * YourShopSales.DISPLAY_SLOTS, 0,
				YourShopSales.DISPLAY_SLOTS)
		for spot in count:
			var card := cards[d * YourShopSales.DISPLAY_SLOTS + spot]
			multimesh.set_instance_transform(spot,
					(case.get_node("CardSpot%d" % spot) as Node3D).transform)
			multimesh.set_instance_color(spot, CardFace.rarity_tint(card.rarity()))
		multimesh.visible_instance_count = count


## Box e bustine sullo Scaffale sigillati: prima i box, ognuno su un ripiano intero, poi le
## bustine nei posti che restano.
func _show_sealed() -> void:
	if sealed_shelf == null:
		return
	var goods := sealed_shelf.get_node("Goods")
	for child in goods.get_children():
		goods.remove_child(child)
		child.queue_free()
	var shop := run.your_shop
	for b in shop.boxes.size():
		_place(goods, BOX_SCENE, "Box%d" % b, "BoxSpot%d" % b, shop.boxes[b].card_set)
	var first := shop.boxes.size() * YourShopSales.BOX_SLOTS
	for p in shop.packs.size():
		_place(goods, PACK_SCENE, "Pack%d" % p, "PackSpot%d" % (first + p), shop.packs[p].card_set)


func _place(goods: Node, scene: PackedScene, node_name: String, spot: String,
		card_set: CardSetData) -> void:
	var body: StaticBody3D = scene.instantiate()
	body.name = node_name
	body.collision_layer = 0
	body.transform = (sealed_shelf.get_node(spot) as Node3D).transform
	goods.add_child(body)
	(body.get_node("Mesh") as MeshInstance3D).material_override = CardArt.pack_material(card_set)


## Entra il cliente della visita `visit`, se c'è posto.
func _arrive(visit: YourShopSales.Visit) -> void:
	if customer_count() >= MAX_CUSTOMERS:
		return
	var outside := _marker("DoorOutside").position
	var inside := _marker("DoorInside").position
	var counter := _marker("CounterFront")
	var browse: Node3D
	if visit.display >= 0 and visit.display < displays.size():
		browse = displays[visit.display].get_node("BrowseSpot")
	elif sealed_shelf != null:
		browse = sealed_shelf.get_node("BrowseSpot")
	else:
		return
	var at := browse.global_transform
	var spot := to_local(at.origin)
	var path: Array[Vector3] = [outside, inside]
	var browse_at := 0
	if browse.get_parent() == sealed_shelf:
		path.append(spot)
		browse_at = path.size() - 1
	else:
		# Lungo il corridoio in mezzo fino alla riga dell'espositore, poi di lato: le righe degli
		# espositori stanno tra un'isola e l'altra.
		path.append(Vector3(AISLE_X, 0, spot.z))
		path.append(spot)
		browse_at = path.size() - 1
		path.append(Vector3(AISLE_X, 0, spot.z))
		path.append(Vector3(AISLE_X, 0, counter.position.z))
	path.append(counter.position)
	var pay_at := path.size() - 1
	path.append(inside)
	path.append(outside)
	var facing := (global_basis.inverse() * at.basis).get_euler().y
	var customer := ShopCustomer.new()
	customer.name = "Customer%d" % _dice.randi()
	_customers.add_child(customer)
	customer.setup(visit.kind, path, browse_at, facing, pay_at, counter.rotation.y, _dice)
	# Una persona dopo l'altra: con al massimo `MAX_CUSTOMERS` dentro non ce ne sono due uguali.
	customer.look_like(_next_person)
	_next_person += 1
	customer.paying.connect(_on_paying)
	customer.left.connect(customer.queue_free)
	match visit.kind:
		YourShopSales.Kind.RICH:
			_play(&"guest_rich")
			EventBus.sound_heard.emit("CAPTION_RICH", _sound, GUEST_HEARD_FROM)
		YourShopSales.Kind.INFLUENCER:
			_play(&"guest_influencer")
			EventBus.sound_heard.emit("CAPTION_INFLUENCER", _sound, GUEST_HEARD_FROM)


func _play(sound: StringName) -> void:
	Audio.load_sound(_sound, sound)
	Audio.play(_sound)


func _on_paying() -> void:
	if clerk != null:
		clerk.set_motion(CharacterModel.Motion.WORK)
		_working = ShopCustomer.PAY_SECONDS


## Se gli espositori si possono riempire adesso: mentre si costruisce no (§6.1).
func _can_fill() -> bool:
	return run.can_fill_displays() and not run.building


func _on_used(by: Node) -> void:
	if by is Player:
		open_for(by as Player)


## E su un espositore: la carta in cima al mazzetto va in mostra.
func _on_show_top(_by: Node) -> void:
	if run.show_top_card():
		_sync()


func _on_closed() -> void:
	_wait_release = true
	if _player != null:
		_player.unlock()
		_player = null


func _marker(marker_name: String) -> Marker3D:
	return _building.get_node(marker_name) as Marker3D
