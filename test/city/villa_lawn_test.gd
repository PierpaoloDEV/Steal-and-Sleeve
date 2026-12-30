extends GdUnitTestSuite
## Il prato della villa è chiuso (#182): dal cancello si va solo sul vialetto, nello spiazzo, nell'atrio e in
## giardino, anche correndo e saltando con le Scarpe a molla. Si esplora tutto quello che si raggiunge, a passi di `STEP`.

const SCENERY := preload("res://scenes/city/visual/city_scenery.tscn")
const PLAYER := preload("res://scenes/player/player.tscn")
const STEP := 0.4
## Fin dove si cerca: tutta la collina e un bel pezzo fuori.
const AREA := Rect2(119, -50, 75, 100)
const DRIVEWAY_HALF := 1.7
const FRONT := Rect2(139, -5, 6, 10)
## Quello che ferma il giocatore: il mondo e i muri solo per lui (strato 4).
const PLAYER_MASK := 9
## Quanti giri fa il giocatore simulato.
const ROUNDS := 60

var _space: PhysicsDirectSpaceState3D
var _query := PhysicsShapeQueryParameters3D.new()
var _slim := PhysicsShapeQueryParameters3D.new()
var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")


func test_the_lawn_cannot_be_reached_even_jumping() -> void:
	var hill := await _load()
	var reached := _explore(hill.to_global(Vector3(111, 0, 0)))
	var driveway := hill.get_node("Driveway") as Path3D
	var outside := PackedVector3Array()
	var in_pool := 0
	for at: Vector3 in reached.values():
		if at.x < City.GATE_X + 0.5:
			continue
		if Rect2(168, -4, 8, 8).has_point(Vector2(at.x, at.z)):
			in_pool += 1
		if not _is_allowed(at, driveway):
			outside.append(at)
	assert_int(in_pool).override_failure_message("la piscina non si raggiunge più").is_greater(100)
	assert_array(outside).override_failure_message("%d punti fuori dal vialetto, per esempio %s" % [outside.size(),
			outside.slice(0, 5)]).is_empty()


## Chi striscia, corre e salta addosso ai muri non ci resta piantato (e non li passa): un corpo come quello del
## giocatore gira a caso sul vialetto, e dopo ogni mossa deve potersi spostare in almeno una direzione.
func test_the_player_never_gets_stuck_against_the_walls() -> void:
	var hill := await _load()
	var driveway := hill.get_node("Driveway") as Path3D
	var body: CharacterBody3D = auto_free(CharacterBody3D.new())
	body.collision_mask = PLAYER_MASK
	var shape := CollisionShape3D.new()
	shape.shape = _capsule()
	shape.position.y = Player.STAND_HEIGHT / 2.0
	body.add_child(shape)
	add_child(body)
	var dice := RandomNumberGenerator.new()
	dice.seed = 182
	var stuck := PackedVector3Array()
	var outside := PackedVector3Array()
	for i in ROUNDS:
		var from := dice.randf_range(2.5, driveway.curve.get_baked_length() - 1.0)
		body.global_position = driveway.to_global(driveway.curve.sample_baked(from)) + Vector3.UP * 0.15
		body.velocity = Vector3.ZERO
		for move in 5:
			var way := Vector3.RIGHT.rotated(Vector3.UP, dice.randf() * TAU)
			_drive(body, way * Player.SPRINT_SPEED, dice.randi_range(15, 60), dice.randf() < 0.4)
			if body.global_position.x > City.GATE_X + 0.5 and not _is_allowed(body.global_position, driveway):
				outside.append(body.global_position)
			if _is_stuck(body):
				stuck.append(body.global_position)
				break
	assert_array(stuck).override_failure_message("bloccato in %s" % stuck).is_empty()
	assert_array(outside).override_failure_message("uscito in %s" % outside).is_empty()


## La città ferma col cancello aperto, come dopo l'acquisto. Restituisce la collina.
func _load() -> Node3D:
	var scenery: Node3D = auto_free(SCENERY.instantiate())
	add_child(scenery)
	(scenery.get_node("Edges/Gate/LeafLeft") as Node3D).rotation.y = VillaGate.LEAF_ANGLE
	(scenery.get_node("Edges/Gate/LeafRight") as Node3D).rotation.y = -VillaGate.LEAF_ANGLE
	await get_tree().physics_frame
	await get_tree().physics_frame
	return scenery.get_node("Hill") as Node3D


## La capsula del giocatore in piedi.
func _capsule() -> CapsuleShape3D:
	var player := PLAYER.instantiate() as Player
	var capsule := (player.get_node("Collision") as CollisionShape3D).shape.duplicate() as CapsuleShape3D
	player.free()
	capsule.height = Player.STAND_HEIGHT
	return capsule


## `frames` passi di fisica a velocità `run`, come in `Player._physics_process`.
func _drive(body: CharacterBody3D, run: Vector3, frames: int, jump := false) -> void:
	var delta := 1.0 / Engine.physics_ticks_per_second
	for i in frames:
		if not body.is_on_floor():
			body.velocity.y -= _gravity * delta
		elif jump and i == 0:
			body.velocity.y = Perks.BASE_JUMP
		body.velocity.x = move_toward(body.velocity.x, run.x, Player.ACCELERATION * delta)
		body.velocity.z = move_toward(body.velocity.z, run.z, Player.ACCELERATION * delta)
		body.move_and_slide()


## Se da qui non ci si sposta in nessuna delle otto direzioni.
func _is_stuck(body: CharacterBody3D) -> bool:
	var at := body.global_position
	var speed := body.velocity
	var stuck := true
	for i in 8:
		body.global_position = at
		body.velocity = Vector3.ZERO
		_drive(body, Vector3.RIGHT.rotated(Vector3.UP, i * PI / 4.0) * Player.WALK_SPEED, 20)
		var moved := body.global_position - at
		if Vector2(moved.x, moved.z).length() > 0.15:
			stuck = false
			break
	body.global_position = at
	body.velocity = speed
	return stuck


## Vialetto, spiazzo davanti alla porta, atrio e giardino dietro la villa, dentro le siepi.
func _is_allowed(at: Vector3, driveway: Path3D) -> bool:
	var flat := Vector2(at.x, at.z)
	# Tra le ante aperte.
	if at.x < City.GATE_X + 2.6 and absf(at.z) < 2.4:
		return true
	if FRONT.has_point(flat):
		return true
	if at.x >= 144 and at.x <= 160:
		return absf(at.z) < 2.2
	if at.x > 160:
		return at.x < 184 and absf(at.z) < 22
	var local := driveway.to_local(at)
	var near := driveway.curve.get_closest_point(local)
	return Vector2(near.x - local.x, near.z - local.z).length() < DRIVEWAY_HALF


## I posti che si raggiungono da `start`, per casella: da ognuno si salta verso le otto vicine e si ricade.
func _explore(start: Vector3) -> Dictionary:
	var capsule := _capsule()
	_query.shape = capsule
	_query.collision_mask = PLAYER_MASK
	_slim.collision_mask = PLAYER_MASK
	# Per salire e ricadere è un filo più stretta: strisciando su un muro non ci si resta appesi.
	_slim.shape = capsule.duplicate()
	(_slim.shape as CapsuleShape3D).radius -= 0.04
	_space = get_tree().root.get_world_3d().direct_space_state
	var jump := Perks.SPRING_JUMP * Perks.SPRING_JUMP / (2.0 * _gravity)
	var center := Vector3.UP * (Player.STAND_HEIGHT / 2.0 + 0.02)
	var first := _fall(start + center + Vector3.UP)
	var reached := {_cell(first): first - center}
	var todo: Array[Vector3] = [first]
	while not todo.is_empty():
		var from: Vector3 = todo.pop_back()
		# Camminando (con un gradino) o saltando: sotto una porta il salto batte sull'architrave.
		for up: float in [0.3, jump]:
			var top := _move(_slim, from, Vector3.UP * up)
			for x in [-1, 0, 1]:
				for z in [-1, 0, 1]:
					if x == 0 and z == 0:
						continue
					var step := Vector3(x, 0, z) * STEP
					var over := _move(_query, top, step)
					if over.distance_to(top) < step.length() * 0.95 or _touches(over):
						continue
					var to := _fall(over)
					var cell := _cell(to)
					if not AREA.has_point(Vector2(to.x, to.z)) or to.y < -5.0 or not _stands(to):
						continue
					# Ci si torna solo se si arriva più in alto: da lì si salta più lontano.
					if reached.has(cell) and to.y - center.y < reached[cell].y + 0.3:
						continue
					reached[cell] = to - center
					todo.append(to)
	return reached


func _cell(at: Vector3) -> Vector2i:
	return Vector2i(roundi(at.x / STEP), roundi(at.z / STEP))


## Se la capsula in `at` tocca già qualcosa: `cast_motion` ignora quello che tocca in partenza, e passerebbe.
func _touches(at: Vector3) -> bool:
	_query.transform = Transform3D(Basis.IDENTITY, at)
	_query.motion = Vector3.ZERO
	return not _space.intersect_shape(_query, 1).is_empty()


## Se in `at` c'è un pavimento sotto i piedi, non un muro o una scarpata.
func _stands(at: Vector3) -> bool:
	_slim.transform = Transform3D(Basis.IDENTITY, at + Vector3.DOWN * 0.1)
	_slim.motion = Vector3.ZERO
	var rest := _space.get_rest_info(_slim)
	return not rest.is_empty() and (rest.normal as Vector3).angle_to(Vector3.UP) < deg_to_rad(50)


## Dove arriva la capsula di `query` muovendosi di `motion` da `from`.
func _move(query: PhysicsShapeQueryParameters3D, from: Vector3, motion: Vector3) -> Vector3:
	query.transform = Transform3D(Basis.IDENTITY, from)
	query.motion = motion
	return from + motion * _space.cast_motion(query)[0]


## Dove si atterra cadendo da `from`, con un dito d'aria sotto i piedi. Un metro alla volta: la precisione di
## `cast_motion` è una frazione della corsa.
func _fall(from: Vector3) -> Vector3:
	for i in 20:
		var to := _move(_slim, from, Vector3.DOWN)
		if to.distance_to(from) < 0.999:
			return to + Vector3.UP * 0.02
		from = to
	return from
