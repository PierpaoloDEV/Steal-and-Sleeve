class_name Workbench
extends Node3D
## Il banco da lavoro del retrobottega (SPEC §6.2): di giorno e di sera ci si siede e si
## aprono a mano le bustine del Deposito. Finite quelle sfuse, "[E] Apri un box" ne tira fuori 12 da un box (§3.6).
## - **Lo strappo:** la bustina arriva davanti; trascinando il mouse verso destra la pellicola
##   resiste un attimo, poi cede e si strappa da sola insieme al suono. Un clic secco fa lo
##   strappo da solo.
## - Le carte scoperte si distribuiscono ai lati; quelle coperte (il jolly Raro o superiore,
##   lo slot raro, tutte e 5 in una Bustina d'oro) fanno la **scalata**: le stelle si
##   accendono una alla volta con la nota che sale, poi la carta si gira con l'enfasi della
##   sua rarità. Con più bustine insieme le carte scoperte piovono nel vassoio.
## - Un clic manda tutto nel **vassoio** e arriva la bustina dopo. Dal vassoio, in piedi,
##   di giorno e di sera, **E** prende tutte le carte come **mazzetto** e **F** lo posa.
## - **La raffica:** con Mani da prestigiatore 2, tenendo premuto Spazio (l'azione `burst`) le bustine si aprono
##   da sole; si ferma sulle carte dalla soglia delle impostazioni in su e sempre sulla
##   Bustina d'oro, e riparte lasciando e ripremendo Spazio.
## - **L'apertura automatica:** un tasto (l'azione `auto_open`) la accende e la spegne, e resta
##   salvata nelle impostazioni. Fa i due clic al posto del giocatore, col ritmo di chi clicca; dove
##   si ferma la raffica aspetta un clic vero, poi riparte da sola.
## Quali carte, in che ordine e con che tempi lo dice `PackOpening`; le carte sono già nel
## vassoio del Run appena la bustina si strappa (`Run.open_packs`), quindi alzarsi a metà, o
## ricaricare, non perde niente. **E** fa alzare.
## L'aspetto del banco sta nella scena visiva `workbench.tscn` coi suoi segnaposto (§12.6).

## Ci si è seduti al banco / ci si è alzati.
signal seated
signal stood_up

enum State { IDLE, ARRIVING, TEAR, OPENING, SHOWN, EMPTY }

const SCENE := preload("res://scenes/home/visual/workbench.tscn")
const PACK_MESH := preload("res://assets/meshes/pack.tres")
## Quanto è alta la striscia che si strappa in cima alla bustina: nel modello c'è un taglio lì.
const STRIP := 0.0286
const CARD_SHADER := preload("res://assets/shaders/card_holo_3d.gdshader")
const RAYS_SHADER := preload("res://assets/shaders/bench_rays.gdshader")
## La carta nel mondo, larga 20 cm con le proporzioni della carta (§7.2).
const CARD_SIZE := Vector2(0.2, 0.2 * 716.0 / 512.0)
## Quanto bisogna tirare prima che la pellicola ceda (da 0 a 1 dello strappo) e quanti pixel
## di mouse verso destra fanno tutta la bustina.
const TEAR_GIVE := 0.25
const TEAR_PIXELS := 260.0
## Un clic: il mouse si è mosso meno di così tra premere e lasciare.
const CLICK_PIXELS := 8.0
## Secondi dello strappo, una volta che la pellicola ha ceduto.
const TEAR_SECONDS := 0.2
## Quante carte si vedono impilate nel vassoio e quante bustine nella cassetta.
const TRAY_PILE := 30
const CRATE_PILE := 10
## Per rarità (§6.2): durata del giro della carta, attesa dopo la rivelazione, quanti
## brillantini, scossa e raggi. Sotto l'Ultra rara corrono con Mani da prestigiatore.
const FLIP_SECONDS: Array[float] = [0.2, 0.2, 0.24, 0.3, 0.36, 0.5]
const HOLD_SECONDS: Array[float] = [0.1, 0.12, 0.25, 0.7, 1.1, 2.2]
const SPARKS: Array[int] = [0, 6, 18, 45, 90, 220]
const SPARK_FORCE: Array[float] = [0.0, 0.35, 0.5, 0.8, 1.1, 1.5]
const SHAKE: Array[float] = [0.0, 0.0, 0.0, 0.008, 0.016, 0.03]
const RAYS_POWER: Array[float] = [0.0, 0.0, 0.0, 0.4, 0.5, 0.6]
const GLOW: Array[float] = [0.0, 0.0, 0.5, 0.8, 1.1, 1.5]
## Quanto si scurisce il banco prima di girare una carta (1 niente, 0 buio).
const DARK: Array[float] = [1.0, 1.0, 1.0, 0.4, 0.22, 0.1]
## Con "riduci i lampi" (§10.2): quanto resta di luce e raggi, e il buio più fondo.
const SOFT_LIGHT := 0.3
const SOFT_DARK := 0.6
const GOLD := Color(1.0, 0.84, 0.35)
## Dopo quante aperture a mano si suggerisce l'apertura automatica, una volta sola.
const TIP_AFTER := 5

var run: Run
var state := State.IDLE
## Le bustine in apertura adesso, con le loro regole.
var opening: PackOpening = null
## La raffica si è fermata: per ripartire si lascia e si ripreme Spazio.
var need_release := false
## Con "premi una volta" (§10.2): la raffica è accesa.
var _burst_on := false
## Da quanti secondi si aspetta un clic: l'apertura automatica lo fa lei dopo un po'.
var _idle := 0.0
## Quante volte si è aperto a mano, senza raffica né apertura automatica.
var _by_hand := 0

var _player: Player
var _camera: Camera3D
## Dove sta la camera seduti, nel mondo: le carte si mettono davanti a questa.
var _view := Transform3D.IDENTITY
## Ogni volta che ci si siede o ci si alza cambia: le attese di prima non fanno più niente.
var _session := 0
var _tear := 0.0
var _tear_auto := false
var _grab := false
var _drag := Vector2.ZERO
var _pack_nodes: Array[Node3D] = []
## Le carte sul banco, aperte o coperte, fino al clic che le manda nel vassoio.
var _card_nodes: Array[Node3D] = []
## Le carte che ci sono già nel giro delle scalate.
var _finished: Array[Node3D] = []
var _tray_nodes: Array[Node3D] = []
var _crate_nodes: Array[Node3D] = []
var _flying := 0
var _shown_deposit := -1
## Alzati con E: finché E resta premuto il banco non si riusa, se no il giocatore si risiede.
var _wait_release := false
var _shaking := 0.0
var _visual: Node3D
var _table_use: Interactable
var _take_use: Interactable
var _put_use: Interactable
var _sounds: BenchSounds
var _glow: OmniLight3D
var _rays: MeshInstance3D
var _dim: MeshInstance3D
var _hud: CanvasLayer
var _hint: Label
var _tip: PanelContainer
var _tip_text: Label
var _left: Label
var _banner: PanelContainer
var _banner_name: Label
var _banner_info: Label
var _star_mesh: Mesh


## Mette il banco nella scena col Run della partita.
func setup(p_run: Run) -> void:
	run = p_run
	_visual = SCENE.instantiate()
	_visual.name = "Visual"
	add_child(_visual)
	_table_use = _add_use(_visual.get_node("Table"), "OPEN_PACKS", _on_table_used)
	_table_use.prompt_note = radar_note
	_take_use = _add_use(_visual.get_node("Tray"), "TAKE_BUNDLE", _on_tray_taken)
	_take_use.prompt_note = _put_note
	_put_use = _add_use(_visual.get_node("Tray"), "PUT_BACK_BUNDLE", _on_bundle_put)
	_put_use.name = "PutBundle"
	_put_use.input_action = "grab"
	_sounds = BenchSounds.new()
	_sounds.name = "Sounds"
	add_child(_sounds)
	_camera = Camera3D.new()
	_camera.name = "Camera"
	add_child(_camera)
	_build_effects()
	_build_hud()
	_star_mesh = _make_star()
	CardArt.art_ready.connect(_on_art_ready)
	_sync()


## Se si è seduti al banco.
func is_seated() -> bool:
	return state != State.IDLE


## Il testo del suggerimento in basso, mentre si è seduti.
func hint_text() -> String:
	return _hint.text if _hint != null else ""


## Se si vede il suggerimento dell'apertura automatica.
func tip_shown() -> bool:
	return _tip.visible


## Quante carte si vedono adesso nel vassoio.
func tray_shown() -> int:
	return _tray_nodes.size()


## Si siede al banco: i comandi passano al banco, il mouse si vede e arriva la prima bustina.
func sit(player: Player) -> void:
	if is_seated() or not run.can_open_packs():
		return
	_player = player
	_session += 1
	var stand := _marker("StandSpot")
	player.lock()
	player.global_position = Vector3(stand.x, player.global_position.y, stand.z)
	player.velocity = Vector3.ZERO
	player.face(_marker("LookSpot"))
	var player_camera := player.get_viewport().get_camera_3d()
	_view = Transform3D(Basis.IDENTITY, _marker("ViewSpot")).looking_at(_marker("LookSpot"))
	_camera.global_transform = player_camera.global_transform if player_camera != null else _view
	_camera.fov = player_camera.fov if player_camera != null else 70.0
	_camera.make_current()
	create_tween().tween_property(_camera, "global_transform", _view, 0.35) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	need_release = false
	_burst_on = false
	_hud.visible = true
	state = State.ARRIVING
	seated.emit()
	_bring_packs()


## Si alza: quello che era sul banco è già nel vassoio (lo dice il Run), qui si toglie solo
## dalla vista.
func stand_up() -> void:
	if not is_seated():
		return
	_wait_release = true
	_session += 1
	_clear_table()
	_calm()
	state = State.IDLE
	opening = null
	_hud.visible = false
	_tip.visible = false
	_camera.clear_current(true)
	if _player != null:
		_player.unlock()
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	stood_up.emit()
	_sync()


func _process(delta: float) -> void:
	if run == null:
		return
	_sync()
	if not is_seated():
		return
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not get_tree().paused \
			and DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_shaking = move_toward(_shaking, 0.0, delta * 0.05)
	_camera.h_offset = randf_range(-1.0, 1.0) * _shaking
	_camera.v_offset = randf_range(-1.0, 1.0) * _shaking
	var tilt := 0.0
	var size := get_viewport().get_visible_rect().size
	if size.x > 0.0:
		tilt = clampf(get_viewport().get_mouse_position().x / size.x - 0.5, -0.5, 0.5)
	for node in _card_nodes:
		((node.get_node("Face") as MeshInstance3D).material_override as ShaderMaterial) \
				.set_shader_parameter("tilt", tilt)
	_idle += delta
	match state:
		State.TEAR:
			if (bursting() or _auto_clicks(PackOpening.AUTO_TEAR_SECONDS)) and not _tear_auto:
				_give()
			if _tear_auto:
				_tear = minf(1.0, _tear + delta * _speed() / TEAR_SECONDS)
			_show_tear()
			if _tear >= 1.0:
				_open()
		State.SHOWN:
			if bursting() or (_auto_clicks(PackOpening.AUTO_LOOK_SECONDS) and not _auto_stopped()):
				collect()
	_hint.text = _hint_for_state()


func _unhandled_input(event: InputEvent) -> void:
	if not is_seated():
		return
	if event.is_action_pressed("interact"):
		get_viewport().set_input_as_handled()
		stand_up()
	elif event.is_action_pressed("burst"):
		# Lasciato e ripremuto: la raffica riparte.
		_burst_on = need_release or not _burst_on
		need_release = false
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("auto_open"):
		get_viewport().set_input_as_handled()
		toggle_auto()
	elif event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		get_viewport().set_input_as_handled()
		if event.is_pressed():
			press()
		else:
			release()
	elif event is InputEventMouseMotion:
		drag((event as InputEventMouseMotion).relative)


## Il tasto del mouse premuto: afferra la bustina, o manda tutto nel vassoio.
func press() -> void:
	match state:
		State.TEAR:
			_grab = true
			_drag = Vector2.ZERO
		State.SHOWN:
			collect()


## Il mouse si muove di `relative` pixel: tenendo la bustina, verso destra la si strappa.
func drag(relative: Vector2) -> void:
	if state != State.TEAR or not _grab:
		return
	_drag += relative
	_tear = clampf(_drag.x / TEAR_PIXELS, _tear, TEAR_GIVE)
	if _tear >= TEAR_GIVE:
		_give()


## Il tasto del mouse lasciato: se non si era mosso è un clic secco, e strappa da solo.
func release() -> void:
	if state == State.TEAR and _grab:
		_grab = false
		if _drag.length() < CLICK_PIXELS:
			_give()


## Se adesso si apre a raffica: Spazio tenuto premuto, con Mani da prestigiatore 2, e la
## raffica non si è fermata.
func bursting() -> bool:
	return is_seated() and _burst_wanted() and not need_release \
			and PackOpening.can_burst(run.sleight_level)


## Se si chiede la raffica: il tasto tenuto giù o, con "premi una volta" (§10.2), acceso.
func _burst_wanted() -> bool:
	return _burst_on if Settings.get_value("once_burst") else Input.is_action_pressed("burst")


## Accende o spegne l'apertura automatica; la scelta resta nelle impostazioni.
func toggle_auto() -> void:
	_idle = 0.0
	_tip.visible = false
	Settings.set_value("auto_open", not Settings.get_value("auto_open"))
	# Chi l'ha trovata da solo non ha bisogno del suggerimento.
	Settings.set_value("auto_open_tip", true)


## Se l'apertura automatica fa adesso il clic che si aspetta da `_idle` secondi. La pausa segue la
## velocità di Mani da prestigiatore, come le animazioni.
func _auto_clicks(pause: float) -> bool:
	return Settings.get_value("auto_open") and _idle >= pause / _speed()


## Se sulle carte mostrate l'apertura automatica aspetta un clic vero, come la raffica.
func _auto_stopped() -> bool:
	return opening != null and opening.stops_burst(burst_stop())


## Il clic a carte mostrate: tutto nel vassoio e arriva la bustina dopo.
func collect() -> void:
	if state != State.SHOWN:
		return
	state = State.ARRIVING
	_calm()
	for i in _card_nodes.size():
		_to_tray(_card_nodes[i], i * 0.03)
	_card_nodes.clear()
	_finished.clear()
	if await _wait(0.16 / _speed()):
		_bring_packs()


## La soglia della raffica, dalle impostazioni (§6.2).
static func burst_stop() -> CardSetData.Rarity:
	return Settings.get_value("burst_stop") as CardSetData.Rarity


# --- l'apertura ---------------------------------------------------------------------------

## Le prossime bustine arrivano dalla cassetta davanti agli occhi.
func _bring_packs() -> void:
	var packs := run.next_packs()
	if packs.is_empty():
		opening = null
		state = State.EMPTY
		return
	opening = PackOpening.new(packs, run.sleight_level)
	var cards: Array[Card] = []
	for pack in packs:
		cards.append_array(pack.cards)
	CardArt.prepare(cards)
	_tear = 0.0
	_tear_auto = false
	_grab = false
	var crate := Transform3D(global_basis * Basis(Vector3.RIGHT, -PI / 2), _marker("CrateSpot") + Vector3(0, 0.05, 0))
	for i in packs.size():
		var node := _make_pack(packs[i])
		node.global_transform = crate
		_pack_nodes.append(node)
		_move(node, _hold(_spread(i, packs.size(), 0.17), -0.01, 0.62), 0.28, 0.0, true)
	_sounds.deal()
	if await _wait(0.28 / _speed()):
		_idle = 0.0
		state = State.TEAR


## La pellicola ha ceduto: da qui lo strappo va da solo, insieme al suono.
func _give() -> void:
	if _tear_auto:
		return
	_grab = false
	_tear_auto = true
	_sounds.tear(_speed())


## Lo strappo è finito: le carte vanno nel vassoio del Run e si fanno vedere.
func _open() -> void:
	state = State.OPENING
	var session := _session
	var packs := run.open_packs()
	if packs.is_empty():
		_clear_table()
		state = State.EMPTY
		return
	EventBus.packs_opened.emit(packs.size())
	if not bursting() and not Settings.get_value("auto_open"):
		_by_hand += 1
	var from := _pack_nodes[0].global_transform.orthonormalized()
	for node in _pack_nodes:
		_foil_away(node)
	_pack_nodes.clear()
	_shake(0.008)
	if opening.has_golden():
		# Quando la strappi esce luce dorata (§7.2), e la raffica si ferma sempre.
		need_release = true
		_sounds.golden()
		_glow_to(GOLD, 1.6)
		_sparks(from.origin, GOLD, 60, 0.9)
	var wait := 0.1
	if opening.is_many():
		_rain(from)
	else:
		var dealt := PackOpening.dealt(packs[0])
		for i in dealt.size():
			var node := _make_card(dealt[i], true)
			node.global_transform = from
			_card_nodes.append(node)
			var x := (i - (dealt.size() - 1) / 2.0) * 0.19 + (0.13 if i >= dealt.size() / 2.0 else -0.13)
			_move(node, _hold(x, -0.17, 0.74, (1.5 - i) * 0.06), 0.24, i * 0.07, true)
			_reveal_small.call_deferred(node, i * 0.07)
		wait = 0.36 if not dealt.is_empty() else 0.1
	if not await _wait(wait / _speed()) or session != _session:
		return
	for turn in opening.rounds():
		if not await _climb(turn, from) or session != _session:
			return
	_idle = 0.0
	state = State.SHOWN
	_suggest_auto()


## Chi ha aperto un po' di bustine a mano scopre, una volta sola, il tasto che lo fa da solo.
func _suggest_auto() -> void:
	if _by_hand < TIP_AFTER or Settings.get_value("auto_open_tip") or Settings.get_value("auto_open"):
		return
	Settings.set_value("auto_open_tip", true)
	_tip_text.text = tr("BENCH_AUTO_TIP") % InputKeys.label_for("auto_open")
	_tip.visible = true
	Cartoleria.drop_in([_tip], 0.07, false)


## Con più bustine insieme le carte scoperte non si guardano: piovono nel vassoio.
func _rain(from: Transform3D) -> void:
	var count := 0
	for pack in opening.packs:
		for card in PackOpening.dealt(pack):
			var node := _make_card(card, true)
			node.global_transform = from
			_to_tray(node, count * 0.035 / _speed())
			count += 1


## Un giro di scalate: le carte coperte arrivano al centro, una accanto all'altra, e le
## stelle salgono; ogni carta si gira quando le stelle arrivano alla sua rarità.
## False se ci si è alzati nel frattempo.
func _climb(cards: Array, from: Transform3D) -> bool:
	var session := _session
	var nodes: Array[Node3D] = []
	for i in cards.size():
		var node := _make_card(cards[i], false)
		node.global_transform = from
		_card_nodes.append(node)
		nodes.append(node)
		_move(node, _slot(i, cards.size()), 0.3, 0.0, true)
	if not await _wait(0.3 / _speed()) or session != _session:
		return false
	var top := 0
	for card: Card in cards:
		top = maxi(top, card.rarity())
	for star in top + 1:
		var alive := nodes.filter(func(n: Node3D) -> bool: return _card_of(n).rarity() >= star)
		for node: Node3D in alive:
			_add_star(node, star)
		_sounds.star(star)
		_glow_to(CardFace.RARITY_COLORS[star], 0.3 + star * 0.45)
		if star >= CardSetData.Rarity.RARE:
			_shake(0.002 * star)
		if star == CardSetData.Rarity.ULTRA_RARE:
			_darken(0.35)
		# Si ferma qui o continua? L'attesa cresce a ogni stella.
		if not await _wait(opening.star_seconds(star, bursting())) or session != _session:
			return false
		for node: Node3D in alive:
			if _card_of(node).rarity() == star:
				if star < CardSetData.Rarity.RARE and nodes.size() > 1:
					_reveal(node)
				elif not await _reveal(node) or session != _session:
					return false
	# Fatta la scalata, le carte si spostano in alto e lasciano il centro al giro dopo.
	for node in nodes:
		_finished.append(node)
	for i in _finished.size():
		_move(_finished[i], _hold(_spread(i, _finished.size(), 0.13), 0.13, 0.95), 0.25)
	return true


## Una carta arrivata scoperta: un suono breve, e brillantini se non è Comune.
func _reveal_small(node: Node3D, delay: float) -> void:
	if not await _wait(delay / _speed()):
		return
	var card := _card_of(node)
	_mark_new(node)
	if card.rarity() >= CardSetData.Rarity.UNCOMMON or card.holo:
		_sounds.reveal(CardSetData.Rarity.UNCOMMON, card.holo)
		_sparks(node.global_position, Color.WHITE if card.holo else CardFace.RARITY_COLORS[1], 8, 0.35)
	else:
		_sounds.deal()


## La carta coperta si gira, con l'enfasi della sua rarità (§6.2): ogni gradino aggiunge
## qualcosa al precedente. False se ci si è alzati nel frattempo.
func _reveal(node: Node3D) -> bool:
	var session := _session
	var card := _card_of(node)
	var rarity := card.rarity()
	var speed := 1.0 if rarity >= PackOpening.FULL_SCENE_FROM else _speed()
	if rarity >= burst_stop():
		need_release = true
	if rarity >= CardSetData.Rarity.ULTRA_RARE:
		# L'attesa: il banco si scurisce, battiti, la carta trema.
		_darken(DARK[rarity])
		for beat in rarity - 2:
			_sounds.drum(beat)
			_shake(0.003 + beat * 0.002)
			var pulse := node.create_tween()
			pulse.tween_property(node, "scale", Vector3.ONE * 1.06, 0.07)
			pulse.tween_property(node, "scale", Vector3.ONE, 0.2)
			if not await _wait(0.27) or session != _session:
				return false
	if rarity == CardSetData.Rarity.LEGENDARY:
		# Buio e mezzo secondo di silenzio prima di girarsi.
		_darken(0.03)
		if not await _wait(PackOpening.LEGENDARY_SILENCE) or session != _session:
			return false
	var stars := node.get_node_or_null("Stars")
	if stars != null:
		stars.queue_free()
	var face := node.get_node("Face") as Node3D
	if face.rotation.y > 0.1:
		_sounds.flip()
		node.create_tween().tween_property(face, "rotation:y", 0.0, FLIP_SECONDS[rarity] / speed) \
				.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		if not await _wait(FLIP_SECONDS[rarity] / 2.0 / speed) or session != _session:
			return false
	var color := CardFace.RARITY_COLORS[rarity]
	_sounds.reveal(rarity, card.holo)
	_mark_new(node)
	if rarity >= CardSetData.Rarity.UNCOMMON:
		_sparks(node.global_position, color, SPARKS[rarity], SPARK_FORCE[rarity])
	if rarity >= CardSetData.Rarity.RARE:
		_glow_to(color, GLOW[rarity])
		_show_banner(card)
	if rarity >= CardSetData.Rarity.ULTRA_RARE:
		_shake(SHAKE[rarity])
		_show_rays(node, color, RAYS_POWER[rarity])
	return await _wait(HOLD_SECONDS[rarity] / speed) and session == _session


# --- vassoio e cassetta -------------------------------------------------------------------

## Tiene in pari quello che si vede col Run: le prompt del banco e del vassoio, le bustine
## nella cassetta e le carte nel vassoio.
func _sync() -> void:
	if _wait_release and not Input.is_action_pressed("interact"):
		_wait_release = false
	_table_use.enabled = not is_seated() and not _wait_release and not run.building \
			and (run.can_open_packs() or run.can_open_box())
	_table_use.prompt_key = "OPEN_BOX" if run.can_open_box() else "OPEN_PACKS"
	_take_use.enabled = not is_seated() and not _wait_release and not run.building \
			and not run.tray.is_empty()
	_put_use.enabled = not is_seated() and not run.building and not run.bundle.is_empty()
	# Con carte in mano e nel vassoio si legge E, e F sta nella sua nota.
	_put_use.show_prompt = not _take_use.enabled
	var waiting := run.deposit.size() - (_pack_nodes.size() if state in [State.ARRIVING, State.TEAR] else 0)
	if waiting != _shown_deposit:
		_shown_deposit = waiting
		_fill_crate(maxi(waiting, 0))
	if _left != null:
		_left.text = tr("BENCH_LEFT") % run.deposit.size()
		if not run.deposit_boxes.is_empty():
			_left.text += " · " + tr("BENCH_BOXES") % run.deposit_boxes.size()
	if _flying == 0 and _tray_nodes.size() != mini(run.tray.size(), TRAY_PILE) \
			and not (state in [State.OPENING, State.SHOWN]):
		_fill_tray()


## Il Radar delle rare sulla prossima bustina del Deposito (§9.1.2): nel retrobottega funziona
## da subito, la fascia al livello 1 e la percentuale dal 2. Vuoto senza Radar o Deposito.
func radar_note() -> String:
	if run == null or run.deposit.is_empty():
		return ""
	return RareRadar.text(run.deposit[0], Perks.radar(run))


func _on_table_used(by: Node) -> void:
	if by is Player:
		if run.can_open_box():
			run.open_box()
		sit(by as Player)


## Accanto a "Prendi il mazzetto", l'altra cosa che si può fare: "[F] posa quello in mano".
func _put_note() -> String:
	return tr("PUT_BACK_BUNDLE_NOTE") % _put_use.key_label() if _put_use.enabled else ""


## E sul vassoio: le sue carte si aggiungono al mazzetto in mano (§7.4).
func _on_tray_taken(_by: Node) -> void:
	run.take_tray()
	_sync()


## F sul vassoio: il mazzetto si posa, anche sopra altre carte (§7.4).
func _on_bundle_put(_by: Node) -> void:
	run.put_back_bundle()
	_sync()


## Le bustine del Deposito impilate nella cassetta, al massimo `CRATE_PILE`.
func _fill_crate(count: int) -> void:
	for node in _crate_nodes:
		node.queue_free()
	_crate_nodes.clear()
	var base := _marker("CrateSpot")
	for i in mini(count, CRATE_PILE):
		var node := MeshInstance3D.new()
		node.mesh = PACK_MESH
		node.material_override = CardArt.pack_material(run.deposit[i].card_set) if i < run.deposit.size() \
				else CardArt.pack_material(CardSets.base_set())
		_visual.add_child(node)
		node.global_transform = Transform3D(global_basis * Basis(Vector3.UP, sin(i * 1.7) * 0.08) \
				* Basis(Vector3.RIGHT, -PI / 2), base + Vector3(0, 0.0125 + i * 0.026, 0))
		_crate_nodes.append(node)


## Le carte del vassoio come le dice il Run, le ultime in cima.
func _fill_tray() -> void:
	for node in _tray_nodes:
		node.queue_free()
	_tray_nodes.clear()
	var shown := run.tray.slice(maxi(0, run.tray.size() - TRAY_PILE))
	for card: Card in shown:
		var node := _make_card(card, true)
		node.global_transform = _tray_spot(_tray_nodes.size())
		_tray_nodes.append(node)


## Dove si posa la carta numero `i` della pila del vassoio, sdraiata a faccia in su.
func _tray_spot(i: int) -> Transform3D:
	var yaw := sin(i * 2.3) * 0.15
	return Transform3D(global_basis * Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, -PI / 2),
			_marker("TraySpot") + Vector3(0, 0.003 + i * 0.0022, 0))


## La carta vola nel vassoio e si posa in cima alla pila.
func _to_tray(node: Node3D, delay := 0.0) -> void:
	var stars := node.get_node_or_null("Stars")
	if stars != null:
		stars.queue_free()
	var badge := node.get_node_or_null("New")
	if badge != null:
		badge.queue_free()
	(node.get_node("Face") as Node3D).rotation.y = 0.0
	_tray_nodes.append(node)
	if _tray_nodes.size() > TRAY_PILE:
		var gone: Node3D = _tray_nodes.pop_front()
		if gone.has_meta("flying"):
			_flying -= 1
		gone.queue_free()
		for i in _tray_nodes.size():
			if _tray_nodes[i] != node and not _tray_nodes[i].has_meta("flying"):
				_tray_nodes[i].global_transform = _tray_spot(i)
	_flying += 1
	node.set_meta("flying", true)
	# Legato alla carta: se la carta sparisce (ci si alza) il volo finisce con lei.
	var tween := node.create_tween()
	tween.tween_interval(delay + 0.001)
	tween.tween_property(node, "global_transform", _tray_spot(_tray_nodes.size() - 1),
			0.22 / minf(_speed(), 2.5)).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_callback(func() -> void:
		node.remove_meta("flying")
		_flying -= 1
		_sounds.deal())


func _clear_table() -> void:
	for node in _pack_nodes + _card_nodes:
		node.queue_free()
	_pack_nodes.clear()
	_card_nodes.clear()
	_finished.clear()
	_flying = 0
	# Le carte in volo e quelle mai arrivate: il vassoio si rifà dal Run.
	_fill_tray()


# --- carte e bustine nel mondo ------------------------------------------------------------

func _make_card(card: Card, face_up: bool) -> Node3D:
	var node := Node3D.new()
	node.set_meta("card", card)
	var face := MeshInstance3D.new()
	face.name = "Face"
	var quad := QuadMesh.new()
	quad.size = CARD_SIZE
	face.mesh = quad
	var material := ShaderMaterial.new()
	material.shader = CARD_SHADER
	material.set_shader_parameter("tex", CardArt.big_texture(card))
	CardFace.set_holo(material, card)
	face.material_override = material
	face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not face_up:
		face.rotation.y = PI
	node.add_child(face)
	add_child(node)
	return node


static func _card_of(node: Node3D) -> Card:
	return node.get_meta("card") as Card


## Una carta è pronta: chi la mostrava con la faccia semplificata prende quella vera.
func _on_art_ready(key: String) -> void:
	for node in _card_nodes + _tray_nodes:
		var card := _card_of(node)
		if card.art_key() == key:
			((node.get_node("Face") as MeshInstance3D).material_override as ShaderMaterial) \
					.set_shader_parameter("tex", CardArt.big_texture(card))


## "NUOVA!" sopra le carte che mancano nell'Album (§6.2): conta solo il numero, così un
## errore di stampa di una carta che hai già non si tradisce.
func _mark_new(node: Node3D) -> void:
	if not run.album.is_missing(_card_of(node)) or node.has_node("New"):
		return
	var badge := Label3D.new()
	badge.name = "New"
	badge.text = "NEW_CARD"
	badge.font = Cartoleria.hand_font()
	badge.font_size = 64
	badge.pixel_size = 0.0008
	badge.modulate = Cartoleria.STAMP_RED
	badge.outline_modulate = Color.WHITE
	badge.outline_size = 12
	badge.no_depth_test = true
	badge.position = Vector3(0.05, CARD_SIZE.y / 2.0 + 0.01, 0.01)
	badge.rotation.z = -0.2
	node.add_child(badge)


## La bustina sul banco: corpo e, in alto, la striscia che si strappa.
func _make_pack(pack: Pack) -> Node3D:
	var node := Node3D.new()
	var material := CardArt.pack_material(pack.card_set)
	for part in ["Body", "Strip"]:
		var mesh := MeshInstance3D.new()
		mesh.name = part
		mesh.material_override = material
		mesh.position.y = (Shop.PACK_SIZE.y - STRIP) / 2.0 if part == "Strip" else -STRIP / 2.0
		mesh.mesh = _piece_of_pack(part == "Strip", mesh.position.y)
		node.add_child(mesh)
	add_child(node)
	return node


## La striscia o il resto della bustina, col centro a `shift_y` da quello della bustina intera: i
## triangoli sopra o sotto il taglio, che nel modello è una fila di spigoli. La confezione sta sulla
## bustina intera: dove sta il pezzo lo dice UV2 a `pack_face.gdshader`.
static func _piece_of_pack(strip: bool, shift_y: float) -> ArrayMesh:
	var arrays := PACK_MESH.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var cut := Shop.PACK_SIZE.y / 2.0 - STRIP
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_uv2(Vector2(0, shift_y))
	var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for i in range(0, corners.size(), 3):
		var middle := (points[corners[i]] + points[corners[i + 1]] + points[corners[i + 2]]) / 3.0
		if (middle.y > cut) != strip:
			continue
		for corner in corners.slice(i, i + 3):
			tool.set_normal(normals[corner])
			tool.add_vertex(points[corner] - Vector3(0, shift_y, 0))
	return tool.commit()


## La striscia in cima si piega e si stacca man mano che si strappa.
func _show_tear() -> void:
	for node in _pack_nodes:
		var strip := node.get_node("Strip") as Node3D
		strip.rotation = Vector3(0.5 * _tear, 0, -0.5 * _tear)
		strip.position = Vector3(0.05 * _tear, (Shop.PACK_SIZE.y - STRIP) / 2.0 + 0.02 * _tear, 0.03 * _tear)


## La pellicola vola via e la bustina sparisce.
func _foil_away(node: Node3D) -> void:
	_sparks(node.global_position, Color("d8dde6"), 14, 0.5)
	for part in ["Body", "Strip"]:
		var piece := node.get_node(part) as Node3D
		piece.reparent(self)
		var side := 1.0 if part == "Strip" else -1.0
		var tween := create_tween().set_parallel()
		var away := piece.global_basis * Vector3(0.5 * side, -0.45 + 0.35 * maxf(side, 0.0), 0.25)
		tween.tween_property(piece, "global_position", piece.global_position + away, 0.45 / _speed()) \
				.set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
		tween.tween_property(piece, "rotation", piece.rotation + Vector3(1.5, 0.5, -2.5 * side), 0.45 / _speed())
		tween.chain().tween_callback(piece.queue_free)
	node.queue_free()


## Le stelle della scalata sopra la carta coperta, tutte del colore della rarità raggiunta.
func _add_star(node: Node3D, star: int) -> void:
	var row := node.get_node_or_null("Stars") as Node3D
	if row == null:
		row = Node3D.new()
		row.name = "Stars"
		row.position = Vector3(0, CARD_SIZE.y / 2.0 + 0.032, 0.01)
		node.add_child(row)
	var color := CardFace.RARITY_COLORS[star]
	var mesh := MeshInstance3D.new()
	mesh.mesh = _star_mesh
	mesh.material_override = _flat(color)
	row.add_child(mesh)
	for i in row.get_child_count():
		var each := row.get_child(i) as MeshInstance3D
		each.position.x = (i - (row.get_child_count() - 1) / 2.0) * 0.031
		(each.material_override as StandardMaterial3D).albedo_color = color
	mesh.scale = Vector3.ONE * 3.0
	mesh.create_tween().tween_property(mesh, "scale", Vector3.ONE, 0.14).set_trans(Tween.TRANS_BACK)


# --- effetti ------------------------------------------------------------------------------

func _build_effects() -> void:
	_glow = OmniLight3D.new()
	_glow.name = "Glow"
	_glow.omni_range = 2.5
	_glow.light_energy = 0.0
	add_child(_glow)
	_glow.global_position = _marker("LookSpot") + Vector3(0, 0.45, 0.1)
	_rays = MeshInstance3D.new()
	_rays.name = "Rays"
	var quad := QuadMesh.new()
	quad.size = Vector2(1.5, 1.5)
	_rays.mesh = quad
	var rays := ShaderMaterial.new()
	rays.shader = RAYS_SHADER
	_rays.material_override = rays
	_rays.visible = false
	add_child(_rays)
	# Il buio: un velo nero dietro le carte, così il banco si scurisce e le carte no.
	_dim = MeshInstance3D.new()
	_dim.name = "Dim"
	var veil := QuadMesh.new()
	veil.size = Vector2(6, 4)
	_dim.mesh = veil
	var black := _flat(Color(0, 0, 0, 0))
	black.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_dim.material_override = black
	_dim.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_dim.visible = false
	add_child(_dim)


## Il banco si scurisce fino a `light` (1 niente, 0 buio).
func _darken(light: float) -> void:
	_dim.global_transform = _hold(0.0, 0.0, 1.05)
	if Settings.get_value("reduce_flashes"):
		light = maxf(light, SOFT_DARK)
	_dim.visible = light < 1.0
	var material := _dim.material_override as StandardMaterial3D
	create_tween().tween_property(material, "albedo_color:a", 1.0 - light, 0.2)


func _glow_to(color: Color, energy: float) -> void:
	_glow.light_color = color
	if Settings.get_value("reduce_flashes"):
		energy *= SOFT_LIGHT
	create_tween().tween_property(_glow, "light_energy", energy, 0.12)


func _shake(amount: float) -> void:
	if Settings.get_value("camera_shake"):
		_shaking = maxf(_shaking, amount)


func _show_rays(node: Node3D, color: Color, power: float) -> void:
	_rays.visible = true
	if Settings.get_value("reduce_flashes"):
		power *= SOFT_LIGHT
	_rays.global_transform = node.global_transform.orthonormalized().translated_local(Vector3(0, 0, -0.05))
	var material := _rays.material_override as ShaderMaterial
	material.set_shader_parameter("col", color)
	create_tween().tween_method(func(v: float) -> void: material.set_shader_parameter("power", v),
			0.0, power, 0.25)


## Tutto torna calmo: niente banner, raggi, buio né luce colorata.
func _calm() -> void:
	_banner.visible = false
	_rays.visible = false
	_glow_to(Color.WHITE, 0.0)
	(_dim.material_override as StandardMaterial3D).albedo_color.a = 0.0
	_dim.visible = false


## Brillantini che escono da dietro la carta, così non coprono l'illustrazione (§6.2).
func _sparks(at: Vector3, color: Color, amount: int, force: float) -> void:
	if amount <= 0:
		return
	var sparks := CPUParticles3D.new()
	sparks.mesh = _star_mesh
	var material := _flat(Color.WHITE)
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	material.vertex_color_use_as_albedo = true
	sparks.material_override = material
	sparks.color = color.lightened(0.2)
	sparks.amount = amount
	sparks.one_shot = true
	sparks.explosiveness = 0.95
	sparks.lifetime = 0.5 + force * 0.6
	sparks.spread = 180.0
	sparks.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	sparks.emission_sphere_radius = 0.07
	sparks.initial_velocity_min = force * 0.4
	sparks.initial_velocity_max = force * 1.1
	sparks.gravity = Vector3(0, -0.9, 0)
	sparks.damping_min = 0.4
	sparks.damping_max = 0.9
	sparks.scale_amount_min = 0.3
	sparks.scale_amount_max = 0.9
	add_child(sparks)
	sparks.global_position = at - _view.basis.z * 0.09
	sparks.emitting = true
	sparks.finished.connect(sparks.queue_free)


func _flat(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.albedo_color = color
	return material


static func _make_star() -> Mesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 10:
		tool.add_vertex(Vector3.ZERO)
		for j in [i + 1, i]:
			var angle: float = PI / 2.0 + PI * j / 5.0
			tool.add_vertex(Vector3(cos(angle), sin(angle), 0) * (0.018 if j % 2 == 0 else 0.008))
	return tool.commit()


# --- testi a schermo ----------------------------------------------------------------------

func _build_hud() -> void:
	_hud = CanvasLayer.new()
	_hud.name = "BenchHud"
	_hud.layer = 5
	_hud.visible = false
	add_child(_hud)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud.add_child(root)
	var note := Cartoleria.sheet(Vector2(18, 10), Cartoleria.POST_IT, -0.01, true)
	note.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	note.grow_horizontal = Control.GROW_DIRECTION_BOTH
	note.grow_vertical = Control.GROW_DIRECTION_BEGIN
	note.offset_bottom = -24
	note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(note)
	_hint = Cartoleria.ink_label(20)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_child(_hint)
	var corner := Cartoleria.sheet(Vector2(14, 8), Cartoleria.PAPER, 0.02, true)
	corner.position = Vector2(24, 24)
	corner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(corner)
	_left = Cartoleria.ink_label(18)
	corner.add_child(_left)
	_tip = Cartoleria.sheet(Vector2(18, 12), Cartoleria.POST_IT, 0.02, true)
	_tip.name = "AutoTip"
	_tip.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_tip.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_tip.offset_right = -24
	# Sotto la mappa, che sta nello stesso angolo.
	_tip.offset_top = 210
	_tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tip.visible = false
	root.add_child(_tip)
	_tip_text = Cartoleria.ink_label(20)
	_tip_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_tip_text.custom_minimum_size = Vector2(240, 0)
	_tip.add_child(_tip_text)
	_banner = Cartoleria.sheet(Vector2(24, 10), Cartoleria.CARD, 0.0, true)
	_banner.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_banner.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_banner.offset_top = 20
	_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_banner.visible = false
	root.add_child(_banner)
	var lines := VBoxContainer.new()
	lines.alignment = BoxContainer.ALIGNMENT_CENTER
	_banner.add_child(lines)
	_banner_name = Cartoleria.ink_label(32)
	_banner_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lines.add_child(_banner_name)
	_banner_info = Cartoleria.ink_label(22)
	_banner_info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lines.add_child(_banner_info)


## Nome e valore in alto (dalla Rara in su, §6.2), con "NUOVA!" se manca nell'Album.
func _show_banner(card: Card) -> void:
	var rarity := card.rarity()
	_banner_name.text = card.printed_name() + ("  ✦ " + tr("HOLO_CARD") if card.holo else "")
	_banner_name.add_theme_font_size_override("font_size", [0, 0, 30, 38, 46, 58][rarity])
	_banner_name.add_theme_color_override("font_color", CardFace.RARITY_COLORS[rarity].darkened(0.35))
	var info := "%s · %s" % [tr(CardSetData.RARITY_KEYS[rarity]), MoneyText.text(run.market.price(card))]
	if run.album.is_missing(card):
		info += "  ·  " + tr("NEW_CARD")
	_banner_info.text = info
	_banner.visible = true
	# Zitto: qui parlano le frasi delle rarità.
	Cartoleria.drop_in([_banner], 0.07, false)


func _hint_for_state() -> String:
	var key := InputKeys.label_for("burst")
	var once: bool = Settings.get_value("once_burst")
	var auto: bool = Settings.get_value("auto_open")
	var lines: Array[String] = []
	var keys: Array[String] = []
	match state:
		State.TEAR:
			lines.append(tr("BENCH_TEAR"))
		State.SHOWN:
			lines.append(tr("BENCH_AUTO_STOPPED" if auto and _auto_stopped() else "BENCH_COLLECT"))
		State.EMPTY:
			lines.append(tr("BENCH_EMPTY" if run.deposit_boxes.is_empty() else "BENCH_ONLY_BOXES"))
	if PackOpening.can_burst(run.sleight_level) and state != State.EMPTY:
		var stopped := "BENCH_BURST_STOPPED_ONCE" if once else "BENCH_BURST_STOPPED"
		var start := "BENCH_BURST_ONCE" if once else "BENCH_BURST"
		keys.append(tr(stopped if need_release and _burst_wanted() else start) % key)
	if state != State.EMPTY:
		keys.append(tr("BENCH_AUTO_OFF" if auto else "BENCH_AUTO_ON") % InputKeys.label_for("auto_open"))
	keys.append(tr("BENCH_LEAVE") % InputKeys.label_for("interact"))
	# I tasti stanno sulla loro riga: tutto insieme non ci starebbe in larghezza.
	lines.append("   ·   ".join(keys))
	return "\n".join(lines)


# --- posti --------------------------------------------------------------------------------

## Quanto corrono le animazioni adesso, con Mani da prestigiatore e raffica.
func _speed() -> float:
	return PackOpening.speed(run.sleight_level, bursting())


## Un posto davanti agli occhi di chi è seduto: `x` a destra, `y` in su, `distance` avanti.
func _hold(x: float, y: float, distance: float, roll := 0.0) -> Transform3D:
	return Transform3D(_view.basis * Basis(Vector3.BACK, roll), _view.origin + _view.basis * Vector3(x, y, -distance))


## Il posto `i` di `count` carte che fanno la scalata insieme: più sono, più stanno lontane.
func _slot(i: int, count: int) -> Transform3D:
	var distance := 0.56 if count == 1 else (0.66 if count <= 3 else 0.86)
	return _hold(_spread(i, count, 0.19), 0.03, distance)


static func _spread(i: int, count: int, step: float) -> float:
	return (i - (count - 1) / 2.0) * step


func _move(node: Node3D, to: Transform3D, seconds: float, delay := 0.0, overshoot := false) -> void:
	var tween := node.create_tween()
	if delay > 0.0:
		tween.tween_interval(delay / _speed())
	tween.tween_property(node, "global_transform", to, seconds / _speed()) \
			.set_trans(Tween.TRANS_BACK if overshoot else Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## Aspetta `seconds` (fermo in pausa). False se intanto ci si è alzati o seduti di nuovo.
func _wait(seconds: float) -> bool:
	var session := _session
	if seconds > 0.0:
		await get_tree().create_timer(seconds, false).timeout
	return session == _session and is_inside_tree()


## Un segnaposto della scena visiva, nel mondo.
func _marker(marker_name: String) -> Vector3:
	return (_visual.get_node(marker_name) as Node3D).global_position


static func _add_use(body: Node, key: String, used: Callable) -> Interactable:
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = key
	use.interacted.connect(used)
	body.add_child(use)
	return use
