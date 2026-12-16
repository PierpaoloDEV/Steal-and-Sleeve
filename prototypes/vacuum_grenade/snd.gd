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

static func _loop(s: PackedFloat32Array) -> AudioStreamWAV:
	# ultimo decimo sfumato sull'inizio, per non sentire lo stacco
	var f := s.size() / 10
	var n := s.size() - f
	for i in f: s[i] = lerpf(s[n + i], s[i], float(i) / f)
	s.resize(n)
	var w := _wav(s)
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_end = n
	return w

## Motore dell'aspiratore: quasi tutto sotto i 900 Hz, per lasciare liberi i "bip" a 2400 Hz.
static func motor() -> AudioStreamWAV:
	var out := PackedFloat32Array()
	var lp := 0.0
	var lp2 := 0.0
	for i in RATE * 2:
		var t := float(i) / RATE
		lp += (randf_range(-1, 1) - lp) * 0.12
		lp2 += (lp - lp2) * 0.2
		var v := lp2 * 1.6
		for h in range(1, 6): v += sin(TAU * 110.0 * h * t + sin(TAU * 7.0 * t) * 0.3) * 0.13 / h
		out.append(v * (0.85 + 0.15 * sin(TAU * 14.0 * t)))
	return _loop(out)

static func wind() -> AudioStreamWAV:
	var out := PackedFloat32Array()
	var lp := 0.0
	for i in RATE * 2:
		var t := float(i) / RATE
		lp += (randf_range(-1, 1) - lp) * (0.12 + 0.08 * sin(TAU * 1.0 * t))
		out.append(lp * 1.5)
	return _loop(out)

static func siren() -> AudioStreamWAV:
	var out := PackedFloat32Array()
	var ph := 0.0
	for i in RATE:
		var t := float(i) / RATE
		ph += (760.0 + 260.0 * signf(sin(TAU * 2.0 * t))) / RATE
		out.append((0.5 if fmod(ph, 1.0) < 0.5 else -0.5) * 0.35)
	return _loop(out)

## Tono che scivola da f0 a f1: "plop", "fuup", rutto.
static func slide(f0: float, f1: float, dur: float, vol := 0.5, buzz := 0.0) -> AudioStreamWAV:
	var out := PackedFloat32Array()
	var ph := 0.0
	for i in int(dur * RATE):
		var k := float(i) / (dur * RATE)
		ph += lerpf(f0, f1, k) * (1.0 + buzz * randf_range(-0.5, 0.5)) / RATE
		var v := sin(TAU * ph)
		if buzz > 0: v = lerpf(v, signf(v), 0.5) * (0.7 + 0.3 * sin(TAU * 23.0 * k * dur))
		out.append(v * vol * minf(1, k * 40) * pow(1 - k, 0.7))
	return _wav(out)
