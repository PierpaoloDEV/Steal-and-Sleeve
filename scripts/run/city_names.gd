class_name CityNames
extends RefCounted
## I nomi delle città (SPEC §3.1): inventati, a sillabe, uguali in tutte le lingue. La prima è sempre
## la stessa; le altre vengono dal seed della partita.

const FIRST := "Valmora"
const _START: Array[String] = ["Bor", "Cal", "Tor", "Mon", "Gra", "Lu", "Per", "San", "Vel", "Cas", "Tri", "Mir"]
const _MIDDLE: Array[String] = ["ba", "go", "le", "ni", "ra", "vi", "do", "ta", ""]
const _END: Array[String] = ["mare", "rosa", "nera", "vento", "lina", "della", "gnola", "zzo", "ria", "sco"]


## Il nome della città numero `city` (da 1) nella partita col seed `game_seed`.
static func name_of(game_seed: int, city: int) -> String:
	if city <= 1:
		return FIRST
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([game_seed, city, "name"])
	return _pick(dice, _START) + _pick(dice, _MIDDLE) + _pick(dice, _END)


static func _pick(dice: RandomNumberGenerator, from: Array[String]) -> String:
	return from[dice.randi_range(0, from.size() - 1)]
