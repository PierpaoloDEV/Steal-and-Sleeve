class_name SoundBook
extends RefCounted
## Tutti i suoni del gioco (SPEC §10.3): l'unico posto dove un nome diventa un suono. Per cambiarne
## uno si tocca solo la sua riga. A suonarli pensa `Audio`.

static var _specs: Dictionary[StringName, SoundSpec] = {}
static var _filled := false


static func spec(id: StringName) -> SoundSpec:
	_fill()
	return _specs.get(id)


static func stream(id: StringName, args: Array = []) -> AudioStream:
	return spec(id).stream(args)


static func ids() -> Array[StringName]:
	spec(&"")
	return _specs.keys()


## Aggiunge o sostituisce una voce.
static func add(id: StringName, kind: SoundSpec.Kind, make: Callable, options := {}) -> void:
	_fill()
	var made := SoundSpec.new(kind, make)
	for option: String in options:
		assert(option in made, "SoundBook: opzione sconosciuta " + option)
		made.set(option, options[option])
	_specs[id] = made


static func _fill() -> void:
	if _filled:
		return
	_filled = true
	const K = SoundSpec.Kind
	const D = SoundSpec.Duck
	# Commessi, controllori e telecamere: quello che serve per non farsi beccare.
	add(&"clerk_step", K.CUE, _takes.bind("world/clerk_step", 6), {duck = D.LIGHT, copies = 4, semitones = 1.0, spread_db = 1.5})
	add(&"guard_keys", K.CUE, _takes.bind("world/guard_keys", 4), {duck = D.LIGHT, copies = 3, semitones = 1.0, spread_db = 1.5, db = -3.0})
	add(&"guard_whistle", K.CUE, _takes.bind("world/guard_whistle", 3), {duck = D.WARN, copies = 2, semitones = 0.5})
	add(&"alarm", K.CUE, _file.bind("world/alarm_loop"), {duck = D.ALARM, copies = 2})
	add(&"closing_bell", K.CUE, _file.bind("flat/closing_bell"), {duck = D.WARN})
	# Granata e aspiratore.
	add(&"grenade_tick", K.CUE, _takes.bind("world/grenade_tick", 6), {duck = D.LIGHT})
	add(&"grenade_wind", K.EFFECT, _file.bind("world/grenade_wind_loop"), {copies = 2, db = -4.0})
	add(&"grenade_pop", K.EFFECT, _takes.bind("world/grenade_pop", 3), {semitones = 0.5})
	add(&"siren", K.CUE, _file.bind("world/siren_loop"), {duck = D.ALARM, copies = 2})
	add(&"vacuum", K.VACUUM, _file.bind("flat/vacuum_loop"), {duck = D.VACUUM})
	# Corriere.
	add(&"courier_bell", K.EFFECT, _takes.bind("world/courier_bell", 3), {copies = 3, semitones = 0.5, spread_db = 1.0})
	add(&"courier_horn", K.EFFECT, _takes.bind("world/courier_horn", 2), {copies = 3, semitones = 0.5, spread_db = 1.0})
	add(&"courier_engine", K.AMBIENCE, _file.bind("world/courier_engine_loop"), {copies = 3, db = -14.0})
	# Le voci (`Babble`). Quelle che dicono cosa sta per succedere abbassano il resto; il borbottio no, e
	# non ha limite: chi tace romperebbe la conversazione.
	add(&"voice_ah", K.VOICE, _voice.bind("ah"), {duck = D.WARN, semitones = 0.7, spread_db = 1.0})
	add(&"voice_mh", K.VOICE, _voice.bind("mh"), {duck = D.LIGHT, semitones = 0.7, spread_db = 1.0})
	add(&"voice_ehi", K.VOICE, _voice.bind("ehi"), {duck = D.WARN, semitones = 0.7, spread_db = 1.0})
	add(&"voice_talk", K.VOICE, _voice.bind("talk"), {semitones = 1.2, spread_db = 1.0})
	# Villa, festa e rogito.
	add(&"applause", K.EFFECT, _file.bind("world/applause_loop"), {copies = 4, db = -3.0})
	add(&"firework", K.EFFECT, _takes.bind("world/firework", 3), {copies = 6, semitones = 2.0, spread_db = 2.0})
	add(&"thermometer_pop", K.EFFECT, _file.bind("world/thermometer_pop"))
	add(&"card_dive", K.EFFECT, _file.bind("world/card_dive"))
	add(&"stamp", K.EFFECT, _file.bind("flat/stamp"), {semitones = 0.5})
	# L'interfaccia, di carta e cancelleria (`PaperSounds`).
	add(&"ui_touch", K.EFFECT, _takes.bind("flat/ui_touch", 4), {semitones = 1.0, spread_db = 1.5, db = -17.0})
	add(&"ui_press", K.EFFECT, _takes.bind("flat/ui_press", 3), {semitones = 1.0, spread_db = 1.0, db = -10.0})
	add(&"ui_sheet", K.EFFECT, _takes.bind("flat/ui_sheet", 3), {semitones = 1.0, spread_db = 1.0, db = -12.0})
	add(&"ui_pen", K.EFFECT, _takes.bind("flat/ui_pen", 3), {semitones = 1.0, spread_db = 1.0, db = -15.0})
	add(&"ui_signature", K.EFFECT, _file.bind("flat/ui_signature"), {db = -12.0})
	add(&"ui_tape", K.EFFECT, _file.bind("flat/ui_tape"), {semitones = 1.0, spread_db = 1.0, db = -16.0})
	add(&"receipt_print", K.EFFECT, _takes.bind("flat/receipt_print", 4), {semitones = 0.3, db = -12.0})
	add(&"receipt_tear", K.EFFECT, _file.bind("flat/receipt_tear"), {semitones = 0.7, db = -5.0})
	# Il tuo negozio, l'asta, il garage e la Bacheca.
	add(&"guest_rich", K.EFFECT, _file.bind("world/guest_rich"))
	add(&"guest_influencer", K.EFFECT, _file.bind("world/guest_influencer"))
	add(&"auction_knock", K.EFFECT, _file.bind("flat/auction_knock"))
	add(&"auction_bid", K.EFFECT, _bid, {db = -6.0})
	add(&"auction_gavel", K.EFFECT, _file.bind("flat/auction_gavel"))
	add(&"garage_cough", K.EFFECT, _file.bind("world/garage_cough"), {semitones = 0.7})
	add(&"garage_van_horn", K.EFFECT, _file.bind("world/garage_van_horn"), {semitones = 0.3, db = -4.0})
	add(&"garage_truck_horn", K.EFFECT, _file.bind("world/garage_truck_horn"), {semitones = 0.3, db = -4.0})
	add(&"garage_semi_horn", K.EFFECT, _file.bind("world/garage_semi_horn"), {semitones = 0.3, db = -4.0})
	add(&"garage_rotor", K.EFFECT, _file.bind("world/garage_rotor"), {semitones = 0.5})
	add(&"garage_ufo", K.EFFECT, _file.bind("world/garage_ufo"), {semitones = 0.5, db = -4.0})
	add(&"garage_countdown", K.EFFECT, _file.bind("world/garage_countdown"), {db = -4.0})
	add(&"garage_rocket", K.EFFECT, _file.bind("world/garage_rocket"), {semitones = 0.5})
	add(&"polaroid", K.EFFECT, _file.bind("world/polaroid"), {semitones = 0.5})
	# Rumori di fondo (`PlaceAmbience`): strada e animali di ogni tema di città, brusio dei negozi.
	add(&"street_province", K.AMBIENCE, _file.bind("flat/street_province_loop"), {db = -14.0})
	add(&"animals_province", K.AMBIENCE, _file.bind("flat/animals_province_loop"), {db = -13.0})
	add(&"street_sea", K.AMBIENCE, _file.bind("flat/street_sea_loop"), {db = -8.0})
	add(&"animals_sea", K.AMBIENCE, _file.bind("flat/animals_sea_loop"), {db = -13.0})
	add(&"street_mountain", K.AMBIENCE, _file.bind("flat/street_mountain_loop"), {db = -10.0})
	add(&"animals_mountain", K.AMBIENCE, _file.bind("flat/animals_mountain_loop"), {db = -2.0})
	add(&"street_tropical", K.AMBIENCE, _file.bind("flat/street_tropical_loop"), {db = -16.0})
	add(&"animals_tropical", K.AMBIENCE, _file.bind("flat/animals_tropical_loop"), {db = -18.0})
	add(&"murmur_small", K.AMBIENCE, _file.bind("flat/murmur_small_loop"), {db = -14.0})
	add(&"murmur_medium", K.AMBIENCE, _file.bind("flat/murmur_medium_loop"), {db = -12.0})
	add(&"murmur_large", K.AMBIENCE, _file.bind("flat/murmur_large_loop"), {db = -11.0})
	add(&"murmur_fair", K.AMBIENCE, _file.bind("flat/murmur_fair_loop"), {db = -12.0})
	# Macchinari del retrobottega (`MachineSounds`): `copies` è quanti ne suonano insieme.
	add(&"machine_belt", K.AMBIENCE, _file.bind("world/machine_belt_loop"), {copies = 4, db = -15.0})
	add(&"machine_rollers", K.AMBIENCE, _file.bind("world/machine_rollers_loop"), {copies = 3, db = -11.0})
	add(&"machine_desk", K.AMBIENCE, _file.bind("world/machine_desk_loop"), {copies = 3, db = -4.0})
	add(&"machine_arm", K.AMBIENCE, _file.bind("world/machine_arm_loop"), {copies = 3, db = -11.0})
	add(&"machine_line", K.AMBIENCE, _file.bind("world/machine_line_loop"), {copies = 3, db = -8.0})
	add(&"machine_duplicator", K.AMBIENCE, _file.bind("world/machine_duplicator_loop"), {copies = 3, db = -3.0})
	add(&"machine_hub", K.AMBIENCE, _file.bind("world/machine_hub_loop"), {copies = 3, db = -14.0})
	add(&"machine_sorter", K.AMBIENCE, _takes.bind("world/machine_sorter", 5), {copies = 4, semitones = 1.0, spread_db = 2.0, db = -5.0})
	add(&"machine_box", K.AMBIENCE, _takes.bind("world/machine_box", 4), {copies = 3, semitones = 1.0, spread_db = 2.0, db = -1.0})
	# Il banco da lavoro.
	add(&"bench_tear", K.EFFECT, _file.bind("flat/tear"), {semitones = 1.3, spread_db = 1.0, db = -1.0})
	add(&"bench_deal", K.EFFECT, _takes.bind("flat/bench_deal", 6), {semitones = 1.0, spread_db = 1.5, db = -10.0})
	add(&"bench_flip", K.EFFECT, _takes.bind("flat/bench_flip", 3), {semitones = 1.0, spread_db = 1.0, db = -10.0})
	add(&"bench_drum", K.EFFECT, _file.bind("flat/bench_drum"), {db = -4.0})
	add(&"bench_golden", K.EFFECT, _file.bind("flat/bench_golden"), {db = -1.0})
	add(&"bench_holo", K.EFFECT, _file.bind("flat/bench_holo"), {db = -10.0})
	for i in 6:
		add("bench_star%d" % i, K.EFFECT, _file.bind("flat/bench_star%d" % i), {db = -8.0})
		add("bench_rarity%d" % i, K.EFFECT, _file.bind("flat/bench_rarity%d" % i))
	_add_music()


## La musica: un suono `music_<posto>` per ogni riga dell'elenco dei brani (`data/music.tres`).
static func _add_music() -> void:
	var list := load(MusicList.PATH) as MusicList
	for place in list.tracks:
		var track := list.tracks[place]
		add(StringName("music_" + place), SoundSpec.Kind.MUSIC, func() -> AudioStream: return track,
				{db = float(list.volumes.get(place, 0.0))})


static func _voice(file: String) -> AudioStream:
	return _file("voices/" + file)


## Il rilancio numero `count` dell'asta (da 1): due note, più alte a ogni rilancio.
static func _bid(count := 1) -> AudioStream:
	return _file("flat/auction_bid_%d" % clampi(count, 1, IllegalAuction.MAX_RAISES))


static func _file(path: String) -> AudioStream:
	return load("res://assets/audio/%s.wav" % path)


## Le riprese diverse di uno stesso suono: `<path>_1.wav`, `<path>_2.wav`...
static func _takes(path: String, count: int) -> Array[AudioStream]:
	var takes: Array[AudioStream] = []
	for i in range(1, count + 1):
		takes.append(_file("%s_%d" % [path, i]))
	return takes
