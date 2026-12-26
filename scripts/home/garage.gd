class_name Garage
extends Node3D
## Il garage dietro il retrobottega, coi veicoli di vendita (SPEC §5.2): dal pickup scassato
## all'Astronave, e col Secondo veicolo due gemelli affiancati.
## - Il **cassone** di ogni veicolo: "[E] Carica il mazzetto" ci mette le carte che hai in mano,
##   quante ne entrano; a mani vuote "[E] Carica una bustina" ci mette la prima bustina del
##   Deposito, da vendere sigillata (§5.1), e F il primo box; finite le bustine, E carica i box. Solo di sera, col veicolo in garage.
## - La **cabina**: "[E] Parti a vendere" chiede alla città la conferma col riepilogo
##   (`depart_requested`).
## - **La partenza buffa**: ogni veicolo ha la sua, a mano o con la Centralina (§5.3). Il garage
##   se ne accorge da solo guardando quale veicolo non è più in garage, poi lo nasconde finché
##   non torna.
## - Sopra ogni veicolo un cartellino dice quanti posti sono pieni o quanto manca al ritorno.
## L'aspetto di ogni veicolo sta nella sua scena visiva (§12.6), con `Cab`, `Bed`, `Bed/Cargo` e
## `StatusSpot`; dove stanno i due gemelli lo dicono i segnaposto `Twin0` e `Twin1` del
## `GarageSpot` della stanza. La scena non tocca i dati: chiede le azioni al Run e si rimette in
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
## Quanto dura la partenza buffa, in secondi, tier per tier.
const DEPARTURE_SECONDS: Array[float] = [2.2, 1.8, 2.0, 2.6, 2.6, 2.0, 3.6]


## Un veicolo parcheggiato: la sua scena e le cose che il garage ci ha montato sopra.
class Parked:
	extends RefCounted
	var model: Node3D
	var tier := -1
	var bed: StaticBody3D
	var cab: StaticBody3D
	var cargo: MeshInstance3D
	var cargo_bottom := 0.0
	var load_bundle: Interactable
	var load_pack: Interactable
	## Lo stesso box: con F mentre ci sono bustine sfuse, con E quando restano solo box.
	var load_box: Interactable
	var load_box_too: Interactable
	var depart: Interactable
	var status: Label3D
	var was_away := false
	var leaving: Tween


var run: Run
var parked: Array[Parked] = []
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
	return index < parked.size() and parked[index].leaving != null \
			and parked[index].leaving.is_valid() and parked[index].leaving.is_running()


## Finisce subito le partenze in corso (per i test e per chi salta la scena).
func finish_departures() -> void:
	for slot in parked:
		if slot.leaving != null and slot.leaving.is_valid():
			slot.leaving.custom_step(60.0)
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
		var leaving := is_leaving(i)
		# Durante la partenza la scena la muove il tween.
		if not leaving:
			slot.model.transform = _spot(i, vehicles.size())
		var away := vehicle.is_away()
		if away and not slot.was_away:
			_leave(i)
			leaving = true
		slot.was_away = away
		slot.model.visible = not away or leaving
		var loadable := run.can_load_vehicle(i)
		slot.load_bundle.enabled = loadable and not run.bundle.is_empty()
		slot.load_pack.enabled = loadable and run.bundle.is_empty() and not run.deposit.is_empty()
		var boxable := run.can_load_box(i) and run.bundle.is_empty()
		slot.load_box.enabled = boxable and run.deposit.is_empty()
		slot.load_box_too.enabled = boxable and not run.deposit.is_empty()
		slot.depart.enabled = run.can_depart(i)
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
		slot.status.visible = run.is_evening() or away


## Dove sta il veicolo `index` quando i veicoli sono `count`: al centro da solo, sui segnaposto
## dei gemelli se sono due.
func _spot(index: int, count: int) -> Transform3D:
	var spot := get_parent()
	if count < 2 or spot == null or not spot.has_node("Twin%d" % index):
		return Transform3D.IDENTITY
	return (spot.get_node("Twin%d" % index) as Node3D).transform


## Monta la scena del veicolo `index` al tier `tier`, al posto di quella che c'era.
func _build(index: int, tier: int) -> void:
	var slot := parked[index]
	if slot.model != null:
		slot.model.queue_free()
	slot.tier = tier
	slot.model = SCENES[tier].instantiate()
	slot.model.name = "Vehicle%d" % index
	add_child(slot.model)
	slot.bed = slot.model.get_node("Bed") as StaticBody3D
	slot.cab = slot.model.get_node("Cab") as StaticBody3D
	slot.cargo = slot.model.get_node("Bed/Cargo") as MeshInstance3D
	slot.cargo_bottom = slot.cargo.position.y - slot.cargo.get_aabb().size.y / 2.0
	# Un solo prompt per corpo: è attivo quello del mazzetto o quello della bustina, mai tutti e due.
	slot.load_bundle = _add_use(slot.bed, "LoadBundle", "LOAD_BUNDLE",
			func(_by: Node) -> void: _on_load_bundle(index))
	slot.load_pack = _add_use(slot.bed, "LoadPack", "LOAD_PACK",
			func(_by: Node) -> void: _on_load_pack(index))
	slot.load_pack.prompt_note = func() -> String:
		return tr("LOAD_BOX_NOTE") % InputKeys.label_for("grab") if run.can_load_box(index) else ""
	slot.load_box = _add_use(slot.bed, "LoadBox", "LOAD_BOX",
			func(_by: Node) -> void: _on_load_box(index))
	slot.load_box_too = _add_use(slot.bed, "LoadBoxToo", "LOAD_BOX",
			func(_by: Node) -> void: _on_load_box(index))
	slot.load_box_too.input_action = "grab"
	slot.load_box_too.show_prompt = false
	slot.depart = _add_use(slot.cab, "Depart", "DEPART_TO_SELL",
			func(_by: Node) -> void: _on_depart(index))
	slot.status = Label3D.new()
	slot.status.name = "Status"
	slot.status.position = (slot.model.get_node("StatusSpot") as Node3D).position
	slot.status.font_size = 48
	slot.status.pixel_size = 0.004
	slot.status.outline_size = 12
	slot.status.modulate = Cartoleria.INK
	slot.status.outline_modulate = Cartoleria.PAPER
	slot.status.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	slot.model.add_child(slot.status)
	slot.was_away = run.vehicle_at(index).is_away()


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
	slot.leaving = tween
	var seconds := DEPARTURE_SECONDS[slot.tier]
	match slot.tier:
		0:
			# Il pickup tossisce, sobbalza tre volte e se ne va a scatti.
			_play(&"garage_cough")
			for i in 3:
				tween.tween_property(body, "position:y", start.origin.y + 0.15, 0.12)
				tween.tween_property(body, "position:y", start.origin.y, 0.12)
			tween.tween_property(body, "position:z", start.origin.z - 6.0, seconds - 0.72) \
					.set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_IN)
		1:
			# Il furgone suona due volte e parte impennandosi sulle sospensioni.
			_play(&"garage_van_horn")
			tween.tween_interval(0.5)
			tween.tween_property(body, "rotation:x", deg_to_rad(6.0), 0.2)
			tween.parallel().tween_property(body, "position:z", start.origin.z - 6.0, seconds - 0.5) \
					.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		2:
			# Il camion fa la clacsonata bassa e alza il muso come in un'impennata.
			_play(&"garage_truck_horn")
			tween.tween_property(body, "rotation:x", deg_to_rad(12.0), 0.5) \
					.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tween.tween_property(body, "position:z", start.origin.z - 7.0, seconds - 0.5) \
					.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		3:
			# Il Tir suona la tromba, prende la rincorsa all'indietro e sfila via lentissimo.
			_play(&"garage_semi_horn")
			tween.tween_property(body, "position:z", start.origin.z + 0.4, 0.6)
			tween.tween_property(body, "position:z", start.origin.z - 10.0, seconds - 0.6) \
					.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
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
			# L'Astronave conta alla rovescia, trema, accende i motori e decolla dal cortile.
			var count := Label3D.new()
			count.name = "Countdown"
			count.position = slot.status.position + Vector3(0, 0.5, 0)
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


## Rimette la scena del veicolo `index` com'era prima della partenza.
func _reset_model(index: int, start: Transform3D) -> void:
	var body := parked[index].model
	body.transform = start
	body.scale = Vector3.ONE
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


func _add_use(body: Node, use_name: String, key: String, action: Callable) -> Interactable:
	var use := Interactable.new()
	use.name = use_name
	use.prompt_key = key
	use.interacted.connect(action)
	body.add_child(use)
	return use
