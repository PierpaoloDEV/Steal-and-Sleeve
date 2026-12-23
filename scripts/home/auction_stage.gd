class_name AuctionStage
extends Node3D
## La scena dell'asta illegale (SPEC §5.4), nello spazio del tuo negozio: a inizio sera, prima
## di tutto il resto, tre incappucciati bussano, entrano e si contendono al bancone la carta più cara
## che avevi in mostra. Recita un `IllegalAuction` già deciso e non tocca il Run.
## Si guarda da una camera sua (`AuctionViewSpot`); il giocatore non decide niente, ma con Spazio
## (o un clic) la scena va `FAST` volte più svelta. All'ultimo rilancio esce `finished`: chi ha
## vinto si porta via la carta mentre tu sei già libero di muoverti.

## L'asta è finita e la camera è tornata al giocatore: si può pagare e la sera continua.
signal finished

enum Phase { IDLE, KNOCK, ENTER, OPENING, BIDDING, SOLD, LEAVING }

const STAND_SCENE := preload("res://scenes/home/visual/auction_stand.tscn")
const KNOCK_SECONDS := 1.4
## Quanto si distanziano entrando e uscendo.
const WALK_DELAY := 0.8
const OPENING_SECONDS := 1.6
const BID_SECONDS := 1.2
const SOLD_SECONDS := 2.6
const FAST := 4.0
const FOV := 55.0

var phase := Phase.IDLE
var fast := false
var bidders: Array[HoodedBidder] = []
var panel: AuctionPanel

var _auction: IllegalAuction
var _building: Node3D
var _camera: Camera3D
var _old_camera: Camera3D
var _stand: Node3D
var _sound: AudioStreamPlayer
var _time := 0.0
## Quanti rilanci si sono già sentiti.
var _heard := 0


func setup(building: Node3D) -> void:
	_building = building
	_camera = Camera3D.new()
	_camera.name = "Camera"
	_camera.fov = FOV
	add_child(_camera)
	_sound = AudioStreamPlayer.new()
	_sound.name = "Sound"
	_sound.bus = &"Effects"
	add_child(_sound)
	var layer := CanvasLayer.new()
	layer.name = "PanelLayer"
	layer.layer = 9
	add_child(layer)
	panel = AuctionPanel.new()
	panel.name = "Panel"
	layer.add_child(panel)


## Se l'asta è in corso: gli incappucciati che se ne vanno non contano.
func is_playing() -> bool:
	return phase != Phase.IDLE and phase != Phase.LEAVING


## Comincia a recitare `auction`.
func play(auction: IllegalAuction) -> void:
	_clear()
	_auction = auction
	_heard = 0
	fast = false
	_old_camera = get_viewport().get_camera_3d()
	_camera.position = _marker("AuctionViewSpot").position
	_camera.look_at(to_global(_marker("AuctionLookSpot").position))
	_camera.make_current()
	_stand = STAND_SCENE.instantiate()
	_stand.name = "Stand"
	_stand.transform = _marker("AuctionCardSpot").transform
	add_child(_stand)
	CardFace.set_holo(_card_material(), auction.card)
	_show_art()
	panel.open(auction)
	_play(YourShopSounds.knock())
	_enter(Phase.KNOCK)


## Da qui in poi la scena va più svelta.
func speed_up() -> void:
	if is_playing():
		fast = true
		panel.show_fast()


func _process(delta: float) -> void:
	if phase == Phase.IDLE or Game.paused:
		return
	if is_playing():
		_show_art()
	advance(delta * FAST if fast and is_playing() else delta)


func _unhandled_input(event: InputEvent) -> void:
	if not is_playing() or fast:
		return
	var click: bool = event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT
	if click or event.is_action_pressed("jump"):
		speed_up()
		get_viewport().set_input_as_handled()


## Va avanti di `delta` secondi di scena (lo chiama anche il test).
func advance(delta: float) -> void:
	_time += delta
	for bidder in bidders:
		bidder.advance(delta)
	match phase:
		Phase.KNOCK:
			if _time >= KNOCK_SECONDS:
				_bring_in()
				_enter(Phase.ENTER)
		Phase.ENTER:
			if not _anyone_walking():
				panel.show_price(_auction, 0)
				_enter(Phase.OPENING)
		Phase.OPENING:
			if _time >= OPENING_SECONDS:
				_next_raise()
				_enter(Phase.BIDDING)
		Phase.BIDDING:
			if _time >= BID_SECONDS:
				if _heard < _auction.raises.size():
					_next_raise()
					_enter(Phase.BIDDING)
				else:
					panel.show_sold()
					_play(YourShopSounds.gavel())
					bidders[_auction.winner()].model.react(CharacterModel.SURPRISE)
					_enter(Phase.SOLD)
		Phase.SOLD:
			if _time >= SOLD_SECONDS:
				_send_away()
				_enter(Phase.LEAVING)
				finished.emit()
		Phase.LEAVING:
			if not _anyone_walking():
				_clear()


func _enter(next: Phase) -> void:
	phase = next
	_time = 0.0


func _bring_in() -> void:
	for i in IllegalAuction.BIDDERS:
		var bidder := HoodedBidder.new()
		bidder.name = "Bidder%d" % i
		add_child(bidder)
		bidder.setup(i)
		bidder.position = _marker("DoorOutside").position
		var spot := _marker("AuctionSpot%d" % i)
		var path: Array[Vector3] = [_marker("DoorInside").position, spot.position]
		bidder.walk(path, spot.rotation.y, i * WALK_DELAY)
		bidders.append(bidder)


func _next_raise() -> void:
	for bidder in bidders:
		bidder.hush()
	var who := _auction.raises[_heard]
	_heard += 1
	bidders[who].bid(_auction.price_after(_heard))
	panel.show_price(_auction, _heard)
	_play(YourShopSounds.bid(_heard))


## Se ne vanno, dall'ultimo entrato, con la carta; la camera torna quella di prima.
func _send_away() -> void:
	panel.close()
	_stand.queue_free()
	_stand = null
	if is_instance_valid(_old_camera):
		_old_camera.make_current()
	for i in bidders.size():
		bidders[i].hush()
		var path: Array[Vector3] = [_marker("DoorInside").position, _marker("DoorOutside").position]
		bidders[i].walk(path, 0.0, (bidders.size() - 1 - i) * WALK_DELAY)


func _clear() -> void:
	for bidder in bidders:
		bidder.queue_free()
	bidders.clear()
	if _stand != null:
		_stand.queue_free()
		_stand = null
	phase = Phase.IDLE


func _anyone_walking() -> bool:
	return bidders.any(func(b: HoodedBidder) -> bool: return b.is_walking())


## L'immagine della carta, che all'inizio può essere ancora la faccia semplificata (§12.4).
func _show_art() -> void:
	var texture := CardArt.big_texture(_auction.card)
	_card_material().set_shader_parameter("tex", texture)
	panel.show_art(texture)


func _card_material() -> ShaderMaterial:
	return (_stand.get_node("Card") as MeshInstance3D).material_override as ShaderMaterial


func _play(stream: AudioStream) -> void:
	_sound.stream = stream
	_sound.play()


func _marker(marker_name: String) -> Marker3D:
	return _building.get_node(marker_name) as Marker3D
