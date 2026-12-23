class_name PartySounds
extends RefCounted
## I suoni della festa in villa e dell'agente (SPEC §2.1, §10.3): borbottio, applausi, fuochi, lo
## scoppio del termometro, il tuffo nelle carte e il timbro. Fatti qui finché non arrivano i suoni
## veri; ognuno si genera una volta sola.


## Il borbottio di un personaggio: sillabe senza parole. `voice` (da 0) cambia l'altezza.
static func mumble(voice: int) -> AudioStreamWAV:
	var pitch := 110.0 + 28.0 * (voice % 5)
	return WatchSounds.sound("mumble%d" % (voice % 5), 1.1, false, func(t: float) -> float:
		var syllable := fmod(t, 0.18) / 0.18
		var bend := pitch * (1.0 + 0.25 * sin(TAU * 2.3 * t))
		return (sin(TAU * bend * t) + 0.5 * sin(TAU * bend * 2.0 * t) + 0.25 * sin(TAU * bend * 5.0 * t)) \
				* sin(PI * syllable) * minf(1.0, (1.1 - t) * 6.0) * 0.28)


## Gli applausi, che vanno in loop.
static func applause() -> AudioStreamWAV:
	var noise := _noise(81)
	return WatchSounds.sound("applause", 1.6, true, func(t: float) -> float:
		var claps := 0.0
		for i in 7:
			# Ogni paio di mani batte un numero intero di volte nel giro, così il loop non si sente.
			claps += exp(-fposmod(t * (5 + i % 4) / 1.6 + i * 0.137, 1.0) * 14.0)
		return noise.randf_range(-1.0, 1.0) * claps * 0.16)


## Un fuoco d'artificio che scoppia lontano.
static func firework() -> AudioStreamWAV:
	var noise := _noise(82)
	return WatchSounds.sound("firework", 1.3, false, func(t: float) -> float:
		return noise.randf_range(-1.0, 1.0) * (exp(-t * 14.0) * 0.7
				+ (0.2 if fmod(t, 0.05) < 0.008 else 0.0) * exp(-t * 2.5)) + sin(TAU * 60.0 * t) * exp(-t * 9.0) * 0.6)


## Il termometro che trabocca e scoppia.
static func pop() -> AudioStreamWAV:
	var noise := _noise(83)
	return WatchSounds.sound("party_pop", 0.7, false, func(t: float) -> float:
		return noise.randf_range(-1.0, 1.0) * exp(-t * 16.0) * 0.8 + sin(TAU * (900.0 - 900.0 * t) * t) * exp(-t * 7.0) * 0.4)


## Il tuffo: un fruscio di migliaia di carte.
static func dive() -> AudioStreamWAV:
	var noise := _noise(84)
	return WatchSounds.sound("card_dive", 1.8, false, func(t: float) -> float:
		return noise.randf_range(-1.0, 1.0) * (0.35 + 0.65 * absf(sin(TAU * 19.0 * t))) * exp(-t * 2.6) * 0.7)


## Il timbro che sbatte sul Rogito.
static func stamp() -> AudioStreamWAV:
	var noise := _noise(85)
	return WatchSounds.sound("deed_stamp", 0.35, false, func(t: float) -> float:
		return (sin(TAU * 85.0 * t) + noise.randf_range(-0.6, 0.6)) * exp(-t * 26.0) * 0.8)


static func _noise(noise_seed: int) -> RandomNumberGenerator:
	var noise := RandomNumberGenerator.new()
	noise.seed = noise_seed
	return noise
