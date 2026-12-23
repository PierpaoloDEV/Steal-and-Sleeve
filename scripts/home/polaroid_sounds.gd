class_name PolaroidSounds
extends RefCounted
## Il clic della Polaroid (SPEC §2.3), fatto qui finché non arriva quello vero (§10.3): lo scatto
## dell'otturatore e il motorino che spinge fuori la foto.

const RATE := 22050
const SECONDS := 0.7

static var _click: AudioStreamWAV


static func click() -> AudioStreamWAV:
	if _click != null:
		return _click
	var noise := RandomNumberGenerator.new()
	noise.seed = 83
	var data := PackedByteArray()
	data.resize(int(RATE * SECONDS) * 2)
	for i in int(RATE * SECONDS):
		var t := float(i) / RATE
		var value := 0.0
		for start: float in [0.0, 0.07]:
			if t >= start:
				value += noise.randf_range(-1, 1) * exp(-(t - start) * 130.0) * 0.6
		if t > 0.13:
			var fade := minf((t - 0.13) * 20.0, 1.0) * clampf((SECONDS - t) * 8.0, 0.0, 1.0)
			value += (sin(TAU * 210.0 * t) * 0.5 + noise.randf_range(-0.4, 0.4)) * 0.16 * fade
		data.encode_s16(i * 2, int(clampf(value, -1, 1) * 32000))
	_click = AudioStreamWAV.new()
	_click.format = AudioStreamWAV.FORMAT_16_BITS
	_click.mix_rate = RATE
	_click.data = data
	return _click
