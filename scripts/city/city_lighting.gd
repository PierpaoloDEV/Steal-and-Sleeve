class_name CityLighting
extends Node
## La luce della città (guida di stile §6): mescola i quattro preset di
## `res://assets/environments/` secondo l'ora e il posto dove sei.
## L'ora (giorno o sera) sceglie tra i due preset della strada: cielo, nebbia, sole e
## lampioni. Il posto (strada, un negozio, il tuo negozio) sceglie luce d'ambiente,
## esposizione ed effetti: dentro valgono quelli dell'interno, ma dalla vetrina si vede il
## cielo dell'ora. Le lampade dei negozi e del tuo negozio stanno sempre come dice il loro
## preset; quando accenderle lo decidono le scene.
## Ogni cambio scivola verso il preset nuovo in `BLEND_SECONDS`, così niente scatta: né
## entrando da una porta né quando arriva la sera.

enum Place { STREET, SHOP, YOUR_SHOP }

const STREET_DAY: LightPreset = preload("res://assets/environments/street_day.tres")
const STREET_EVENING: LightPreset = preload("res://assets/environments/street_evening.tres")
const SHOP_INTERIOR: LightPreset = preload("res://assets/environments/shop_interior.tres")
const YOUR_SHOP: LightPreset = preload("res://assets/environments/your_shop.tres")
## In quanto tempo la luce fa il 95% della strada verso il preset nuovo.
const BLEND_SECONDS := 1.2
## Sotto questa differenza un valore è arrivato e si smette di aggiornare.
const SETTLED := 0.001

## La strada di giorno e di sera: cambiano col tema della città (§3.1).
var street_day := STREET_DAY
var street_evening := STREET_EVENING
## Di sera vale il preset della strada di sera.
var evening := false
## Dove sei: decide l'ambiente.
var place := Place.STREET
## L'ambiente vivo della città: una copia di quello della strada di giorno che si muove
## verso i preset.
var environment: Environment

var _sun: DirectionalLight3D
## I valori di adesso, per nome (`LightPreset.values` e compagni).
var _now := {}
var _settled := false


## Prende in mano ambiente e sole della città e mette subito la luce giusta.
func setup(world: WorldEnvironment, sun: DirectionalLight3D) -> void:
	environment = street_day.environment.duplicate(true)
	world.environment = environment
	_sun = sun
	_apply_quality()
	_apply_shadows()
	if not Settings.changed.is_connected(_on_setting_changed):
		Settings.changed.connect(_on_setting_changed)
	snap()


func _on_setting_changed(key: String) -> void:
	if key == "quality":
		_apply_quality()
	elif key == "shadows":
		_apply_shadows()


## In qualità Bassa niente effetti: la scena resta leggibile e la scheda video lavora la metà.
func _apply_quality() -> void:
	var effects := Settings.has_effects()
	environment.ssao_enabled = effects and street_day.environment.ssao_enabled
	environment.ssil_enabled = effects and street_day.environment.ssil_enabled
	environment.glow_enabled = effects and street_day.environment.glow_enabled


## L'ombra del sole; quelle delle lampade le spegne `Settings`.
func _apply_shadows() -> void:
	_sun.shadow_enabled = Settings.has_shadows()


## Salta la dissolvenza: la luce va subito al preset (all'avvio della città).
func snap() -> void:
	_now = target()
	_apply()
	_settled = true


## I valori verso cui va la luce adesso.
func target() -> Dictionary:
	var time := street_evening if evening else street_day
	var here: LightPreset = time
	match place:
		Place.SHOP:
			here = SHOP_INTERIOR
		Place.YOUR_SHOP:
			here = YOUR_SHOP
	var out := time.values(LightPreset.TIME_KEYS)
	out.merge(time.sky_values())
	out.merge(time.sun_values())
	out.merge(time.lamp_values())
	out.merge(here.values(LightPreset.PLACE_KEYS))
	out.merge(SHOP_INTERIOR.lamp_values())
	out.merge(YOUR_SHOP.lamp_values())
	# Senza ombre il tetto non ferma il sole: al chiuso si spegne lui, se no i negozi si schiariscono.
	if place != Place.STREET and not Settings.has_shadows():
		out[&"sun:energy"] = 0.0
	return out


## Il valore di adesso di una chiave (per i test e il banco di prova).
func now(key: StringName) -> Variant:
	return _now.get(key)


func _process(delta: float) -> void:
	if environment == null:
		return
	var goal := target()
	if _settled and _same(goal):
		return
	var weight := 1.0 - exp(-delta * 3.0 / BLEND_SECONDS)
	var done := true
	for key: StringName in goal:
		var to: Variant = goal[key]
		var from: Variant = _now.get(key, to)
		var next: Variant = lerp(from, to, weight)
		if _distance(next, to) < SETTLED:
			next = to
		else:
			done = false
		_now[key] = next
	_apply()
	_settled = done


## Le lampade di una scena appena costruita (un negozio nuovo) prendono subito la luce.
func refresh_lamps() -> void:
	_apply()


func _same(goal: Dictionary) -> bool:
	for key: StringName in goal:
		if not _now.has(key) or _distance(_now[key], goal[key]) >= SETTLED:
			return false
	return true


static func _distance(a: Variant, b: Variant) -> float:
	if a is Color:
		var d: Color = a - b
		return absf(d.r) + absf(d.g) + absf(d.b) + absf(d.a)
	return absf(float(a) - float(b))


func _apply() -> void:
	var sky := environment.sky.sky_material if environment.sky != null else null
	var lamps := {}
	for key: StringName in _now:
		var value: Variant = _now[key]
		var id := String(key)
		if id.begins_with("sky:"):
			if sky != null:
				sky.set(id.trim_prefix("sky:"), value)
		elif id == "sun:color":
			if _sun != null:
				_sun.light_color = value
		elif id == "sun:energy":
			if _sun != null:
				_sun.light_energy = value
		elif id.contains(":"):
			lamps[id] = value
		else:
			environment.set(key, value)
	if not is_inside_tree():
		return
	for id: String in lamps:
		var parts := id.split(":")
		for light: Light3D in get_tree().get_nodes_in_group(parts[0]):
			if parts[1] == "color":
				light.light_color = lamps[id]
			else:
				light.light_energy = lamps[id]
