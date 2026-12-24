class_name WatchSounds
extends RefCounted
## I suoni di commessi, controllori e telecamere (SPEC §4.4, §10.3): passi, chiavi, fischietto, ronzio,
## "bip bip", allarme e campanella. Fatti qui finché non arrivano i suoni veri; ognuno si genera una volta sola.

const RATE := 22050

static var _made := {}


## Un passo: un tonfo breve e sordo.
static func step() -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	# Una variabile catturata si copia: il filtro tiene la sua memoria in un array.
	var smooth := [0.0]
	return sound("step", 0.08, false, func(t: float) -> float:
		smooth[0] = lerpf(smooth[0], rng.randf_range(-1.0, 1.0), 0.15)
		return (sin(TAU * 90.0 * t) * 0.6 + smooth[0] * 0.8) * exp(-t * 45.0) * 0.87)


## Il "drin" della campanella dei negozi: due colpi, uno dopo l'altro.
static func shop_bell() -> AudioStreamWAV:
	return sound("shop_bell", 1.6, false, func(t: float) -> float:
		var ring := sin(TAU * 1320.0 * t) * 0.6 + sin(TAU * 1980.0 * t) * 0.3
		return ring * exp(-(fmod(t, 0.4) if t < 1.2 else t - 0.8) * 9.0) * 0.67)


## Il mazzo di chiavi che tintinna a ogni passo.
static func keys() -> AudioStreamWAV:
	return sound("keys", 0.18, false, func(t: float) -> float:
		var late := maxf(0.0, t - 0.06)
		return (sin(TAU * 4300.0 * t) * exp(-t * 45.0)
				+ (sin(TAU * 5600.0 * late) * exp(-late * 40.0) if t > 0.06 else 0.0)) * 0.22)


## Il fischietto: una nota che trilla.
static func whistle() -> AudioStreamWAV:
	return sound("whistle", 0.6, false, func(t: float) -> float:
		var trill := 0.65 + 0.35 * sin(TAU * 32.0 * t)
		return sin(TAU * 2700.0 * t) * trill * minf(1.0, (0.6 - t) * 12.0) * 0.5)


## Il ronzio leggero della telecamera accesa.
static func hum() -> AudioStreamWAV:
	return sound("hum", 0.5, true, func(t: float) -> float:
		return (sin(TAU * 100.0 * t) + 0.5 * sin(TAU * 200.0 * t)) * 0.06)


## "Bip bip": quattro colpi in 0,8 s.
static func beep() -> AudioStreamWAV:
	return sound("beep", CameraEye.BEEP_SECONDS, false, func(t: float) -> float:
		return sin(TAU * 1760.0 * t) * 0.5 if fmod(t, 0.2) < 0.1 else 0.0)


## L'allarme: due note che si alternano finché dura.
static func alarm() -> AudioStreamWAV:
	return sound("alarm", 0.8, true, func(t: float) -> float:
		return signf(sin(TAU * (880.0 if t < 0.4 else 660.0) * t)) * 0.22)


## Il suono `id`, lungo `seconds`: `wave` dà il volume (da -1 a 1) a ogni istante. Si genera la prima
## volta che serve.
static func sound(id: String, seconds: float, loops: bool, wave: Callable) -> AudioStreamWAV:
	if _made.has(id):
		return _made[id]
	var samples := int(RATE * seconds)
	var data := PackedByteArray()
	data.resize(samples * 2)
	for i in samples:
		data.encode_s16(i * 2, int(clampf(wave.call(float(i) / RATE), -1.0, 1.0) * 30000.0))
	var made := AudioStreamWAV.new()
	made.format = AudioStreamWAV.FORMAT_16_BITS
	made.mix_rate = RATE
	made.data = data
	if loops:
		made.loop_mode = AudioStreamWAV.LOOP_FORWARD
		made.loop_end = samples
	_made[id] = made
	return made
