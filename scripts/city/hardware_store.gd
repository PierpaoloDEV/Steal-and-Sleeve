class_name HardwareStore
extends Node
## La Ferramenta Industriale (SPEC §6.3), di fronte al tuo negozio: un negozio vero della strada
## in cui si entra in prima persona. Apre la sera: la saracinesca si alza, le luci si accendono
## e al bancone **[E]** apre il tablet sulla scheda Ferramenta (`counter_used`). Di giorno è
## chiusa e al buio.
## L'aspetto sta nella scena visiva `hardware_store.tscn`, dentro il fondale della città; questo
## nodo la prende in mano e la tiene in pari col Run.

## Il giocatore ha premuto [E] al bancone: la città apre il tablet sulla scheda Ferramenta.
signal counter_used

var run: Run
## La scena della Ferramenta nel fondale.
var building: Node3D
var counter: Interactable

var _door: StaticBody3D
var _lamps: Array[OmniLight3D] = []
var _open := false


## Prende in mano la Ferramenta `p_building` del fondale, per il Run `p_run`.
func setup(p_run: Run, p_building: Node3D) -> void:
	run = p_run
	building = p_building
	_door = building.get_node("Door") as StaticBody3D
	for lamp_name in ["Lamp", "Lamp2"]:
		_lamps.append(building.get_node(lamp_name) as OmniLight3D)
	counter = Interactable.new()
	counter.name = "Interactable"
	counter.prompt_key = "HARDWARE_COUNTER"
	counter.interacted.connect(func(_by: Node) -> void: counter_used.emit())
	building.get_node("Counter").add_child(counter)
	_open = not run.is_evening()
	_sync()


func _process(_delta: float) -> void:
	if run != null:
		_sync()


## Se adesso è aperta: solo di sera.
func is_open() -> bool:
	return _open


## Se `point` (nel mondo) è dentro la Ferramenta.
func contains(point: Vector3) -> bool:
	var a := (building.get_node("InteriorMin") as Node3D).global_position
	var b := (building.get_node("InteriorMax") as Node3D).global_position
	var low := a.min(b)
	var high := a.max(b)
	return point.x > low.x and point.x < high.x and point.z > low.z and point.z < high.z


func _sync() -> void:
	var open := run.is_evening()
	if open == _open:
		return
	_open = open
	_door.visible = not open
	(_door.get_node("Shape") as CollisionShape3D).disabled = open
	counter.enabled = open
	for lamp in _lamps:
		lamp.visible = open
