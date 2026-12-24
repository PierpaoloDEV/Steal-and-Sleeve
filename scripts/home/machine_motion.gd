class_name MachineMotion
extends Node
## Come si muove una parte di un macchinario (SPEC §6.7, §12.6). Sta nella scena visiva del macchinario,
## accanto al modello, e muove il nodo `part` seguendo la simulazione a tick: se il macchinario è fermo sta
## ferma anche la parte. La fa avanzare `MachineModel.follow`. Chi rifà un modello decide qui cosa si muove
## e quanto, senza toccare il codice.

## Che cosa dà il movimento:
## - `CLOCK`: gira sempre, `amount` al secondo (la parabola della centralina); con `keys` ripete quei
##   valori, `amount` volte al secondo (le ventose della linea).
## - `BUSY`: come `CLOCK`, ma solo mentre c'è merce (rulli, lame).
## - `WORK`: segue il lavoro sulla bustina o sulla carta: passa per i valori di `keys` da quando comincia a
##   quando finisce, e a macchinario vuoto torna al primo.
## - `EXIT`: guarda il lato dove va la merce, o da cui viene per l'unione.
## - `HOLD`: va ad `amount` mentre c'è merce e torna a 0 quando non ce n'è (un portellino).
enum Drive { CLOCK, BUSY, WORK, EXIT, HOLD }
## In che modo si muove: attorno a un asse (gradi) o lungo un asse (metri).
enum Move { TURN_X, TURN_Y, TURN_Z, SLIDE_X, SLIDE_Y, SLIDE_Z }

## Quanto in fretta una parte arriva dove deve, in frazione al secondo (`EXIT`, `HOLD`, e `WORK` a vuoto).
const EASE := 12.0

## Il nodo da muovere, dalla radice della scena; quello che dice il modello è la sua posa a riposo.
@export var part: NodePath
@export var drive := Drive.CLOCK
@export var move := Move.TURN_Y
## Gradi o metri: al secondo per `CLOCK` e `BUSY`, in tutto per `HOLD`.
@export var amount := 90.0
## I valori lungo il lavoro (`WORK`) o lungo un giro (`CLOCK`, `BUSY`), a distanza uguale tra loro.
@export var keys := PackedFloat32Array()
## Per `WORK`: di quanta parte del lavoro è avanti rispetto agli altri (bracci che si danno il turno).
@export_range(0.0, 1.0) var phase := 0.0

## Il valore di adesso, in gradi o metri (per i test).
var value := 0.0

var _node: Node3D
var _turned := 0.0
var _rest := Transform3D.IDENTITY


## Porta avanti la parte di `delta` secondi della simulazione. `work` è il lavoro fatto, da 0 a 1 (-1 se è
## vuoto), `side` il lato dell'uscita come in `MachineView.SIDES` (-1 per restare dov'è).
func advance(delta: float, busy: bool, work: float, side: int) -> void:
	if _node == null:
		_node = owner.get_node(part) as Node3D
		_rest = _node.transform
		value = _start()
		_apply()
	var before := value
	var ease := clampf(delta * EASE, 0.0, 1.0)
	match drive:
		Drive.CLOCK, Drive.BUSY:
			if busy or drive == Drive.CLOCK:
				_turned = fposmod(_turned + amount * delta, 360.0)
			value = _turned if keys.is_empty() else sample(fposmod(_turned + phase, 1.0))
		Drive.WORK:
			value = sample(fposmod(work + phase, 1.0)) if work >= 0.0 else lerpf(value, _start(), ease)
		Drive.EXIT:
			if side >= 0:
				value = rad_to_deg(lerp_angle(deg_to_rad(value), -side * PI / 2.0, ease))
		Drive.HOLD:
			value = lerpf(value, amount if busy else 0.0, ease)
	if value != before:
		_apply()


## Il valore di `keys` a `at` del lavoro, da 0 a 1, con le partenze e gli arrivi morbidi.
func sample(at: float) -> float:
	if keys.is_empty():
		return 0.0
	var place := clampf(at, 0.0, 1.0) * (keys.size() - 1)
	var from := mini(int(place), keys.size() - 1)
	return lerpf(keys[from], keys[mini(from + 1, keys.size() - 1)], smoothstep(0.0, 1.0, place - from))


func _start() -> float:
	return sample(phase) if drive == Drive.WORK else 0.0


func _apply() -> void:
	var axis: Vector3 = [Vector3.RIGHT, Vector3.UP, Vector3.BACK][move % 3]
	if move < Move.SLIDE_X:
		_node.transform = Transform3D(_rest.basis * Basis(axis, deg_to_rad(value)), _rest.origin)
	else:
		_node.transform = _rest.translated_local(axis * value)
