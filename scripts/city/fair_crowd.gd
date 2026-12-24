class_name FairCrowd
extends Node3D
## La folla della Fiera (SPEC §7.1): i visitatori che girano tra gli scaffali del tendone e alle bancarelle
## della piazza. È solo di scena: non compra e non tocca il Run. C'è a negozi aperti e, come chi gioca ai
## tavoli, resta finché il giocatore è dentro. Sta nell'origine della Fiera.

## Personaggi nella Fiera, contando chi ci lavora (§7.1). Quanto costano lo dice `tools/fair_bench`.
const MOST_PEOPLE := 30
const IN_SQUARE := 6
## Secondi davanti a uno scaffale o a una bancarella.
const BROWSE := Vector2(4.0, 10.0)
## Il posto nuovo è entro tanti metri, e a tanti da quelli degli altri.
const STROLL := 14.0
const ELBOW_ROOM := 1.1
## Chi guarda se ne va se il giocatore gli arriva così vicino, e nessuno sceglie posti accanto a lui.
const MAKE_WAY := 1.6
const AWAY_FROM_PLAYER := 3.0
## Le bancarelle di `fair_front` (`STALLS` in `blender/models/fair.py`): il centro di ognuna, dalla porta. Ci si
## ferma davanti in due, e si passa dall'una all'altra più in là, ognuno sulla sua fila.
const STALLS: Array[float] = [-15.0, -10.5, -6.0, 6.0, 10.5]
const STALL_SIDE := 0.6
const STALL_FRONT := 4.55
const FIRST_LANE := 5.6
const LANE_STEP := 0.8

var visitors: Array[FairVisitor] = []

var _shop: Shop
var _dice := RandomNumberGenerator.new()
var _shelf_stands: Array[Transform3D] = []
var _stall_stands: Array[Transform3D] = []


func setup(shop: Shop) -> void:
	_shop = shop
	# Un caso tutto suo: quello del Run decide le scorte e non va toccato.
	_dice.seed = hash([shop.run.shop_at(shop.index).stock_seed, "crowd"])
	_find_stands()
	for i in MOST_PEOPLE - shop.staff().size():
		var visitor := FairVisitor.new()
		visitor.name = "Visitor%d" % i
		add_child(visitor)
		var free := _free_stands(visitor, i < IN_SQUARE, Vector3.INF)
		visitors.append(visitor)
		# Chi è già lì ha cominciato a guardare prima: non ripartono tutti insieme.
		visitor.setup(i, free[_dice.randi_range(0, free.size() - 1)], _dice.randf_range(0.0, BROWSE.y), _dice.randi())
	_show()


func _physics_process(delta: float) -> void:
	_show()
	if is_visible_in_tree():
		advance(delta)


## Va avanti di `delta` secondi (lo chiama anche il test).
func advance(delta: float) -> void:
	var player := _player_at()
	for i in visitors.size():
		var visitor := visitors[i]
		if not visitor.is_walking() and visitor.position.distance_to(player) < MAKE_WAY:
			visitor.leave()
		if visitor.is_done():
			_send(i, player)
		visitor.advance(delta, player, is_free)


## Se in `local`, a terra nello spazio della Fiera, c'è posto per stare in piedi.
func is_free(local: Vector3) -> bool:
	if local.z > _front():
		return true
	return _shop.is_walkable(to_global(local))


func _show() -> void:
	visible = _shop.run.shops_open() or (visible and _shop.contains(to_global(_player_at())))


## Il giocatore, nello spazio della Fiera; lontanissimo se non c'è.
func _player_at() -> Vector3:
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	return to_local(player.global_position) if player != null else Vector3.INF


func _front() -> float:
	return _shop.data.size.y / 2.0 + Shop.WALL_THICKNESS


func _find_stands() -> void:
	for spot in range(0, _shop.data.packs, ShopData.PACKS_PER_SHELF):
		var stand := global_transform.affine_inverse() * _shop.shelf_front(spot)
		stand.origin.y = 0.0
		if is_free(stand.origin):
			_shelf_stands.append(stand)
	for x in STALLS:
		for side: float in [-STALL_SIDE, STALL_SIDE]:
			_stall_stands.append(Transform3D(Basis.IDENTITY, Vector3(x + side, 0, _front() + STALL_FRONT)))


## Dove può andare `visitor`: i posti che nessuno occupa o ha già scelto, non accanto al giocatore.
func _free_stands(visitor: FairVisitor, in_square: bool, player: Vector3) -> Array[Transform3D]:
	return (_stall_stands if in_square else _shelf_stands).filter(func(stand: Transform3D) -> bool:
		if stand.origin.distance_to(player) < AWAY_FROM_PLAYER:
			return false
		return visitors.all(func(other: FairVisitor) -> bool:
			return other == visitor or other.goal.origin.distance_to(stand.origin) >= ELBOW_ROOM))


## Manda il visitatore `i` a un altro posto a caso; se non ce n'è, ci riprova al prossimo passo.
func _send(i: int, player: Vector3) -> void:
	var visitor := visitors[i]
	var in_square := i < IN_SQUARE
	var free := _free_stands(visitor, in_square, player)
	if not in_square:
		free = free.filter(func(stand: Transform3D) -> bool:
			return stand.origin.distance_to(visitor.position) < STROLL)
	free = free.filter(func(stand: Transform3D) -> bool:
		return not stand.origin.is_equal_approx(visitor.goal.origin))
	if free.is_empty():
		return
	var stand := free[_dice.randi_range(0, free.size() - 1)]
	var path := _square_path(visitor.position, stand.origin, i) if in_square else _tent_path(visitor.position, stand.origin)
	if not path.is_empty():
		visitor.walk(path, stand, _dice.randf_range(BROWSE.x, BROWSE.y))


func _tent_path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var out := _shop.path(to_global(from), to_global(to))
	for i in out.size():
		out[i] = to_local(out[i])
	return out


## Indietro dalla bancarella, lungo la sua fila, e avanti fino all'altra.
func _square_path(from: Vector3, to: Vector3, i: int) -> PackedVector3Array:
	var lane := _front() + FIRST_LANE + LANE_STEP * i
	return [Vector3(from.x, 0, lane), Vector3(to.x, 0, lane), to]
