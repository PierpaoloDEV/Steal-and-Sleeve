extends GdUnitTestSuite
## Box, vetrinette e chiavi nei dati (SPEC §3.6, §9.1): la chiave cambia posto ogni mattina, il
## box si ruba o si compra e resta box fino al Deposito, e chi ti vede con lui lo rimette a posto.

const L2 := "res://data/shops/shop_level_2.tres"
const L3 := "res://data/shops/shop_level_3.tres"


func _day(path := L2, upgrades := {}) -> Run:
	var run := Run.new()
	run.game_seed = 77
	run.add_shop(load(path))
	for id: String in upgrades:
		run.upgrades[id] = upgrades[id]
	return run


## Un giorno con la vetrinetta già aperta con la chiave.
func _opened(path := L2, upgrades := {}) -> Run:
	var run := _day(path, upgrades)
	assert_bool(run.take_key(0, run.shops[0].key_spot())).is_true()
	assert_bool(run.unlock_cabinet(0)).is_true()
	return run


func _evening_with_boxes(count: int) -> Run:
	var run := Run.new_game(5)
	for i in count:
		run.deposit_boxes.append(Box.new(CardSets.base_set(), 100 + i))
	run.close_shops()
	run.arrive_home()
	run.close_report()
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


# --- il box -------------------------------------------------------------------------------

func test_a_box_is_twelve_packs_and_a_holo_promo_always_the_same() -> void:
	var box := Box.new(CardSets.base_set(), 42)
	box.paid = true
	var packs := box.packs()
	assert_int(packs.size()).is_equal(12)
	var seeds := {}
	for i in packs.size():
		seeds[packs[i].to_dict().hash()] = true
		assert_bool(packs[i].paid).is_true()
		assert_dict(packs[i].to_dict()).is_equal(box.packs()[i].to_dict())
	assert_int(seeds.size()).is_equal(12)
	var promo := box.promo()
	assert_bool(promo.holo).is_true()
	assert_bool(promo.paid).is_true()
	assert_int(promo.rarity()).is_equal(CardSetData.Rarity.UNCOMMON)
	assert_dict(promo.to_dict()).is_equal(box.promo().to_dict())


func test_a_box_costs_ten_packs() -> void:
	assert_int(ShopData.for_level(2).box_price()).is_equal(100_00)
	assert_int(ShopData.for_level(3).box_price()).is_equal(240_00)


# --- la chiave ----------------------------------------------------------------------------

func test_the_key_moves_every_morning_over_all_the_spots() -> void:
	var shop := _day(L3).shops[0]
	var seen := {}
	for morning in 200:
		shop.restock(hash(morning))
		seen[shop.key_spot()] = true
	assert_int(seen.size()).is_equal(shop.data.key_spots.size())
	assert_int(seen.keys().min()).is_equal(0)


func test_the_key_is_only_in_todays_spot_and_opens_the_cabinet() -> void:
	var run := _day()
	var spot := run.shops[0].key_spot()
	assert_bool(run.can_take_box(0, 0)).is_false()
	assert_bool(run.take_key(0, (spot + 1) % 4)).is_false()
	assert_bool(run.unlock_cabinet(0)).is_false()
	assert_bool(run.take_key(0, spot)).is_true()
	assert_int(run.hands_used()).is_equal(1)
	# Con la chiave in mano non si afferra né si ruba altro.
	assert_bool(run.can_grab(0, 0)).is_false()
	assert_bool(run.can_steal(0, 0)).is_false()
	assert_bool(run.unlock_cabinet(0)).is_true()
	assert_int(run.key_shop).is_equal(-1)
	assert_bool(run.can_take_key(0, spot)).is_false()


func test_the_key_goes_back_with_f_at_closing_and_when_banned() -> void:
	var run := _day()
	var spot := run.shops[0].key_spot()
	run.take_key(0, spot)
	assert_bool(run.put_back_key()).is_true()
	assert_bool(run.can_take_key(0, spot)).is_true()
	run.take_key(0, spot)
	run.close_shops()
	assert_int(run.key_shop).is_equal(-1)
	var banned := _day()
	banned.take_key(0, banned.shops[0].key_spot())
	for i in RunShop.MAX_STRIKES:
		banned.catch_red_handed(0)
	assert_int(banned.key_shop).is_equal(-1)


func test_the_key_takes_longer_than_a_pack() -> void:
	var run := _day()
	assert_float(Perks.key_seconds(run)).is_equal_approx(Perks.steal_seconds(run) * 2.5, 0.001)


# --- in mano ------------------------------------------------------------------------------

func test_a_box_fills_the_hands_and_slows_you() -> void:
	var run := _opened()
	assert_float(Perks.load_factor(run)).is_equal(1.0)
	assert_bool(run.take_box(0, 0)).is_true()
	assert_int(run.shops[0].box_stock()).is_equal(0)
	assert_float(Perks.load_factor(run)).is_equal_approx(0.6, 0.001)
	assert_bool(run.can_steal(0, 0)).is_false()
	assert_bool(run.can_grab(0, 0)).is_false()
	assert_int(run.unpaid_boxes(0).size()).is_equal(1)
	assert_bool(run.put_back_box(0)).is_true()
	assert_bool(run.shops[0].has_box(0)).is_true()
	assert_bool(run.put_back_box(0)).is_false()


func test_caught_with_the_box_it_goes_back_and_costs_a_strike() -> void:
	var run := _opened()
	run.take_box(0, 0)
	assert_bool(run.catch_red_handed(0)).is_true()
	assert_int(run.shops[0].strikes).is_equal(1)
	assert_array(run.boxes).is_empty()
	assert_bool(run.shops[0].has_box(0)).is_true()
	# La vetrinetta resta aperta: ci si può riprovare.
	assert_bool(run.can_take_box(0, 0)).is_true()


func test_a_paid_box_or_one_from_elsewhere_is_not_red_handed() -> void:
	var run := _opened()
	run.add_shop(load(L2))
	run.take_box(0, 0)
	assert_array(run.unpaid_boxes(1)).is_empty()
	run.catch_red_handed(1)
	assert_int(run.boxes.size()).is_equal(1)
	run.boxes[0].box.paid = true
	assert_array(run.unpaid_boxes(0)).is_empty()
	run.catch_red_handed(0)
	assert_int(run.boxes.size()).is_equal(1)


func test_the_duffel_bag_hides_one_box() -> void:
	var run := _opened(L3, {"duffel_bag": 1})
	assert_bool(run.take_box(0, 0)).is_true()
	assert_array(run.boxes_in_hand()).is_empty()
	assert_float(Perks.load_factor(run)).is_equal(1.0)
	assert_array(run.unpaid_boxes(0)).is_empty()
	assert_bool(run.can_grab(0, 0)).is_true()
	assert_bool(run.take_box(0, 1)).is_true()
	assert_int(run.boxes_in_hand().size()).is_equal(1)
	run.catch_red_handed(0)
	assert_int(run.boxes.size()).is_equal(1)
	assert_int(run.shops[0].box_stock()).is_equal(1)


# --- comprare -----------------------------------------------------------------------------

func test_paying_a_carried_box_marks_it_bought() -> void:
	var run := _opened()
	run.take_box(0, 0)
	run.money = 99_99
	assert_int(run.held_price()).is_equal(100_00)
	assert_bool(run.pay_held(0)).is_false()
	run.money = 150_00
	assert_bool(run.pay_held(0)).is_true()
	assert_int(run.money).is_equal(50_00)
	assert_bool(run.boxes[0].box.paid).is_true()
	assert_array(run.unpaid_boxes(0)).is_empty()


func test_asking_the_clerk_needs_no_key() -> void:
	var run := _day()
	run.money = 99_99
	assert_bool(run.ask_box(0)).is_false()
	run.money = 100_00
	assert_bool(run.ask_box(0)).is_true()
	assert_int(run.money).is_equal(0)
	assert_bool(run.boxes[0].box.paid).is_true()
	assert_bool(run.shops[0].cabinet_open).is_false()
	assert_int(run.shops[0].box_stock()).is_equal(0)
	run.empty_pockets()
	assert_bool(run.deposit_boxes[0].paid).is_true()
	run.open_box()
	for pack in run.deposit:
		assert_bool(pack.paid).is_true()
	assert_bool(run.tray.back().paid).is_true()


func test_the_whole_shelf_sells_boxes_too() -> void:
	var run := _day(L2, {Upgrades.WHOLE_SHELF_ID: 1})
	run.money = 1000_00
	var lines := run.whole_shelf_lines(0)
	assert_bool(lines.back().boxes).is_true()
	assert_int(lines.back().stock).is_equal(1)
	var counts: Array[int] = []
	counts.resize(lines.size())
	counts[-1] = 1
	assert_bool(run.buy_whole_shelf(0, counts)).is_true()
	assert_int(run.deposit_boxes.size()).is_equal(1)
	assert_bool(run.deposit_boxes[0].paid).is_true()
	assert_int(run.shops[0].box_stock()).is_equal(0)


# --- Scivolo, Deposito, banco, veicolo, macchinari ----------------------------------------

func test_boxes_go_down_the_chute_and_stay_boxes() -> void:
	var run := _opened()
	run.take_box(0, 0)
	assert_bool(run.can_empty_pockets()).is_true()
	assert_int(run.empty_pockets()).is_equal(1)
	assert_array(run.boxes).is_empty()
	assert_array(run.deposit).is_empty()
	assert_int(run.deposit_boxes.size()).is_equal(1)
	assert_bool(run.deposit_boxes[0].paid).is_false()
	run.close_shops()
	run.arrive_home()
	assert_int(run.boxes_home_today).is_equal(1)


func test_opening_a_box_at_the_bench_after_the_loose_packs() -> void:
	var run := _evening_with_boxes(1)
	run.deposit.append(Pack.new(CardSets.base_set(), 1))
	assert_bool(run.can_open_box()).is_false()
	run.deposit.clear()
	assert_bool(run.can_open_box()).is_true()
	var tray := run.tray.size()
	assert_bool(run.open_box()).is_true()
	assert_int(run.deposit.size()).is_equal(12)
	assert_int(run.tray.size()).is_equal(tray + 1)
	assert_bool(run.open_box()).is_false()


func test_a_sealed_box_on_the_vehicle_takes_five_slots_at_45_percent() -> void:
	var run := _evening_with_boxes(2)
	run.fleet.vehicles.append(Vehicle.new()) if run.fleet.vehicles.is_empty() else null
	var vehicle := run.vehicle_at(0)
	var free := vehicle.free_slots()
	assert_bool(run.load_deposit_box(0)).is_true()
	assert_int(vehicle.free_slots()).is_equal(free - 5)
	assert_int(Vehicle.box_price(vehicle.boxes[0], Market.new())).is_equal(
			roundi(CardSets.base_set().pack_price() * 10 * 0.45))
	assert_int(vehicle.estimate(run.market, 0.0)).is_greater(0)
	var back := Vehicle.from_reader(SaveReader.new(JSON.parse_string(JSON.stringify(vehicle.to_dict()))))
	assert_int(back.boxes.size()).is_equal(1)


func test_machines_open_a_box_when_loose_packs_run_out() -> void:
	var run := Run.new_game(5)
	run.deposit_boxes.append(Box.new(CardSets.base_set(), 9))
	run.advance_tick()
	assert_int(run.deposit_boxes.size()).is_equal(1)
	run.layout.pieces.append(BackroomLayout.Piece.new(BackroomSim.LOADING_BAY_ID))
	assert_bool(BackroomSim.wants_packs(run.layout)).is_true()
	run.advance_tick()
	assert_array(run.deposit_boxes).is_empty()
	assert_int(run.deposit.size()).is_greater(0)


# --- Grimaldello e Soffiata ---------------------------------------------------------------

func test_the_lockpick_opens_without_the_key() -> void:
	var run := _day()
	assert_bool(run.pick_lock(0)).is_false()
	run.upgrades["lockpick"] = 1
	assert_bool(run.pick_lock(0)).is_true()
	assert_bool(run.shops[0].cabinet_open).is_true()
	assert_bool(run.can_pick_lock(0)).is_false()


func test_the_tip_off_names_a_shop_with_boxes_all_day() -> void:
	var run := _day()
	run.add_shop(load("res://data/shops/shop_level_1.tres"))
	assert_int(run.tipped_shop()).is_equal(-1)
	run.upgrades["tip_off"] = 1
	assert_int(run.tipped_shop()).is_equal(0)
	run.take_key(0, run.shops[0].key_spot())
	run.unlock_cabinet(0)
	assert_int(run.tipped_shop()).is_equal(-1)


# --- giornata e salvataggio ---------------------------------------------------------------

func test_a_new_morning_locks_and_refills_the_cabinet() -> void:
	var run := _opened()
	run.take_box(0, 0)
	run.shops[0].restock(123)
	assert_bool(run.shops[0].cabinet_open).is_false()
	assert_int(run.shops[0].box_stock()).is_equal(1)


func test_everything_comes_back_from_a_save() -> void:
	var run := Run.new_game(8)
	var shop := run.add_shop(load(L3))
	run.take_key(shop, run.shops[shop].key_spot())
	assert_int(_through_json(run).key_shop).is_equal(shop)
	run.unlock_cabinet(shop)
	run.take_box(shop, 1)
	run.deposit_boxes.append(Box.new(CardSets.base_set(), -7))
	run.boxes_home_today = 3
	var back := _through_json(run)
	assert_bool(back.shops[shop].cabinet_open).is_true()
	assert_bool(back.shops[shop].has_box(0)).is_true()
	assert_bool(back.shops[shop].has_box(1)).is_false()
	assert_int(back.shops[shop].key_spot()).is_equal(run.shops[shop].key_spot())
	assert_dict(back.boxes[0].to_dict()).is_equal(run.boxes[0].to_dict())
	assert_dict(back.deposit_boxes[0].to_dict()).is_equal(run.deposit_boxes[0].to_dict())
	assert_int(back.boxes_home_today).is_equal(3)


func test_saves_from_before_have_full_locked_cabinets() -> void:
	var run := Run.new_game(8)
	var shop := run.add_shop(load(L3))
	var saved := run.to_dict()
	for key in ["boxes", "key_shop", "deposit_boxes", "boxes_home_today"]:
		saved.erase(key)
	for entry: Dictionary in saved.shops:
		entry.erase("boxes")
		entry.erase("cabinet_open")
	var back := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_object(back).is_not_null()
	assert_int(back.shops[shop].box_stock()).is_equal(2)
	assert_bool(back.shops[shop].cabinet_open).is_false()
	assert_int(back.key_shop).is_equal(-1)
