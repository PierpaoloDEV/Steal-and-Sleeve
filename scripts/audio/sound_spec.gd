class_name SoundSpec
extends RefCounted
## Una voce di `SoundBook`: da dove viene il suono, che posto ha nel mix (SPEC §10.3), quante copie
## se ne sentono insieme e quanto cambia ogni volta che si ripete.

## Che posto ha nel mix: decide il bus.
enum Kind { CUE, VACUUM, AMBIENCE, EFFECT, VOICE, MUSIC }
## Quanto fa abbassare il resto mentre si sente (`Audio.DUCKS`).
enum Duck { NONE, VACUUM, LIGHT, WARN, ALARM }

const BUSES: Dictionary[Kind, StringName] = {
	Kind.CUE: &"Cues", Kind.VACUUM: &"Vacuum", Kind.AMBIENCE: &"Ambience",
	Kind.EFFECT: &"Effects", Kind.VOICE: &"Voices", Kind.MUSIC: &"MusicDuck",
}

var kind := Kind.EFFECT
var duck := Duck.NONE
## Quante copie se ne sentono insieme, le più vicine; 0 se non c'è limite.
var copies := 0
## Il volume di base, in dB.
var db := 0.0
## Quanto varia ogni volta, in più o in meno: semitoni e dB.
var semitones := 0.0
var spread_db := 0.0

## Dà il suono, o un array di riprese diverse dello stesso.
var _make: Callable
var _made := {}


func _init(p_kind: Kind, make: Callable) -> void:
	kind = p_kind
	_make = make


func bus() -> StringName:
	return BUSES[kind]


## Il suono pronto da mettere in un altoparlante, sempre lo stesso a parità di `args`. Con delle
## variazioni è un `AudioStreamRandomizer`.
func stream(args: Array = []) -> AudioStream:
	if not _made.has(args):
		_made[args] = _build(_make.callv(args))
	return _made[args]


func _build(made: Variant) -> AudioStream:
	var takes: Array = made if made is Array else [made]
	if takes.size() == 1 and semitones == 0.0 and spread_db == 0.0:
		return takes[0]
	var varied := AudioStreamRandomizer.new()
	for take: AudioStream in takes:
		varied.add_stream(-1, take)
	varied.random_pitch_semitones = semitones
	varied.random_volume_offset_db = spread_db
	return varied


## Se `sound` si ripete da solo finché non lo si ferma.
static func loops(sound: AudioStream) -> bool:
	if sound is AudioStreamWAV:
		return (sound as AudioStreamWAV).loop_mode != AudioStreamWAV.LOOP_DISABLED
	if sound is AudioStreamOggVorbis:
		return (sound as AudioStreamOggVorbis).loop
	if sound is AudioStreamMP3:
		return (sound as AudioStreamMP3).loop
	return false
