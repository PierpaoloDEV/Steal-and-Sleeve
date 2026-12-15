# PROTOTIPO USA E GETTA. Suoni sintetizzati, solo per dare il ritmo: nel gioco saranno veri.
class_name Snd extends Node

const SR := 22050
const HI := 44100 # la pellicola vive sulle frequenze alte
var lib := {}
var mute := false
var players: Array[AudioStreamPlayer] = []

func _ready() -> void:
	for i in 16:
		var p := AudioStreamPlayer.new()
		add_child(p)
		players.append(p)
	_foil()
	if FileAccess.file_exists("res://tear.wav"): # strappo vero registrato dall'utente; senza il file resta quello sintetico
		lib.real = AudioStreamWAV.load_from_file("res://tear.wav")
	lib.tear = _noise(0.22, 0.75, 3.0, true)
	lib.grain = _noise(0.05, 0.8, 5.0, true)
	lib.swish = _noise(0.14, 0.25, 4.0)
	lib.pop = _mix([_noise(0.2, 0.9, 7.0), _seq([110], 0.2, 14.0, 0.8)])
	lib.tick = _seq([880], 0.16, 14.0, 0.5)
	lib.drum = _seq([62], 0.35, 9.0, 1.0)
	# una frase musicale per rarità, sempre più lunga
	lib.r0 = _noise(0.07, 0.35, 5.0)
	lib.r1 = _seq([659], 0.3, 9.0, 0.35)
	lib.r2 = _seq([659, 880], 0.5, 6.0, 0.45)
	lib.r3 = _seq([523, 659, 784, 1047], 0.9, 4.0, 0.5)
	lib.r4 = _mix([_seq([440, 554, 659, 880, 1109], 1.3, 3.0, 0.5), _seq([110], 1.0, 4.0, 0.6)])
	lib.r5 = _mix([_seq([523, 659, 784, 1047, 1319, 1568, 2093], 2.4, 1.8, 0.4), _seq([131, 131, 196, 262], 2.0, 2.0, 0.5), _noise(0.9, 0.2, 2.5)])

# Pellicola vera: centinaia di scricchiolii cortissimi (1-7 kHz) e una raffica di "denti" della saldatura.
var rip_p: AudioStreamPlayer
var rip_v := 0.0

func _foil() -> void:
	var w := _wav(_crackle(1.6, 1500, 1300, 7000, 58.0, 0.05), HI)
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_end = int(1.6 * HI)
	rip_p = AudioStreamPlayer.new()
	rip_p.stream = w
	rip_p.volume_db = -80
	add_child(rip_p)
	rip_p.play()
	lib.crinkle = _wav(_fade(_crackle(0.2, 170, 900, 5000, 0.0, 0.008), 2.0), HI) # le dita afferrano la bustina
	lib.snap = _wav(_fade(_crackle(0.16, 2600, 1100, 6500, 0.0, 0.1), 6.0), HI) # la striscia si stacca
	lib.slide = _wav(_fade(_crackle(0.3, 260, 900, 4000, 0.0, 0.05), 2.5), HI) # le carte scivolano fuori

# v = strappi al secondo (1 = tutta la bustina in un secondo)
func rip(v: float, dt: float) -> void:
	rip_v = lerpf(rip_v, clampf(v / 3.0, 0.0, 1.0), minf(1.0, dt * (45 if v > 0 else 22)))
	rip_p.volume_db = -80.0 if mute or rip_v < 0.01 else linear_to_db(pow(rip_v, 0.6)) - 3.0
	rip_p.pitch_scale = 0.85 + rip_v * 0.4

func _crackle(dur: float, rate: float, f0: float, f1: float, teeth: float, bed: float) -> PackedFloat32Array:
	var n := int(dur * HI)
	var o := PackedFloat32Array()
	o.resize(n)
	for k in int(dur * rate):
		var at := randi() % n
		if teeth > 0: # gli scricchiolii si addensano su ogni dente della saldatura, con un po' di irregolarità
			var tt := at / float(HI)
			at = posmod(int((roundf(tt * teeth) / teeth + randfn(0.0, 0.0028)) * HI), n)
		var amp := 0.06 + pow(randf(), 5.0)
		var w := TAU * randf_range(f0, f1) / HI
		var tau := randf_range(0.0002, 0.0012) * HI
		var ph := randf() * TAU
		for i in int(tau * 5):
			o[(at + i) % n] += amp * sin(ph + w * i) * exp(-i / tau)
	var prev := 0.0
	var prev2 := 0.0
	var peak := 0.001
	for i in n: # letto di fruscio, banda 1-6 kHz circa
		prev = lerpf(prev, randf_range(-1, 1), 0.42)
		prev2 = lerpf(prev2, prev, 0.14)
		o[i] += (prev - prev2) * bed * 2.0
		peak = maxf(peak, absf(o[i]))
	for i in n: # saturazione morbida: i picchi non coprono la trama
		o[i] = tanh(o[i] / peak * 2.6) * 0.9
	return o

func _fade(a: PackedFloat32Array, decay: float) -> PackedFloat32Array:
	for i in a.size():
		var t := i / float(a.size())
		a[i] *= exp(-decay * t) * minf(1.0, (1.0 - t) * 8.0)
	return a

func play(n: String, pitch := 1.0, db := -6.0) -> void:
	if mute:
		return
	for p in players:
		if not p.playing:
			p.stream = _wav(lib[n]) if lib[n] is PackedFloat32Array else lib[n]
			lib[n] = p.stream
			p.pitch_scale = pitch
			p.volume_db = db
			p.play()
			return

func _noise(dur: float, vol: float, decay: float, crackle := false) -> PackedFloat32Array:
	var o := PackedFloat32Array()
	var last := 0.0
	var gate := 1.0
	for i in int(dur * SR):
		var t := i / float(SR)
		if crackle and i % 90 == 0:
			gate = randf_range(0.1, 1.0)
		last = lerpf(last, randf_range(-1, 1), 0.55)
		o.append(last * vol * gate * exp(-decay * t / dur) * minf(1.0, t * 300))
	return o

func _seq(freqs: Array, dur: float, decay: float, vol: float) -> PackedFloat32Array:
	var o := PackedFloat32Array()
	o.resize(int(dur * SR))
	for k in freqs.size():
		var st := int(k * 0.085 * SR)
		for i in range(st, o.size()):
			var t := (i - st) / float(SR)
			var ph: float = TAU * freqs[k] * t
			o[i] += (sin(ph) + 0.35 * sin(ph * 2.0) + 0.15 * sin(ph * 3.01)) * vol * 0.45 * exp(-decay * t) * minf(1.0, t * 400)
	return o

func _mix(a: Array) -> PackedFloat32Array:
	var o := PackedFloat32Array()
	for s in a:
		if s.size() > o.size():
			o.resize(s.size())
	for s in a:
		for i in s.size():
			o[i] += s[i]
	return o

func _wav(f: PackedFloat32Array, sr := SR) -> AudioStreamWAV:
	var b := PackedByteArray()
	b.resize(f.size() * 2)
	for i in f.size():
		b.encode_s16(i * 2, int(clampf(f[i], -1, 1) * 32000))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = sr
	w.data = b
	return w
