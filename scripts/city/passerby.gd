class_name Passerby
extends FairVisitor
## Un passante della strada (SPEC §3.9): cammina come un visitatore della Fiera e a volte ha una bustina
## o una carta che sporge dalla tasca dietro. Si sfila tenendo premuto il tasto d'interazione da dietro
## di lui, anche mentre cammina: se resta indietro chi la sfila, la barra si svuota. Non se ne accorge
## nessuno. Le regole stanno nel Run (`rob_passerby`); dove va lo decide `Passersby`.

const PASSERBY_SCENE := preload("res://scenes/npc/visual/passerby_model.tscn")
const CARD_SHADER := preload("res://assets/shaders/card_holo_3d.gdshader")
const PACK_MESH := preload("res://assets/meshes/pack.tres")
const GOLD := preload("res://assets/materials/plastic_glossy_yellow.tres")
## Le due tasche dietro, destra e sinistra: quello che sporge sta in una a caso.
const POCKETS: Array[String] = ["Model/armature/Skeleton3D/Hips/PocketR", "Model/armature/Skeleton3D/Hips/PocketL"]
## Bustine e carte in tasca sono un po' più piccole, per starci.
const LOOT_SCALE := 0.8
## Quanto si mira attorno alla tasca: più della bustina, perché si muove.
const GRIP := Vector3(0.42, 0.5, 0.2)

## Quello che gli sporge dalla tasca; null se niente, o se gliel'hanno già preso.
var loot: StreetLoot
## Il negozio in cui sta entrando (indice nel Run); -1 se resta in strada.
var entering := -1

var _run: Run
var _grip: StaticBody3D
var _pick: Interactable
var _shown: Node3D
var _paint: ShaderMaterial


func _model_scene() -> PackedScene:
	return PASSERBY_SCENE


## Gli mette `p_loot` nella tasca dietro (null per niente).
func carry(run: Run, p_loot: StreetLoot) -> void:
	_run = run
	loot = p_loot
	if loot == null:
		return
	_shown = _card_mesh(loot.card) if loot.card != null else _pack_mesh(loot.pack)
	var side := _dice.randi_range(0, 1)
	_shown.scale = Vector3.ONE * LOOT_SCALE
	_shown.position *= LOOT_SCALE
	model.get_node(POCKETS[side]).add_child(_shown)
	_grip = StaticBody3D.new()
	_grip.name = "Grip"
	_grip.collision_layer = Shop.PACK_LAYER
	_grip.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = GRIP
	shape.shape = box
	_grip.add_child(shape)
	_grip.position = Vector3(0.1 if side == 0 else -0.1, 0.8, 0.3) * Vector3(1, model.stature(), 1)
	_pick = Interactable.new()
	_pick.name = "Interactable"
	_pick.prompt_key = "PICK_CARD" if loot.card != null else "PICK_POCKET"
	if loot.card != null:
		_pick.prompt_note = _rarity
	_pick.by_hand = true
	_pick.enabled = false
	_pick.interacted.connect(_on_picked)
	_grip.add_child(_pick)
	add_child(_grip)


## Toglie quello che sporge: rubato, o è sera.
func drop_loot() -> void:
	if loot == null:
		return
	loot = null
	_paint = null
	_shown.queue_free()
	_grip.queue_free()
	if CardArt.art_ready.is_connected(_on_art_ready):
		CardArt.art_ready.disconnect(_on_art_ready)


## Tiene in pari la tasca; `player` è il giocatore. Si sfila solo da dietro.
func sync(player: Vector3) -> void:
	if loot != null:
		_pick.enabled = player.is_finite() and to_local(player).z > 0.0 and _run.can_rob_passerby()
		_pick.hold_seconds = Perks.pocket_seconds(_run)


func _rarity() -> String:
	return tr(CardSetData.RARITY_KEYS[loot.card.rarity()]) if loot != null and loot.card != null else ""


func _on_picked(_by: Node) -> void:
	if _run.rob_passerby(loot):
		drop_loot()
		EventBus.passerby_robbed.emit()


func _pack_mesh(pack: Pack) -> Node3D:
	var out := MeshInstance3D.new()
	out.name = "Pack"
	out.mesh = PACK_MESH
	out.material_override = CardArt.pack_material(pack.card_set)
	out.position.y = Shop.PACK_SIZE.y / 2.0
	return out


## La carta con la cornice dorata, come quella rara dei tavoli.
func _card_mesh(card: Card) -> Node3D:
	var out := MeshInstance3D.new()
	out.name = "Card"
	var frame := BoxMesh.new()
	frame.size = Vector3(GameTable.CARD_SIZE.x + 0.014, GameTable.CARD_SIZE.y + 0.014, 0.004)
	frame.material = GOLD
	out.mesh = frame
	# Più in alto della bustina: è più corta, e se ne deve vedere più di metà.
	out.position.y = frame.size.y / 2.0 + 0.03
	var face := MeshInstance3D.new()
	face.name = "Face"
	var quad := QuadMesh.new()
	quad.size = GameTable.CARD_SIZE
	face.mesh = quad
	_paint = ShaderMaterial.new()
	_paint.shader = CARD_SHADER
	_paint.set_shader_parameter("tex", CardArt.big_texture(card))
	CardFace.set_holo(_paint, card)
	face.material_override = _paint
	face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	face.position.z = frame.size.z / 2.0 + 0.001
	out.add_child(face)
	CardArt.art_ready.connect(_on_art_ready)
	return out


func _on_art_ready(key: String) -> void:
	if loot != null and loot.card != null and loot.card.art_key() == key:
		_paint.set_shader_parameter("tex", CardArt.big_texture(loot.card))
