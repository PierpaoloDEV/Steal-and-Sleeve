class_name CourierSounds
extends RefCounted
## I suoni del Corriere (SPEC §9.5.1, §10.3): campanello, clacson e motorino. Fatti con `WatchSounds`
## finché non arrivano i suoni veri; i droni per ora sono silenziosi.


## Il campanello della bicicletta: "drin drin".
static func bell() -> AudioStreamWAV:
	return WatchSounds.sound("courier_bell", 0.5, false, func(t: float) -> float:
		var hit := fmod(t, 0.16) if t < 0.32 else t - 0.16
		return (sin(TAU * 2100.0 * t) + 0.5 * sin(TAU * 3150.0 * t)) * exp(-hit * 14.0) * 0.3)


## Il clacson del motorino: "bi-bip".
static func horn() -> AudioStreamWAV:
	return WatchSounds.sound("courier_horn", 0.32, false, func(t: float) -> float:
		return signf(sin(TAU * 520.0 * t)) * 0.16 if t < 0.09 or t > 0.15 else 0.0)


## Il motorino acceso.
static func engine() -> AudioStreamWAV:
	return WatchSounds.sound("courier_engine", 0.5, true, func(t: float) -> float:
		var beat := fmod(t * 24.0, 1.0)
		return (sin(TAU * 96.0 * t) + 0.4 * sin(TAU * 192.0 * t)) * exp(-beat * 3.0) * 0.2)
