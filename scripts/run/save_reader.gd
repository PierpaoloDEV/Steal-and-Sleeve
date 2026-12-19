class_name SaveReader
extends RefCounted
## Legge un pezzo di salvataggio già passato dal JSON (SPEC §12.5) controllando i tipi:
## il JSON dà i numeri come float, e un file rovinato può avere di tutto. Ogni valore che
## manca o ha il tipo sbagliato segna `broken` (anche su chi ha creato questo lettore con
## `child`) e restituisce un valore neutro, così chi legge va avanti e alla fine guarda solo
## `broken`.

## Qualcosa non andava: il salvataggio non va usato.
var broken := false

var _data: Dictionary = {}
var _parent: SaveReader


func _init(source: Variant, parent: SaveReader = null) -> void:
	_parent = parent
	if source is Dictionary:
		_data = source
	else:
		fail()


## Un lettore per un pezzo dentro questo: i suoi errori valgono anche qui.
func child(source: Variant) -> SaveReader:
	return SaveReader.new(source, self)


## Segna il salvataggio come rovinato.
func fail() -> void:
	broken = true
	if _parent != null:
		_parent.fail()


## Un numero intero. Il JSON lo dà come float: va bene solo se non ha parte decimale.
func integer(key: String) -> int:
	var v: Variant = _data.get(key)
	if v is int:
		return v
	if v is float and is_finite(v) and v == floorf(v) and absf(v) < 9.0e15:
		return int(v)
	fail()
	return 0


## Un intero grande scritto come testo (seed, stato del generatore).
func big_integer(key: String) -> int:
	var v: Variant = _data.get(key)
	if v is String and (v as String).is_valid_int():
		return (v as String).to_int()
	fail()
	return 0


func number(key: String) -> float:
	var v: Variant = _data.get(key)
	if (v is float and is_finite(v)) or v is int:
		return float(v)
	fail()
	return 0.0


func boolean(key: String) -> bool:
	var v: Variant = _data.get(key)
	if v is bool:
		return v
	fail()
	return false


func text(key: String) -> String:
	var v: Variant = _data.get(key)
	if v is String:
		return v
	fail()
	return ""


## Una voce di un enum, scritta col suo nome; se non c'è, la prima.
func choice(key: String, names: Dictionary) -> int:
	var name := text(key)
	if names.has(name):
		return names[name]
	fail()
	return 0


func list(key: String) -> Array:
	var v: Variant = _data.get(key)
	if v is Array:
		return v
	fail()
	return []


## Tre numeri `[x, y, z]`.
func vector3(key: String) -> Vector3:
	var v := list(key)
	if v.size() != 3 or not v.all(func(n: Variant) -> bool: return (n is float and is_finite(n)) or n is int):
		fail()
		return Vector3.ZERO
	return Vector3(v[0], v[1], v[2])


## Le chiavi di questo pezzo, per i dizionari con chiavi libere (i set dell'Album).
func keys() -> Array:
	return _data.keys()


## Un valore che può mancare o essere null: lo restituisce così com'è.
func optional(key: String) -> Variant:
	return _data.get(key)
