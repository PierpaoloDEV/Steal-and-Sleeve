class_name GrenadeSounds
extends RefCounted
## I suoni della Granata risucchiatutto (SPEC §3.8 B, §10.3): ticchettio, vento e sirena. Fatti con
## `WatchSounds` finché non arrivano i suoni veri.


## Un colpo del conto alla rovescia.
static func tick() -> AudioStreamWAV:
	return WatchSounds.sound("grenade_tick", 0.06, false, func(t: float) -> float:
		return sin(TAU * 1300.0 * t) * exp(-t * 70.0) * 0.6)


## Il vortice che risucchia: vento che ulula.
static func wind() -> AudioStreamWAV:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	# Una variabile catturata si copia: il filtro tiene la sua memoria in un array.
	var memory := [0.0]
	return WatchSounds.sound("grenade_wind", 1.0, true, func(t: float) -> float:
		memory[0] = lerpf(memory[0], rng.randf_range(-1.0, 1.0), 0.12)
		return memory[0] * (0.75 + 0.25 * sin(TAU * 3.0 * t)) + 0.12 * sin(TAU * 70.0 * t))


## Il vortice che si chiude: "blop".
static func pop() -> AudioStreamWAV:
	return WatchSounds.sound("grenade_pop", 0.35, false, func(t: float) -> float:
		return sin(TAU * (260.0 * t - 320.0 * t * t)) * exp(-t * 9.0) * 0.8)


## La sirena del negozio: sale e scende finché dura.
static func siren() -> AudioStreamWAV:
	return WatchSounds.sound("grenade_siren", 1.0, true, func(t: float) -> float:
		# La fase è l'integrale di 750 + 250·sin(2πt) Hz: dopo un secondo torna intera.
		return sin(TAU * 750.0 * t - 250.0 * cos(TAU * t)) * 0.4)
