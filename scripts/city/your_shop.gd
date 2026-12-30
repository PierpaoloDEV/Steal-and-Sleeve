class_name YourShop
extends Node3D
## Il tuo negozio (SPEC §3.1): il locale sulla strada e il retrobottega dietro. L'origine è a
## terra al centro della porta, sul lato strada, e il fronte guarda +Z: il negozio si allunga
## verso -Z. Qui ci sono le cose che si usano e quello che dice se sei a casa.
## - Lo **Scivolo** (§3.4), appena dentro la porta: "[E] Svuota tasche" manda le bustine
##   nel Deposito del retrobottega. Si usa sempre, di giorno e di sera.
## - Il **banco da lavoro** (§6.2, `Workbench`), nel retrobottega: ci si siede ad
##   aprire le bustine del Deposito, e dal suo vassoio si prende il mazzetto.
## - La **Bacheca** (§2.2, `PinBoard`), appesa al muro di mezzo sopra il banco: ci sta il
##   Foglietto quando non è in mano.
## - Il **leggio con l'Album** (§7.4, `AlbumLectern`), a muro accanto al banco: di sera si apre
##   il librone e ci si mettono le carte del mazzetto.
## - Il **tablet appeso** (§9.0, `WallTablet`), tra la Bacheca e il leggio: di giorno lo si legge da lì,
##   la sera il gancio è vuoto.
## - Il **garage** (§5.2, `Garage`), la piazzola sulla stradina oltre il varco nel muro di fondo:
##   restando dentro, di giorno e di sera, si carica il pickup e lo si manda a vendere, dopo una conferma
##   (`depart_requested`).
## - Il **retrobottega** (§6.1) è la stanza del suo livello (`Backroom`), attaccata dietro il muro
##   di mezzo. Quando lo espandi i muri si spostano fin dove arriva quella nuova, col garage
##   attaccato al muro di fondo; banco e leggio stanno contro il muro di mezzo e restano dove sono.
## - Il **locale che vende** (§5.4, `YourShopFloor`): gli espositori del livello del negozio, lo
##   Scaffale sigillati, il tuo commesso al bancone e i clienti che entrano a comprare.
## - L'**asta illegale** (§5.4, `AuctionStage`): certe sere, appena comincia, tre incappucciati
##   si contendono al bancone la carta più cara rimasta in mostra.
## - La **Mensola dei trofei** (§2.1, `TrophyShelf`), sul muro di mezzo dietro il bancone: modellini
##   e Rogiti incorniciati degli obiettivi finali.
## - La **Lavagnetta dei traguardi** (§2.4, `AchievementsBoard`), lì accanto.
## - Il **Cartello** sulla vetrina (§2): dice APERTO di giorno e CHIUSO dalla chiusura in poi.
##   Di sera lo si gira su APERTO, dopo una conferma che chiede la città (`open_requested`).
## Di giorno nel tuo negozio si può usare solo lo Scivolo; tutto il resto è della sera e
## arriverà coi suoi ticket, acceso solo quando `Run.is_evening()`.
## L'aspetto sta nelle scene visive (§12.6): l'edificio coi suoi segnaposto (dove vanno
## Scivolo e Cartello, dove ti ritrovi la sera, gli angoli dello spazio dentro i muri), lo
## Scivolo e il Cartello.
## La scena non tocca i dati: chiede le azioni al Run e si rimette in pari leggendolo.

## Il giocatore ha girato il Cartello: la città chiede conferma prima di aprire.
signal open_requested
## Il giocatore vuole far partire il veicolo: la città chiede conferma col riepilogo.
signal depart_requested(index: int)
## Il retrobottega è di un altro livello: la città gli fa posto (`backroom_reach`).
signal backroom_changed

const BUILDING_SCENE := preload("res://scenes/home/visual/your_shop_building.tscn")
const CHUTE_SCENE := preload("res://scenes/home/visual/chute.tscn")
const SIGN_SCENE := preload("res://scenes/home/visual/sign.tscn")
const OPEN_GREEN := Color(0.15, 0.5, 0.2)
## Quanto ci mettono i muri del retrobottega a spostarsi dopo un'espansione (§6.1).
const GROW_SECONDS := 1.6
## Le palazzine attorno alla piazzola del veicolo: quanto vanno indietro dal varco quelle ai lati, e
## quanto è lungo il tratto di quelle di fronte.
const YARD_SIDES := 6.5
const YARD_FRONT := 25.0
## Dove sta la Bacheca rispetto al banco: in alto, appena davanti al muro di mezzo.
const PIN_BOARD_SPOT := Vector3(0, 1.55, -0.47)

var run: Run
var chute: StaticBody3D
var open_sign: StaticBody3D
var workbench: Workbench
var lectern: AlbumLectern
var pin_board: PinBoard
## Il tablet sul gancio (§9.0).
var wall_tablet: WallTablet
var garage: Garage
## La stanza del retrobottega che si vede adesso, e il suo livello.
var backroom: Node3D
var backroom_level := 0
## Il costruttore del retrobottega (§6.1, `BackroomBuilder`), nello spazio della stanza.
var builder: BackroomBuilder
## Il locale quando vende (§5.4, `YourShopFloor`): espositori, commesso e clienti.
var floor_shop: YourShopFloor
## La scena dell'asta illegale (§5.4).
var auction_stage: AuctionStage
## La Mensola dei trofei (§2.1).
var trophy_shelf: TrophyShelf
## La Lavagnetta dei traguardi (§2.4).
var achievements_board: AchievementsBoard

var _building: Node3D
## Gli angoli opposti dello spazio dentro i muri, nello spazio di questo nodo.
var _inside_min := Vector3.ZERO
var _inside_max := Vector3.ZERO
var _sign_words: Array[FittedSign] = []
## I muri che si stanno spostando dopo un'espansione.
var _growing: Tween


## Alza l'edificio e ci mette Scivolo, Cartello e banco da lavoro.
func setup(p_run: Run) -> void:
	run = p_run
	_building = BUILDING_SCENE.instantiate()
	_building.name = "Building"
	add_child(_building)
	var a := _marker("InteriorMin").position
	var b := _marker("InteriorMax").position
	_inside_min = a.min(b)
	_inside_max = a.max(b)
	_build_chute()
	_build_sign()
	_build_workbench()
	_build_pin_board()
	_build_lectern()
	_build_wall_tablet()
	_build_backroom()
	_build_garage()
	_build_builder()
	_build_floor()
	_build_auction_stage()
	_build_trophy_shelf()
	_build_achievements_board()
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()
		if run.backroom_level != backroom_level:
			_grow_backroom()


## Se `point` (nel mondo) è dentro il tuo negozio: locale o retrobottega.
func contains(point: Vector3) -> bool:
	var local := to_local(point)
	return _inside(local, _inside_min, _inside_max) \
			or _inside_markers(local, backroom.get_node("InteriorMin"), backroom.get_node("InteriorMax"))


## Se i muri del retrobottega si stanno ancora spostando dopo un'espansione.
func is_growing() -> bool:
	return _growing != null and _growing.is_running()


## Quanto è grande adesso lo spazio del retrobottega dentro i muri (larghezza × profondità, in
## metri): quello della stanza mostrata, a muri fermi.
func backroom_size() -> Vector2:
	var a := to_local((backroom.get_node("InteriorMin") as Node3D).global_position)
	var b := to_local((backroom.get_node("InteriorMax") as Node3D).global_position)
	return Vector2(absf(b.x - a.x), absf(b.z - a.z))


## Fin dove arrivano, a muri fermi, il retrobottega e la stradina dietro, nello spazio di questo nodo: `x`
## il fianco destro della stanza, `y` quanto è lontano dalla strada la fine della stradina.
func backroom_reach() -> Vector2:
	var size := Backroom.size(run.backroom_level)
	var start := _marker("BackroomSpot").position
	var garage_depth := -(_garage_marker("GarageMin").position.z)
	return Vector2(start.x + Backroom.center_x(run.backroom_level) + size.x / 2.0,
			-start.z + size.y + garage_depth)


func _inside_markers(local: Vector3, a: Node3D, b: Node3D) -> bool:
	var pa := to_local(a.global_position)
	var pb := to_local(b.global_position)
	return _inside(local, pa.min(pb), pa.max(pb))


func _garage_marker(marker_name: String) -> Node3D:
	return backroom.get_node("BackWall/Garage/" + marker_name) as Node3D


static func _inside(local: Vector3, low: Vector3, high: Vector3) -> bool:
	return local.x > low.x and local.x < high.x and local.z > low.z and local.z < high.z


## Dove ti ritrovi quando a fine giornata torni a casa (nel mondo): `HomeSpot`.
func home_spot() -> Vector3:
	return _marker("HomeSpot").global_position


## Quello che dice il Cartello adesso, come chiave di traduzione.
func sign_key() -> String:
	return "SIGN_OPEN" if run.shops_open() else "SHOP_CLOSED"


func _sync() -> void:
	(chute.get_node("Interactable") as Interactable).enabled = run.can_empty_pockets()
	(chute.get_node("Interactable") as Interactable).prompt_key = "EMPTY_POCKETS" \
			if run.boxes.is_empty() or not run.pockets.is_empty() or not run.pocket_cards.is_empty() else "DROP_BOX"
	(open_sign.get_node("Interactable") as Interactable).enabled = run.is_evening()
	var key := sign_key()
	for words in _sign_words:
		if words.text != key:
			words.show_text(key)
			words.modulate = OPEN_GREEN if run.shops_open() else Cartoleria.STAMP_RED


func _on_chute_used(_by: Node) -> void:
	var count := run.empty_pockets()
	if count > 0:
		EventBus.pockets_emptied.emit(count)
	_sync()


func _on_sign_used(_by: Node) -> void:
	if run.is_evening():
		open_requested.emit()


func _build_chute() -> void:
	chute = CHUTE_SCENE.instantiate()
	chute.name = "Chute"
	chute.transform = _marker("ChuteSpot").transform
	add_child(chute)
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "EMPTY_POCKETS"
	use.interacted.connect(_on_chute_used)
	chute.add_child(use)


func _build_sign() -> void:
	open_sign = SIGN_SCENE.instantiate()
	open_sign.name = "Sign"
	open_sign.transform = _marker("SignSpot").transform
	add_child(open_sign)
	# La faccia verso il locale e, sull'altro lato della vetrina, quella verso la strada.
	for words_name in ["Inside", "Outside"]:
		_sign_words.append(open_sign.get_node(words_name) as FittedSign)
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "FLIP_SIGN"
	use.interacted.connect(_on_sign_used)
	open_sign.add_child(use)


func _build_workbench() -> void:
	workbench = Workbench.new()
	workbench.name = "Workbench"
	workbench.transform = _marker("WorkbenchSpot").transform
	add_child(workbench)
	workbench.setup(run)


## La Bacheca sopra il banco, contro il muro di mezzo dietro di lui (il banco guarda +Z).
func _build_pin_board() -> void:
	pin_board = PinBoard.new()
	pin_board.name = "PinBoard"
	pin_board.transform = _marker("WorkbenchSpot").transform \
			* Transform3D(Basis.IDENTITY, PIN_BOARD_SPOT)
	add_child(pin_board)
	pin_board.hold = func() -> bool: return workbench != null and workbench.state == Workbench.State.OPENING
	pin_board.setup(run)


func _build_lectern() -> void:
	lectern = AlbumLectern.new()
	lectern.name = "Lectern"
	lectern.transform = _marker("LecternSpot").transform
	add_child(lectern)
	lectern.setup(run)


func _build_wall_tablet() -> void:
	wall_tablet = WallTablet.new()
	wall_tablet.name = "WallTablet"
	wall_tablet.transform = _marker("TabletSpot").transform
	add_child(wall_tablet)
	wall_tablet.setup(run)


## Il garage col veicolo, al `GarageSpot` della stanza del retrobottega: segue il muro di fondo.
func _build_garage() -> void:
	garage = Garage.new()
	garage.name = "Garage"
	_garage_marker("GarageSpot").add_child(garage)
	garage.setup(run)
	garage.depart_requested.connect(depart_requested.emit)
	garage.hands_busy = func() -> bool: return builder != null and (builder.is_holding() or builder.building)


## Il locale che vende: espositori, Scaffale sigillati, commesso, clienti e arredo dei livelli.
func _build_floor() -> void:
	floor_shop = YourShopFloor.new()
	floor_shop.name = "Floor"
	add_child(floor_shop)
	floor_shop.setup(run, _building)


func _build_auction_stage() -> void:
	auction_stage = AuctionStage.new()
	auction_stage.name = "AuctionStage"
	add_child(auction_stage)
	auction_stage.setup(_building)


## Dove sta la statuetta della Statua, finché ci sta (§9.8).
func statue_spot() -> Marker3D:
	return _marker("StatueSpot")


func _build_trophy_shelf() -> void:
	trophy_shelf = TrophyShelf.new()
	trophy_shelf.name = "TrophyShelf"
	trophy_shelf.transform = _marker("TrophySpot").transform
	add_child(trophy_shelf)
	trophy_shelf.setup(run)


func _build_achievements_board() -> void:
	achievements_board = AchievementsBoard.new()
	achievements_board.name = "AchievementsBoard"
	achievements_board.transform = _marker("AchievementsSpot").transform
	add_child(achievements_board)
	achievements_board.setup(run)


## Recita l'asta illegale di stasera; alla fine `auction_stage` dice `finished`.
func play_auction() -> void:
	floor_shop.send_customers_away()
	auction_stage.play(run.auction)


## Il costruttore del retrobottega: sta dove sta la stanza (`BackroomSpot`), così le celle
## restano ferme quando la stanza si allarga. Ogni pezzo piazzato o smontato si salva.
func _build_builder() -> void:
	builder = BackroomBuilder.new()
	builder.name = "Builder"
	builder.transform = _marker("BackroomSpot").transform
	add_child(builder)
	builder.setup(run)
	builder.changed.connect(SaveSystem.save_now)


## La stanza del retrobottega del livello che hai, dietro il muro di mezzo (`BackroomSpot`).
func _build_backroom() -> void:
	backroom_level = run.backroom_level
	backroom = Backroom.build(run.backroom_level)
	backroom.name = "Backroom"
	backroom.transform = _marker("BackroomSpot").transform
	add_child(backroom)
	_dress_yard()


## Le palazzine attorno alla piazzola del veicolo, coi colori della città: due ai lati, che coprono
## dove finisce la stradina, e una fila di fronte.
func _dress_yard() -> void:
	var yard := backroom.get_node("BackWall/Garage")
	var low := _garage_marker("GarageMin").position
	var high := _garage_marker("GarageMax").position
	var theme := CityTheme.of_city(run.city)
	var rows := {
		"HousesLeft": [Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(low.x, 0, high.z)), 0.0, YARD_SIDES],
		"HousesRight": [Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(high.x, 0, high.z)), -YARD_SIDES, 0.0],
		"HousesFront": [Transform3D(Basis.IDENTITY, Vector3(0, 0, low.z)), -YARD_FRONT / 2.0, YARD_FRONT / 2.0],
	}
	for row: String in rows:
		var houses := Palazzine.new(theme, row.hash())
		houses.name = row
		houses.balconies = false
		houses.row(rows[row][1], rows[row][2])
		houses.finish()
		houses.transform = rows[row][0]
		yard.add_child(houses)


## L'espansione (§6.1): arriva la stanza nuova, coi muri messi dove stavano quelli vecchi, e i
## muri scivolano fin dove devono stare. Il garage, attaccato al muro di fondo, viene con lui.
func _grow_backroom() -> void:
	if _growing != null:
		_growing.kill()
	var old := backroom
	var starts := {}
	for wall in Backroom.MOVING_WALLS:
		starts[wall] = (old.get_node(wall) as Node3D).position
	_build_backroom()
	garage.reparent(_garage_marker("GarageSpot"), false)
	garage.transform = Transform3D.IDENTITY
	remove_child(old)
	old.queue_free()
	backroom_changed.emit()
	_growing = create_tween().set_parallel()
	var targets := {}
	for wall in Backroom.MOVING_WALLS:
		var node := backroom.get_node(wall) as Node3D
		var target := node.position
		targets[wall] = target
		node.position = starts[wall]
		_growing.tween_property(node, "position", target, GROW_SECONDS) \
				.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	for stub: String in Backroom.FRONT_STUBS:
		var node := backroom.get_node_or_null(stub) as Node3D
		if node == null:
			continue
		var side: String = Backroom.FRONT_STUBS[stub]
		var target := node.position
		# Il pezzo davanti parte da dove stava il suo muro e scorre con lui.
		node.position.x += (starts[side] as Vector3).x - (targets[side] as Vector3).x
		_growing.tween_property(node, "position", target, GROW_SECONDS) \
				.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


## Un segnaposto dell'edificio, nello spazio di questo nodo (l'edificio sta nell'origine).
func _marker(marker_name: String) -> Marker3D:
	return _building.get_node(marker_name) as Marker3D
