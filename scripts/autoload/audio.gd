extends Node
## Come i suoni stanno insieme (SPEC §10.3). Ogni suono di `SoundBook` si mette in un altoparlante con
## `speaker` o `flat` e si accende e spegne con `play` e `stop`, mai da solo: così qui si sa cosa si
## sente, e intanto
## - quello che serve a giocare fa abbassare aspiratore, rumori di fondo e musica (`DUCKS`);
## - di uno stesso suono si sentono solo le copie più vicine (`SoundSpec.copies`).
## Abbassa i bus `MusicDuck`, `Vacuum` e `Ambience`, che stanno sotto a quelli delle impostazioni:
## i volumi scelti dal giocatore non si toccano.

const META := &"sound"
## Il volume di partenza dei bus che si abbassano, in dB: l'aspiratore sta sopra i rumori di fondo, e
## la musica sotto a tutti.
const BASE: Dictionary[StringName, float] = {&"Vacuum": 0.0, &"Ambience": -6.0, &"MusicDuck": -10.0}
## Di quanto scendono, in dB, per ogni `SoundSpec.Duck`. Se si sentono più suoni vale il più forte.
const DUCKS: Dictionary[SoundSpec.Duck, Dictionary] = {
	SoundSpec.Duck.NONE: {&"Vacuum": 0.0, &"Ambience": 0.0, &"MusicDuck": 0.0},
	SoundSpec.Duck.VACUUM: {&"Vacuum": 0.0, &"Ambience": -18.0, &"MusicDuck": -22.0},
	SoundSpec.Duck.LIGHT: {&"Vacuum": -2.0, &"Ambience": -3.0, &"MusicDuck": -4.0},
	SoundSpec.Duck.WARN: {&"Vacuum": -8.0, &"Ambience": -20.0, &"MusicDuck": -26.0},
	SoundSpec.Duck.ALARM: {&"Vacuum": -12.0, &"Ambience": -26.0, &"MusicDuck": -40.0},
}
## Scendono in un attimo; finito il suono aspettano un po' (tra un passo e l'altro non si sente
## pompare) e risalgono piano. In dB al secondo e secondi.
const DOWN_SPEED := 200.0
const UP_SPEED := 10.0
const HOLD_SECONDS := 1.0
## Ogni quanto si rifanno i conti, in secondi.
const REVIEW_SECONDS := 0.1
## Chi si sente già resta finché un altro non è più vicino di così, in metri: niente andirivieni.
const STICKY := 1.0

## La musica del posto dove sei: sta qui perché passa da una scena all'altra senza stacchi.
var music: PlaceMusic

## Gli altoparlanti accesi, per suono.
var _on: Dictionary[StringName, Array] = {}
var _wait := 0.0
var _wanted: Dictionary[StringName, float] = {}
var _ducked: Dictionary[StringName, float] = {}
var _hold: Dictionary[StringName, float] = {}
## I suoni di carta dell'interfaccia: qui perché servono in ogni scena, menu e pausa compresi.
var paper: PaperSounds


func _ready() -> void:
	music = PlaceMusic.new()
	music.name = "Music"
	add_child(music)
	for bus in BASE:
		_wanted[bus] = 0.0
		_ducked[bus] = 0.0
		_hold[bus] = 0.0
		_apply(bus)
	paper = PaperSounds.new()
	paper.name = "Paper"
	add_child(paper)


# --- gli altoparlanti ---------------------------------------------------------------------

## Un altoparlante 3D figlio di `parent` col suono `id`, che si sente fino a `heard_from` metri (0: senza
## un limite).
func speaker(parent: Node, p_name: String, id: StringName, heard_from := 0.0, args: Array = []) -> AudioStreamPlayer3D:
	var player := AudioStreamPlayer3D.new()
	player.name = p_name
	if heard_from > 0.0:
		player.max_distance = heard_from
		player.unit_size = 3.0
	load_sound(player, id, args)
	parent.add_child(player)
	return player


## Un altoparlante senza un posto nel mondo: interfaccia, musica, quello che hai addosso.
func flat(parent: Node, p_name: String, id: StringName, args: Array = []) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.name = p_name
	load_sound(player, id, args)
	parent.add_child(player)
	return player


## Mette in `player` (un `AudioStreamPlayer` o un `AudioStreamPlayer3D`) il suono `id`.
func load_sound(player: Node, id: StringName, args: Array = []) -> void:
	var spec := SoundBook.spec(id)
	if spec == null:
		push_error("Audio: il suono \"%s\" non è in SoundBook" % id)
		return
	stop(player)
	player.set_meta(META, id)
	player.set(&"stream", spec.stream(args))
	player.set(&"bus", spec.bus())
	player.set(&"volume_db", spec.db)


## Lo accende. False se resta zitto perché ce ne sono già abbastanza di più vicini: uno breve è perso,
## uno che si ripete tornerà a sentirsi quando sarà tra i più vicini.
func play(player: Node) -> bool:
	var id: StringName = player.get_meta(META, &"")
	var spec := SoundBook.spec(id)
	if spec == null or not player.is_inside_tree():
		return false
	var others := _live(id)
	others.erase(player)
	_wait = 0.0
	var heard := true
	if spec.copies > 0 and others.size() >= spec.copies:
		var sounding := others.filter(func(other: Node) -> bool: return other.get(&"playing"))
		if sounding.size() >= spec.copies:
			var farthest: Node = sounding[0]
			for other: Node in sounding:
				if _distance(other) > _distance(farthest):
					farthest = other
			heard = _distance(player) < _distance(farthest)
			if heard and not SoundSpec.loops(farthest.get(&"stream")):
				# Chi aspetta che finisca non deve restare ad aspettare.
				others.erase(farthest)
				farthest.call(&"stop")
				farthest.emit_signal(&"finished")
			elif heard:
				farthest.set(&"stream_paused", true)
	var looping := SoundSpec.loops(player.get(&"stream"))
	if heard or looping:
		player.set(&"stream_paused", false)
		player.call(&"play")
		player.set(&"stream_paused", not heard)
		others.append(player)
	_on[id] = others
	return heard


func stop(player: Node) -> void:
	var id: StringName = player.get_meta(META, &"")
	if _on.has(id):
		_on[id].erase(player)
		_wait = 0.0
	player.set(&"stream_paused", false)
	player.call(&"stop")


## Se è acceso, anche quando tace perché ce ne sono di più vicini. `playing` in quel caso dice di no.
func is_on(player: Node) -> bool:
	return player in _live(player.get_meta(META, &""))


# --- il mix -------------------------------------------------------------------------------

## Di quanto è sceso adesso `bus`, in dB (0 o meno).
func ducked(bus: StringName) -> float:
	return _ducked[bus]


func _process(delta: float) -> void:
	_wait -= delta
	if _wait <= 0.0:
		_wait = REVIEW_SECONDS
		_review()
	for bus in BASE:
		var wanted := _wanted[bus]
		if wanted <= _ducked[bus]:
			_hold[bus] = HOLD_SECONDS
			_ducked[bus] = move_toward(_ducked[bus], wanted, DOWN_SPEED * delta)
		elif _hold[bus] > 0.0:
			_hold[bus] -= delta
		else:
			_ducked[bus] = move_toward(_ducked[bus], wanted, UP_SPEED * delta)
		_apply(bus)


## Fa tacere le copie lontane e vede quanto deve scendere il resto.
func _review() -> void:
	for bus in BASE:
		_wanted[bus] = 0.0
	for id: StringName in _on.keys():
		var players := _live(id)
		if players.is_empty():
			_on.erase(id)
			continue
		_on[id] = players
		var spec := SoundBook.spec(id)
		if spec.copies > 0 and players.size() > 1:
			_limit(players, spec.copies)
		if spec.duck != SoundSpec.Duck.NONE and players.any(_is_heard):
			for bus in BASE:
				_wanted[bus] = minf(_wanted[bus], DUCKS[spec.duck][bus])


## Dei suoni che si ripetono restano i `copies` più vicini; gli altri vanno in pausa, che non costa niente.
func _limit(players: Array, copies: int) -> void:
	var active := players.filter(func(p: Node) -> bool:
		return p.can_process() and SoundSpec.loops(p.get(&"stream")))
	var far := {}
	for player: Node in active:
		far[player] = _distance(player) - (0.0 if player.get(&"stream_paused") else STICKY)
	active.sort_custom(func(a: Node, b: Node) -> bool: return far[a] < far[b])
	for i in active.size():
		var quiet := i >= copies
		if active[i].get(&"stream_paused") != quiet:
			active[i].set(&"stream_paused", quiet)


## Gli altoparlanti accesi col suono `id`: toglie chi non c'è più e chi ha finito.
func _live(id: StringName) -> Array:
	return _on.get(id, []).filter(func(player: Variant) -> bool:
		if not is_instance_valid(player) or not player.is_inside_tree():
			return false
		# In pausa, perché lontano o perché il gioco è fermo, `playing` è falso ma non ha finito.
		return player.playing or player.stream_paused)


func _is_heard(player: Node) -> bool:
	if not player.get(&"playing"):
		return false
	var place := player as AudioStreamPlayer3D
	return place == null or place.max_distance <= 0.0 or _distance(place) <= place.max_distance


## Quanto è lontano da chi ascolta; 0 se non ha un posto nel mondo.
func _distance(player: Node) -> float:
	var place := player as AudioStreamPlayer3D
	var camera := get_viewport().get_camera_3d()
	if place == null or camera == null:
		return 0.0
	return place.global_position.distance_to(camera.global_position)


func _apply(bus: StringName) -> void:
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index(bus), BASE[bus] + _ducked[bus])
