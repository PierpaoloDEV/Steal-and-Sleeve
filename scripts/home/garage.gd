class_name Garage
extends Node3D
## Il garage dietro il retrobottega, col veicolo di vendita (SPEC §5.2): per ora il pickup
## scassato. Si usa solo di sera, e solo quando il veicolo è in garage.
## - Il **cassone**: "[E] Carica il mazzetto" mette sul veicolo le carte che hai in mano,
##   quante ne entrano; a mani vuote "[E] Carica una bustina" ci mette la prima bustina del
##   Deposito, da vendere sigillata (§5.1).
## - La **cabina**: "[E] Parti a vendere" chiede alla città la conferma col riepilogo
##   (`depart_requested`); confermato, il pickup tossisce, parte e torna dopo il viaggio.
## - Sopra il veicolo un cartellino dice quanti posti sono pieni o quanto manca al ritorno.
## L'aspetto sta nella scena visiva `pickup.tscn` (§12.6). La scena non tocca i dati: chiede
## le azioni al Run e si rimette in pari leggendolo.

## Il giocatore vuole partire a vendere: la città chiede conferma col riepilogo.
signal depart_requested

const SCENE := preload("res://scenes/home/visual/pickup.tscn")
## Dove sta il cartellino, sopra il veicolo e verso il varco.
const STATUS_SPOT := Vector3(0, 2.45, 1.2)

var run: Run
var pickup: Node3D

var _bed: StaticBody3D
var _cab: StaticBody3D
var _load_bundle: Interactable
var _load_pack: Interactable
var _depart: Interactable
var _cargo: MeshInstance3D
var _status: Label3D
var _cough: AudioStreamPlayer3D


func setup(p_run: Run) -> void:
	run = p_run
	pickup = SCENE.instantiate()
	pickup.name = "Visual"
	add_child(pickup)
	_bed = pickup.get_node("Bed") as StaticBody3D
	_cab = pickup.get_node("Cab") as StaticBody3D
	_cargo = pickup.get_node("Bed/Cargo") as MeshInstance3D
	# Un solo prompt per corpo: è attivo quello del mazzetto o quello della bustina, mai tutti e due.
	_load_bundle = _add_use(_bed, "LoadBundle", "LOAD_BUNDLE", _on_load_bundle)
	_load_pack = _add_use(_bed, "LoadPack", "LOAD_PACK", _on_load_pack)
	_depart = _add_use(_cab, "Depart", "DEPART_TO_SELL", _on_depart)
	_status = Label3D.new()
	_status.name = "Status"
	_status.position = STATUS_SPOT
	_status.font_size = 48
	_status.pixel_size = 0.004
	_status.outline_size = 12
	_status.modulate = Cartoleria.INK
	_status.outline_modulate = Cartoleria.PAPER
	_status.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	add_child(_status)
	_cough = AudioStreamPlayer3D.new()
	_cough.name = "Cough"
	_cough.stream = _cough_sound()
	_cough.bus = &"Effects"
	add_child(_cough)
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


## Quello che dice il cartellino adesso: "12/40" in garage, "In viaggio: 23 s" fuori.
func status_text() -> String:
	if run.vehicle.is_away():
		return tr("VEHICLE_AWAY") % run.vehicle.away_seconds()
	return "%d/%d" % [run.vehicle.used_slots(), run.vehicle.slots]


## La domanda della conferma (§5.2): cosa c'è a bordo e quanto vale, con la saturazione di oggi.
func confirm_text() -> String:
	return tr("DEPART_CONFIRM") % [run.vehicle.cards.size(), run.vehicle.packs.size(),
			MoneyText.text(run.vehicle.estimate(run.market))]


## Il veicolo è partito: tossisce, sparisce dal garage e torna dopo il viaggio.
func drive_off() -> void:
	if _cough.stream != null and is_inside_tree():
		_cough.play()
	_sync()


func _sync() -> void:
	var away := run.vehicle.is_away()
	pickup.visible = not away
	var loadable := run.can_load_vehicle()
	_load_bundle.enabled = loadable and not run.bundle.is_empty()
	_load_pack.enabled = loadable and run.bundle.is_empty() and not run.deposit.is_empty()
	_depart.enabled = run.can_depart()
	_bed.collision_layer = 0 if away else 1
	_cab.collision_layer = 0 if away else 1
	var fill := float(run.vehicle.used_slots()) / run.vehicle.slots
	_cargo.visible = fill > 0.0
	_cargo.scale = Vector3(1, maxf(fill, 0.01), 1)
	_cargo.position.y = 0.9 + 0.25 * fill
	var text := status_text()
	if _status.text != text:
		_status.text = text
	_status.visible = run.is_evening() or away


func _on_load_bundle(_by: Node) -> void:
	run.load_bundle()
	_sync()


func _on_load_pack(_by: Node) -> void:
	run.load_deposit_pack()
	_sync()


func _on_depart(_by: Node) -> void:
	if run.can_depart():
		depart_requested.emit()


func _add_use(body: Node, use_name: String, key: String, action: Callable) -> Interactable:
	var use := Interactable.new()
	use.name = use_name
	use.prompt_key = key
	use.interacted.connect(action)
	body.add_child(use)
	return use


## Il colpo di tosse del pickup che parte (§5.2): fatto qui finché non arrivano i suoni veri.
static func _cough_sound() -> AudioStreamWAV:
	var rate := 22050
	var samples := int(rate * 0.9)
	var data := PackedByteArray()
	data.resize(samples * 2)
	var noise := RandomNumberGenerator.new()
	noise.seed = 5
	for i in samples:
		var t := float(i) / rate
		# Tre colpi sordi che si spengono, sopra un brontolio basso.
		var puff := 0.0
		for start: float in [0.0, 0.22, 0.5]:
			var dt := t - start
			if dt >= 0.0:
				puff += exp(-dt * 18.0) * noise.randf_range(-1.0, 1.0)
		var rumble := sin(TAU * 48.0 * t) * 0.35 * clampf(t * 4.0, 0.0, 1.0) * (1.0 - t / 0.9)
		var value := clampf(puff * 0.6 + rumble, -1.0, 1.0)
		data.encode_s16(i * 2, int(value * 32000.0))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = rate
	wav.data = data
	return wav
