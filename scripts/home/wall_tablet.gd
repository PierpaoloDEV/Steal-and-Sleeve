class_name WallTablet
extends Node3D
## Il **tablet appeso** nel retrobottega (SPEC §9.0): di giorno sta sul gancio e con **E** si apre in
## sola lettura (`used`); la sera lo hai in mano, si apre con Tab e il gancio resta vuoto.
## L'aspetto sta in `wall_tablet.tscn` (§12.6): l'origine è contro il muro, il fronte guarda +Z.

## Il giocatore lo ha preso dal gancio: la città apre il tablet.
signal used

const SCENE := preload("res://scenes/home/visual/wall_tablet.tscn")
## Quanto ci si può allontanare leggendolo di giorno, in metri: più in là torna sul gancio.
const READ_DISTANCE := 3.0

var run: Run
## Se il giocatore lo sta leggendo: finché lo ha in mano il gancio è vuoto.
var reading := false

var _tablet: Node3D
var _use: Interactable


func setup(p_run: Run) -> void:
	run = p_run
	var visual := SCENE.instantiate()
	visual.name = "Visual"
	add_child(visual)
	_tablet = visual.get_node("Tablet") as Node3D
	_use = Interactable.new()
	_use.name = "Interactable"
	_use.prompt_key = "TABLET_LOOK"
	_use.interacted.connect(func(_by: Node) -> void: used.emit())
	visual.get_node("Board").add_child(_use)
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


## Se adesso il tablet è sul gancio.
func is_hung() -> bool:
	return not run.is_evening() and not reading


## Se da `point` (nel mondo) lo si può ancora leggere.
func in_reach(point: Vector3) -> bool:
	var away := point - global_position
	return Vector2(away.x, away.z).length() <= READ_DISTANCE


func _sync() -> void:
	_tablet.visible = is_hung()
	_use.enabled = is_hung()
