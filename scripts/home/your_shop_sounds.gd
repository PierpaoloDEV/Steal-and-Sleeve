class_name YourShopSounds
extends RefCounted
## I suoni dei due clienti speciali e dell'asta illegale nel tuo negozio (SPEC §5.4), fatti qui
## finché non arrivano quelli veri: il Riccone entra con una cassa che fa "ka-ching" e una pioggia
## di monete, l'Influencer con gli scatti di una fotocamera e un luccichio; all'asta si bussa, ogni
## rilancio è una nota più alta e alla fine batte il martelletto. Ogni suono è un
## `AudioStreamWAV` a 16 bit, sempre uguale, come quelli del garage (`GarageSounds`).

const RATE := 22050

static var _cache := {}


## Il Riccone: il campanello della cassa, due note acute, poi monete che tintinnano.
static func rich() -> AudioStreamWAV:
	return _cached("rich", 1.2, func(t: float, noise: RandomNumberGenerator) -> float:
		var bell := 0.0
		for note: Array in [[0.0, 1568.0], [0.12, 2093.0]]:
			var dt := t - float(note[0])
			if dt >= 0.0:
				bell += sin(TAU * float(note[1]) * dt) * exp(-dt * 6.0) * 0.35
		var coins := 0.0
		for start: float in [0.35, 0.43, 0.5, 0.58, 0.63, 0.72, 0.8, 0.86]:
			var dt := t - start
			if dt >= 0.0:
				coins += sin(TAU * (3200.0 + start * 900.0) * dt) * exp(-dt * 40.0) * 0.25
		return bell + coins + noise.randf_range(-1.0, 1.0) * 0.02 * exp(-t * 3.0))


## L'Influencer: tre scatti di fotocamera e un luccichio che sale.
static func influencer() -> AudioStreamWAV:
	return _cached("influencer", 1.1, func(t: float, noise: RandomNumberGenerator) -> float:
		var clicks := 0.0
		for start: float in [0.0, 0.18, 0.36]:
			var dt := t - start
			if dt >= 0.0:
				clicks += noise.randf_range(-1.0, 1.0) * exp(-dt * 90.0) * 0.8
				clicks += noise.randf_range(-1.0, 1.0) * exp(-maxf(dt - 0.05, 0.0) * 120.0) \
						* 0.4 * float(dt > 0.05)
		var sparkle := 0.0
		if t > 0.5:
			var dt := t - 0.5
			var pitch := 1800.0 + 2400.0 * dt
			sparkle = sin(TAU * pitch * dt) * 0.3 * exp(-dt * 4.0) * (0.6 + 0.4 * sin(TAU * 24.0 * dt))
		return clicks + sparkle)


## Gli incappucciati bussano: tre colpi sordi sul legno.
static func knock() -> AudioStreamWAV:
	return _cached("knock", 1.1, func(t: float, noise: RandomNumberGenerator) -> float:
		return _knocks(t, noise, [0.0, 0.28, 0.56], 140.0))


## Il rilancio numero `count` (da 1): due note, più alte a ogni rilancio.
static func bid(count: int) -> AudioStreamWAV:
	var pitch := 330.0 * pow(2.0, count / 12.0 * 2.0)
	return _cached("bid%d" % count, 0.4, func(t: float, _noise: RandomNumberGenerator) -> float:
		var out := sin(TAU * pitch * t) * exp(-t * 9.0) * 0.35
		if t > 0.09:
			out += sin(TAU * pitch * 1.5 * (t - 0.09)) * exp(-(t - 0.09) * 9.0) * 0.35
		return out)


## Venduta: due colpi di martelletto.
static func gavel() -> AudioStreamWAV:
	return _cached("gavel", 0.8, func(t: float, noise: RandomNumberGenerator) -> float:
		return _knocks(t, noise, [0.0, 0.2], 420.0))


## Colpi sul legno agli istanti `starts`, di nota `pitch`.
static func _knocks(t: float, noise: RandomNumberGenerator, starts: Array, pitch: float) -> float:
	var out := 0.0
	for start: float in starts:
		var dt := t - start
		if dt >= 0.0:
			out += sin(TAU * pitch * dt) * exp(-dt * 28.0) * 0.7
			out += noise.randf_range(-1.0, 1.0) * exp(-dt * 120.0) * 0.3
	return out


## Il suono `key`, lungo `seconds`, campione per campione da `wave(t, noise)`.
static func _cached(key: String, seconds: float, wave: Callable) -> AudioStreamWAV:
	if _cache.has(key):
		return _cache[key]
	var samples := int(RATE * seconds)
	var data := PackedByteArray()
	data.resize(samples * 2)
	var noise := RandomNumberGenerator.new()
	noise.seed = 7
	for i in samples:
		var value: float = clampf(wave.call(float(i) / RATE, noise), -1.0, 1.0)
		data.encode_s16(i * 2, int(value * 32000.0))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.data = data
	_cache[key] = wav
	return wav
