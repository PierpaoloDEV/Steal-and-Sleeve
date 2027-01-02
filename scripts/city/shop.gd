class_name Shop
extends Node3D
## Un negozio della città costruito dai dati (SPEC §3.7, §12.4): pavimento, muri con la porta
## e gli scaffali con le bustine vengono da `ShopData`, niente è piazzato a mano.
## L'origine è al centro del pavimento e la facciata con la porta guarda +Z.
## Ci mette anche i commessi (§4.4), gli specchi antitaccheggio (§4.1) e la griglia su cui i
## commessi trovano la strada tra scaffali e bancone.
## La scena non tocca i dati: chiede al Run il furto (mirando una bustina e tenendo premuto il
## tasto d'interazione), l'acquisto (afferrandola con F e pagandola al bancone) e rimette
## gli scaffali come dice la scorta nel Run. Quando un commesso ti coglie in flagrante chiede
## al Run il richiamo e rimanda la bustina sullo scaffale; al terzo richiamo parte la cacciata
## (`Ejection`) e la porta resta chiusa per te finché il Run dice che sei cacciato, e a
## negozi chiusi (§3.2): chi è dentro esce, poi la porta si chiude col cartello e la luce si spegne.
## Dal livello 2 gli ultimi scaffali sono le **Vecchie edizioni** (§7.1): una targa in cima al
## primo e le confezioni del set vecchio di oggi, che cambiano ogni mattina.
## I box chiusi a chiave, la chiave nascosta e il Grimaldello (§3.6) stanno in `ShopBoxes`.
## Dal livello 3 girano i **controllori** e dal 4 ci sono le **telecamere** (§4.4): un commesso
## sospettoso avvisa il controllore più vicino, una telecamera che ti riprende mentre rubi fa partire
## l'allarme e il commesso più vicino ti corre incontro. Il **Megastore** ha due piani: metà scaffali
## per piano, una griglia dei percorsi per piano e le scale in mezzo (`ShopData.stairs`).
## Dove gli scaffali lasciano posto ci sono i **tavoli** con chi si sfida a carte (§3.7, `GameTable`).
## Cinque negozi per città hanno una **stanza segreta** dietro uno scaffale (§3.10, `SecretRoom`).
## L'aspetto sta nelle scene visive (§12.6): dentro e facciata indicate da `ShopData`, bancone,
## scaffale, bustina, specchio e targa delle Vecchie edizioni. Porta, posti delle bustine e del commesso si trovano coi loro
## `Marker3D`; qui restano solo le misure che servono alle regole (ingombri e disposizione). I mobili
## prendono i materiali del livello da `ShopLook`.

## Il gruppo dei negozi: l'Aspiratore e la mira della granata ci trovano quello in cui sei.
const GROUP := &"shops"
const PACK_SCENE := preload("res://scenes/city/visual/pack.tscn")
const COUNTER_SCENE := preload("res://scenes/city/visual/counter.tscn")
const MIRROR_SCENE := preload("res://scenes/city/anti_theft_mirror.tscn")
const OLD_EDITIONS_SCENE := preload("res://scenes/city/visual/old_editions_sign.tscn")
## Lo spessore dei muri: la facciata sta a filo del lotto (`City.lot_transform`).
const WALL_THICKNESS := 0.2
## Dalla porta in là lungo i muri laterali non si mettono scaffali: resta l'ingresso.
const ENTRANCE_DEPTH := 1.78
## Distanza tra i centri di due scaffali affiancati (larghi 1,2 m).
const SHELF_STEP := 1.4
const SHELF_DEPTH := 0.4
## Le isole a due facce: distanza tra le file e corridoio libero lungo i muri laterali.
const ISLAND_ROW_STEP := 2.4
const ISLAND_SIDE_AISLE := 1.6
## Le file lunghe hanno in mezzo un corridoio largo così, da tanti scaffali in su.
const ISLAND_CENTER_AISLE := 1.6
const ISLAND_SPLIT_FROM := 6
## Quanto resta libero attorno alle scale.
const STAIRS_GAP := 1.3
## Dal pavimento di un piano a quello sopra, e quanto sotto si è già "al piano di sopra".
const FLOOR_HEIGHT := 3.4
const FLOOR_MARGIN := 0.6
## Dove si arriva e si parte ai due capi delle scale.
const STAIRS_LANDING := 0.6

## Strato fisico delle bustine: il raggio del giocatore le vede, il suo corpo ci passa.
const PACK_LAYER := 2
## Lo strato di disegno degli arredi (lo strato 2, "arredi dei negozi"): il sole della città
## non li usa per le ombre (`shadow_caster_mask` in city.tscn).
const FURNITURE_LAYERS := 1 << 1
## La barra di furto di base (§3.5 B); "Mani veloci" la accorcia (`Perks.steal_seconds`).
static var STEAL_SECONDS := Balance.shared().steal_seconds
## Quanto è grande una bustina (l'ingombro di `pack.tscn`, controllato da un test).
const PACK_SIZE := Vector3(0.15, 0.22, 0.025)
## Il bancone sta nell'ingresso, a sinistra entrando, lontano dalla porta e dagli scaffali:
## lungo la facciata, col lato del commesso verso la vetrina e quello dei clienti verso il fondo.
## Il suo ingombro (quello di `counter.tscn`) tiene libera la strada dei commessi.
const COUNTER_SIZE := Vector3(2.0, 1.0, 0.6)
const COUNTER_WALL_GAP := 0.2
## Dietro ci sta il commesso, girato da che parte vuole senza entrare nel muro né nel bancone.
const COUNTER_FRONT_GAP := 1.04
## Con le vetrinette dietro al bancone (dal livello 5) il bancone sta più avanti, e l'ingresso
## senza scaffali è più profondo di altrettanto.
const COUNTER_BOXES_GAP := 2.2
## Più commessi allo stesso bancone stanno a questa distanza l'uno dall'altro.
const COUNTER_CLERK_SPACING := 0.8
## Il Girovago si ferma a sistemare a questa distanza dal fronte dello scaffale.
const PATROL_AISLE_GAP := 0.6
## La griglia dei percorsi: lato di una cella e spazio da lasciare attorno agli ostacoli.
const PATH_CELL := 0.25
const PATH_CLEARANCE := 0.3
## Gli specchi: uno sopra uno scaffale ogni tre, a quest'altezza, inclinati verso il basso.
const MIRROR_EVERY := 3
## Nei negozi grandi sono più radi: non più di tanti in tutto.
const MIRROR_MAX := 12
const MIRROR_HEIGHT := 2.45
const MIRROR_TILT := deg_to_rad(25.0)
## La bustina del flagrante vola dalla tua mano al commesso e poi sullo scaffale.
const FLY_TO_CLERK := 0.35
const FLY_TO_SHELF := 0.5
## Se ti vedono uscire si guarda da qui, un po' dentro la soglia: più in là lo stipite della porta
## coprirebbe chi è appena passato.
const THRESHOLD_INSIDE := 0.3
## La porta: un battente che si apre verso fuori, cardini sul lato destro.
const DOOR_OPEN := PI / 2.0
const DOOR_WIDTH := 1.2
## Quanto si tiene premuto al bancone per chiedere un box al commesso (§3.6).
const ASK_BOX_SECONDS := 0.8
## Coi Guanti calamita la bustina vola dallo scaffale a te (§9.1.4).
const FLY_TO_PLAYER := 0.3
## Le bustine aspirate (§3.8 A) volano dritte alla bocca: quanto ci mettono, più tanto a metro, e
## quanto ondeggiano, in metri.
const SUCK_SECONDS := 0.25
const SUCK_SECONDS_PER_METER := 0.07
const SUCK_WOBBLE := 0.04
## Dove si guarda se una bustina è libera: un po' davanti a lei, fuori dallo scaffale.
const SUCK_CLEAR := 0.1
## Dove stanno la scorta e i cambi degli scaffali in `_run_state`.
const STOCK_STATE := 1
const SHELF_CHANGES_STATE := 2

## Al bancone, a mani vuote e con Tutto lo scaffale, hai chiesto la sua schermata (§3.5).
signal whole_shelf_asked(shop: int)

var run: Run
var index := -1
var data: ShopData
var clerks: Array[Clerk] = []
var guards: Array[Guard] = []
var cameras: Array[SecurityCamera] = []
## Il commesso che ti corre incontro per l'allarme; null se non c'è nessun allarme (§4.4).
var alarm_clerk: Clerk
## Le vetrinette coi box e la chiave (§3.6); vuote se il negozio non vende box.
var boxes: ShopBoxes
## La Granata risucchiatutto lanciata qui dentro, con la sirena e la saracinesca (§3.8 B).
var grenade: ShopGrenade
## I ladri della Banda che si vedono qui (§3.8 C).
var thieves: ShopThieves
## La radio, col brano del livello.
var radio: ShopRadio
## I tavoli con chi si sfida a carte (§3.7).
var tables: Array[GameTable] = []
## La stanza segreta (§3.10); null se questo negozio non ce l'ha.
var secret: SecretRoom

var _packs: Array[StaticBody3D] = []
var _counter: StaticBody3D
## I percorsi, un piano per griglia.
var _grids: Array[AStarGrid2D] = []
## La telecamera o la teca che ha fatto partire l'allarme in corso.
var _alarm_source: Node3D
## Il seed della mattina di cui i controllori fanno il giro.
var _guards_seed := 0
var _shelves: Array[Transform3D] = []
## Dopo un flagrante, per la durata della scena nessun altro commesso dà richiami (§4.4).
var _catch_left := 0.0
var _player_inside := false
## Se ai tavoli si gioca: solo nei negozi dove si ragiona (`set_clerks_active`).
var _tables_active := true
var _door: Node3D
var _closed_sign: Node3D
## La cacciata in corso, se ce n'è una.
var ejection: Ejection
## Quello che del Run si vedeva all'ultimo `_sync`: se cambia, si rimette in pari la scena.
var _shown_state := []
## Le scene visive del dentro e della facciata.
var _interior: Node3D
var _facade: Node3D
## Le bustine si disegnano tutte insieme, una `MultiMesh` per colore: 80 bustine sono 3
## oggetti da disegnare invece di 80. `_pack_slot[spot]` = (materiale, istanza).
var _pack_meshes: Array[MultiMesh] = []
## I materiali delle bustine sugli scaffali: la confezione del set nuovo (§7.2) e, dal livello
## 2, quella delle Vecchie edizioni di oggi.
var _pack_materials: Array[Material] = []
var _pack_mesh_nodes: Array[MultiMeshInstance3D] = []
## Il set delle Vecchie edizioni che si vede adesso: cambia ogni mattina.
var _shown_old_set: CardSetData
var _pack_slot: Array[Vector2i] = []
var _pack_at: Array[Transform3D] = []
## Le bustine che stanno volando via dallo scaffale (il flagrante): non si disegnano sul posto.
var _flying := {}
## Le letture del Radar sulle bustine di stamattina, per posto (§9.1.2), e per quale scorta e
## livello valgono.
var _radar_readings := {}
var _radar_for := []
## Quante bustine hai aspirato da ogni scaffale da quando l'Aspiratore è acceso.
var _swept := {}


## Costruisce il negozio numero `shop_index` del Run e lo tiene allineato alla sua scorta.
func setup(p_run: Run, shop_index: int) -> void:
	run = p_run
	index = shop_index
	data = run.shop_at(index).data
	var here := run.shop_at(index)
	_pack_materials = [CardArt.pack_material(here.card_set)]
	if data.old_edition_packs() > 0:
		_shown_old_set = here.old_set if here.old_set != null else here.card_set
		_pack_materials.append(CardArt.pack_material(_shown_old_set))
	_build()
	_build_pack_meshes()
	_mark_furniture()
	_build_disguise()
	add_to_group(GROUP)
	# F senza niente da afferrare: il giocatore posa quello che ha in mano.
	add_to_group(Player.PUT_DOWN_GROUP)
	add_to_group(GROUP)
	EventBus.coin_landed.connect(_on_coin_landed)
	_sync()


func _process(delta: float) -> void:
	_catch_left = maxf(0.0, _catch_left - delta)
	# Lo stato si legge dal Run: la scorta può cambiare anche senza passare da qui.
	if run != null and _run_state() != _shown_state:
		_sync()
	_track_player()
	radio.on = _player_inside


## Se `point` (nel mondo) è dentro il negozio, tra i suoi muri o nella sua stanza segreta.
func contains(point: Vector3) -> bool:
	var local := to_local(point)
	var half := data.size / 2.0
	return (absf(local.x) < half.x and absf(local.z) < half.y) or (secret != null and secret.holds(local))


## L'allarme (§4.4): il commesso deve raggiungerti; se esci prima, finisce lì.
func _physics_process(_delta: float) -> void:
	if alarm_clerk == null:
		return
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player == null or not contains(player.global_position):
		end_alarm(false)


## Quello che chi sorveglia vede come un furto: la barra che si riempie, l'Aspiratore acceso, o un box
## non pagato in mano (§3.6).
func sees_theft(player: Player) -> bool:
	return player.is_stealing() or not run.unpaid_boxes(index).is_empty()


## Se qualcuno ti sta beccando adesso: un commesso o un controllore ti ha visto, una telecamera ti
## riprende o suona l'allarme. L'Aspiratore si abbassa, così si sente (§3.8 A).
func is_onto_you() -> bool:
	return alarm_clerk != null or _catch_left > 0.0 \
			or staff().any(func(c: Clerk) -> bool: return c.brain.is_alarmed()) \
			or cameras.any(func(c: SecurityCamera) -> bool: return c.eye.is_warning())


## Aspira la prossima bustina (o il prossimo box) nel cono davanti a `player` (§3.8 A): la più
## vicina e al centro tra quelle libere. È tua appena si stacca, il volo è solo da vedere. False se
## non c'è niente da aspirare o non c'è posto.
func vacuum_next(player: Player) -> bool:
	if not run.can_use_vacuum(index) or run.pockets_full():
		return false
	var space := global_transform
	var eyes := player.eyes()
	var look := player.look_direction()
	var reach := Perks.vacuum_range(run)
	var narrow := cos(deg_to_rad(Vacuum.CONE_ANGLE / 2.0))
	# [quanto è lontana dal centro della bocca, dov'è libera, posto, se è un box]
	var found := []
	var consider := func(at: Transform3D, spot: int, is_box: bool) -> void:
		var to := at.origin - eyes
		var distance := to.length()
		var along := to.dot(look)
		if distance <= reach and along >= distance * narrow:
			found.append([2.0 * distance - along, at * Vector3(0, 0, SUCK_CLEAR), spot, is_box])
	for spot in run.shop_at(index).filled_spots():
		consider.call(space * _pack_at[spot], spot, false)
	if run.can_vacuum_boxes(index):
		for spot in data.boxes:
			if run.shop_at(index).has_box(spot):
				consider.call(boxes.box_center(spot), spot, true)
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for target: Array in found:
		if _is_clear(eyes, target[1], player):
			return _suck_box(target[2], player) if target[3] else _suck_pack(target[2], player)
	return false


## L'Aspiratore si è appena acceso: comincia una passata nuova.
func start_sweep() -> void:
	_swept.clear()


## Se tra `from` e `to` non c'è niente: scaffali, muri e persone fermano l'aria.
func _is_clear(from: Vector3, to: Vector3, player: Player) -> bool:
	var query := PhysicsRayQueryParameters3D.create(from, to, VisionCone.SIGHT_MASK, [player.get_rid()])
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


func _suck_pack(spot: int, player: Player) -> bool:
	if not run.vacuum_pack(index, spot):
		return false
	_fly_to_mouth(_packs[spot].get_node("Mesh") as MeshInstance3D, player)
	if run.pockets_full():
		_sync()
	else:
		# È cambiato solo questo posto: rimettere in pari tutto il negozio a ogni bustina, quindici
		# volte al secondo, si vedrebbe.
		_clear_spot(spot)
	EventBus.pack_stolen.emit(index, spot)
	@warning_ignore("integer_division")
	var shelf := spot / ShopData.PACKS_PER_SHELF
	_swept[shelf] = _swept.get(shelf, 0) + 1
	if _swept[shelf] == mini(ShopData.PACKS_PER_SHELF, _packs.size() - shelf * ShopData.PACKS_PER_SHELF):
		run.sweep_shelf()
	return true


func _suck_box(spot: int, player: Player) -> bool:
	if not run.vacuum_box(index, spot):
		return false
	_fly_to_mouth(boxes.box_body(spot).get_node("Mesh") as MeshInstance3D, player)
	_sync()
	EventBus.box_vacuumed.emit(index, spot)
	return true


## La bustina al posto `spot` non c'è più, e nient'altro è cambiato.
func _clear_spot(spot: int) -> void:
	var body := _packs[spot]
	body.visible = false
	body.collision_layer = 0
	(body.get_node("Interactable") as Interactable).enabled = false
	(body.get_node("Grab") as Interactable).enabled = false
	_show_pack(spot)
	# Si conta solo questa bustina: se intanto un ladro della Banda ne ha presa un'altra (§3.8 C), lo
	# stato resta diverso e il negozio si rimette in pari.
	_shown_state[STOCK_STATE] -= 1
	_shown_state[SHELF_CHANGES_STATE] += 1


## Una copia di `real` va dritta alla bocca dell'Aspiratore ondeggiando appena, senza ruotare.
func _fly_to_mouth(real: MeshInstance3D, player: Player) -> void:
	var from := real.global_transform
	var ghost := real.duplicate() as MeshInstance3D
	ghost.name = "SuckedPack"
	ghost.visible = true
	ghost.top_level = true
	add_child(ghost)
	ghost.global_transform = from
	var side := from.basis.x.normalized()
	var seconds := SUCK_SECONDS + SUCK_SECONDS_PER_METER * from.origin.distance_to(player.eyes())
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		if is_instance_valid(player):
			var sway := side * sin(t * TAU * 1.5) * SUCK_WOBBLE * (1.0 - t)
			ghost.global_transform = Transform3D(from.basis.scaled(Vector3.ONE * lerpf(1.0, 0.35, t * t)),
					from.origin.lerp(player.vacuum.mouth(), t) + sway), \
			0.0, 1.0, seconds).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_callback(ghost.queue_free)


## La telecamera o la teca (§3.10) `source` ti ha scoperto: suona (`ring`) e il commesso più vicino ti corre incontro.
## False se non parte: c'è già un allarme, ti hanno appena preso o nel negozio non c'è un commesso.
func start_alarm(source: Node3D) -> bool:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if alarm_clerk != null or grenade.siren_on() or _catch_left > 0.0 or ejection != null or player == null \
			or not contains(player.global_position):
		return false
	alarm_clerk = nearest_to(clerks, player.global_position) as Clerk
	if alarm_clerk == null:
		return false
	_alarm_source = source
	source.call("ring", true)
	alarm_clerk.start_chase()
	EventBus.alarm_started.emit(index)
	return true


## L'allarme è finito: ti hanno preso (`caught`) o sei uscito.
func end_alarm(caught: bool) -> void:
	if alarm_clerk == null:
		return
	alarm_clerk.stop_chase()
	alarm_clerk = null
	_alarm_source.call("ring", false)
	_alarm_source = null
	EventBus.alarm_ended.emit(index, caught)


## Chi tra `people` ha la strada più corta fino a `point`; null se non c'è nessuno.
func nearest_to(people: Array, point: Vector3) -> Clerk:
	var best: Clerk = null
	var best_length := INF
	for someone: Clerk in people:
		var length := 0.0
		var at := someone.global_position
		for step in path(at, point):
			length += at.distance_to(step)
			at = step
		if length < best_length:
			best = someone
			best_length = length
	return best


## Un commesso si è insospettito: avvisa il controllore più vicino, che viene a vedere (§4.4).
func _on_clerk_suspicious(clerk: Clerk) -> void:
	var guard := nearest_to(guards, clerk.global_position) as Guard
	if guard != null:
		guard.warn(clerk.brain.last_seen)


## A che piano sta `local` (nello spazio del negozio): 0 a terra, 1 sopra.
func _floor_of(local: Vector3) -> int:
	return 1 if data.floors > 1 and local.y > FLOOR_HEIGHT - FLOOR_MARGIN else 0


## Se due punti del mondo sono allo stesso piano.
func same_floor(a: Vector3, b: Vector3) -> bool:
	return _floor_of(to_local(a)) == _floor_of(to_local(b))


## L'altezza (nel mondo) di quello che c'è sotto i piedi in `point`: un piano o le scale.
func ground_at(point: Vector3) -> float:
	var local := to_local(point)
	local.y = _stairs_height(local) if _on_stairs(local) else _floor_of(local) * FLOOR_HEIGHT
	return to_global(local).y


## Se `local` è sulla rampa delle scale.
func _on_stairs(local: Vector3) -> bool:
	return data.floors > 1 and data.stairs.has_point(Vector2(local.x, local.z))


func _stairs_height(local: Vector3) -> float:
	return FLOOR_HEIGHT * clampf((data.stairs.end.y - local.z) / data.stairs.size.y, 0.0, 1.0)


## I due punti a un capo delle scale, al piano `level`: dove si sta in piedi e dove comincia la rampa.
func _stairs_end(level: int) -> PackedVector3Array:
	var x := data.stairs.get_center().x
	if level == 0:
		return [Vector3(x, 0, data.stairs.end.y + STAIRS_LANDING), Vector3(x, 0, data.stairs.end.y)]
	return [Vector3(x, FLOOR_HEIGHT, data.stairs.position.y - STAIRS_LANDING),
			Vector3(x, FLOOR_HEIGHT, data.stairs.position.y)]


## La strada a piedi da `from` a `to` (nel mondo) che gira attorno a scaffali e bancone, e passa
## dalle scale se serve: i punti da raggiungere uno dopo l'altro, l'ultimo il più vicino possibile
## a `to`.
func path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var a := to_local(from)
	var b := to_local(to)
	if secret != null and (secret.holds(a) or secret.holds(b)):
		return _secret_path(from, to)
	var points := PackedVector3Array()
	var climbing := _on_stairs(a)
	var to_stairs := _on_stairs(b)
	var here := _floor_of(a)
	var there := _floor_of(b)
	if climbing and to_stairs:
		points.append(Vector3(b.x, _stairs_height(b), b.z))
	elif to_stairs:
		points = _floor_path(a, _stairs_end(here)[0], here)
		points.append(_stairs_end(here)[1])
		points.append(Vector3(b.x, _stairs_height(b), b.z))
	elif climbing or here != there:
		if not climbing:
			points = _floor_path(a, _stairs_end(here)[0], here)
			points.append(_stairs_end(here)[1])
		points.append(_stairs_end(there)[1])
		points.append(_stairs_end(there)[0])
		points.append_array(_floor_path(_stairs_end(there)[0], b, there))
	else:
		points = _floor_path(a, b, here)
	for i in points.size():
		points[i] = to_global(points[i])
	return points


## La strada che comincia o finisce nella stanza segreta: si passa dal varco.
func _secret_path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var way := secret.way_in()
	var outside := to_global(way[0])
	var inside := to_global(way[1])
	var points := PackedVector3Array()
	if not secret.holds(to_local(from)):
		points = path(from, outside)
		points.append(inside)
	elif not secret.holds(to_local(to)):
		points.append(inside)
		points.append(outside)
		points.append_array(path(outside, to))
		return points
	points.append(Vector3(to.x, global_position.y, to.z))
	return points


## Se in `point` (nel mondo) si può stare in piedi senza toccare muri, scaffali e bancone.
func is_walkable(point: Vector3) -> bool:
	var local := to_local(point)
	var grid := _grids[_floor_of(local)]
	var cell := _cell_of(local)
	return grid.region.has_point(cell) and not grid.is_point_solid(cell)


## La strada tra due punti del piano `level`, tutto nello spazio del negozio.
func _floor_path(from: Vector3, to: Vector3, level: int) -> PackedVector3Array:
	var points := PackedVector3Array()
	var grid := _grids[level]
	var start := _nearest_free(_cell_of(from), level)
	var goal := _nearest_free(_cell_of(to), level)
	if start == Vector2i(-1, -1) or goal == Vector2i(-1, -1):
		return points
	var cells := grid.get_id_path(start, goal, true)
	for i in range(1, cells.size()):
		points.append(_cell_center(cells[i], level))
	var end := Vector3(to.x, level * FLOOR_HEIGHT, to.z)
	var end_cell := _cell_of(end)
	if grid.region.has_point(end_cell) and not grid.is_point_solid(end_cell):
		# L'ultima cella porta proprio dove si voleva andare.
		if not points.is_empty():
			points.remove_at(points.size() - 1)
		points.append(end)
	return points


## Dove sta il commesso al bancone: dietro il bancone, guardando verso il negozio (-Z). Lo
## dice il segnaposto `ClerkSpot` della scena del bancone.
func clerk_post() -> Transform3D:
	return _counter.transform * (_counter.get_node("ClerkSpot") as Node3D).transform


## Il corpo della bustina al posto `spot`.
func pack_body(spot: int) -> StaticBody3D:
	return _packs[spot]


## Commessi e controllori: chi ti può dare un richiamo.
func staff() -> Array[Clerk]:
	var out: Array[Clerk] = clerks.duplicate()
	out.append_array(guards)
	return out


## Commessi, controllori e telecamere al lavoro o fermi al loro posto (§12.4): la città li fa ragionare solo nel
## negozio dove sei e in quelli accanto.
func set_clerks_active(active: bool) -> void:
	for camera in cameras:
		camera.set_active(active)
	for clerk in staff():
		clerk.process_mode = Node.PROCESS_MODE_INHERIT if active else Node.PROCESS_MODE_DISABLED
		if not active:
			clerk.hide_cone()
	_tables_active = active
	for table in tables:
		table.process_mode = Node.PROCESS_MODE_INHERIT if active else Node.PROCESS_MODE_DISABLED
	_sync_tables()


## Se i commessi stanno ragionando (vero anche in un negozio senza commessi).
func clerks_active() -> bool:
	return clerks.all(func(c: Clerk) -> bool: return c.process_mode != Node.PROCESS_MODE_DISABLED)


## Quante bustine si vedono sugli scaffali.
func visible_packs() -> int:
	return _packs.filter(func(p: StaticBody3D) -> bool: return p.visible).size()


## Dove vanno gli scaffali in un negozio di `size` metri: prima lungo il muro di fondo,
## poi lungo i muri laterali lasciando libero l'ingresso (`entrance`), poi a isole a due facce,
## quante file bastano, distribuite nella profondità; le file lunghe hanno un corridoio in mezzo.
## Dove sta `keep_free` (le scale) non se ne mettono.
## Ogni trasformazione mette l'origine dello scaffale a terra col fronte verso la corsia.
static func shelf_transforms(size: Vector2, count: int, entrance := ENTRANCE_DEPTH,
		keep_free := Rect2()) -> Array[Transform3D]:
	var spots: Array[Transform3D] = []
	var half := size / 2.0
	var wall_gap := SHELF_DEPTH / 2.0 + 0.02

	var back := _back_count(size.x)
	for i in back:
		var x := (i - (back - 1) / 2.0) * SHELF_STEP
		spots.append(Transform3D(Basis.IDENTITY, Vector3(x, 0, -half.y + wall_gap)))

	var side_start := -half.y + SHELF_DEPTH + 0.2
	var side_end := half.y - entrance
	var per_side := floori((side_end - side_start) / SHELF_STEP)
	for i in per_side:
		var z := side_start + SHELF_STEP / 2.0 + i * SHELF_STEP
		spots.append(Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(-half.x + wall_gap, 0, z)))
		spots.append(Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(half.x - wall_gap, 0, z)))

	var first := -half.y + SHELF_DEPTH + ISLAND_ROW_STEP
	var span := half.y - entrance - SHELF_DEPTH - first
	var columns := _island_columns(size.x - 2.0 * ISLAND_SIDE_AISLE)
	var islands: Array[Transform3D] = []
	var rows := 1
	while spots.size() + islands.size() < count and span / rows >= ISLAND_ROW_STEP and not columns.is_empty():
		islands.clear()
		for row in rows:
			var z := first + (row + 0.5) * span / rows
			for x in columns:
				if keep_free.has_area() and keep_free.grow(STAIRS_GAP).intersects(
						Rect2(x - 0.6, z - SHELF_DEPTH, 1.2, 2.0 * SHELF_DEPTH)):
					continue
				islands.append(Transform3D(Basis(Vector3.UP, PI), Vector3(x, 0, z - SHELF_DEPTH / 2.0)))
				islands.append(Transform3D(Basis.IDENTITY, Vector3(x, 0, z + SHELF_DEPTH / 2.0)))
		rows += 1
	spots.append_array(islands)

	if spots.size() < count:
		push_warning("Negozio %s: ci stanno %d scaffali, ne servono %d" % [size, spots.size(), count])
	return spots.slice(0, count)


## Quanti scaffali stanno lungo un muro di fondo largo `width`.
static func _back_count(width: float) -> int:
	return floori((width - 2.0 * (SHELF_DEPTH / 2.0 + 0.02)) / SHELF_STEP)


## Quanti scaffali ha il muro di fondo del negozio `shop_data`, a terra: sono i primi di `shelves_of`.
static func back_shelves(shop_data: ShopData) -> int:
	return mini(_back_count(shop_data.size.x), shop_data.shelf_count())


## I centri degli scaffali di una fila larga al più `width`, col corridoio in mezzo se è lunga.
static func _island_columns(width: float) -> Array[float]:
	var columns: Array[float] = []
	var count := floori(width / SHELF_STEP)
	if count < ISLAND_SPLIT_FROM:
		for i in count:
			columns.append((i - (count - 1) / 2.0) * SHELF_STEP)
		return columns
	@warning_ignore("integer_division")
	var per_half := floori((width - ISLAND_CENTER_AISLE) / SHELF_STEP) / 2
	for i in range(per_half, 0, -1):
		columns.append(-ISLAND_CENTER_AISLE / 2.0 - (i - 0.5) * SHELF_STEP)
	for i in range(1, per_half + 1):
		columns.append(ISLAND_CENTER_AISLE / 2.0 + (i - 0.5) * SHELF_STEP)
	return columns


## Gli scaffali del negozio `shop_data`: metà per piano se i piani sono due (il secondo ha i suoi più in alto).
static func shelves_of(shop_data: ShopData) -> Array[Transform3D]:
	return _furniture_of(shop_data).slice(0, shop_data.shelf_count())


## Dove vanno le vetrinette dei box (§3.6): hanno l'ingombro degli scaffali e prendono i posti
## subito dopo di loro; dal livello 5 stanno contro la facciata, dietro al bancone (§4.4).
static func cabinet_transforms(shop_data: ShopData) -> Array[Transform3D]:
	if not shop_data.boxes_behind_counter:
		return _furniture_of(shop_data).slice(shop_data.shelf_count())
	var out: Array[Transform3D] = []
	var half := shop_data.size / 2.0
	for i in shop_data.cabinet_count():
		out.append(Transform3D(Basis(Vector3.UP, PI),
				Vector3(-half.x + 0.02 + 0.6 + i * SHELF_STEP, 0, half.y - SHELF_DEPTH / 2.0 - 0.02)))
	return out


## Gli scaffali e, dopo, le vetrinette che stanno tra loro.
static func _furniture_of(shop_data: ShopData) -> Array[Transform3D]:
	var count := shop_data.shelf_count()
	if not shop_data.boxes_behind_counter:
		count += shop_data.cabinet_count()
	var entrance := ENTRANCE_DEPTH + _counter_gap(shop_data) - COUNTER_FRONT_GAP
	var per_floor := ceili(float(count) / shop_data.floors)
	var spots := shelf_transforms(shop_data.size, per_floor, entrance, shop_data.stairs)
	var out: Array[Transform3D] = []
	for i in count:
		@warning_ignore("integer_division")
		out.append(spots[i % per_floor].translated(Vector3(0, i / per_floor * FLOOR_HEIGHT, 0)))
	return out


## Dove vanno i tavoli dei giocatori (§3.7), al piano terra.
static func table_transforms(shop_data: ShopData) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for spot in shop_data.table_spots:
		out.append(Transform3D(Basis.IDENTITY, Vector3(spot.x, 0, spot.y)))
	return out


static func _counter_gap(shop_data: ShopData) -> float:
	return COUNTER_BOXES_GAP if shop_data.boxes_behind_counter else COUNTER_FRONT_GAP


## Il bancone, dove si paga la bustina afferrata.
func counter_body() -> StaticBody3D:
	return _counter


## Dove sta il bancone del negozio `shop_data`: il centro della sua base, a terra.
static func counter_position(shop_data: ShopData) -> Vector3:
	var half := shop_data.size / 2.0
	return Vector3(-half.x + COUNTER_WALL_GAP + COUNTER_SIZE.x / 2.0, 0,
			half.y - _counter_gap(shop_data) - COUNTER_SIZE.z / 2.0)


func _run_state() -> Array:
	return [run.pockets_full(), run.shop_at(index).stock(), run.shop_at(index).shelf_changes, run.held_items.size(), run.held_shop,
			run.shop_at(index).old_set,
			run.money, run.is_banned(index), run.shops_open(), _player_inside,
			Perks.steal_seconds(run), run.cart_paid.size(), run.can_whole_shelf(index),
			run.can_disguise(index), run.day, run.key_shop, run.boxes.size(), run.hands_used(),
			run.shop_at(index).stock_seed,
			run.has_to_pay(index), run.can_ask_box(index), boxes.state(),
			run.shop_at(index).seat_packs(), run.shop_at(index).table_cards(),
			secret.state() if secret != null else []]


## Se la porta va tenuta chiusa per te: cacciato (§4.2), o a negozi chiusi (§3.2). Chi è
## dentro quando i negozi chiudono può ancora uscire: la porta si chiude alle sue spalle.
func _shut_for_player() -> bool:
	return run.is_banned(index) or (not run.shops_open() and not _player_inside)


## Il colore (il materiale) della bustina al posto `spot`: 1 sulle Vecchie edizioni, 0 altrove.
func _color_of(spot: int) -> int:
	return 1 if _pack_materials.size() > 1 and spot >= data.packs - data.old_edition_packs() else 0


## Ogni mattina le Vecchie edizioni cambiano set: le loro confezioni si rifanno.
func _sync_old_editions() -> void:
	var old := run.shop_at(index).old_set
	if _pack_materials.size() < 2 or old == null or old == _shown_old_set:
		return
	_shown_old_set = old
	_pack_materials[1] = CardArt.pack_material(old)
	if _pack_mesh_nodes.size() > 1:
		_pack_mesh_nodes[1].material_override = _pack_materials[1]
	for spot in _packs.size():
		if _color_of(spot) == 1:
			(_packs[spot].get_node("Mesh") as MeshInstance3D).material_override = _pack_materials[1]


func _sync() -> void:
	_shown_state = _run_state()
	_sync_old_editions()
	_sync_guards()
	var shop := run.shop_at(index)
	var steal_seconds := Perks.steal_seconds(run)
	for spot in _packs.size():
		var present := shop.has_pack(spot)
		var body := _packs[spot]
		body.visible = present
		_show_pack(spot)
		body.collision_layer = PACK_LAYER if present else 0
		var steal := body.get_node("Interactable") as Interactable
		steal.enabled = run.can_steal(index, spot)
		steal.hold_seconds = steal_seconds
		(body.get_node("Grab") as Interactable).enabled = run.can_grab(index, spot)

	# Chiuso per te finché sei cacciato (§4.2) e a negozi chiusi (§3.2); durante la cacciata
	# la porta la sbatte la scena.
	if ejection == null and _shut_for_player() != is_door_closed():
		set_door_closed(_shut_for_player())
	if not grenade.siren_on() and not run.is_banned(index):
		grenade.open_shutter()
	for lamp in _interior.find_children("Lamp*", "OmniLight3D"):
		(lamp as OmniLight3D).visible = run.shops_open()
	var bulbs := _interior.get_node_or_null("Model/Bulbs") as Node3D
	if bulbs != null:
		bulbs.visible = run.shops_open()

	var pay := _counter.get_node("Interactable") as Interactable
	var holding := run.has_to_pay(index)
	var whole := run.can_whole_shelf(index)
	pay.enabled = holding or whole or run.can_ask_box(index)
	# Il box chiesto al commesso si paga subito: il tasto va tenuto, così non si compra per sbaglio.
	pay.hold_seconds = ASK_BOX_SECONDS if not holding and not whole else 0.0
	if not holding and whole:
		pay.prompt_key = "WHOLE_SHELF"
		pay.prompt_args = []
	elif not holding:
		pay.prompt_key = "ASK_BOX"
		pay.prompt_args = [MoneyText.text(run.box_price_at(index))]
	elif run.money >= run.held_price():
		pay.prompt_key = "PAY"
		pay.prompt_args = [MoneyText.text(run.held_price())]
	else:
		pay.prompt_key = "PAY_NOT_ENOUGH"
		pay.prompt_args = [MoneyText.text(run.held_price()), MoneyText.text(run.money)]

	boxes.sync()
	if secret != null:
		secret.sync()
	_sync_tables()
	var disguise := _door.get_node("Panel/Disguise") as Interactable
	disguise.enabled = run.can_disguise(index) and not _player_inside


## Chi gioca ai tavoli c'è a negozi aperti, e finché sei dentro anche dopo la chiusura.
func _sync_tables() -> void:
	for table in tables:
		table.sync(_tables_active and (run.shops_open() or _player_inside))


## Rimette subito la scena in pari col Run.
func refresh() -> void:
	_sync()


## Dove sta la bustina del posto `spot`, nel mondo: il suo centro.
func pack_place(spot: int) -> Transform3D:
	return global_transform * _pack_at[spot]


## Dà in pasto a `vortex` le bustine dei posti `spots`, ognuna con la sua confezione, da dove stavano
## (`places`, per posto).
func feed_vortex(vortex: Vortex, spots: Array, places: Dictionary) -> void:
	for color in _pack_meshes.size():
		var from: Array[Transform3D] = []
		for spot: int in spots:
			if _color_of(spot) == color:
				from.append(places[spot])
		vortex.swallow(_pack_meshes[color].mesh, _pack_materials[color], from)


## Dove sta la saracinesca (§3.8 B): appena dentro la porta, al centro.
func shutter_place() -> Vector3:
	return _door.position + Vector3(-DOOR_WIDTH / 2.0, 0, -WALL_THICKNESS / 2.0 - 0.03)


func _on_pack_used(by: Node, spot: int) -> void:
	var from := (_packs[spot].get_node("Mesh") as Node3D).global_position
	if run.steal_pack(index, spot):
		EventBus.pack_stolen.emit(index, spot)
		var player := by as Player
		if player != null and player.eyes().distance_to(from) > Player.REACH:
			_fly_to_player(from, player)
	_sync()


func _on_pack_grabbed(_by: Node, spot: int) -> void:
	run.grab_pack(index, spot)
	_sync()


## Al bancone: si pagano bustine e box in mano; a mani vuote, con Tutto lo scaffale, si chiede la
## sua schermata (§3.5), senza si chiede un box al commesso (§3.6).
func _on_counter_used(_by: Node) -> void:
	if not run.has_to_pay(index):
		if run.can_whole_shelf(index):
			whole_shelf_asked.emit(index)
		elif run.ask_box(index):
			EventBus.box_bought.emit(index)
			_sync()
		return
	var bought_boxes := run.unpaid_boxes(index).size()
	var spots: Array[int] = []
	for item in run.held_items:
		spots.append(item.spot)
	if run.pay_held(index):
		for spot in spots:
			EventBus.pack_bought.emit(index, spot)
		for i in bought_boxes:
			EventBus.box_bought.emit(index)
	_sync()


## Il Travestimento davanti alla porta di un negozio che ti ha cacciato (§9.1): il cartello
## "[E] Travestiti" sul battente chiuso. Entrando sei di nuovo il benvenuto, coi richiami a 0.
func _build_disguise() -> void:
	var disguise := Interactable.new()
	disguise.name = "Disguise"
	disguise.prompt_key = "DISGUISE"
	disguise.enabled = false
	disguise.interacted.connect(_on_disguise_used)
	_door.get_node("Panel").add_child(disguise)


func _on_disguise_used(_by: Node) -> void:
	if run.use_disguise(index):
		for clerk in staff():
			clerk.brain.reset()
		EventBus.disguised.emit(index)
	_sync()


## Una Monetina è caduta (§9.1): se è nel negozio, i commessi che la sentono si girano lì.
func _on_coin_landed(point: Vector3) -> void:
	if not contains(point):
		return
	for clerk in staff():
		clerk.hear_noise(point)


## La lettura del Radar sulla bustina al posto `spot`, per il prompt (§9.1.2): solo dal livello
## che funziona nei negozi; dal 4 dice anche se è la migliore del suo scaffale.
func radar_note(spot: int) -> String:
	var level := Perks.radar(run)
	if not RareRadar.works_in_shops(level) or not run.shop_at(index).has_pack(spot):
		return ""
	var pack := run.shop_at(index).pack_at(spot)
	var text := RareRadar.text(pack, level)
	if level >= RareRadar.BEST_ON_SHELF_FROM and _best_on_shelf(spot, level):
		text += " · " + tr("RADAR_BEST")
	return text


## Se la bustina al posto `spot` è quella che il Radar legge più alta sul suo scaffale.
func _best_on_shelf(spot: int, level: int) -> bool:
	var shop := run.shop_at(index)
	var key := [shop.stock_seed, level]
	if key != _radar_for:
		_radar_for = key
		_radar_readings.clear()
	var first := spot - spot % ShopData.PACKS_PER_SHELF
	var best := -1
	var best_reading := -1
	for at in range(first, mini(first + ShopData.PACKS_PER_SHELF, _packs.size())):
		if not shop.has_pack(at):
			continue
		if not _radar_readings.has(at):
			_radar_readings[at] = RareRadar.reading(shop.pack_at(at), level)
		if _radar_readings[at] > best_reading:
			best = at
			best_reading = _radar_readings[at]
	return best == spot


## La bustina presa coi Guanti calamita vola dallo scaffale in tasca (§9.1.4).
func _fly_to_player(from: Vector3, player: Player) -> void:
	var ghost := _ghost_pack(from)
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		if is_instance_valid(player):
			ghost.global_position = from.lerp(player.eyes() + Vector3(0, -0.3, 0), t), \
			0.0, 1.0, FLY_TO_PLAYER).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_callback(ghost.queue_free)


## Una copia della bustina, a sé, da far volare a partire da `at`.
func _ghost_pack(at: Vector3) -> MeshInstance3D:
	var real := _packs[0].get_node("Mesh") as MeshInstance3D
	var ghost := real.duplicate() as MeshInstance3D
	ghost.name = "FlyingPack"
	ghost.visible = true
	ghost.top_level = true
	add_child(ghost)
	ghost.global_position = at
	return ghost


func _build() -> void:
	_build_room()
	_build_counter()
	var shelves := Node3D.new()
	shelves.name = "Shelves"
	add_child(shelves)
	var placed := shelves_of(data)
	_shelves = placed
	# Il mobile che mostra ogni scaffale: uno lungo ne mostra tre.
	var units: Array[ShelfUnit] = []
	units.resize(placed.size())
	var furniture: Array[Node3D] = []
	furniture.resize(placed.size())
	var hiding := SecretRoom.shelf_for(data, run.secret_seed(index)) if run.has_secret_room(index) else -1
	for unit in ShelfUnit.units_of(data, hiding):
		var model: Node3D = unit.scene().instantiate()
		model.transform = unit.transform
		ShopLook.dress(model, data.level)
		shelves.add_child(model)
		for shelf in unit.shelves:
			units[shelf] = unit
			furniture[shelf] = model
	# Le bustine in ordine di posto, ognuna sul suo `PackSpot`.
	for spot in data.packs:
		@warning_ignore("integer_division")
		var shelf := spot / ShopData.PACKS_PER_SHELF
		var at := furniture[shelf].get_node(units[shelf].pack_spot(shelf, spot % ShopData.PACKS_PER_SHELF)) as Node3D
		furniture[shelf].add_child(_pack(spot, at.transform))
	if hiding >= 0:
		secret = SecretRoom.new()
		secret.name = "SecretRoom"
		add_child(secret)
		secret.setup(self, hiding, furniture[hiding])
	for t in table_transforms(data):
		var table := GameTable.new()
		table.name = "GameTable%d" % tables.size()
		table.transform = t
		add_child(table)
		table.setup(self, tables.size())
		tables.append(table)
	boxes = ShopBoxes.new()
	boxes.name = "Boxes"
	add_child(boxes)
	boxes.setup(self)
	grenade = ShopGrenade.new()
	grenade.name = "Grenade"
	add_child(grenade)
	grenade.setup(self)
	thieves = ShopThieves.new()
	thieves.name = "Thieves"
	add_child(thieves)
	thieves.setup(self)
	radio = ShopRadio.new()
	radio.name = "Radio"
	add_child(radio)
	radio.setup(self)
	_build_paths(placed)
	_build_mirrors(placed)
	_build_old_editions_sign(placed)
	_build_clerks()
	_build_guards()
	_build_cameras()


## La targa "Vecchie edizioni" in cima al primo scaffale delle Vecchie edizioni (§7.1).
func _build_old_editions_sign(shelves: Array[Transform3D]) -> void:
	if data.old_edition_packs() <= 0:
		return
	@warning_ignore("integer_division")
	var first := (data.packs - data.old_edition_packs()) / ShopData.PACKS_PER_SHELF
	if first >= shelves.size():
		return
	var sign: Node3D = OLD_EDITIONS_SCENE.instantiate()
	sign.name = "OldEditionsSign"
	sign.transform = shelves[first]
	add_child(sign)


## Dove vanno gli specchi: sopra uno scaffale ogni `MIRROR_EVERY` (di più se sono tanti), contando dal secondo, alti
## e inclinati verso la corsia. Ogni trasformazione guarda col suo +Z verso il negozio.
static func mirror_transforms(shelves: Array[Transform3D]) -> Array[Transform3D]:
	var spots: Array[Transform3D] = []
	var every := maxi(MIRROR_EVERY, ceili(float(shelves.size()) / MIRROR_MAX))
	for i in shelves.size():
		if i % every != 1 and not (shelves.size() == 1 and i == 0):
			continue
		var shelf := shelves[i]
		var tilted := shelf.basis * Basis(Vector3.RIGHT, MIRROR_TILT)
		spots.append(Transform3D(tilted, shelf.origin + Vector3(0, MIRROR_HEIGHT, 0)))
	return spots


func _build_mirrors(shelves: Array[Transform3D]) -> void:
	var mirrors := Node3D.new()
	mirrors.name = "Mirrors"
	add_child(mirrors)
	for t in mirror_transforms(shelves):
		var mirror: AntiTheftMirror = MIRROR_SCENE.instantiate()
		mirror.transform = t
		ShopLook.dress(mirror, data.level)
		mirrors.add_child(mirror)


func _build_clerks() -> void:
	var at_counter := 0
	var wanderers := 0
	for kind in data.clerks:
		if kind == ShopData.ClerkKind.WANDERER:
			wanderers += 1
		else:
			at_counter += 1
	var counter_i := 0
	var wanderer_i := 0
	for kind in data.clerks:
		var clerk := Clerk.new()
		clerk.name = "Clerk%d" % clerks.size()
		add_child(clerk)
		if kind == ShopData.ClerkKind.WANDERER:
			# Uno per piano; quelli sullo stesso piano partono da punti del giro distanti tra loro.
			var level := wanderer_i % data.floors
			var stops := patrol_stops(level).size()
			@warning_ignore("integer_division")
			var turn := wanderer_i / data.floors
			var sharing := ceili(float(wanderers) / data.floors)
			clerk.setup(self, Transform3D.IDENTITY, kind, null, floori(float(turn * stops) / sharing), level)
			wanderer_i += 1
		else:
			var post := clerk_post()
			post.origin.x += (counter_i - (at_counter - 1) / 2.0) * COUNTER_CLERK_SPACING
			clerk.setup(self, post, kind)
			counter_i += 1
		clerk.caught.connect(_on_clerk_caught)
		clerk.brain.became_suspicious.connect(_on_clerk_suspicious.bind(clerk))
		clerk.brain.got_away.connect(_on_got_away)
		clerks.append(clerk)


## Le soste del giro dei Girovaghi (§4.4) al piano `level`, nel mondo: una nella corsia davanti a
## ogni scaffale, guardandolo (-Z), in ordine così che il giro faccia un anello attorno al
## negozio; dove ci sono le isole, un corridoio dopo l'altro.
func patrol_stops(level := 0) -> Array[Transform3D]:
	var stops: Array[Transform3D] = []
	for shelf in _shelves:
		if _floor_of(shelf.origin) != level:
			continue
		stops.append(_in_front_of(shelf))
	var rows := _island_rows()
	stops.sort_custom(func(a: Transform3D, b: Transform3D) -> bool:
		if rows.is_empty():
			return atan2(a.origin.x, a.origin.z) < atan2(b.origin.x, b.origin.z)
		var lane_a := rows.filter(func(z: float) -> bool: return z < a.origin.z).size()
		var lane_b := rows.filter(func(z: float) -> bool: return z < b.origin.z).size()
		if lane_a != lane_b:
			return lane_a < lane_b
		if not is_equal_approx(a.origin.x, b.origin.x):
			return (a.origin.x < b.origin.x) == (lane_a % 2 == 0)
		return a.origin.z < b.origin.z)
	var world: Array[Transform3D] = []
	for stop in stops:
		world.append(global_transform * stop)
	return world


## Dove si sta in piedi davanti allo scaffale `shelf`, guardandolo (-Z), nello spazio del negozio.
func _in_front_of(shelf: Transform3D) -> Transform3D:
	return Transform3D(shelf.basis, shelf.origin + shelf.basis.z * (SHELF_DEPTH / 2.0 + PATROL_AISLE_GAP))



## La scena visiva della facciata, che le traverse vestono a tema (`ShopFront`).
func facade() -> Node3D:
	return _facade


## Dove si mette chi prende la bustina al posto `spot`, nel mondo: davanti al suo scaffale.
func shelf_front(spot: int) -> Transform3D:
	@warning_ignore("integer_division")
	return global_transform * _in_front_of(_shelves[spot / ShopData.PACKS_PER_SHELF])


## Dove stanno le file di isole nella profondità del negozio, dal fondo.
func _island_rows() -> Array[float]:
	var rows: Array[float] = []
	for shelf in _shelves:
		if shelf.basis.z.z < -0.5:
			var z := snappedf(shelf.origin.z + SHELF_DEPTH / 2.0, 0.01)
			if not rows.has(z):
				rows.append(z)
	rows.sort()
	return rows


## Gli incroci dei corridoi principali al piano `level`, a terra nel mondo: i due laterali e quello
## di mezzo, davanti e dietro a ogni fila di isole. Senza isole, tre file di punti nello spazio libero.
func crossings(level := 0) -> PackedVector3Array:
	var half := data.size / 2.0
	var back := -half.y + SHELF_DEPTH + 1.0
	var front := counter_position(data).z - COUNTER_SIZE.z / 2.0 - 0.8
	var rows := _island_rows()
	var lanes: Array[float] = [back]
	for i in range(1, rows.size()):
		lanes.append((rows[i - 1] + rows[i]) / 2.0)
	if rows.is_empty():
		lanes.append((back + front) / 2.0)
	lanes.append(front)
	var out := PackedVector3Array()
	for z in lanes:
		for x: float in [-half.x + SHELF_DEPTH + 0.8, 0.0, half.x - SHELF_DEPTH - 0.8]:
			var cell := _nearest_free(_cell_of(Vector3(x, 0, z)), level)
			if cell != Vector2i(-1, -1):
				out.append(to_global(_cell_center(cell, level)))
	return out


## Il giro del controllore `guard` nella mattina `morning` (il seed della scorta): cambia ogni giorno e
## resta quello fino a sera (§4.4). Un controllore per piano; chi avanza fa su e giù per le scale.
func guard_stops(guard: int, morning: int) -> PackedVector3Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([morning, "guard", guard])
	if data.floors == 1:
		return _tour(crossings(), rng, 5, 8)
	if guard < data.floors:
		return _tour(crossings(guard), rng, 5, 8)
	var both := _tour(crossings(0), rng, 3, 4)
	both.append_array(_tour(crossings(1), rng, 3, 4))
	return both


## Da `least` a `most` punti a caso di `points`, in ordine da uno a quello più vicino.
static func _tour(points: PackedVector3Array, rng: RandomNumberGenerator, least: int, most: int) -> PackedVector3Array:
	var left: Array[Vector3] = []
	left.assign(points)
	while left.size() > maxi(1, rng.randi_range(least, most)):
		left.remove_at(rng.randi_range(0, left.size() - 1))
	var out := PackedVector3Array()
	var at := rng.randi_range(0, left.size() - 1)
	while true:
		out.append(left[at])
		left.remove_at(at)
		if left.is_empty():
			return out
		at = 0
		for i in left.size():
			if left[i].distance_squared_to(out[-1]) < left[at].distance_squared_to(out[-1]):
				at = i
	return out


func _build_guards() -> void:
	_guards_seed = run.shop_at(index).stock_seed
	for i in data.guards:
		var guard := Guard.new()
		guard.name = "Guard%d" % i
		add_child(guard)
		guard.patrol_shop(self, guard_stops(i, _guards_seed))
		guard.caught.connect(_on_clerk_caught)
		guards.append(guard)


## Ogni mattina i controllori hanno un giro nuovo (§4.4).
func _sync_guards() -> void:
	var morning := run.shop_at(index).stock_seed
	if morning == _guards_seed:
		return
	_guards_seed = morning
	for i in guards.size():
		guards[i].new_round(guard_stops(i, morning))


## Dove stanno le telecamere di `shop_data` (§4.4), a terra sotto di loro e col -Z verso il centro di
## quello che riprendono: nei due angoli in fondo e davanti in mezzo, altrettante per piano.
static func camera_transforms(shop_data: ShopData) -> Array[Transform3D]:
	var half := shop_data.size / 2.0
	var spots: Array[Transform3D] = [
		Transform3D(Basis.looking_at(Vector3(1, 0, 1)), Vector3(-half.x + 1.0, 0, -half.y + 1.0)),
		Transform3D(Basis.looking_at(Vector3(-1, 0, 1)), Vector3(half.x - 1.0, 0, -half.y + 1.0)),
		Transform3D(Basis.looking_at(Vector3(0, 0, -1)), Vector3(0, 0, half.y - 1.2)),
		# La Fiera ne ha di più: a metà dei tre muri e accanto alla porta e al bancone.
		Transform3D(Basis.looking_at(Vector3(1, 0, 0)), Vector3(-half.x + 1.0, 0, 0)),
		Transform3D(Basis.looking_at(Vector3(-1, 0, 0)), Vector3(half.x - 1.0, 0, 0)),
		Transform3D(Basis.looking_at(Vector3(0, 0, 1)), Vector3(0, 0, -half.y + 1.0)),
		Transform3D(Basis.looking_at(Vector3(1, 0, -1)), Vector3(-half.x / 2.0, 0, half.y - 1.2)),
		Transform3D(Basis.looking_at(Vector3(-1, 0, -1)), Vector3(half.x / 2.0, 0, half.y - 1.2)),
	]
	var out: Array[Transform3D] = []
	var per_floor := ceili(float(shop_data.cameras) / shop_data.floors)
	for i in shop_data.cameras:
		@warning_ignore("integer_division")
		var level := i / per_floor
		out.append(spots[i % per_floor % spots.size()].translated(Vector3(0, level * FLOOR_HEIGHT, 0)))
	return out


func _build_cameras() -> void:
	for t in camera_transforms(data):
		var camera := SecurityCamera.new()
		camera.name = "Camera%d" % cameras.size()
		camera.transform = t
		add_child(camera)
		# Ognuna è a un punto diverso del suo ritmo.
		camera.setup(self, cameras.size() * CameraEye.PERIOD / data.cameras)
		cameras.append(camera)


## Le griglie dei percorsi, una per piano: pavimento a celle, con scaffali, bancone, scale e muri
## allargati di `PATH_CLEARANCE` perché chi cammina non ci strusci contro.
func _build_paths(shelves: Array[Transform3D]) -> void:
	for level in data.floors:
		_grids.append(_build_grid(shelves, level))


func _build_grid(shelves: Array[Transform3D], level: int) -> AStarGrid2D:
	var grid := AStarGrid2D.new()
	var cells := Vector2i(floori(data.size.x / PATH_CELL), floori(data.size.y / PATH_CELL))
	grid.region = Rect2i(Vector2i.ZERO, cells)
	grid.cell_size = Vector2.ONE * PATH_CELL
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	var obstacles: Array[Rect2] = []
	for t in shelves + cabinet_transforms(data):
		if _floor_of(t.origin) == level:
			obstacles.append(_footprint(t, Vector2(1.2, SHELF_DEPTH)))
	for spot in data.key_spots:
		if spot.footprint != Vector2.ZERO and _floor_of(spot.position) == level:
			obstacles.append(_footprint(spot.transform(), spot.footprint))
	if level == 0:
		obstacles.append(_footprint(Transform3D(Basis.IDENTITY, counter_position(data)),
				Vector2(COUNTER_SIZE.x, COUNTER_SIZE.z)))
		for t in table_transforms(data):
			obstacles.append(_footprint(t, GameTable.FOOTPRINT))
	if data.floors > 1:
		obstacles.append(data.stairs)
	var half := data.size / 2.0
	grid.fill_solid_region(grid.region, true)
	var free := Rect2(-half, data.size).grow(-PATH_CLEARANCE)
	for x in cells.x:
		for y in cells.y:
			var center := _cell_center(Vector2i(x, y))
			if free.has_point(Vector2(center.x, center.z)):
				grid.set_point_solid(Vector2i(x, y), false)
	# Solo le celle attorno a ogni ostacolo: nel Megastore sono migliaia.
	for rect in obstacles:
		var wide := rect.grow(PATH_CLEARANCE)
		var from := _cell_of(Vector3(wide.position.x, 0, wide.position.y)).clamp(Vector2i.ZERO, cells - Vector2i.ONE)
		var to := _cell_of(Vector3(wide.end.x, 0, wide.end.y)).clamp(Vector2i.ZERO, cells - Vector2i.ONE)
		for x in range(from.x, to.x + 1):
			for y in range(from.y, to.y + 1):
				var center := _cell_center(Vector2i(x, y))
				if wide.has_point(Vector2(center.x, center.z)):
					grid.set_point_solid(Vector2i(x, y), true)
	return grid


## L'ingombro a terra (x, z) di una scatola larga `size` messa con la trasformazione `t`.
static func _footprint(t: Transform3D, size: Vector2) -> Rect2:
	var rect := Rect2()
	var first := true
	for corner in [Vector3(-1, 0, -1), Vector3(1, 0, -1), Vector3(-1, 0, 1), Vector3(1, 0, 1)]:
		var p: Vector3 = t * (corner * Vector3(size.x, 0, size.y) / 2.0)
		if first:
			rect = Rect2(Vector2(p.x, p.z), Vector2.ZERO)
			first = false
		else:
			rect = rect.expand(Vector2(p.x, p.z))
	return rect


func _cell_of(local: Vector3) -> Vector2i:
	var half := data.size / 2.0
	return Vector2i(floori((local.x + half.x) / PATH_CELL), floori((local.z + half.y) / PATH_CELL))


func _cell_center(cell: Vector2i, level := 0) -> Vector3:
	var half := data.size / 2.0
	return Vector3((cell.x + 0.5) * PATH_CELL - half.x, level * FLOOR_HEIGHT, (cell.y + 0.5) * PATH_CELL - half.y)


## La cella libera del piano `level` più vicina a `cell`; (-1, -1) se non ce n'è.
func _nearest_free(cell: Vector2i, level := 0) -> Vector2i:
	var grid := _grids[level]
	var region := grid.region
	cell = cell.clamp(region.position, region.end - Vector2i.ONE)
	for radius in maxi(region.size.x, region.size.y):
		var best := Vector2i(-1, -1)
		var best_distance := INF
		for dx in range(-radius, radius + 1):
			for dy in range(-radius, radius + 1):
				if maxi(absi(dx), absi(dy)) != radius:
					continue
				var c := cell + Vector2i(dx, dy)
				if region.has_point(c) and not grid.is_point_solid(c):
					var d := Vector2(dx, dy).length()
					if d < best_distance:
						best = c
						best_distance = d
		if best != Vector2i(-1, -1):
			return best
	return Vector2i(-1, -1)


## Entrando e uscendo dal negozio lo si dice sull'EventBus: l'HUD mostra i suoi richiami.
func _track_player() -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	var inside := player != null and data != null and contains(player.global_position)
	if inside == _player_inside:
		return
	_player_inside = inside
	if inside:
		EventBus.shop_entered.emit(index)
	else:
		_check_unpaid_exit(player)
		EventBus.shop_left.emit(index)


## Sei appena uscito: se hai in mano bustine non pagate e qualcuno ti vede passare la porta, è
## flagrante (§3.5 A), senza attimo di grazia. Se nessuno ti vede le bustine restano in mano.
func _check_unpaid_exit(player: Player) -> void:
	if player == null or ejection != null or _catch_left > 0.0 or run.unpaid_packs(index).is_empty():
		return
	# Sei fuori: allarme e sirena finiscono qui, e chi ti inseguiva non ti prende per quelli.
	end_alarm(false)
	grenade.end_siren(true)
	var half := data.size / 2.0 - Vector2.ONE * THRESHOLD_INSIDE
	var eyes := to_local(player.eyes())
	eyes.x = clampf(eyes.x, -half.x, half.x)
	eyes.z = clampf(eyes.z, -half.y, half.y)
	for someone in staff():
		if someone.sees_at(player, to_global(eyes)):
			someone.brain.catch_now()
			return


## Hai mollato mentre un commesso faceva "Ah!". Se intanto ti ha preso un altro non vale.
func _on_got_away() -> void:
	if _catch_left <= 0.0 and alarm_clerk == null and ejection == null:
		run.slip_away()


## Flagrante (§4.2): la bustina che stavi rubando ti scappa di mano, vola al commesso e torna
## sullo scaffale; il negozio prende un richiamo. Le bustine in tasca restano tue.
## Con più commessi conta solo chi ti becca per primo: durante la scena nessun altro dà
## richiami (§4.4).
## Fuori dalla porta ti prendono solo perché uscivi con bustine non pagate in mano: volano via
## quelle (§3.5 A).
func _on_clerk_caught(clerk: Clerk) -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player != null and grenade.is_chasing(clerk):
		# La sirena della granata (§3.8 B): niente richiamo, ma il negozio chiude.
		grenade.caught_by(clerk)
		return
	if player == null or _catch_left > 0.0:
		return
	var leaving := not contains(player.global_position)
	var chased := clerk == alarm_clerk and not player.is_stealing()
	# Preso, dal commesso che corre o da chiunque altro: l'allarme ha fatto il suo.
	end_alarm(true)
	# Il commesso dell'allarme ti prende anche mentre non rubi: allora in mano non hai niente.
	# Aspirando non hai niente in mano: quello che è nel sacco, anche in volo, resta tuo (§3.8 A).
	var spots: Array[int] = []
	if leaving:
		for item in run.unpaid_packs(index):
			spots.append(item.spot)
	elif player.focused != null and not chased and not player.vacuum.is_on():
		var spot := _packs.find(player.focused.get_parent())
		if spot >= 0:
			spots.append(spot)
	player.cancel_steal()
	boxes.stop_picking()
	# I box non pagati che avevi in mano tornano nella vetrinetta (§4.2).
	var lost := run.unpaid_boxes(index)
	_catch_left = ClerkBrain.CAUGHT_SECONDS
	if run.catch_red_handed(index, leaving):
		EventBus.caught_red_handed.emit(index, run.shop_at(index).strikes)
	elif run.last_catch_excused:
		clerk.apologize()
		EventBus.receipt_saved.emit(index)
	for spot in spots:
		_fly_back(spot, player, clerk)
	for carried in lost:
		boxes.fly_back(carried.spot, player, clerk)
	if run.is_banned(index) and ejection == null:
		_eject(player, clerk, leaving)


## Cacciata (§4.2): al terzo richiamo il commesso ti porta fuori. La prima della giornata è
## la scena accompagnata, le altre quella lampo; lampo anche se eri già sulla porta (`leaving`),
## perché non c'è più nessuno da accompagnare.
func _eject(player: Player, clerk: Clerk, leaving: bool) -> void:
	var escorted := run.ejections_today <= 1 and not leaving
	grenade.end_siren(false)
	EventBus.ejected.emit(index, escorted)
	throw_out(player, clerk, escorted)


## La scena che ti porta fuori, accompagnata o lampo: `clerk` è chi lo fa.
func throw_out(player: Player, clerk: Clerk, escorted: bool) -> void:
	ejection = Ejection.new()
	ejection.name = "Ejection"
	add_child(ejection)
	ejection.finished.connect(func() -> void:
		ejection.queue_free()
		ejection = null
		_sync())
	ejection.start(self, clerk, player, escorted)


## Un punto appena dentro la porta, a terra (nel mondo): il segnaposto `DoorInside`.
func door_inside() -> Vector3:
	return _facade_point("DoorInside")


## Il marciapiede davanti alla porta, dove finisci cacciato (nel mondo): `Sidewalk`.
func sidewalk() -> Vector3:
	return _facade_point("Sidewalk")


## Il centro della porta, all'altezza del cartello (nel mondo): `DoorSign`.
func door_point() -> Vector3:
	return _facade_point("DoorSign")


func _facade_point(marker: String) -> Vector3:
	return (_facade.get_node(marker) as Node3D).global_position


func is_door_closed() -> bool:
	return is_equal_approx(_door.rotation.y, 0.0)


## Chiude o apre la porta; in `seconds` se non è subito. Chiudendola appende il cartello
## "CHIUSO", che dondola se la porta sbatte.
func set_door_closed(closed: bool, seconds := 0.0) -> void:
	var angle := 0.0 if closed else DOOR_OPEN
	_closed_sign.visible = closed
	if seconds <= 0.0:
		_door.rotation.y = angle
		return
	var tween := create_tween()
	tween.tween_property(_door, "rotation:y", angle, seconds).set_trans(Tween.TRANS_QUAD) \
			.set_ease(Tween.EASE_IN)
	if closed:
		_closed_sign.rotation.z = 0.5
		var swing := create_tween()
		swing.tween_interval(seconds)
		for i in 4:
			var side := -1.0 if i % 2 == 0 else 1.0
			swing.tween_property(_closed_sign, "rotation:z", side * 0.4 / (i + 1), 0.35) \
					.set_trans(Tween.TRANS_SINE)
		swing.tween_property(_closed_sign, "rotation:z", 0.0, 0.3).set_trans(Tween.TRANS_SINE)


func _fly_back(spot: int, player: Player, clerk: Clerk) -> void:
	_flying[spot] = true
	_show_pack(spot)
	fly_from_hand(_packs[spot].get_node("Mesh") as MeshInstance3D, player, clerk, func() -> void:
		_flying.erase(spot)
		_show_pack(spot))


## Una copia di `real` ti scappa di mano, vola al commesso e poi al posto di `real`, dove
## sparisce e chiama `landed`.
func fly_from_hand(real: MeshInstance3D, player: Player, clerk: Clerk, landed: Callable) -> void:
	var ghost := real.duplicate() as MeshInstance3D
	ghost.name = "FlyingPack"
	ghost.visible = true
	add_child(ghost)
	ghost.top_level = true
	ghost.global_basis = real.global_basis
	var look := -player.global_basis.z
	ghost.global_position = player.eyes() + look * 0.45 + Vector3(0, -0.15, 0)
	var tween := create_tween()
	tween.tween_property(ghost, "global_position", clerk.hand_position(), FLY_TO_CLERK) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(ghost, "global_position", real.global_position, FLY_TO_SHELF) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	tween.tween_callback(func() -> void:
		landed.call()
		ghost.queue_free())


## Il giocatore posa quello che ha in mano (F): la chiave torna al suo nascondiglio, l'ultimo box
## non pagato nella sua vetrinetta. Solo se è qui dentro.
func put_down(player: Player) -> void:
	if run != null and contains(player.global_position):
		if not (run.key_shop == index and run.put_back_key()):
			run.put_back_box(index)
		_sync()


## Un rumore in `point`: i commessi entro `heard_from` metri si girano a guardare lì (§9.1).
func make_noise(point: Vector3, heard_from: float) -> void:
	for clerk in staff():
		clerk.hear_noise(point, heard_from)


## Disegna le bustine: per ogni colore una `MultiMesh` con un'istanza per posto, dove sta la
## `Mesh` di `pack.tscn` (che resta come stampo, nascosta). Il corpo con le azioni resta
## per posto: è quello che il raggio del giocatore mira.
func _build_pack_meshes() -> void:
	if _packs.is_empty():
		return
	var holder := Node3D.new()
	holder.name = "PackMeshes"
	add_child(holder)
	var mesh := (_packs[0].get_node("Mesh") as MeshInstance3D).mesh
	var counts: Array[int] = []
	counts.resize(_pack_materials.size())
	for spot in _packs.size():
		var color := _color_of(spot)
		_pack_slot.append(Vector2i(color, counts[color]))
		counts[color] += 1
		var model := _packs[spot].get_node("Mesh") as MeshInstance3D
		_pack_at.append(_from_here(model))
		model.visible = false
	for color in _pack_materials.size():
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = mesh
		multi.instance_count = counts[color]
		var shown := MultiMeshInstance3D.new()
		shown.name = "Packs%d" % color
		shown.multimesh = multi
		shown.material_override = _pack_materials[color]
		holder.add_child(shown)
		_pack_meshes.append(multi)
		_pack_mesh_nodes.append(shown)
	for spot in _packs.size():
		_show_pack(spot)


## Mostra o nasconde la bustina `spot` nella sua `MultiMesh`: c'è se c'è il suo corpo e non sta
## volando.
func _show_pack(spot: int) -> void:
	if spot >= _pack_slot.size():
		return
	var slot := _pack_slot[spot]
	var at := _pack_at[spot]
	if not _packs[spot].visible or _flying.has(spot):
		at = Transform3D(Basis.from_scale(Vector3.ZERO), at.origin)
	_pack_meshes[slot.x].set_instance_transform(slot.y, at)


## Lo scaffale `shelf` si è spostato (il passaggio segreto): le sue bustine lo seguono.
func shelf_moved(shelf: int) -> void:
	var first := shelf * ShopData.PACKS_PER_SHELF
	for spot in range(first, mini(first + ShopData.PACKS_PER_SHELF, _packs.size())):
		_pack_at[spot] = _from_here(_packs[spot].get_node("Mesh") as Node3D)
		_show_pack(spot)


## L'interno del negozio (`ShopData.interior_scene`): muri, pavimento e luci.
func interior() -> Node3D:
	return _interior


## Dove sta `node` nello spazio del negozio.
func _from_here(node: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	var at: Node = node
	while at != self:
		t = (at as Node3D).transform * t
		at = at.get_parent()
	return t


## Gli arredi (scaffali, bustine, bancone, specchi, commessi) vanno sullo strato 2: il sole non
## li usa per le ombre (stanno sotto il soffitto) e così non li ridisegna per ogni fascia d'ombra.
## Pavimento, muri, soffitto e facciata restano sullo strato 1 e fanno ombra, e così la stanza segreta.
func _mark_furniture() -> void:
	for geometry: GeometryInstance3D in find_children("*", "GeometryInstance3D", true, false):
		if not _interior.is_ancestor_of(geometry) and not _facade.is_ancestor_of(geometry) \
				and (secret == null or not secret.is_ancestor_of(geometry)):
			geometry.layers = FURNITURE_LAYERS


## La bustina al posto `spot`, con la base in `at` (nello spazio dello scaffale, appoggiata allo schienale): la scena
## `pack.tscn` con la confezione del set, più le azioni per rubarla e afferrarla.
func _pack(spot: int, at: Transform3D) -> StaticBody3D:
	var body: StaticBody3D = PACK_SCENE.instantiate()
	body.name = "Pack%d" % spot
	body.transform = at
	body.collision_layer = PACK_LAYER
	(body.get_node("Mesh") as MeshInstance3D).material_override = _pack_materials[_color_of(spot)]

	var interactable := Interactable.new()
	interactable.name = "Interactable"
	interactable.prompt_key = "STEAL"
	interactable.hold_seconds = STEAL_SECONDS
	interactable.is_theft = true
	interactable.prompt_note = radar_note.bind(spot)
	interactable.interacted.connect(_on_pack_used.bind(spot))
	body.add_child(interactable)

	# Comprare non si spiega mai (§3.5): F afferra la bustina ma non compare a schermo.
	var grab := Interactable.new()
	grab.name = "Grab"
	grab.input_action = "grab"
	grab.show_prompt = false
	grab.interacted.connect(_on_pack_grabbed.bind(spot))
	body.add_child(grab)

	_packs.append(body)
	return body


## Il bancone (`counter.tscn`), con la cassa a sinistra del commesso: ci guarda quando batte
## gli scontrini (§4.4). Si paga mirandolo.
func _build_counter() -> void:
	_counter = COUNTER_SCENE.instantiate()
	_counter.name = "Counter"
	_counter.position = counter_position(data)
	ShopLook.dress(_counter, data.level)
	var pay := Interactable.new()
	pay.name = "Interactable"
	pay.prompt_key = "PAY"
	pay.enabled = false
	pay.interacted.connect(_on_counter_used)
	_counter.add_child(pay)
	add_child(_counter)


## Il dentro (pavimento, muri, luce) e la facciata con la porta, dalle scene del livello.
## La porta parte aperta; il cartello "CHIUSO" è appeso al battente, nascosto.
func _build_room() -> void:
	_interior = (load(data.interior_scene) as PackedScene).instantiate()
	_interior.name = "Interior"
	add_child(_interior)
	_facade = (load(data.facade_scene) as PackedScene).instantiate()
	_facade.name = "Facade"
	add_child(_facade)
	_door = _facade.get_node("Door")
	_door.rotation.y = DOOR_OPEN
	_closed_sign = _door.get_node("Panel/ClosedSign")
	_closed_sign.visible = false
