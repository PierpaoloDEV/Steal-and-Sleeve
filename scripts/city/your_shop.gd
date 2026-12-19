class_name YourShop
extends Node3D
## Il tuo negozio (SPEC §3.1): il locale sulla strada e il retrobottega dietro. I muri li
## alza la città; qui ci sono le cose che si usano e quello che dice se sei a casa.
## - Lo **Scivolo** (§3.4), appena dentro la porta: "[E] Svuota tasche" manda le bustine
##   nel Deposito del retrobottega. Si usa sempre, di giorno e di sera.
## - Il **Cartello** sulla vetrina (§2): dice APERTO di giorno e CHIUSO dalla chiusura in poi.
##   Di sera lo si gira su APERTO, dopo una conferma che chiede la città (`open_requested`).
## Di giorno nel tuo negozio si può usare solo lo Scivolo; tutto il resto è della sera e
## arriverà coi suoi ticket, acceso solo quando `Run.is_evening()`.
## La scena non tocca i dati: chiede le azioni al Run e si rimette in pari leggendolo.

## Il giocatore ha girato il Cartello: la città chiede conferma prima di aprire.
signal open_requested

## Lo Scivolo: un cestone con un tubo che scende nel retrobottega, a destra della porta.
const CHUTE_OFFSET := Vector3(1.7, 0, 0.9)
const CHUTE_RADIUS := 0.4
const CHUTE_HEIGHT := 1.0
## Il Cartello appeso alla vetrina, a sinistra della porta, all'altezza degli occhi.
const SIGN_OFFSET := Vector3(-1.9, 1.6, 0)
const SIGN_SIZE := Vector3(0.8, 0.32, 0.03)
## Dove ti ritrovi rientrando a fine giornata: nel locale, davanti alla porta.
const HOME_SPOT_DEPTH := 3.0

const CHUTE_COLOR := Color(0.45, 0.5, 0.55)
const OPEN_GREEN := Color(0.15, 0.5, 0.2)

var run: Run
var chute: StaticBody3D
var open_sign: StaticBody3D

var _width := 0.0
var _front := 0.0
var _back := 0.0
var _sign_words: Array[Label3D] = []


## Mette Scivolo e Cartello in un negozio largo `width` con la vetrina (il suo lato interno)
## a z = `front` e il muro di fondo a z = `back`, tutto nello spazio di questo nodo.
func setup(p_run: Run, width: float, front: float, back: float) -> void:
	run = p_run
	_width = width
	_front = front
	_back = back
	_build_chute()
	_build_sign()
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


## Se `point` (nel mondo) è dentro il tuo negozio, locale o retrobottega.
func contains(point: Vector3) -> bool:
	var local := to_local(point)
	return absf(local.x) < _width / 2.0 and local.z > _front and local.z < _back


## Dove ti ritrovi quando a fine giornata torni a casa (nel mondo).
func home_spot() -> Vector3:
	return to_global(Vector3(0, 0, _front + HOME_SPOT_DEPTH))


## Quello che dice il Cartello adesso, come chiave di traduzione.
func sign_key() -> String:
	return "SIGN_OPEN" if run.shops_open() else "SHOP_CLOSED"


func _sync() -> void:
	(chute.get_node("Interactable") as Interactable).enabled = run.can_empty_pockets()
	(open_sign.get_node("Interactable") as Interactable).enabled = run.is_evening()
	var key := sign_key()
	for words in _sign_words:
		if words.text != key:
			words.text = key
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
	chute = StaticBody3D.new()
	chute.name = "Chute"
	chute.position = Vector3(CHUTE_OFFSET.x, 0, _front + CHUTE_OFFSET.z)
	add_child(chute)
	var basket := MeshInstance3D.new()
	basket.name = "Basket"
	var cone := CylinderMesh.new()
	cone.top_radius = CHUTE_RADIUS
	cone.bottom_radius = CHUTE_RADIUS * 0.55
	cone.height = CHUTE_HEIGHT
	cone.material = _flat(CHUTE_COLOR)
	basket.mesh = cone
	basket.position.y = CHUTE_HEIGHT / 2.0
	chute.add_child(basket)
	# La bocca scura del tubo, vista dall'alto.
	var mouth := MeshInstance3D.new()
	mouth.name = "Mouth"
	var hole := CylinderMesh.new()
	hole.top_radius = CHUTE_RADIUS * 0.85
	hole.bottom_radius = CHUTE_RADIUS * 0.85
	hole.height = 0.02
	hole.material = _flat(Color(0.08, 0.08, 0.1))
	mouth.mesh = hole
	mouth.position.y = CHUTE_HEIGHT + 0.005
	chute.add_child(mouth)
	var shape := CollisionShape3D.new()
	var cylinder := CylinderShape3D.new()
	cylinder.radius = CHUTE_RADIUS
	cylinder.height = CHUTE_HEIGHT
	shape.shape = cylinder
	shape.position.y = CHUTE_HEIGHT / 2.0
	chute.add_child(shape)
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "EMPTY_POCKETS"
	use.interacted.connect(_on_chute_used)
	chute.add_child(use)


func _build_sign() -> void:
	open_sign = StaticBody3D.new()
	open_sign.name = "Sign"
	open_sign.position = Vector3(SIGN_OFFSET.x, SIGN_OFFSET.y, _front + SIGN_SIZE.z / 2.0 + 0.01)
	add_child(open_sign)
	var board := MeshInstance3D.new()
	board.name = "Board"
	var box := BoxMesh.new()
	box.size = SIGN_SIZE
	box.material = _flat(Cartoleria.PAPER)
	board.mesh = box
	open_sign.add_child(board)
	var shape := CollisionShape3D.new()
	var box_shape := BoxShape3D.new()
	box_shape.size = SIGN_SIZE
	shape.shape = box_shape
	open_sign.add_child(shape)
	# La faccia verso il locale e, sull'altro lato della vetrina, quella verso la strada.
	var through := SIGN_SIZE.z + 0.01 + Shop.WALL_THICKNESS
	var outside := MeshInstance3D.new()
	outside.name = "OutsideBoard"
	outside.mesh = box
	outside.position.z = -through - 0.005
	open_sign.add_child(outside)
	for side: float in [1.0, -1.0]:
		var words := Label3D.new()
		words.name = "Inside" if side > 0 else "Outside"
		words.font_size = 56
		words.pixel_size = 0.004
		words.outline_size = 0
		words.position.z = SIGN_SIZE.z / 2.0 + 0.003 if side > 0 else -through - SIGN_SIZE.z - 0.008
		words.rotation.y = 0.0 if side > 0 else PI
		words.double_sided = false
		open_sign.add_child(words)
		_sign_words.append(words)
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "FLIP_SIGN"
	use.interacted.connect(_on_sign_used)
	open_sign.add_child(use)


func _flat(color: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	return m
