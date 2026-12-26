class_name Garage
extends Node3D
## I veicoli di vendita dietro il retrobottega (SPEC §5.2): dal pickup scassato all'Astronave, e
## col Secondo veicolo due gemelli affiancati. Aspettano fuori, sulla piazzola davanti al varco
## (`backroom_yard.tscn`), col retro verso di te; il giocatore resta dentro e fa tutto dal varco.
## - **Col mazzetto in mano** "[E] Carica il mazzetto" ci mette le carte, quante ne entrano.
## - **A mani vuote, o col veicolo pieno**, "[E] Manda a vendere" chiede alla città la conferma
##   col riepilogo (`depart_requested`). F carica la prima bustina del Deposito, da vendere
##   sigillata (§5.1), R il primo box.
## - **Q riprende tutto** quello che è a bordo: le carte in mano, bustine e box nel Deposito.
## - **La partenza buffa**: ogni veicolo ha la sua, a mano o con la Centralina (§5.3); quelli con
##   le ruote poi vanno via a destra per la stradina. Il garage se ne accorge da solo guardando
##   quale veicolo non è più lì.
## - **Il ritorno**: negli ultimi secondi del viaggio chi ha le ruote arriva dalla stradina, passa
##   davanti al varco e si rimette al suo posto in retromarcia; chi vola scende dal cielo.
## - Sopra ogni veicolo un cartellino dice quanti posti sono pieni o quanto manca al ritorno.
## L'aspetto di ogni veicolo sta nella sua scena visiva (§12.6), con `Cab`, `Bed`, `Bed/Cargo` e
## `StatusSpot`; dove arriva il loro retro lo dicono il `GarageSpot` della piazzola e, per i due
## gemelli, `Twin0` e `Twin1`. La scena non tocca i dati: chiede le azioni al Run e si rimette in
## pari leggendolo.

## Il giocatore vuole far partire il veicolo `index`: la città chiede conferma col riepilogo.
signal depart_requested(index: int)

## Le scene visive dei veicoli, tier per tier (§5.2); dall'Astronave in su si usa l'ultima.
const SCENES: Array[PackedScene] = [
	preload("res://scenes/home/visual/pickup.tscn"),
	preload("res://scenes/home/visual/van.tscn"),
	preload("res://scenes/home/visual/truck.tscn"),
	preload("res://scenes/home/visual/semi.tscn"),
	preload("res://scenes/home/visual/helicopter.tscn"),
	preload("res://scenes/home/visual/ufo.tscn"),
	preload("res://scenes/home/visual/spaceship.tscn"),
]
## L'ultimo tier con le ruote: da quello dopo si vola.
const LAST_ON_WHEELS := 3
## Quanto durano la partenza buffa e il ritorno, in secondi, tier per tier: insieme stanno nel
## viaggio (`Balance.vehicle_trip_seconds`).
const DEPARTURE_SECONDS: Array[float] = [3.2, 3.0, 3.4, 4.4, 2.6, 2.0, 3.6]
const RETURN_SECONDS: Array[float] = [4.2, 4.2, 4.6, 5.4, 2.5, 1.5, 1.2]
## Il raggio delle curve, e a che distanza lungo la stradina un veicolo non si vede più: lo
## coprono le palazzine ai lati della piazzola.
const TURN_RADIUS := 4.0
const OUT_OF_SIGHT := 14.0
## Da quanto in alto scende chi vola.
const LANDING_HEIGHT := 12.0
## La mezzeria della stradina, se la piazzola non ha il segnaposto `RoadSpot`.
const ROAD_Z := -8.6
## Le azioni che si leggono nella nota del prompt di un'altra, e la loro voce.
const OTHER_USES := {"LoadPack": "LOAD_PACK_NOTE", "LoadBox": "LOAD_BOX_NOTE", "TakeBack": "TAKE_BACK"}


## Un veicolo parcheggiato: la sua scena e le cose che il garage ci ha montato sopra.
class Parked:
	extends RefCounted
	var model: Node3D
	var tier := -1
	var bed: StaticBody3D
	var cab: StaticBody3D
	var cargo: MeshInstance3D
	var cargo_bottom := 0.0
	## Quanto sporge dietro, dall'origine del modello.
	var rear := 0.0
	## I modi di usarlo, per nome: ognuno sta sia sul cassone sia sulla cabina, così va bene
	## qualunque punto si guardi dal varco.
	var uses := {}
	var status: Label3D
	var was_away := false
	## Sta tornando, o è già al suo posto e aspetta che finisca il viaggio.
	var arriving := false
	var moving: Tween


var run: Run
var parked: Array[Parked] = []
## Se il giocatore ha un pezzo in mano o la modalità costruzione accesa: R e Q servono a quello.
var hands_busy := Callable()
## La scena del primo veicolo (per i test e per chi guarda solo quello).
var pickup: Node3D:
	get:
		return parked[0].model if not parked.is_empty() else null

var _sound: AudioStreamPlayer3D


func setup(p_run: Run) -> void:
	run = p_run
	_sound = Audio.speaker(self, "Sound", &"garage_cough")
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


## La scena visiva del veicolo `index`; null se non c'è.
func model(index: int) -> Node3D:
	return parked[index].model if index >= 0 and index < parked.size() else null


## Se il veicolo `index` sta facendo la sua partenza buffa.
func is_leaving(index: int) -> bool:
	return _is_moving(index) and not parked[index].arriving


## Se il veicolo `index` sta tornando al suo posto.
func is_arriving(index: int) -> bool:
	return index < parked.size() and parked[index].arriving


func _is_moving(index: int) -> bool:
	return index < parked.size() and parked[index].moving != null \
			and parked[index].moving.is_valid() and parked[index].moving.is_running()


## Finisce subito le partenze e i ritorni in corso (per i test e per chi salta la scena).
func finish_departures() -> void:
	for slot in parked:
		if slot.moving != null and slot.moving.is_valid():
			slot.moving.custom_step(60.0)
	_sync()


## Quello che dice il cartellino del veicolo `index`: "12/40" in garage, "In viaggio: 23 s"
## fuori.
func status_text(index := 0) -> String:
	var vehicle := run.vehicle_at(index)
	if vehicle.is_away():
		return tr("VEHICLE_AWAY") % vehicle.away_seconds()
	return "%d/%d" % [vehicle.used_slots(), vehicle.slots]


## La domanda della conferma (§5.2): cosa c'è a bordo del veicolo `index` e quanto vale, con la
## saturazione di oggi e i Contatti all'ingrosso.
func confirm_text(index := -1) -> String:
	var vehicle := run.vehicle_at(index)
	if not vehicle.boxes.is_empty():
		return tr("DEPART_CONFIRM_BOXES") % [vehicle.cards.size(), vehicle.packs.size(),
				vehicle.boxes.size(), MoneyText.text(vehicle.estimate(run.market, run.wholesale_bonus()))]
	return tr("DEPART_CONFIRM") % [vehicle.cards.size(), vehicle.packs.size(),
			MoneyText.text(vehicle.estimate(run.market, run.wholesale_bonus()))]


func _sync() -> void:
	var vehicles := run.fleet.vehicles
	while parked.size() < vehicles.size():
		parked.append(Parked.new())
	for i in vehicles.size():
		var slot := parked[i]
		var vehicle := vehicles[i]
		var tier := mini(vehicle.tier, SCENES.size() - 1)
		if slot.tier != tier:
			_build(i, tier)
		var away := vehicle.is_away()
		if not away and slot.arriving:
			# Il viaggio è finito: è al suo posto anche se il ritorno era indietro di un soffio.
			slot.arriving = false
			_stop(slot)
		if away and not slot.was_away:
			_leave(i)
		elif away and not slot.arriving and not is_leaving(i) \
				and vehicle.away_ticks <= RETURN_SECONDS[tier] * TickClock.TICKS_PER_SECOND:
			_come_back(i, float(vehicle.away_ticks) / TickClock.TICKS_PER_SECOND)
		slot.was_away = away
		var leaving := is_leaving(i)
		# Durante la partenza e il ritorno la scena la muove il tween.
		if not _is_moving(i):
			slot.model.transform = _spot(i)
		slot.model.visible = not away or leaving or slot.arriving
		_sync_uses(i)
		slot.bed.collision_layer = 0 if away else 1
		slot.cab.collision_layer = 0 if away else 1
		if not leaving:
			var fill := float(vehicle.used_slots()) / vehicle.slots
			var height := slot.cargo.get_aabb().size.y
			slot.cargo.visible = fill > 0.0
			slot.cargo.scale = Vector3(1, maxf(fill, 0.01), 1)
			slot.cargo.position.y = slot.cargo_bottom + height * maxf(fill, 0.01) / 2.0
		var text := status_text(i)
		if slot.status.text != text:
			slot.status.text = text
		slot.status.position = _spot(i) * (slot.model.get_node("StatusSpot") as Node3D).position
		slot.status.visible = run.is_evening() or away


## Che cosa si può fare adesso col veicolo `index`. Una sola azione ha il prompt, le altre stanno
## nella sua nota: prima il mazzetto, poi la vendita, poi quello che c'è nel Deposito.
func _sync_uses(index: int) -> void:
	var hands_free: bool = not hands_busy.is_valid() or not hands_busy.call()
	var empty_handed := run.bundle.is_empty()
	var loads := run.can_load_vehicle(index) and not empty_handed
	var can := {
		"LoadBundle": loads,
		"Depart": run.can_depart(index) and not loads,
		"LoadPack": run.can_load_vehicle(index) and empty_handed and not run.deposit.is_empty(),
		"LoadBox": run.can_load_box(index) and empty_handed,
		"TakeBack": run.can_unload_vehicle(index),
	}
	var prompted := false
	for use_name: String in can:
		var on: bool = hands_free and can[use_name]
		for use: Interactable in parked[index].uses[use_name]:
			use.enabled = on
			use.show_prompt = on and not prompted
		prompted = prompted or on


## Le altre azioni possibili, da scrivere dopo il verbo di `shown`: "[F] una bustina · [Q] riprendi
## tutto".
func _other_uses(index: int, shown: String) -> String:
	var notes := PackedStringArray()
	for use_name: String in OTHER_USES:
		var use: Interactable = parked[index].uses[use_name][0]
		if use_name != shown and use.enabled:
			notes.append(tr(OTHER_USES[use_name]) % use.key_label())
	return " · ".join(notes)


## Dove sta il veicolo `index`: al centro da solo, sui segnaposto dei gemelli se sono due, sempre
## col retro alla stessa distanza dal varco.
func _spot(index: int) -> Transform3D:
	var spot := get_parent()
	var out := Transform3D.IDENTITY
	if run.fleet.vehicles.size() > 1 and spot != null and spot.has_node("Twin%d" % index):
		out = (spot.get_node("Twin%d" % index) as Node3D).transform
	return out.translated_local(Vector3(0, 0, -parked[index].rear))


## La mezzeria della stradina, nello spazio di questo nodo.
func _road_z() -> float:
	var spot := get_parent()
	return (spot.get_node("RoadSpot") as Node3D).position.z if spot != null and spot.has_node("RoadSpot") else ROAD_Z


## Monta la scena del veicolo `index` al tier `tier`, al posto di quella che c'era.
func _build(index: int, tier: int) -> void:
	var slot := parked[index]
	_stop(slot)
	slot.arriving = false
	if slot.model != null:
		slot.model.queue_free()
		slot.status.queue_free()
	slot.tier = tier
	slot.model = SCENES[tier].instantiate()
	slot.model.name = "Vehicle%d" % index
	add_child(slot.model)
	slot.bed = slot.model.get_node("Bed") as StaticBody3D
	slot.cab = slot.model.get_node("Cab") as StaticBody3D
	slot.cargo = slot.model.get_node("Bed/Cargo") as MeshInstance3D
	slot.cargo_bottom = slot.cargo.position.y - slot.cargo.get_aabb().size.y / 2.0
	slot.rear = _rear_of(slot.model)
	slot.uses = {}
	_add_use(index, "LoadBundle", "LOAD_BUNDLE", "interact", _on_load_bundle)
	_add_use(index, "Depart", "DEPART_TO_SELL", "interact", _on_depart)
	_add_use(index, "LoadPack", "LOAD_PACK", "grab", _on_load_pack)
	_add_use(index, "LoadBox", "LOAD_BOX", "rotate", _on_load_box)
	_add_use(index, "TakeBack", "TAKE_BACK", "put_away", _on_take_back)
	slot.status = Label3D.new()
	slot.status.name = "Status%d" % index
	slot.status.font_size = 48
	slot.status.pixel_size = 0.004
	slot.status.outline_size = 12
	slot.status.modulate = Cartoleria.INK
	slot.status.outline_modulate = Cartoleria.PAPER
	slot.status.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	add_child(slot.status)
	slot.was_away = run.vehicle_at(index).is_away()


## Quanto sporge dietro (+Z) il veicolo `body`, dalla sua origine.
static func _rear_of(body: Node3D) -> float:
	var out := 0.0
	for mesh: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
		var at := mesh.transform
		var parent := mesh.get_parent() as Node3D
		while parent != null and parent != body:
			at = parent.transform * at
			parent = parent.get_parent() as Node3D
		out = maxf(out, (at * mesh.get_aabb()).end.z)
	return out


static func _stop(slot: Parked) -> void:
	if slot.moving != null and slot.moving.is_valid():
		slot.moving.kill()
	if slot.model != null:
		_turn_wheels(slot.model, 0.0)


## Il veicolo `index` va via per la stradina: dritto fuori dalla piazzola, curva a destra e
## avanti finché non si vede più. `meters` è la strada fatta dal suo posto.
func _drive_away(meters: float, index: int) -> void:
	var slot := parked[index]
	var start := _spot(index).origin
	var road := _road_z()
	var straight := start.z - (road + TURN_RADIUS)
	var curve := TURN_RADIUS * PI / 2.0
	var at := Vector3(start.x, start.y, start.z - meters)
	var yaw := 0.0
	if meters > straight + curve:
		at = Vector3(start.x + TURN_RADIUS + meters - straight - curve, start.y, road)
		yaw = -PI / 2.0
	elif meters > straight:
		var turn := (meters - straight) / TURN_RADIUS
		at = Vector3(start.x + TURN_RADIUS * (1.0 - cos(turn)), start.y, road + TURN_RADIUS * (1.0 - sin(turn)))
		yaw = -turn
	slot.model.transform = Transform3D(Basis(Vector3.UP, yaw), at)
	_turn_wheels(slot.model, meters)


## Quanta strada fa il veicolo `index` prima di sparire alla vista.
func _way_out(index: int) -> float:
	return _spot(index).origin.z - _road_z() - TURN_RADIUS + TURN_RADIUS * PI / 2.0 + OUT_OF_SIGHT - TURN_RADIUS


## Il veicolo `index` arriva dalla stradina e passa davanti al varco: `meters` da dove spunta.
func _drive_by(meters: float, index: int) -> void:
	var start := _spot(index).origin
	parked[index].model.transform = Transform3D(Basis(Vector3.UP, PI / 2.0),
			Vector3(start.x + OUT_OF_SIGHT - meters, start.y, _road_z()))
	_turn_wheels(parked[index].model, meters)


## La retromarcia che lo rimette al suo posto: `meters` da dove si è fermato, oltre il varco.
func _back_in(meters: float, index: int) -> void:
	var start := _spot(index).origin
	var road := _road_z()
	var turn := minf(meters / TURN_RADIUS, PI / 2.0)
	var at := Vector3(start.x - TURN_RADIUS * (1.0 - sin(turn)), start.y, road + TURN_RADIUS * (1.0 - cos(turn)))
	at.z += maxf(0.0, meters - TURN_RADIUS * PI / 2.0)
	parked[index].model.transform = Transform3D(Basis(Vector3.UP, PI / 2.0 - turn), at)
	_turn_wheels(parked[index].model, -meters)


## Le ruote del veicolo `body` girano per `meters` metri in avanti.
static func _turn_wheels(body: Node3D, meters: float) -> void:
	for wheel: Node3D in body.find_children("Wheel*", "Node3D", true, false):
		wheel.rotation.x = fmod(-meters / maxf(wheel.position.y, 0.2), TAU)


## Il ritorno del veicolo `index`, in `seconds` secondi (di meno se si carica la partita a metà).
func _come_back(index: int, seconds: float) -> void:
	var slot := parked[index]
	_stop(slot)
	slot.arriving = true
	var tween := create_tween()
	slot.moving = tween
	if slot.tier > LAST_ON_WHEELS:
		var home := _spot(index)
		slot.model.transform = home.translated(Vector3.UP * LANDING_HEIGHT)
		tween.tween_property(slot.model, "position:y", home.origin.y, seconds) \
				.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		return
	_drive_by(0.0, index)
	var way_in := TURN_RADIUS * PI / 2.0 + _spot(index).origin.z - _road_z() - TURN_RADIUS
	tween.tween_method(_drive_by.bind(index), 0.0, OUT_OF_SIGHT + TURN_RADIUS, seconds * 0.45) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tween.tween_interval(seconds * 0.07)
	tween.tween_method(_back_in.bind(index), 0.0, way_in, seconds * 0.45) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)

## La partenza buffa del veicolo `index` (§5.2): ogni veicolo la sua, poi sparisce fino al
## ritorno. Si muove solo la scena visiva: i dati sono già partiti.
func _leave(index: int) -> void:
	var slot := parked[index]
	var body := slot.model
	var start := body.transform
	# Il suono parte da questo veicolo, non dal centro del garage.
	if is_inside_tree():
		_sound.global_position = body.global_position + Vector3.UP
	var tween := create_tween()
	slot.moving = tween
	var seconds := DEPARTURE_SECONDS[slot.tier]
	match slot.tier:
		0:
			# Il pickup tossisce, sobbalza tre volte e se ne va.
			_play(&"garage_cough")
			for i in 3:
				tween.tween_property(body, "position:y", start.origin.y + 0.15, 0.12)
				tween.tween_property(body, "position:y", start.origin.y, 0.12)
			_drive_off(tween, index, seconds - 0.72)
		1:
			# Il furgone suona due volte e parte impennandosi sulle sospensioni.
			_play(&"garage_van_horn")
			tween.tween_interval(0.5)
			tween.tween_property(body, "rotation:x", deg_to_rad(6.0), 0.2)
			tween.tween_property(body, "rotation:x", 0.0, 0.15)
			_drive_off(tween, index, seconds - 0.85)
		2:
			# Il camion fa la clacsonata bassa e alza il muso come in un'impennata.
			_play(&"garage_truck_horn")
			tween.tween_property(body, "rotation:x", deg_to_rad(12.0), 0.5) \
					.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tween.tween_property(body, "rotation:x", 0.0, 0.2)
			_drive_off(tween, index, seconds - 0.7)
		3:
			# Il Tir suona la tromba, prende la rincorsa all'indietro e sfila via lentissimo.
			_play(&"garage_semi_horn")
			tween.tween_property(body, "position:z", start.origin.z + 0.4, 0.6)
			tween.tween_property(body, "position:z", start.origin.z, 0.4)
			_drive_off(tween, index, seconds - 1.0)
		4:
			# L'elicottero fa girare il rotore, si stacca a fatica e sale col muso giù.
			_play(&"garage_rotor")
			var rotor := body.get_node_or_null("Rotor") as Node3D
			if rotor != null:
				tween.parallel().tween_property(rotor, "rotation:y", TAU * 12.0, seconds) \
						.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
			tween.parallel().tween_property(body, "position:y", start.origin.y + 0.3, 0.9) \
					.set_delay(0.4).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
			tween.chain().tween_property(body, "rotation:x", deg_to_rad(-15.0), 0.3)
			tween.tween_property(body, "position:y", start.origin.y + 8.0, seconds - 1.6) \
					.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		5:
			# L'UFO accende il raggio traente, gira su sé stesso e schizza in alto.
			_play(&"garage_ufo")
			var beam := body.get_node_or_null("Beam") as Node3D
			if beam != null:
				beam.visible = true
				tween.tween_callback(func() -> void: beam.visible = false).set_delay(seconds * 0.6)
			tween.parallel().tween_property(body, "rotation:y", TAU * 2.0, seconds * 0.6)
			tween.chain().tween_property(body, "position:y", start.origin.y + 12.0, seconds * 0.4) \
					.set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_IN)
			tween.parallel().tween_property(body, "scale", Vector3.ONE * 0.2, seconds * 0.4)
		_:
			# L'Astronave conta alla rovescia, trema, accende i motori e decolla dalla piazzola.
			var count := Label3D.new()
			count.name = "Countdown"
			count.position = (body.get_node("StatusSpot") as Node3D).position + Vector3(0, 0.5, 0)
			count.font_size = 96
			count.pixel_size = 0.006
			count.outline_size = 16
			count.modulate = Cartoleria.STAMP_RED
			count.outline_modulate = Cartoleria.PAPER
			count.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			body.add_child(count)
			for n in [3, 2, 1]:
				tween.tween_callback(func() -> void:
					count.text = str(n)
					_play(&"garage_countdown"))
				tween.tween_property(body, "position:x", start.origin.x + 0.05, 0.25)
				tween.tween_property(body, "position:x", start.origin.x, 0.25)
			var flame := body.get_node_or_null("Flame") as Node3D
			tween.tween_callback(func() -> void:
				count.queue_free()
				if flame != null:
					flame.visible = true
				_play(&"garage_rocket"))
			tween.tween_property(body, "position:y", start.origin.y + 15.0, seconds - 1.5) \
					.set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_IN)
	# Tornato a terra e com'era, pronto per quando il veicolo rientra.
	tween.chain().tween_callback(func() -> void: _reset_model(index, start))


## In fondo alla partenza `tween` il veicolo `index` prende velocità e va via per la stradina.
func _drive_off(tween: Tween, index: int, seconds: float) -> void:
	tween.tween_method(_drive_away.bind(index), 0.0, _way_out(index), seconds) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)


## Rimette la scena del veicolo `index` com'era prima della partenza.
func _reset_model(index: int, start: Transform3D) -> void:
	var body := parked[index].model
	body.transform = start
	body.scale = Vector3.ONE
	# Prima che la scena se ne accorga da sola: se no per un fotogramma lo si rivede al suo posto.
	body.visible = not run.vehicle_at(index).is_away()
	_turn_wheels(body, 0.0)
	for part in ["Beam", "Flame"]:
		var node := body.get_node_or_null(part) as Node3D
		if node != null:
			node.visible = false
	var rotor := body.get_node_or_null("Rotor") as Node3D
	if rotor != null:
		rotor.rotation = Vector3.ZERO


func _play(sound: StringName) -> void:
	if not is_inside_tree():
		return
	Audio.load_sound(_sound, sound)
	Audio.play(_sound)


func _on_load_bundle(index: int) -> void:
	run.load_bundle(index)
	_sync()


func _on_load_pack(index: int) -> void:
	run.load_deposit_pack(index)
	_sync()


func _on_load_box(index: int) -> void:
	run.load_deposit_box(index)
	_sync()


func _on_depart(index: int) -> void:
	if run.can_depart(index):
		depart_requested.emit(index)


## Quello che era a bordo torna a te: le carte in mano, bustine e box nel Deposito.
func _on_take_back(index: int) -> void:
	run.unload_vehicle(index)
	_sync()


## Mette un modo di usare il veicolo `index` sul cassone e sulla cabina.
func _add_use(index: int, use_name: String, key: String, input: String, action: Callable) -> void:
	var slot := parked[index]
	slot.uses[use_name] = []
	for body: Node in [slot.bed, slot.cab]:
		var use := Interactable.new()
		use.name = use_name
		use.prompt_key = key
		use.input_action = input
		use.prompt_note = _other_uses.bind(index, use_name)
		use.interacted.connect(func(_by: Node) -> void: action.call(index))
		body.add_child(use)
		slot.uses[use_name].append(use)
