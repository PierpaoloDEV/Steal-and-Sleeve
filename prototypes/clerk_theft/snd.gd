class_name Snd
## PROTOTIPO: suoni sintetizzati, solo per dare l'idea.
const RATE := 22050

static func _wav(s: PackedFloat32Array) -> AudioStreamWAV:
	var b := PackedByteArray()
	b.resize(s.size() * 2)
	for i in s.size():
		b.encode_s16(i * 2, int(clampf(s[i], -1.0, 1.0) * 32000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.data = b
	return w

## Voce buffa senza parole: una sillaba per ogni altezza (in Hz).
static func voice(pitches: Array, syl := 0.1, vol := 0.5) -> AudioStreamWAV:
	var out := PackedFloat32Array()
	var forms := [[700.0, 1200.0], [400.0, 2000.0], [500.0, 900.0], [350.0, 700.0]]
	var ph := 0.0
	for k in pitches.size():
		var f: Array = forms[(k * 7 + int(pitches[k])) % 4]
		var n := int(syl * RATE)
		for i in n:
			var t := float(i) / n
			var p: float = lerpf(pitches[k], pitches[mini(k + 1, pitches.size() - 1)], t * 0.5)
			ph += p / RATE
			var v := 0.0
			for h in range(1, 16):
				var hz := p * h
				var a := exp(-pow((hz - f[0]) / 180.0, 2.0)) + 0.6 * exp(-pow((hz - f[1]) / 250.0, 2.0)) + 0.08 / h
				v += sin(TAU * ph * h) * a
			out.append(v * vol * 0.6 * minf(1.0, minf(t * 8.0, (1.0 - t) * 5.0)))
	return _wav(out)

static func noise(dur: float, cut: float, vol: float, thump := 0.0) -> AudioStreamWAV:
	var out := PackedFloat32Array()
	var lp := 0.0
	var r := RandomNumberGenerator.new()
	r.seed = 7
	for i in int(dur * RATE):
		var t := float(i) / RATE
		lp += (r.randf_range(-1, 1) - lp) * cut
		var env := pow(1.0 - t / dur, 3.0) * minf(1.0, t * 300.0)
		out.append((lp * vol + sin(TAU * 70.0 * t) * thump) * env)
	return _wav(out)

static func tones(list: Array, each := 0.09, vol := 0.3) -> AudioStreamWAV:
	var out := PackedFloat32Array()
	for f in list:
		for i in int(each * RATE):
			var t := float(i) / RATE
			out.append(sin(TAU * float(f) * t) * vol * exp(-t * 9.0) * minf(1.0, t * 400.0))
	return _wav(out)
