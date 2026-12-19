class_name HeldPack
extends MeshInstance3D
## La bustina afferrata per comprarla, in mano davanti alla camera (SPEC §3.5 A).
## Si vede quando nel Run in corso c'è una bustina in mano; non ha collisioni, quindi il
## raggio d'interazione ci passa attraverso. L'aspetto (la stessa scatola e lo stesso colore
## delle bustine sugli scaffali) è messo nella scena del giocatore.
## Quando una bustina arriva in mano, `CardArt` comincia a preparare le sue carte (§12.4):
## all'apertura sono già pronte.

var _pack: Pack = null


func _ready() -> void:
	_refresh()


func _process(_delta: float) -> void:
	_refresh()


func _refresh() -> void:
	var pack: Pack = Game.run.held if Game.run != null else null
	visible = pack != null
	if pack != _pack:
		_pack = pack
		if pack != null:
			CardArt.prepare(pack.cards)
