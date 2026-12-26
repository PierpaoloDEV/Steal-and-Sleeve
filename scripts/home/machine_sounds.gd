class_name MachineSounds
extends Node3D
## I rumori dei macchinari del retrobottega (SPEC §10.3), ognuno da dove si trova. Gli altoparlanti sono
## pochi e fissi, tanti quante copie dello stesso suono si possono sentire (`SoundSpec.copies`): vanno dai
## macchinari al lavoro più vicini a chi ascolta, così cento nastri costano e si sentono come quattro.
## Sta nello spazio della stanza, come `BackroomBuilder` che lo crea.

## Che rumore fa ogni macchinario.
const SOUNDS: Dictionary[String, StringName] = {
	"belt": &"machine_belt", "fast_belt": &"machine_belt", "express_belt": &"machine_belt",
	BackroomSim.LOADING_BAY_ID: &"machine_rollers", BackroomSim.COLLECTOR_ID: &"machine_rollers",
	BackroomSim.VEHICLE_BELT_ID: &"machine_rollers", BackroomSim.DISPLAY_FEEDER_ID: &"machine_rollers",
	BackroomSim.DESK_ID: &"machine_desk", BackroomSim.ARM_ID: &"machine_arm",
	BackroomSim.LINE_ID: &"machine_line", BackroomSim.DUPLICATOR_ID: &"machine_duplicator",
	BackroomSim.SHIPPING_HUB_ID: &"machine_hub",
	BackroomSim.SPLITTER_ID: &"machine_sorter", BackroomSim.MERGER_ID: &"machine_sorter",
	BackroomSim.RARITY_SORTER_ID: &"machine_sorter", BackroomSim.PROGRAMMABLE_SORTER_ID: &"machine_sorter",
	BackroomSim.CARD_BOX_ID: &"machine_box",
}
## Questi non girano di continuo: un colpo per ogni bustina o carta che arriva.
const KNOCKS: Array[StringName] = [&"machine_sorter", &"machine_box"]
## Quanto più acuto è un nastro per ogni freccia in più (veloce, express).
const BELT_PITCH := 0.15
## Fin dove si sentono, in metri.
const HEARD_FROM := 14.0
## Ogni quanto si guarda quali sono i più vicini, e quanto ci mette un rumore ad accendersi o spegnersi.
const REVIEW_SECONDS := 0.2
const FADE_SECONDS := 0.25
## Chi si sente già resta finché un altro non è più vicino di così, in metri.
const STICKY := 1.0


## Un altoparlante e il macchinario da cui suona adesso.
class Voice:
	var player: AudioStreamPlayer3D
	var piece: BackroomLayout.Piece
	var wanted := false
	var gain := 0.0
	## Per i colpi: quello che c'era dentro all'ultima occhiata.
	var last: Goods
	var count := 0


var run: Run
var _voices: Dictionary[StringName, Array] = {}
var _works: MachineWorks
var _version := -1
var _pieces: Array[BackroomLayout.Piece] = []
var _spots := PackedVector3Array()
var _wait := 0.0


func setup(p_run: Run) -> void:
	run = p_run
	for id: StringName in SOUNDS.values():
		if _voices.has(id):
			continue
		_voices[id] = []
		for i in SoundBook.spec(id).copies:
			var voice := Voice.new()
			voice.player = Audio.speaker(self, "%s%d" % [String(id).to_pascal_case(), i], id, HEARD_FROM)
			_voices[id].append(voice)


## I macchinari che si sentono adesso col suono `id` (per i test).
func heard(id: StringName) -> Array[BackroomLayout.Piece]:
	var out: Array[BackroomLayout.Piece] = []
	for voice: Voice in _voices[id]:
		if voice.piece != null and voice.wanted:
			out.append(voice.piece)
	return out


func _process(delta: float) -> void:
	if run == null:
		return
	_wait -= delta
	if _wait <= 0.0 or _version != run.layout.version:
		_wait = REVIEW_SECONDS
		_review()
	for id in _voices:
		var knocks := id in KNOCKS
		for voice: Voice in _voices[id]:
			if voice.piece == null:
				continue
			if knocks:
				_listen_for_knocks(voice)
			else:
				_fade(voice, SoundBook.spec(id).db, delta)


## Manda gli altoparlanti dai macchinari al lavoro più vicini.
func _review() -> void:
	if _works == null or _works.layout != run.layout or _version != run.layout.version:
		_find_pieces()
	var near := {}
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		var ear := to_local(camera.global_position)
		var held := {}
		for id in _voices:
			for voice: Voice in _voices[id]:
				if voice.wanted:
					held[voice.piece] = true
		for i in _pieces.size():
			var away := ear.distance_to(_spots[i])
			if away < HEARD_FROM:
				var piece := _pieces[i]
				near.get_or_add(SOUNDS[piece.id], []).append([away - (STICKY if held.has(piece) else 0.0), piece, _spots[i]])
	for id in _voices:
		var found: Array = near.get(id, [])
		found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		_share(id, found)


## Dà gli altoparlanti di `id` ai primi di `found` che lavorano; chi ce l'ha già lo tiene.
func _share(id: StringName, found: Array) -> void:
	var voices: Array = _voices[id]
	var chosen := {}
	for near: Array in found:
		if chosen.size() >= voices.size():
			break
		if _is_working(near[1]):
			chosen[near[1]] = near[2]
	for voice: Voice in voices:
		voice.wanted = voice.piece != null and chosen.has(voice.piece)
		if voice.wanted:
			chosen.erase(voice.piece)
		elif id in KNOCKS:
			voice.piece = null
	# Un altoparlante che si sta spegnendo si libera tra un attimo: il macchinario nuovo aspetta.
	for voice: Voice in voices:
		if voice.piece == null and not chosen.is_empty():
			var piece: BackroomLayout.Piece = chosen.keys()[0]
			_move(voice, piece, chosen[piece], id in KNOCKS)
			chosen.erase(piece)


func _move(voice: Voice, piece: BackroomLayout.Piece, spot: Vector3, knocks: bool) -> void:
	voice.piece = piece
	voice.wanted = true
	voice.gain = 0.0
	voice.last = piece.goods[0] if not piece.goods.is_empty() else null
	voice.count = piece.goods.size()
	var player := voice.player
	player.position = spot
	if knocks:
		return
	var data := piece.data()
	player.pitch_scale = 1.0 + BELT_PITCH * (MachineView.belt_chevrons(data) - 1) if data.belt else 1.0
	player.volume_db = -80.0
	Audio.play(player)
	# Due macchinari uguali non vanno all'unisono, o sembrerebbero uno solo più forte.
	player.seek(randf() * player.stream.get_length())


func _fade(voice: Voice, db: float, delta: float) -> void:
	voice.gain = move_toward(voice.gain, 1.0 if voice.wanted else 0.0, delta / FADE_SECONDS)
	if voice.gain <= 0.0 and not voice.wanted:
		Audio.stop(voice.player)
		voice.piece = null
		return
	voice.player.volume_db = db + linear_to_db(maxf(voice.gain, 0.0001))


func _listen_for_knocks(voice: Voice) -> void:
	var goods := voice.piece.goods
	var first: Goods = goods[0] if not goods.is_empty() else null
	# Nella cassetta la prima carta resta sotto: lì conta che la pila cresca.
	var arrived := goods.size() > voice.count \
			or (voice.piece.id != BackroomSim.CARD_BOX_ID and first != null and first != voice.last)
	voice.last = first
	voice.count = goods.size()
	if arrived:
		Audio.play(voice.player)


## I nastri e la Centralina non si fermano mai, lo sbustatore solo se dorme o aspetta. Chi fa un colpo alla
## volta va seguito anche da vuoto.
func _is_working(piece: BackroomLayout.Piece) -> bool:
	if piece.data().belt or piece.id == BackroomSim.SHIPPING_HUB_ID or SOUNDS[piece.id] in KNOCKS:
		return true
	if piece.id == BackroomSim.DESK_ID:
		return run.desk_state(piece) == BackroomSim.DeskState.WORKING
	return _works.is_busy(piece)


func _find_pieces() -> void:
	_version = run.layout.version
	_works = MachineWorks.new(run.layout)
	_pieces.clear()
	_spots.clear()
	for piece in run.layout.pieces:
		if SOUNDS.has(piece.id):
			var data := piece.data()
			_pieces.append(piece)
			_spots.append(MachineView.center(data, piece.origin, piece.turns) + Vector3(0, data.height * 0.7, 0))
	# Un pezzo smontato, o messo altrove, tace.
	for id in _voices:
		for voice: Voice in _voices[id]:
			if voice.piece != null and not (voice.piece in run.layout.pieces
					and voice.player.position.is_equal_approx(_spots[_pieces.find(voice.piece)])):
				Audio.stop(voice.player)
				voice.piece = null
				voice.wanted = false
