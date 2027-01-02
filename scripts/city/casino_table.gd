class_name CasinoTable
extends Node3D
## Quello che hanno in comune i tavoli del casinò (SPEC §3.11): il modello, la carta puntata coricata sul panno
## e il pannello che si apre con E, col giocatore fermo finché non lo chiude.

const CARD_SHADER := preload("res://assets/shaders/card_holo_3d.gdshader")
const CARD_SIZE := Vector2(0.15, 0.21)
## La carta coricata sul panno.
const LYING := Basis(Vector3.RIGHT, -PI / 2.0)

var run: Run
var play: Interactable

var _scene: Node3D
var _card: MeshInstance3D
var _shown_card: Card
var _player: Player
var _wager_panel: WagerPanel


## Costruisce il tavolo `scene`, che ha `Body` da mirare e `CardSpot` per la carta, col suo pannello.
func _build(p_run: Run, scene: PackedScene, prompt_key: String, p_panel: WagerPanel) -> void:
	run = p_run
	_scene = scene.instantiate()
	add_child(_scene)
	_card = MeshInstance3D.new()
	_card.name = "Card"
	var quad := QuadMesh.new()
	quad.size = CARD_SIZE
	_card.mesh = quad
	var paint := ShaderMaterial.new()
	paint.shader = CARD_SHADER
	_card.material_override = paint
	_card.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_card.transform = (_scene.get_node("CardSpot") as Node3D).transform * Transform3D(LYING, Vector3.ZERO)
	_card.visible = false
	add_child(_card)
	play = Interactable.new()
	play.name = "Interactable"
	play.prompt_key = prompt_key
	play.interacted.connect(_on_play)
	_scene.get_node("Body").add_child(play)
	var layer := CanvasLayer.new()
	layer.name = "PanelLayer"
	layer.layer = 6
	add_child(layer)
	_wager_panel = p_panel
	_wager_panel.name = "Panel"
	layer.add_child(_wager_panel)
	_wager_panel.closed.connect(_on_closed)
	CardArt.art_ready.connect(_on_art_ready)


## Posa `card` sul panno; null la toglie.
func _lay(card: Card) -> void:
	_shown_card = card
	_card.visible = card != null
	if card != null:
		var paint := _card.material_override as ShaderMaterial
		paint.set_shader_parameter("tex", CardArt.big_texture(card))
		CardFace.set_holo(paint, card)


func _on_play(by: Node) -> void:
	_player = by as Player
	if _player != null:
		_player.lock()
	_wager_panel.open(run)


func _on_closed() -> void:
	if _player != null:
		_player.unlock()
		_player = null


func _on_art_ready(key: String) -> void:
	if _shown_card != null and _shown_card.art_key() == key:
		_lay(_shown_card)
