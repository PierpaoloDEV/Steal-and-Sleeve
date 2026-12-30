class_name ShopCustomer
extends Node3D
## Un cliente del tuo negozio (SPEC §5.4) che recita una visita già decisa dal Run
## (`YourShopSales.Visit`): entra dalla porta, va all'espositore dove ha preso la prima carta (o
## allo Scaffale sigillati), ci pensa un po', paga al bancone e se ne va. Non tocca i dati: i
## soldi li ha già contati il Run. Il Riccone ha il cilindro, l'Influencer gli occhiali e,
## davanti all'espositore, il telefono in mano per la foto.
## Il percorso è una fila di punti a terra, nello spazio del negozio: si cammina in linea retta
## da uno all'altro, e il negozio li sceglie lungo i corridoi liberi.

## Il cliente ha finito di pagare: il commesso batte lo scontrino.
signal paying
## È uscito dalla porta: il negozio lo toglie.
signal left

const MODEL_SCENE := preload("res://scenes/npc/visual/customer_model.tscn")
const SPEED := 1.4
const BROWSE_SECONDS := 2.6
const PAY_SECONDS := 1.4
const VOICE_HEARD_FROM := 10.0
## Gli accessori di un cliente qualunque: uno a caso, o niente.
const EVERYDAY_LOOKS: Array[String] = ["Cap", "Beanie", ""]

var kind := YourShopSales.Kind.NORMAL
var model: CharacterModel

var _voice: AudioStreamPlayer3D
var _path: Array[Vector3] = []
## Dopo quale punto del percorso si ferma a guardare, e dopo quale paga.
var _browse_at := -1
var _pay_at := -1
## Dove guarda mentre è fermo.
var _browse_facing := 0.0
var _pay_facing := 0.0
var _wait := 0.0
var _reached := 0
var _paid := false
var _gone := false


## Il cliente di tipo `p_kind` che fa il percorso `path`: si ferma a guardare in
## `path[browse_at]` voltato verso `browse_facing` (yaw) e paga in `path[pay_at]`.
func setup(p_kind: YourShopSales.Kind, path: Array[Vector3], browse_at: int, browse_facing: float,
		pay_at: int, pay_facing: float, dice: RandomNumberGenerator) -> void:
	kind = p_kind
	_path = path
	_browse_at = browse_at
	_browse_facing = browse_facing
	_pay_at = pay_at
	_pay_facing = pay_facing
	model = MODEL_SCENE.instantiate()
	model.name = "Model"
	add_child(model)
	SmoothMotion.of(model)
	model.set_skin(CharacterModel.SKIN_TONES[dice.randi_range(0, CharacterModel.SKIN_TONES.size() - 1)])
	var look := ""
	var tone := Babble.CUSTOMER
	match kind:
		YourShopSales.Kind.RICH:
			look = "TopHat"
			tone = Babble.RICH
		YourShopSales.Kind.INFLUENCER:
			look = "Shades"
			tone = Babble.INFLUENCER
		_:
			look = EVERYDAY_LOOKS[dice.randi_range(0, EVERYDAY_LOOKS.size() - 1)]
	if look != "":
		(_looks().get_node(look) as Node3D).visible = true
	_voice = Babble.speaker(self, tone, VOICE_HEARD_FROM)
	position = path[0]
	_reached = 0
	model.set_motion(CharacterModel.Motion.WALK, SPEED)


## Diventa la persona `index` di `CustomerModel.PEOPLE`, con la sua statura.
func look_like(index: int) -> void:
	var customer := model as CustomerModel
	customer.set_person(index)
	customer.scale = Vector3.ONE * customer.stature()


## Quale accessorio porta: il nome del nodo sotto `Looks`, vuoto se nessuno.
func look_name() -> String:
	for child in _looks().get_children():
		if (child as Node3D).visible:
			return child.name
	return ""


## Se ha già pagato (ha la borsa al fianco).
func has_paid() -> bool:
	return _paid


## Se è già uscito dalla porta.
func is_gone() -> bool:
	return _gone


func _physics_process(delta: float) -> void:
	advance(delta)


## Va avanti di `delta` secondi lungo il percorso (lo chiama anche il test).
func advance(delta: float) -> void:
	if _wait > 0.0:
		_wait -= delta
		if _wait <= 0.0:
			_set_moving(true)
		return
	var next := _reached + 1
	if next >= _path.size():
		if not _gone:
			_gone = true
			set_physics_process(false)
			left.emit()
		return
	var to := _path[next] - position
	to.y = 0.0
	var step := SPEED * delta
	if to.length() > step:
		position += to.normalized() * step
		rotation.y = atan2(-to.x, -to.z)
		return
	position = _path[next]
	_reached = next
	if _reached == _browse_at:
		_stop(BROWSE_SECONDS, _browse_facing)
		if kind == YourShopSales.Kind.INFLUENCER:
			model.set_motion(CharacterModel.Motion.PHONE)
			model.show_phone(true)
	elif _reached == _pay_at:
		_stop(PAY_SECONDS, _pay_facing)
		_paid = true
		(model.get_node("Model/armature/Skeleton3D/Carry/Bag") as Node3D).visible = true
		if kind == YourShopSales.Kind.RICH:
			model.react(CharacterModel.SURPRISE)
		Babble.say(_voice)
		EventBus.voice_heard.emit("CAPTION_CUSTOMER", tr("CAPTION_MUMBLE"), _voice, VOICE_HEARD_FROM)
		paying.emit()


func _stop(seconds: float, facing: float) -> void:
	_wait = seconds
	rotation.y = facing
	model.set_motion(CharacterModel.Motion.IDLE)


func _set_moving(moving: bool) -> void:
	model.show_phone(false)
	model.set_motion(CharacterModel.Motion.WALK if moving else CharacterModel.Motion.IDLE, SPEED)


func _looks() -> Node:
	return model.get_node("Model/armature/Skeleton3D/Looks")
