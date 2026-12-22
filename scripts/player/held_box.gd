class_name HeldBox
extends Node3D
## Il box o la chiave della vetrinetta che hai in mano, davanti alla camera (SPEC §3.6): le stesse
## scene visive del negozio, senza collisioni, così il raggio d'interazione ci passa attraverso.
## Con un box nascosto nel Borsone non si vede niente. Legge il Run in corso.

const BOX_SCENE := preload("res://scenes/city/visual/box.tscn")
const KEY_SCENE := preload("res://scenes/city/visual/key.tscn")
## Il box sta basso al centro, a due mani; la chiave a destra, in piedi.
const BOX_SPOT := Transform3D(Basis.IDENTITY, Vector3(0, -0.42, -0.62))
const KEY_SPOT := Vector3(0.24, -0.18, -0.5)

var _box: StaticBody3D
var _key: StaticBody3D
var _shown: Box = null


func _ready() -> void:
	_box = _held(BOX_SCENE)
	_box.transform = BOX_SPOT
	_key = _held(KEY_SCENE)
	_key.position = KEY_SPOT
	_key.rotation = Vector3(PI / 2.0, 0, PI / 2.0)
	_refresh()


func _process(_delta: float) -> void:
	_refresh()


## Se si vede un box in mano.
func shows_box() -> bool:
	return visible and _box.visible


## Se si vede la chiave in mano.
func shows_key() -> bool:
	return visible and _key.visible


func _refresh() -> void:
	var run: Run = Game.run
	var in_hand: Array[CarriedBox] = []
	if run != null:
		in_hand = run.boxes_in_hand()
	_box.visible = not in_hand.is_empty()
	_key.visible = run != null and run.key_shop >= 0
	visible = _box.visible or _key.visible
	if _box.visible and in_hand.back().box != _shown:
		_shown = in_hand.back().box
		(_box.get_node("Mesh") as MeshInstance3D).material_override = CardArt.pack_material(_shown.card_set)


func _held(scene: PackedScene) -> StaticBody3D:
	var body: StaticBody3D = scene.instantiate()
	body.collision_layer = 0
	add_child(body)
	for geometry: GeometryInstance3D in body.find_children("*", "GeometryInstance3D", true, false):
		geometry.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return body
