class_name PlaceAmbience
extends SoundFader
## I rumori di fondo del posto dove sei (SPEC §10.3): la strada del tema di città, con gli animali finché
## è giorno, e il brusio dei negozi, che cresce col livello. La città dice cosa si deve sentire
## (`listen`); qui si passa da uno all'altro con una dissolvenza.
## Quelli dei macchinari hanno un posto nel mondo e stanno in `MachineSounds`.

const FADE_SECONDS := 1.5
## Quanto resta della strada stando al chiuso, in dB.
const INDOORS_DB := -16.0
## Che brusio c'è in un negozio di ogni livello, e di quanto si alza, in dB.
const MURMURS := {
	1: [&"murmur_small", -4.0], 2: [&"murmur_small", 0.0],
	3: [&"murmur_medium", -1.5], 4: [&"murmur_medium", 0.0],
	5: [&"murmur_large", -1.5], 6: [&"murmur_large", 0.0],
	CardSetData.FAIR_LEVEL: [&"murmur_fair", 0.0],
}


func _init() -> void:
	fade_seconds = FADE_SECONDS


## Cosa si sente nella città a tema `theme_id`. `shop_level` è il livello del negozio in cui sei, 0 se non
## sei in un negozio aperto; `indoors` se sei al chiuso; `day` finché non è sera.
static func sounds_for(theme_id: String, indoors: bool, shop_level: int, day: bool) -> Dictionary[StringName, float]:
	var out: Dictionary[StringName, float] = {}
	var street_db := INDOORS_DB if indoors else 0.0
	out[StringName("street_" + theme_id)] = street_db
	if day:
		out[StringName("animals_" + theme_id)] = street_db
	if MURMURS.has(shop_level):
		out[MURMURS[shop_level][0]] = MURMURS[shop_level][1]
	return out
