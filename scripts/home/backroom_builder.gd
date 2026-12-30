class_name BackroomBuilder
extends Node3D
## Costruire nel retrobottega in prima persona (SPEC §6.1): niente camera dall'alto. Sta nello spazio della stanza (origine al centro del muro di mezzo, la stanza verso
## -Z) e disegna i pezzi della disposizione del Run.
## - **La modalità costruzione** (`building`) si accende dal tablet (scheda I miei pezzi,
##   `set_building`) o prendendo in mano un pezzo. Solo da accesa si ruotano e si smontano i pezzi
##   piazzati, così non se ne toglie uno per sbaglio; a schermo si vede coi suoi tasti. Si spegne con
##   **Q** a mani vuote, uscendo dal retrobottega o quando non è più sera. Finché è accesa il
##   mazzetto non si vede e carte e mazzetti non si toccano (`Run.building`).
## - **Il pezzo in mano** arriva dal tablet (scheda I miei pezzi, `hold`). Con un pezzo in mano
##   la **griglia** compare per terra intorno a dove guardi e sulla cella mirata c'è
##   l'**anteprima**, verde se ci sta e rossa se no. Si arriva a `REACH` metri.
## - **Clic** piazza; dopo resta in mano lo stesso pezzo finché ne hai, poi mani vuote. Con un
##   nastro, **tenendo premuto** e muovendo lo sguardo lo si stende cella per cella e quello
##   prima si gira verso il nuovo: le curve vengono da sole.
## - **R** ruota il pezzo piazzato che guardi, se ne guardi uno, altrimenti l'anteprima; un pezzo
##   che girato non ci sta non ruota e lampeggia rosso. **Q** rimette via il pezzo in
##   mano, e a mani vuote esce dalla modalità costruzione. **Clic destro** smonta il pezzo che guardi e lo rimette nei Pezzi da montare.
## - **Le frecce per terra** (verdi dove entra, arancioni dove esce) compaiono sotto l'anteprima e
##   sotto il pezzo piazzato che guardi da vicino.
## - **La merce** che si muove sui nastri e nei macchinari la disegna `BackroomGoods`, e con **E**
##   sulla cassetta carte le sue carte passano nel mazzetto. **E** sullo smistatore per rarità
##   cambia la sua soglia (§6.4), che il prompt dice: "Soglia: Rara o superiore". **E** sullo
##   Smistatore programmabile chiede alla città il pannello delle sue regole (`sorter_asked`).
## Si costruisce solo di sera, dalla Stanza in su, stando nel retrobottega e senza un'altra scena
## che tiene i comandi. Ogni cambio lo chiede al Run e lo annuncia con `changed`.

## La disposizione è cambiata: la città salva.
signal changed
## E sullo Smistatore programmabile con la cella in alto a sinistra in `origin` (§6.4): la città
## apre il pannello delle regole.
signal sorter_asked(origin: Vector2i)
## E sulla Centralina di spedizione: la città apre il pannello delle regole (§5.3).
signal hub_asked

## Fin dove si arriva col pezzo in mano, in metri (§6.1): uguale in ogni livello.
const REACH := 7.0
## Da quanto vicino un pezzo piazzato mostra le sue frecce.
const LOOK_CLOSE := 3.5
## Il segno sull'anteprima: ci sta o no.
const OK_SIGN := "✓"
const NO_SIGN := "✗"
## Quanto dura il lampo rosso di un pezzo che non può ruotare.
const FLASH_SECONDS := 0.35
const GRID_SHADER := preload("res://assets/shaders/build_grid.gdshader")
const OK_GREEN := Color(0.3, 0.9, 0.4, 0.45)
const NO_RED := Color(0.95, 0.25, 0.2, 0.45)

var run: Run
## Il pezzo in mano (un id di `Machines`), vuoto a mani vuote, e il verso dell'anteprima.
var held_id := ""
var held_turns := 0
## Se la modalità costruzione è accesa: sta nel Run, così la leggono anche mazzetto, banco, Album
## ed espositori.
var building: bool:
	get:
		return run != null and run.building
	set(on):
		if run != null:
			run.building = on
## La cella mirata adesso (`BackroomLayout.NOWHERE` se non ne miri una) e se l'anteprima ci sta.
var aimed := BackroomLayout.NOWHERE
var preview_ok := false
## Per i test: una cella mirata che prende il posto dello sguardo (`NOWHERE` per guardare
## davvero), e la cella dove si è in piedi.
var aim_override := BackroomLayout.NOWHERE
var standing_override := BackroomLayout.NOWHERE

## La merce che si muove sui nastri e nei macchinari, e gli sbustatori (§6.7).
var goods: BackroomGoods
## I rumori dei macchinari (§10.3).
var sounds: MachineSounds

var _pieces: Node3D
## Le viste dei pezzi piazzati, per pezzo.
var _views := {}
## I macchinari piazzati, senza i nastri, e che cosa stanno facendo: le loro parti si muovono con la
## simulazione (`_move_machines`).
var _models := {}
var _works: MachineWorks
## La E delle cassette carte, per pezzo: si accende quando c'è qualcosa da prendere.
var _box_uses := {}
## Com'è ogni pezzo che si vede (cella, verso, curva, incastri): se non cambia, la sua vista resta.
var _looks := {}
var _shown_version := -1
var _shown_level := -1
var _grid: MeshInstance3D
var _grid_material: ShaderMaterial
var _ghost: Node3D
var _ghost_key := ""
var _ghost_arrows: Node3D
var _look_arrows: Node3D
var _look_piece: BackroomLayout.Piece
var _ok_material: StandardMaterial3D
var _no_material: StandardMaterial3D
## Stendendo i nastri: il tasto è premuto e quale cella è stata l'ultima.
var _laying := false
var _laid_last := BackroomLayout.NOWHERE
var _laid_any := false
var _hint: Label


## Disegna la disposizione del Run `p_run`.
func setup(p_run: Run) -> void:
	run = p_run
	_pieces = Node3D.new()
	_pieces.name = "Pieces"
	add_child(_pieces)
	_ok_material = _ghost_material(OK_GREEN)
	_no_material = _ghost_material(NO_RED)
	_build_grid()
	_build_hint()
	goods = BackroomGoods.new()
	goods.name = "Goods"
	add_child(goods)
	goods.setup(run)
	sounds = MachineSounds.new()
	sounds.name = "Sounds"
	add_child(sounds)
	sounds.setup(run)
	_sync_pieces()


## Prende in mano il pezzo `id` dei Pezzi da montare (dal tablet). False se non ne hai o adesso
## non si costruisce.
func hold(id: String) -> bool:
	if run == null or not run.can_build() or run.part_count(id) <= 0:
		return false
	if held_id != id:
		held_turns = 0
	held_id = id
	_laying = false
	# Preso da fuori, la modalità si accende entrando nel retrobottega (`_process`).
	building = can_build_here()
	return true


## Accende o spegne la modalità costruzione (dal tablet, o Q a mani vuote); spegnendola si rimette
## via il pezzo in mano. Restituisce se adesso è accesa: fuori dal retrobottega o di giorno no.
func set_building(on: bool) -> bool:
	building = on and can_build_here()
	if not building and is_holding():
		put_away()
	return building


## Se adesso si può costruire: di sera, stando nel retrobottega.
func can_build_here() -> bool:
	return run != null and run.can_build() and _in_room()


## Rimette via il pezzo in mano (Q): resta nei Pezzi da montare, e la modalità resta accesa.
func put_away() -> void:
	var laid := _laying and _laid_any
	held_id = ""
	_laying = false
	_laid_any = false
	if laid:
		changed.emit()


## Se c'è un pezzo in mano.
func is_holding() -> bool:
	return not held_id.is_empty()


## Clic: piazza il pezzo in mano sulla cella mirata; con un nastro comincia a stenderlo.
## Restituisce se ha piazzato qualcosa.
func press_place() -> bool:
	if held_id.is_empty() or aimed == BackroomLayout.NOWHERE:
		return false
	var data := Machines.find(held_id)
	if data.belt:
		_laying = true
		_laid_last = aimed
		_laid_any = _lay_belt(aimed, held_turns)
		return _laid_any
	var piece := run.place_part(held_id, BackroomLayout.origin_for(data, aimed, held_turns),
			held_turns, _standing())
	if piece == null:
		return false
	_after_use()
	changed.emit()
	return true


## Il clic è lasciato: finisce di stendere i nastri.
func release_place() -> void:
	if not _laying:
		return
	_laying = false
	if _laid_any:
		changed.emit()
	_laid_any = false
	_after_use()


## R: ruota il pezzo piazzato mirato o, se non ne miri uno, l'anteprima. False se il pezzo
## mirato girato non ci sta (e allora lampeggia rosso) o la modalità costruzione è spenta.
func press_rotate() -> bool:
	var piece := _aimed_piece() if building else null
	if piece != null:
		if run.rotate_part(aimed, _standing()):
			changed.emit()
			return true
		_flash(piece)
		return false
	if held_id.is_empty():
		return false
	held_turns = (held_turns + 1) % 4
	return true


## Clic destro: smonta il pezzo mirato e lo rimette nei Pezzi da montare. Restituisce il suo id;
## vuoto, senza toccare niente, fuori dalla modalità costruzione.
func press_dismantle() -> String:
	if not building or aimed == BackroomLayout.NOWHERE:
		return ""
	var id := run.dismantle(aimed)
	if not id.is_empty():
		changed.emit()
	return id


## Quanti pezzi si vedono (per i test).
func shown_pieces() -> int:
	return _views.size()


## La vista del pezzo sulla cella `cell` (per i test); null se non c'è.
func view_at(cell: Vector2i) -> Node3D:
	var piece := run.layout.piece_at(cell)
	return _views.get(piece) as Node3D if piece != null else null


## Se la griglia per terra si vede (per i test).
func grid_shown() -> bool:
	return _grid.visible


## L'anteprima del pezzo in mano, se si vede (per i test).
func ghost() -> Node3D:
	return _ghost if _ghost != null and _ghost.visible else null


## Le frecce del pezzo piazzato guardato da vicino, se si vedono (per i test).
func look_arrows() -> Node3D:
	return _look_arrows if _look_arrows != null and _look_arrows.visible else null


func _unhandled_input(event: InputEvent) -> void:
	if run == null or not _active():
		if event.is_action_released("build_place"):
			release_place()
		return
	var once: bool = Settings.get_value("once_belts")
	if event.is_action_pressed("build_place") and is_holding():
		get_viewport().set_input_as_handled()
		if once and _laying:
			release_place()
		else:
			press_place()
	elif event.is_action_released("build_place") and not once:
		release_place()
	elif event.is_action_pressed("build_remove"):
		if not press_dismantle().is_empty():
			get_viewport().set_input_as_handled()
	elif event.is_action_pressed("rotate"):
		press_rotate()
	elif event.is_action_pressed("put_away") and (is_holding() or building):
		get_viewport().set_input_as_handled()
		if is_holding():
			put_away()
		else:
			set_building(false)


func _process(_delta: float) -> void:
	if run == null:
		return
	if is_holding() and (run.part_count(held_id) <= 0 and not _laying or not run.can_build()):
		put_away()
	# Uscendo dal retrobottega si spegne; rientrando con un pezzo ancora in mano si riaccende.
	building = can_build_here() and (building or is_holding())
	_sync_pieces()
	_move_machines()
	for piece: BackroomLayout.Piece in _box_uses:
		(_box_uses[piece] as Interactable).enabled = not building and not piece.collected().is_empty()
	_update_aim()
	if _laying and Settings.get_value("once_belts") and not _active():
		# "Premi una volta": uscendo dal retrobottega il nastro finisce lì.
		release_place()
	if _laying and aimed != BackroomLayout.NOWHERE and aimed != _laid_last:
		_lay_towards(aimed)
	_show_ghost()
	_show_look_arrows()
	_show_hint()


# --- dove guardi ---------------------------------------------------------------------------

## Se adesso il giocatore può costruire: di sera, nel retrobottega, coi comandi in mano.
func _active() -> bool:
	if not run.can_build():
		return false
	if aim_override != BackroomLayout.NOWHERE:
		return true
	var player := _player()
	return player != null and not player.locked and not player.cursor_free and _in_room()


## Se il giocatore è nel retrobottega, anche col tablet aperto o fermo a un pannello.
func _in_room() -> bool:
	if aim_override != BackroomLayout.NOWHERE:
		return true
	var player := _player()
	return player != null \
			and Backroom.in_room(run.backroom_level, Backroom.cell_at(to_local(player.global_position)))


func _update_aim() -> void:
	aimed = BackroomLayout.NOWHERE
	if not _active():
		return
	if aim_override != BackroomLayout.NOWHERE:
		aimed = aim_override
		return
	var camera := get_viewport().get_camera_3d()
	var player := _player()
	if camera == null or player == null:
		return
	var from := camera.global_position
	var direction := -camera.global_basis.z
	var to := from + direction * (REACH + 2.0)
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	var point := Vector3.INF
	if not hit.is_empty() and (hit.collider as Object).has_meta("backroom_cell"):
		point = hit.position
		aimed = (hit.collider as Object).get_meta("backroom_cell")
	else:
		# Il pavimento della stanza: dove lo sguardo lo tocca, se un muro non è più vicino.
		var floor_y := global_position.y
		if direction.y > -0.01:
			return
		var t := (floor_y - from.y) / direction.y
		point = from + direction * t
		if not hit.is_empty() and from.distance_to(hit.position) < t - 0.05:
			return
		aimed = Backroom.cell_at(to_local(point))
	var flat := Vector2(point.x - player.global_position.x, point.z - player.global_position.z)
	if flat.length() > REACH or not Backroom.in_room(run.backroom_level, aimed):
		aimed = BackroomLayout.NOWHERE


## La cella dove sei in piedi, se sei nel retrobottega.
func _standing() -> Vector2i:
	if standing_override != BackroomLayout.NOWHERE:
		return standing_override
	var player := _player()
	if player == null:
		return BackroomLayout.NOWHERE
	var cell := Backroom.cell_at(to_local(player.global_position))
	return cell if Backroom.in_room(run.backroom_level, cell) else BackroomLayout.NOWHERE


func _aimed_piece() -> BackroomLayout.Piece:
	return run.layout.piece_at(aimed) if aimed != BackroomLayout.NOWHERE else null


func _player() -> Player:
	return get_tree().get_first_node_in_group(Player.GROUP) as Player if is_inside_tree() else null


# --- i nastri ------------------------------------------------------------------------------

## Stende i nastri dall'ultima cella fino a `cell`, una cella accanto all'altra: ognuno guarda
## verso il prossimo, e quello prima si gira verso di lui.
func _lay_towards(cell: Vector2i) -> void:
	var previous := _laid_last
	for step in BackroomLayout.steps_between(_laid_last, cell):
		var turns := BackroomLayout.turns_of(step - previous)
		run.turn_belt(previous, turns)
		held_turns = turns
		if _lay_belt(step, turns):
			_laid_any = true
		previous = step
	_laid_last = cell


## Un nastro sulla cella `cell` col verso `turns`: se c'è già un nastro lo gira, altrimenti ne
## piazza uno dai Pezzi da montare. False se lì non ci va.
func _lay_belt(cell: Vector2i, turns: int) -> bool:
	var there := run.layout.piece_at(cell)
	if there != null:
		return there.data().belt and run.turn_belt(cell, turns)
	return run.place_part(held_id, cell, turns, _standing()) != null


## Finiti i pezzi di quel tipo, mani vuote (§6.1).
func _after_use() -> void:
	if run.part_count(held_id) <= 0:
		put_away()


# --- cosa si vede --------------------------------------------------------------------------

## Ridisegna i pezzi quando la disposizione cambia. Si rifanno solo quelli cambiati (un nastro
## anche quando i vicini gli cambiano la curva o gli incastri): nel capannone sono centinaia.
func _sync_pieces() -> void:
	if run.layout.version == _shown_version and run.backroom_level == _shown_level:
		return
	_shown_version = run.layout.version
	_shown_level = run.backroom_level
	var old := _views
	var old_looks := _looks
	_views = {}
	_models.clear()
	_looks = {}
	for piece in run.layout.pieces:
		var look := [piece.origin, piece.turns,
				run.layout.belt_shape(piece) if piece.data().belt else 0,
				run.layout.belt_joints(piece) if piece.data().belt else []]
		_looks[piece] = look
		if old_looks.get(piece) == look:
			_views[piece] = old[piece]
			old.erase(piece)
	for piece: BackroomLayout.Piece in old:
		_box_uses.erase(piece)
		_pieces.remove_child(old[piece])
		(old[piece] as Node).queue_free()
	for piece in run.layout.pieces:
		if not _views.has(piece):
			_views[piece] = _view_of(piece)
			_pieces.add_child(_views[piece])
		if _views[piece] is MachineModel:
			_models[piece] = _views[piece]
	_resize_grid()


## Le parti mobili seguono la simulazione, interpolate tra un tick e l'altro come la merce; da fuori non si
## vedono e stanno ferme.
func _move_machines() -> void:
	if not goods.is_drawing():
		return
	if _works == null or _works.layout != run.layout:
		_works = MachineWorks.new(run.layout)
	var fraction := goods.tick_fraction()
	MachineView.run_belts((run.tick_count + fraction) * TickClock.TICK_SECONDS)
	var camera := get_viewport().get_camera_3d()
	var frustum: Array[Plane] = camera.get_frustum() if camera != null else ([] as Array[Plane])
	for piece: BackroomLayout.Piece in _models:
		var model: MachineModel = _models[piece]
		if not _in_view(model, piece.data(), frustum):
			continue
		if piece.id == BackroomSim.ARM_ID:
			model.show_tier(run.upgrade_level(Upgrades.ARM_SPEED_ID))
		elif piece.id == BackroomSim.RARITY_SORTER_ID:
			model.show_threshold(piece.threshold)
		model.follow(run.tick_count, fraction, _works.is_busy(piece), MachineWorks.progress(piece), _works.side(piece))


## Se il macchinario `model` può essere nell'inquadratura `frustum`: gli altri stanno fermi, muoverne le parti
## costerebbe per niente. Quando tornano in vista riprendono dal punto giusto (`MachineModel.follow`).
static func _in_view(model: Node3D, data: MachineData, frustum: Array[Plane]) -> bool:
	var reach := Vector2(data.footprint).length() * Backroom.CELL / 2.0 + data.height
	var at := model.global_position
	for side in frustum:
		if side.distance_to(at) > reach:
			return false
	return true


func _view_of(piece: BackroomLayout.Piece) -> Node3D:
	var data := piece.data()
	var view := MachineView.build(data, run.layout.belt_shape(piece), run.layout.belt_joints(piece)) \
			if data.belt else MachineView.build(data)
	MachineView.drop_shadows(view)
	view.position = MachineView.center(data, piece.origin, piece.turns)
	view.rotation.y = MachineView.yaw(piece.turns)
	if not data.belt:
		var solid := MachineView.body(data)
		solid.set_meta("backroom_cell", piece.origin)
		view.add_child(solid)
		if piece.id in [BackroomSim.CARD_BOX_ID, BackroomSim.DESK_ID]:
			var use := Interactable.new()
			use.name = "Interactable"
			use.prompt_key = "TAKE_CARD_BOX"
			use.interacted.connect(func(_by: Node) -> void: take_card_box(piece.origin))
			solid.add_child(use)
			_box_uses[piece] = use
		elif piece.id == BackroomSim.RARITY_SORTER_ID:
			var use := Interactable.new()
			use.name = "Interactable"
			use.prompt_key = "SORTER_THRESHOLD"
			use.prompt_args = [tr(CardSetData.RARITY_KEYS[piece.threshold])]
			use.interacted.connect(func(_by: Node) -> void:
				cycle_sorter_threshold(piece.origin)
				use.prompt_args = [tr(CardSetData.RARITY_KEYS[piece.threshold])])
			solid.add_child(use)
		elif piece.id == BackroomSim.PROGRAMMABLE_SORTER_ID:
			var use := Interactable.new()
			use.name = "Interactable"
			use.prompt_key = "SORTER_RULES"
			use.interacted.connect(func(_by: Node) -> void: sorter_asked.emit(piece.origin))
			solid.add_child(use)
		elif piece.id == BackroomSim.SHIPPING_HUB_ID:
			var use := Interactable.new()
			use.name = "Interactable"
			use.prompt_key = "HUB_RULES"
			use.interacted.connect(func(_by: Node) -> void: hub_asked.emit())
			solid.add_child(use)
	return view


## E sullo smistatore per rarità di `origin`: la soglia passa alla rarità dopo (§6.4).
## Restituisce la nuova; -1 se lì non c'è uno smistatore.
func cycle_sorter_threshold(origin: Vector2i) -> int:
	var threshold := run.cycle_sorter_threshold(origin)
	if threshold >= 0:
		changed.emit()
	return threshold


## E sulla cassetta carte o sulla scrivania di `origin`: le sue carte vanno nel mazzetto in mano (§7.4).
## Restituisce quante.
func take_card_box(origin: Vector2i) -> int:
	var count := run.take_card_box(origin)
	if count > 0:
		changed.emit()
	return count


func _show_ghost() -> void:
	var show := is_holding() and aimed != BackroomLayout.NOWHERE
	_grid.visible = show
	if not show:
		if _ghost != null:
			_ghost.visible = false
		preview_ok = false
		return
	var data := Machines.find(held_id)
	var origin := BackroomLayout.origin_for(data, aimed, held_turns)
	var there := run.layout.piece_at(aimed)
	if data.belt and _laying:
		preview_ok = true
	elif data.belt and there != null and there.data().belt:
		# Su un nastro già piazzato il clic lo gira: si può.
		preview_ok = true
	else:
		preview_ok = run.can_place(held_id, origin, held_turns, _standing())
	var key := "%s|%d" % [held_id, int(preview_ok)]
	if key != _ghost_key or _ghost == null:
		_ghost_key = key
		if _ghost != null:
			_ghost.queue_free()
		_ghost = MachineView.build(data)
		_ghost.name = "Ghost"
		if _ghost is MachineModel:
			(_ghost as MachineModel).show_tier(run.upgrade_level(Upgrades.ARM_SPEED_ID))
		for mesh: MeshInstance3D in _ghost.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = _ok_material if preview_ok else _no_material
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_ghost_arrows = MachineView.arrows(data)
		_ghost.add_child(_ghost_arrows)
		# Se ci sta lo dice anche un segno, non solo il verde o il rosso (§10.2).
		var mark := MachineView.sign_text(OK_SIGN if preview_ok else NO_SIGN, data.height + 0.35, 110)
		mark.name = "Sign"
		_ghost.add_child(mark)
		add_child(_ghost)
	_ghost.visible = true
	_ghost.position = MachineView.center(data, origin, held_turns) + Vector3(0, 0.02, 0)
	_ghost.rotation.y = MachineView.yaw(held_turns)
	var center := Backroom.cell_center(aimed)
	_grid_material.set_shader_parameter("center", Vector2(center.x, center.z))


## Le frecce del pezzo piazzato che guardi da vicino (a mani vuote, o con un altro pezzo).
func _show_look_arrows() -> void:
	var piece := _aimed_piece()
	var near := piece != null and not piece.data().belt and _close_to(piece)
	if not near:
		if _look_arrows != null:
			_look_arrows.visible = false
		_look_piece = null
		return
	if piece != _look_piece or _look_arrows == null:
		_look_piece = piece
		if _look_arrows != null:
			_look_arrows.queue_free()
		_look_arrows = MachineView.arrows(piece.data())
		# Il nome: i macchinari si somigliano, e li distinguerebbe solo il colore (§10.2).
		var plate := MachineView.sign_text(tr(piece.data().name_key), piece.data().height + 0.3)
		plate.name = "Plate"
		_look_arrows.add_child(plate)
		add_child(_look_arrows)
	_look_arrows.visible = true
	_look_arrows.position = MachineView.center(piece.data(), piece.origin, piece.turns)
	_look_arrows.rotation.y = MachineView.yaw(piece.turns)


func _close_to(piece: BackroomLayout.Piece) -> bool:
	if aim_override != BackroomLayout.NOWHERE:
		return true
	var player := _player()
	if player == null:
		return false
	var at := to_global(MachineView.center(piece.data(), piece.origin, piece.turns))
	return Vector2(at.x - player.global_position.x, at.z - player.global_position.z).length() \
			<= LOOK_CLOSE


## Il lampo rosso di un pezzo che non può ruotare.
func _flash(piece: BackroomLayout.Piece) -> void:
	var view := _views.get(piece) as Node3D
	if view == null or view.has_node("No"):
		return
	var no := MachineView.sign_text(NO_SIGN, piece.data().height + 0.35, 110)
	no.name = "No"
	view.add_child(no)
	for mesh: MeshInstance3D in view.find_children("*", "MeshInstance3D", true, false):
		mesh.set_meta("flash_material", mesh.material_override)
		mesh.material_override = _no_material
	get_tree().create_timer(FLASH_SECONDS).timeout.connect(func() -> void:
		if not is_instance_valid(view):
			return
		view.remove_child(no)
		no.queue_free()
		for mesh: MeshInstance3D in view.find_children("*", "MeshInstance3D", true, false):
			if mesh.has_meta("flash_material"):
				mesh.material_override = mesh.get_meta("flash_material")
				mesh.remove_meta("flash_material"))


func _ghost_material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return material


func _build_grid() -> void:
	_grid = MeshInstance3D.new()
	_grid.name = "Grid"
	_grid.mesh = PlaneMesh.new()
	_grid_material = ShaderMaterial.new()
	_grid_material.shader = GRID_SHADER
	_grid_material.set_shader_parameter("cell", Backroom.CELL)
	_grid.material_override = _grid_material
	_grid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_grid.visible = false
	add_child(_grid)
	_resize_grid()


## La griglia copre la stanza del livello che hai.
func _resize_grid() -> void:
	if _grid == null:
		return
	var size := Backroom.size(run.backroom_level)
	(_grid.mesh as PlaneMesh).size = size
	var middle := Vector2(Backroom.center_x(run.backroom_level), -size.y / 2.0)
	_grid.position = Vector3(middle.x, 0.025, middle.y)
	_grid_material.set_shader_parameter("offset", middle)


## Il promemoria della modalità costruzione: che è accesa, cosa fanno i tasti e, col pezzo in mano, il
## suo nome e quanti ne restano.
func _build_hint() -> void:
	var layer := CanvasLayer.new()
	layer.name = "BuildHud"
	add_child(layer)
	_hint = Cartoleria.ink_label(18, Color.WHITE)
	_hint.name = "Hint"
	_hint.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	_hint.add_theme_constant_override("outline_size", 6)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.anchor_left = 0.5
	_hint.anchor_right = 0.5
	_hint.anchor_top = 1.0
	_hint.anchor_bottom = 1.0
	# Sopra le tasche, e stretto: ai lati ci sono il Foglietto e i sottotitoli.
	_hint.offset_top = -PocketsHud.HEIGHT
	_hint.offset_bottom = -PocketsHud.HEIGHT
	_hint.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hint.custom_minimum_size.x = 340
	_hint.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_hint.visible = false
	layer.add_child(_hint)


func _show_hint() -> void:
	var player := _player()
	# Resta anche col tablet aperto; sotto i pannelli che fermano il giocatore no.
	_hint.visible = building and player != null and not player.locked
	if not _hint.visible:
		return
	if not is_holding():
		_hint.text = "%s\n%s" % [tr("BUILD_MODE"), tr("BUILD_MODE_KEYS_HINT") % [
				InputKeys.label_for("rotate"), InputKeys.label_for("build_remove"),
				InputKeys.label_for("put_away")]]
		return
	var data := Machines.find(held_id)
	_hint.text = "%s\n%s ×%d\n%s" % [tr("BUILD_MODE"), tr(data.name_key), run.part_count(held_id),
			tr("BUILD_KEYS_ONCE_HINT" if Settings.get_value("once_belts") else "BUILD_KEYS_HINT") % [
			InputKeys.label_for("build_place"), InputKeys.label_for("rotate"),
			InputKeys.label_for("put_away"), InputKeys.label_for("build_remove")]]
