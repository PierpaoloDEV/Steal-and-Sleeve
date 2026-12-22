class_name CourierSounds
extends RefCounted
## I suoni di Corriere e droni (SPEC §9.5.1, §10.3): campanello, clacson, motorino ed eliche. Fatti
## con `WatchSounds` finché non arrivano i suoni veri.


## Il campanello della bicicletta: "drin drin".
static func bell() -> AudioStreamWAV:
	return WatchSounds.sound("courier_bell", 0.5, false, func(t: float) -> float:
		var hit := fmod(t, 0.16) if t < 0.32 else t - 0.16
		return (sin(TAU * 2100.0 * t) + 0.5 * sin(TAU * 3150.0 * t)) * exp(-hit * 14.0) * 0.3)


## Il clacson del motorino: "bi-bip".
static func horn() -> AudioStreamWAV:
	return WatchSounds.sound("courier_horn", 0.32, false, func(t: float) -> float:
		return signf(sin(TAU * 520.0 * t)) * 0.16 if t < 0.09 or t > 0.15 else 0.0)


## Il drone che ha preso il carico: due note che salgono.
static func chirp() -> AudioStreamWAV:
	return WatchSounds.sound("courier_chirp", 0.24, false, func(t: float) -> float:
		return sin(TAU * (880.0 if t < 0.1 else 1320.0) * t) * minf(1.0, (0.24 - t) * 20.0) * 0.3)


## Il motorino acceso.
static func engine() -> AudioStreamWAV:
	return WatchSounds.sound("courier_engine", 0.5, true, func(t: float) -> float:
		var beat := fmod(t * 24.0, 1.0)
		return (sin(TAU * 96.0 * t) + 0.4 * sin(TAU * 192.0 * t)) * exp(-beat * 3.0) * 0.2)


## Le eliche di un drone.
static func rotors() -> AudioStreamWAV:
	return WatchSounds.sound("courier_rotors", 0.5, true, func(t: float) -> float:
		return (sin(TAU * 180.0 * t) + 0.5 * sin(TAU * 364.0 * t) + 0.25 * sin(TAU * 720.0 * t)) * 0.08)
