extends GdUnitTestSuite
## I ladri della Banda che si vedono in un negozio (SPEC §3.8 C): entrano dalla porta, vanno allo
## scaffale della prossima bustina, escono quando li beccano o si chiude, e spariscono dai negozi
## lontani. Il tempo lo fa scorrere il test.

const SHOP_SCENE := preload("res://scenes/city/shop.tscn")
const STEP := 1.0 / 30.0

var _shop: Shop
var _run: Run


func _open(level: int, owned: Dictionary) -> void:
	_run = Run.new()
	_run.add_shop(ShopData.for_level(level))
	_run.upgrades = owned
	_shop = auto_free(SHOP_SCENE.instantiate())
	add_child(_shop)
	_shop.setup(_run, 0)
	_shop.thieves.set_process(false)
	for watcher: Node in _shop.staff() + _shop.cameras:
		watcher.set_physics_process(false)
	_shop.thieves.sync()


func _morning() -> void:
	_run.begin_day()
	for raid in _run.gang.raids:
		raid.caught_at = -1
	_shop.thieves.sync()


func _walk(thief: ShopThief, seconds: float) -> void:
	thief.set_physics_process(false)
	for i in ceili(seconds / STEP):
		thief.advance(STEP)


func test_a_thief_walks_in_to_the_shelf_of_the_next_pack() -> void:
	for level in [1, 3, 6]:
		_open(level, {"thief": 1})
		assert_int(_shop.thieves.actors().size()).is_equal(0)
		_morning()
		var thief := _shop.thieves.actors()[0]
		assert_bool(_shop.contains(thief.global_position)).is_false()
		_walk(thief, 40.0)
		var spot := _run.gang.raids[0].next
		assert_float(thief.global_position.distance_to(_shop.shelf_front(spot).origin)).is_less(0.4)
		assert_float(thief.global_position.distance_to(_shop.pack_place(spot).origin)).is_less(2.5)


func test_the_shelf_empties_as_the_run_says() -> void:
	_open(1, {"thief": 1, "gang_training": 3})
	_morning()
	for i in 300:
		_run.advance_tick()
	_shop._process(0.0)
	assert_int(_shop.visible_packs()).is_equal(_run.shops[0].stock())
	assert_int(_shop.visible_packs()).is_less(40)


func test_a_caught_thief_runs_out_and_the_packs_come_back() -> void:
	_open(1, {"thief": 1})
	_morning()
	var thief := _shop.thieves.actors()[0]
	_walk(thief, 20.0)
	_run.gang.raids[0].caught_at = 900
	for i in 900:
		_run.advance_tick()
	_shop.thieves.sync()
	assert_bool(thief.is_leaving()).is_true()
	_walk(thief, 10.0)
	assert_bool(_shop.contains(thief.global_position)).is_false()
	assert_int(_shop.thieves.actors().size()).is_equal(0)
	_shop._process(0.0)
	assert_int(_shop.visible_packs()).is_equal(40)


func test_at_closing_time_they_leave() -> void:
	_open(1, {"thief": 2})
	_morning()
	assert_int(_shop.thieves.actors().size()).is_equal(2)
	_run.close_shops()
	_shop.thieves.sync()
	assert_bool(_shop.thieves.actors().all(func(t: ShopThief) -> bool: return t.is_leaving())).is_true()


func test_far_shops_have_no_actors_and_near_ones_find_them_at_work() -> void:
	_open(1, {"thief": 1})
	_morning()
	_shop.set_clerks_active(false)
	_shop.thieves.sync()
	assert_int(_shop.thieves.actors().size()).is_equal(0)
	_shop.set_clerks_active(true)
	_shop.thieves.sync()
	var thief := _shop.thieves.actors()[0]
	assert_bool(_shop.contains(thief.global_position)).is_true()


func test_the_mini_grenade_opens_a_small_vortex() -> void:
	_open(3, {"thief": 1, "gang_leader": 1})
	_morning()
	_run.gang.raids[0].throw_at = 1
	_run.advance_tick()
	_shop.thieves.sync()
	var vortex := _shop.thieves.get_node("MiniVortex") as Vortex
	assert_int(vortex.kind).is_equal(Vortex.Kind.TORNADO)
	assert_int(vortex.count()).is_equal(_run.gang.raids[0].blast.size())
	vortex.time = Vortex.SECONDS
	_shop.thieves.sync()
	assert_bool(vortex.is_queued_for_deletion()).is_true()
