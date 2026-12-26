class_name PlaceMusic
extends SoundFader
## La musica del posto dove sei (SPEC §10.3): il brano della strada finché è giorno, il lo-fi nel
## retrobottega di sera, il tema della villa e quello del menu. Sta in `Audio`, fuori dalle scene, così
## anche tra il menu e la città si passa con una dissolvenza. Le radio dei negozi hanno un posto nel
## mondo e stanno in `ShopRadio`. I brani li dice `MusicList`.

enum Place { STREET, SHOP, INDOORS, YOUR_SHOP, VILLA }

const FADE_SECONDS := 2.5
const MENU := &"music_menu"
## Quanto resta della strada stando al chiuso, in dB, dove non c'è una radio.
const INDOORS_DB := -12.0
## Quanto si abbassa mentre sei seduto al banco da lavoro, in dB.
const BENCH_DB := -12.0


func _init() -> void:
	fade_seconds = FADE_SECONDS
	resumes = true
	# Il menu di pausa ferma il gioco, non la musica.
	process_mode = Node.PROCESS_MODE_ALWAYS


## Cosa si sente nella città a tema `theme_id`. `at_bench` se sei seduto al banco da lavoro.
static func sounds_for(theme_id: String, place: Place, evening: bool, at_bench := false) -> Dictionary[StringName, float]:
	if place == Place.VILLA:
		return {&"music_villa": 0.0}
	if place == Place.SHOP:
		return {}
	var bench_db := BENCH_DB if at_bench else 0.0
	if evening:
		if place == Place.YOUR_SHOP:
			return {&"music_backroom": bench_db}
		return {}
	var street := StringName("music_street_" + theme_id)
	return {street: (0.0 if place == Place.STREET else INDOORS_DB) + bench_db}
