class_name GarageSounds
extends RefCounted
## I suoni delle partenze buffe dei veicoli (SPEC §5.2), fatti qui finché non arrivano quelli
## veri: la tosse del pickup, i clacson, il rotore dell'elicottero e il ronzio dell'UFO. Ogni
## suono è un `AudioStreamWAV` a 16 bit, sempre uguale a parità di argomenti.

const RATE := 22050

static var _cache := {}


## Il colpo di tosse del pickup che parte: tre colpi sordi sopra un brontolio basso.
static func cough() -> AudioStreamWAV:
	return _cached("cough", 0.9, func(t: float, noise: RandomNumberGenerator) -> float:
		var puff := 0.0
		for start: float in [0.0, 0.22, 0.5]:
			var dt := t - start
			if dt >= 0.0:
				puff += exp(-dt * 18.0) * noise.randf_range(-1.0, 1.0)
		var rumble := sin(TAU * 48.0 * t) * 0.35 * clampf(t * 4.0, 0.0, 1.0) * (1.0 - t / 0.9)
		return puff * 0.6 + rumble)


## `times` colpi di clacson alla frequenza `pitch`, lunghi `length` secondi ciascuno.
static func honk(times: int, pitch: float, length := 0.22) -> AudioStreamWAV:
	var gap := length * 0.6
	var total := times * (length + gap)
	return _cached("honk%d_%d_%d" % [times, pitch, length * 1000], total,
			func(t: float, _noise: RandomNumberGenerator) -> float:
				var inside := fmod(t, length + gap)
				if inside > length:
					return 0.0
				var envelope := clampf(inside * 60.0, 0.0, 1.0) * clampf((length - inside) * 60.0, 0.0, 1.0)
				# Due note quasi uguali: il clacson stona un po'.
				return (sign(sin(TAU * pitch * t)) * 0.3 + sin(TAU * pitch * 1.26 * t) * 0.3) * envelope)


## Il rotore che accelera (elicottero) o il motore che sale (astronave), per `seconds`.
static func whirr(seconds: float) -> AudioStreamWAV:
	return _cached("whirr%d" % (seconds * 1000), seconds,
			func(t: float, noise: RandomNumberGenerator) -> float:
				var rate := 4.0 + 20.0 * t / seconds
				var chop := 0.5 + 0.5 * sin(TAU * rate * t)
				var fade := clampf(t * 3.0, 0.0, 1.0) * clampf((seconds - t) * 3.0, 0.0, 1.0)
				return noise.randf_range(-1.0, 1.0) * chop * 0.5 * fade)


## Il ronzio dell'UFO che sale e scende di tono, per `seconds`.
static func wobble(seconds: float) -> AudioStreamWAV:
	return _cached("wobble%d" % (seconds * 1000), seconds,
			func(t: float, _noise: RandomNumberGenerator) -> float:
				var pitch := 300.0 + 120.0 * sin(TAU * 3.0 * t) + 400.0 * t / seconds
				var fade := clampf(t * 4.0, 0.0, 1.0) * clampf((seconds - t) * 4.0, 0.0, 1.0)
				return sin(TAU * pitch * t) * 0.4 * fade)


## Il suono `key`, lungo `seconds`, campione per campione da `wave(t, noise)`.
static func _cached(key: String, seconds: float, wave: Callable) -> AudioStreamWAV:
	if _cache.has(key):
		return _cache[key]
	var samples := int(RATE * seconds)
	var data := PackedByteArray()
	data.resize(samples * 2)
	var noise := RandomNumberGenerator.new()
	noise.seed = 5
	for i in samples:
		var value: float = clampf(wave.call(float(i) / RATE, noise), -1.0, 1.0)
		data.encode_s16(i * 2, int(value * 32000.0))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = RATE
	wav.data = data
	_cache[key] = wav
	return wav
