class_name WatchSounds
extends RefCounted
## Fabbrica dei suoni fatti dal codice: serve a quelli che non hanno ancora un file vero (corriere,
## granata, festa...). Ognuno si genera una volta sola.

const RATE := 22050

static var _made := {}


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
