class_name LightPreset
extends Resource
## Un preset di luce della guida di stile (docs/art-style.md §6): l'`Environment` e le luci di
## un posto. Stanno in `res://assets/environments/`: strada di giorno, strada di sera, interno
## dei negozi, tuo negozio e retrobottega. Li mescola `CityLighting`.
##
## Dei due preset della strada contano cielo, nebbia e sole: sono l'ora del giorno, e si
## vedono anche dalle vetrine. Dei preset degli interni contano solo la luce d'ambiente,
## l'esposizione e gli effetti (`PLACE_KEYS`): il cielo resta quello dell'ora.

## Le proprietà dell'`Environment` che dipendono dall'ora (cielo e nebbia).
const TIME_KEYS: Array[StringName] = [
	&"background_energy_multiplier", &"fog_density", &"fog_light_color", &"fog_light_energy",
	&"fog_sky_affect",
]
## Le proprietà del cielo (`ProceduralSkyMaterial`) che dipendono dall'ora.
const SKY_KEYS: Array[StringName] = [
	&"sky_top_color", &"sky_horizon_color", &"ground_horizon_color", &"ground_bottom_color",
	&"sky_energy_multiplier",
]
## Le proprietà dell'`Environment` che dipendono da dove sei (strada, negozio, tuo negozio).
const PLACE_KEYS: Array[StringName] = [
	&"ambient_light_color", &"ambient_light_energy", &"ambient_light_sky_contribution",
	&"tonemap_exposure", &"ssao_intensity", &"ssil_intensity", &"glow_intensity",
	&"glow_bloom", &"sdfgi_energy",
]

## Tonemapping AgX, ombre di contatto (SSAO), luce rimbalzata (SSIL), bagliore, cielo e nebbia.
@export var environment: Environment
@export_group("Sole")
## Solo per i preset della strada: la luce del sole (o della luna) a quell'ora.
@export var sun_color := Color.WHITE
@export_range(0.0, 8.0) var sun_energy := 1.0
@export_group("Lampade")
## Le lampade che questo preset accende: per gruppo, colore ed energia.
@export var lamps: Array[LampLight] = []


## I valori del preset, per nome: le chiavi dell'`Environment` così come sono, quelle del
## cielo col prefisso `sky:`, il sole come `sun:color` e `sun:energy`, le lampade come
## `<gruppo>:color` e `<gruppo>:energy`.
func values(keys: Array[StringName]) -> Dictionary:
	var out := {}
	for key in keys:
		out[key] = environment.get(key)
	return out


func sky_values() -> Dictionary:
	var out := {}
	var sky := environment.sky.sky_material if environment.sky != null else null
	if sky == null:
		return out
	for key in SKY_KEYS:
		out[&"sky:" + key] = sky.get(key)
	return out


func sun_values() -> Dictionary:
	return {&"sun:color": sun_color, &"sun:energy": sun_energy}


func lamp_values() -> Dictionary:
	var out := {}
	for lamp in lamps:
		out[StringName(lamp.group + ":color")] = lamp.color
		out[StringName(lamp.group + ":energy")] = lamp.energy
	return out
