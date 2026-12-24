class_name Babble
extends RefCounted
## Le voci dei personaggi (SPEC §10.3): che verso si sente per ogni battuta, e di quanto cambia il tono
## da uno all'altro. Per ora la voce è la stessa per tutti e i toni restano vicini.

## Le interiezioni che hanno un verso loro. Le altre battute sono solo borbottio (`TALK`): "Ah!", "Mh?"
## ed "EHI!" dicono cosa sta per succedere, e non devono sentirsi per altro.
const SOUNDS: Dictionary[String, StringName] = {
	Clerk.GASP: &"voice_ah", Clerk.HM: &"voice_mh", Clerk.HEY: &"voice_ehi", Clerk.OUT: &"voice_ehi",
}
const TALK := &"voice_talk"
## Il tono di ognuno: 1 è la voce com'è registrata.
const DISTRACTED := 1.0
const CURIOUS := 1.06
const WANDERER := 0.96
const GUARD := 0.9
const CUSTOMER := 1.02
const RICH := 0.93
const INFLUENCER := 1.08
const AGENT := 0.98
const HOODED := 0.88


## La voce di `parent`, all'altezza della testa.
static func speaker(parent: Node, tone: float, heard_from: float, height := 1.6) -> AudioStreamPlayer3D:
	var voice := Audio.speaker(parent, "Voice", TALK, heard_from)
	voice.position.y = height
	voice.pitch_scale = tone
	return voice


## Dice `words`; una battuta nuova tronca quella di prima.
static func say(voice: AudioStreamPlayer3D, words := "") -> void:
	Audio.load_sound(voice, sound_for(words))
	Audio.play(voice)


static func sound_for(words: String) -> StringName:
	return SOUNDS.get(words, TALK)
