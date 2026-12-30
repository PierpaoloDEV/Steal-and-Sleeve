class_name HeldBundle
extends Node3D
## Il mazzetto che hai in mano, a sinistra davanti alla camera (SPEC §7.4): una pila di carte, più
## spessa quando sono di più, con in cima l'ultima presa o quella scelta con la rotella. Senza
## collisioni, così il raggio
## d'interazione ci passa attraverso. In modalità costruzione non si vede (§6.1). Legge il Run in
## corso.

const CARD_SHADER := preload("res://assets/shaders/card_holo_3d.gdshader")
const PAPER := preload("res://assets/materials/paper_white.tres")
const CARD_SIZE := Vector2(0.13, 0.13 * 716.0 / 512.0)
const SPOT := Vector3(-0.3, -0.2, -0.6)
## Un po' di fianco: così si vede il taglio delle carte, e quanto è alta la pila.
const TILT := Vector3(-0.2, -0.35, 0.1)
## Lo spessore di una carta sola e quello del mazzetto più alto, che si raggiunge a `FULL_AT` carte.
const THIN := 0.003
const THICK := 0.09
const FULL_AT := 2000

var _pile: MeshInstance3D
var _top: MeshInstance3D
var _paint: ShaderMaterial
var _card: Card
var _shown_run: Run
var _shown_count := -1


func _ready() -> void:
	position = SPOT
	rotation = TILT
	_pile = MeshInstance3D.new()
	_pile.name = "Pile"
	_pile.mesh = BoxMesh.new()
	_pile.material_override = PAPER
	_pile.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_pile)
	_top = MeshInstance3D.new()
	_top.name = "Top"
	var quad := QuadMesh.new()
	quad.size = CARD_SIZE
	_top.mesh = quad
	_paint = ShaderMaterial.new()
	_paint.shader = CARD_SHADER
	_top.material_override = _paint
	_top.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_top)
	CardArt.art_ready.connect(_on_art_ready)
	_refresh()


func _process(_delta: float) -> void:
	_refresh()


## Quanto è spesso un mazzetto di `count` carte: cresce in fretta all'inizio, poi sempre meno.
static func thickness(count: int) -> float:
	return lerpf(THIN, THICK, clampf(log(maxf(count, 1.0)) / log(FULL_AT), 0.0, 1.0))


func _refresh() -> void:
	var run: Run = Game.run
	var count := run.bundle.size() if run != null and not run.building else 0
	var top := run.bundle_in_order().top() if count > 0 else null
	if run == _shown_run and count == _shown_count and top == _card:
		return
	_shown_run = run
	_shown_count = count
	visible = count > 0
	_card = top
	if count == 0:
		return
	var deep := thickness(count)
	(_pile.mesh as BoxMesh).size = Vector3(CARD_SIZE.x * 0.99, CARD_SIZE.y * 0.99, deep)
	# La pila cresce all'indietro: la carta in cima resta dov'è.
	_pile.position.z = -deep / 2.0 - 0.0005
	_paint.set_shader_parameter("tex", CardArt.big_texture(_card))
	CardFace.set_holo(_paint, _card)


## La carta in cima è pronta: al posto della faccia semplificata prende quella vera.
func _on_art_ready(key: String) -> void:
	if _card != null and _card.art_key() == key:
		_paint.set_shader_parameter("tex", CardArt.big_texture(_card))
