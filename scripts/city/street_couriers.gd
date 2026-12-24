class_name StreetCouriers
extends Node3D
## Corriere e droni per strada (SPEC §9.5.1): uno `StreetCourier` per ognuno che hai. Di giorno e
## mentre rientri i droni ti seguono e aspettano fuori dalla porta del posto in cui sei. Bicicletta e
## motorino stanno fermi davanti al tuo negozio, e quando entri in un altro vengono lì davanti e ci
## restano finché non entri altrove. Nei negozi non entrano mai. Per
## strada, mirandone uno libero con qualcosa addosso, "[E] Consegna il carico" lo manda allo Scivolo; nessuno si chiama con un tasto. Le regole stanno nel Run (`Run.hand_over`).

## Quanto stanno di lato alla porta, e quanto uno dall'altro.
const DOOR_SIDE := 1.9
const DOOR_GAP := 1.2
## A quanti metri da te si sparpagliano i droni che ti seguono.
const RING := 1.8
const CARGO_RING := 2.4
## Oltre i primi, i droni stanno una fila più in alto, per non coprire la vista.
const LOW_DRONES := 3
const HIGH_ROW := 1.0
## Quanto stanno lontani dalle facciate.
const FACADE_GAP := 1.0
## Quanto stanno lontani dal centro della piazzetta, dove c'è la Statua.
const STATUE_GAP := 3.2

var actors: Array[StreetCourier] = []

var _city: City
var _tier := 0
## La porta davanti a cui sta chi va a terra: quella dell'ultimo posto in cui sei entrato.
var _parked_at := City.YOUR_DOOR


func setup(city: City) -> void:
	_city = city


func _physics_process(delta: float) -> void:
	advance(delta)


## Avanti di `delta` secondi (lo chiama anche il test).
func advance(delta: float) -> void:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player == null:
		return
	_park(player)
	_sync(player)
	var outside := _city.is_on_street(player.global_position) and not player.locked
	var trips := _city.run.couriers.trips
	var trip := Perks.courier_trip_ticks(_city.run) * TickClock.TICK_SECONDS
	var door := _door(player)
	for i in actors.size():
		actors[i].use.enabled = outside and _city.run.can_hand_over(i)
		var left := trips[i] * TickClock.TICK_SECONDS
		if left > 0.0 and Game.run == _city.run:
			left = maxf(0.001, left - Game.tick_fraction() * TickClock.TICK_SECONDS)
		actors[i].advance(delta, spot(i, player, door), home(), left, trip)


## Dove dovrebbe stare il numero `i`: un drone vicino a te, o accanto alla porta `door` del posto in
## cui sei; chi va a terra accanto alla porta davanti a cui è parcheggiato.
func spot(i: int, player: Player, door := Vector3.INF) -> Vector3:
	var at := player.global_position
	var height := 0.0
	if not actors[i].flies():
		door = _parked_at
	if door != Vector3.INF:
		@warning_ignore("integer_division")
		var side := (DOOR_SIDE + DOOR_GAP * (i / 2)) * (1.0 if i % 2 == 0 else -1.0)
		at = door + _along(door) * side
	else:
		var angle := TAU * i / actors.size() + PI / 4.0
		at += Vector3(cos(angle), 0, sin(angle)) * (CARGO_RING if _tier >= StreetCourier.SCENES.size() else RING)
		height = HIGH_ROW if i >= LOW_DRONES else 0.0
	var street := City.street_at(at if door == Vector3.INF else door)
	if street >= 0:
		return CrossStreet.clamp_to_street(street, Vector3(at.x, height, at.z), FACADE_GAP)
	if City.on_west_square(at):
		return _in_west_square(Vector3(at.x, height, at.z))
	var edge := City.STREET_HALF - FACADE_GAP
	return Vector3(clampf(at.x, City.WEST_X, City.GATE_X - 1.0), height, clampf(at.z, -edge, edge))


## Il punto della piazzetta più vicino ad `at` dove si può stare: lontano dai muri e dalla Statua.
static func _in_west_square(at: Vector3) -> Vector3:
	var square := City.WEST_SQUARE.grow(-FACADE_GAP)
	var spot := Vector2(at.x, at.z).clamp(square.position, square.end)
	var away := spot - City.WEST_SQUARE.get_center()
	if away.length() < STATUE_GAP:
		spot += (away.normalized() if away.length() > 0.01 else Vector2.RIGHT) * (STATUE_GAP - away.length())
	return Vector3(spot.x, at.y, spot.y)


## Da che parte ci si allinea davanti alla porta `door`: lungo la sua facciata.
static func _along(door: Vector3) -> Vector3:
	var street := City.street_at(door)
	return Vector3.BACK if street >= 0 and CrossStreet.depth(street, door) < CrossStreet.SQUARE_Z \
			else Vector3.RIGHT


## La porta del tuo negozio, dove portano il carico.
static func home() -> Vector3:
	return City.YOUR_DOOR


## La porta davanti a cui aspettano mentre sei dentro da qualche parte; `Vector3.INF` se sei per strada.
func _door(player: Player) -> Vector3:
	var at := player.global_position
	var shop := _city.shop_with_player()
	if shop != null:
		return shop.sidewalk()
	if _city.is_on_street(at):
		return Vector3.INF
	return City.YOUR_DOOR if at.z > 0.0 else Vector3(City.YOUR_DOOR.x, 0, -City.YOUR_DOOR.z)


## Entrando in un negozio, anche il tuo, chi va a terra si sposta lì davanti; la sera torna a casa.
func _park(player: Player) -> void:
	var shop := _city.shop_with_player()
	if shop != null:
		_parked_at = shop.sidewalk()
	elif _city.run.is_evening() or _city.your_shop.contains(player.global_position):
		_parked_at = home()


## Tanti quanti ne ha il Run oggi, del tier comprato; la sera nessuno.
func _sync(player: Player) -> void:
	var run := _city.run
	var tier := Perks.courier_tier(run)
	if tier == _tier and actors.size() == run.couriers.trips.size():
		return
	for actor in actors:
		actor.queue_free()
	actors.clear()
	_tier = tier
	for i in run.couriers.trips.size():
		var actor := StreetCourier.new()
		actor.name = "Courier%d" % i
		add_child(actor, true)
		actor.setup(tier, CharacterModel.SKIN_TONES[
				posmod(hash([run.game_seed, "courier"]), CharacterModel.SKIN_TONES.size())])
		actor.asked.connect(_hand_over.bind(i))
		actors.append(actor)
	var door := _door(player)
	for i in actors.size():
		actors[i].place(spot(i, player, door))


func _hand_over(index: int) -> void:
	var count := _city.run.hand_over(index)
	if count > 0:
		actors[index].take_load()
		EventBus.load_collected.emit(count)
