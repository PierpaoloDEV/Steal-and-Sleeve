class_name HoodedBidder
extends Node3D
## Uno dei tre incappucciati dell'asta illegale (SPEC §5.4): cammina in linea retta lungo i punti
## che gli dà la scena (`AuctionStage`), grida il suo rilancio e se ne va. Non decide niente.

const MODEL_SCENE := preload("res://scenes/npc/visual/hooded_model.tscn")
const SPEED := 1.7
const VOICE_HEARD_FROM := 14.0

var model: CharacterModel

var _voice: AudioStreamPlayer3D
var _path: Array[Vector3] = []
var _facing := 0.0
var _wait := 0.0


## L'incappucciato `index` (da 0), col bordo del cappuccio del suo colore.
func setup(index: int) -> void:
	model = MODEL_SCENE.instantiate()
	model.name = "Model"
	add_child(model)
	(model.get_node("Model/armature/Skeleton3D/Hood/Rim%d" % index) as Node3D).visible = true
	model.show_phone(false)
	_voice = Babble.speaker(self, Babble.HOODED + 0.04 * index, VOICE_HEARD_FROM)


## Va lungo `path`, partendo dopo `delay` secondi, e alla fine si volta verso `facing` (yaw).
func walk(path: Array[Vector3], facing: float, delay := 0.0) -> void:
	_path = path.duplicate()
	_facing = facing
	_wait = delay


func is_walking() -> bool:
	return not _path.is_empty()


## Grida il suo prezzo, che gli resta sopra la testa finché non si zittisce.
func bid(price: int) -> void:
	_label().text = MoneyText.text(price)
	_label().visible = true
	model.react(CharacterModel.SHOUT)
	Babble.say(_voice)
	EventBus.voice_heard.emit("CAPTION_HOODED", shown_bid(), _voice, VOICE_HEARD_FROM)


func hush() -> void:
	_label().visible = false


## Il prezzo sopra la testa; vuoto se non sta rilanciando.
func shown_bid() -> String:
	return _label().text if _label().visible else ""


## Va avanti di `delta` secondi: lo chiama la scena, che può andare più in fretta.
func advance(delta: float) -> void:
	if _path.is_empty():
		return
	if _wait > 0.0:
		_wait -= delta
		return
	var to := _path[0] - position
	to.y = 0.0
	var step := SPEED * delta
	if to.length() > step:
		model.set_motion(CharacterModel.Motion.WALK, SPEED)
		position += to.normalized() * step
		rotation.y = atan2(-to.x, -to.z)
		return
	position = _path.pop_front()
	if _path.is_empty():
		rotation.y = _facing
		model.set_motion(CharacterModel.Motion.IDLE)


func _label() -> Label3D:
	return model.get_node("Bid") as Label3D
