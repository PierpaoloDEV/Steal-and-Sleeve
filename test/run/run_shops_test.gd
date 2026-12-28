extends GdUnitTestSuite
## I negozi della strada nel Run (SPEC §3.7, §7.1, §9.0, §9.4): "Nuovo negozio" apre un negozio
## di livello 1 fino al tetto del retrobottega, "Potenzia negozio" lo porta al livello dopo, mai
## oltre il retrobottega; il primo che arriva a un livello porta un set, il secondo l'altro.
## Dal livello 2 il 20% delle bustine sta sulle Vecchie edizioni, con un set vecchio al giorno.


## Una partita di sera, coi soldi `money` e il retrobottega a `backroom`.
func _evening(money := 0, backroom := 1) -> Run:
	var run := Run.new_game(63)
	run.close_shops()
	run.arrive_home()
	run.close_report()
	run.money = money
	run.backroom_level = backroom
	return run


## Il numero massimo di negozi per livello del retrobottega (§9.0).
func test_shop_count_caps_follow_the_backroom() -> void:
	var data := Upgrades.find(Upgrades.NEW_SHOP_ID)
	var caps: Array[int] = []
	for backroom in range(1, 7):
		caps.append(Run.STARTING_SHOPS + data.levels_open(backroom))
	assert_array(caps).is_equal([2, 4, 6, 8, 14, 20])


func test_new_shop_prices_follow_the_price_list() -> void:
	var data := Upgrades.find(Upgrades.NEW_SHOP_ID)
	# 3°, 4° (§8.2), 5°, 6° e 7°, 8° (§8.3); dal 9° 15.000 € e +20% l'uno.
	var euros: Array[int] = []
	for level in 8:
		euros.append(roundi(data.price(level) / 100.0))
	assert_array(euros).is_equal([150, 300, 800, 1200, 4000, 6000, 15000, 18000])
	assert_int(data.price(12)).is_equal(100_000_00)


func test_a_new_shop_opens_on_the_street_at_level_1() -> void:
	var run := _evening(1_000_00, 2)
	assert_int(run.upgrade_level(Upgrades.NEW_SHOP_ID)).is_equal(0)
	assert_int(run.upgrade_price(Upgrades.NEW_SHOP_ID)).is_equal(150_00)
	assert_bool(run.buy_upgrade(Upgrades.NEW_SHOP_ID)).is_true()
	assert_int(run.shops.size()).is_equal(3)
	assert_int(run.shops[2].level()).is_equal(1)
	assert_str(run.shops[2].shop_name).is_equal("Pianeta Carte")
	assert_int(run.shops[2].stock()).is_equal(40)
	assert_int(run.money).is_equal(850_00)
	assert_int(run.upgrade_level(Upgrades.NEW_SHOP_ID)).is_equal(1)
	assert_int(run.upgrade_price(Upgrades.NEW_SHOP_ID)).is_equal(300_00)
	assert_bool(run.buy_upgrade(Upgrades.NEW_SHOP_ID)).is_true()
	# Con il retrobottega 2 i negozi sono al massimo 4.
	assert_bool(run.upgrade_open(Upgrades.NEW_SHOP_ID)).is_false()
	assert_bool(run.buy_upgrade(Upgrades.NEW_SHOP_ID)).is_false()
	assert_int(run.shops.size()).is_equal(4)


func test_no_new_shop_in_the_stanzetta_or_by_day() -> void:
	var run := _evening(1_000_00, 1)
	assert_bool(run.buy_upgrade(Upgrades.NEW_SHOP_ID)).is_false()
	var day := Run.new_game(63)
	day.money = 1_000_00
	day.backroom_level = 2
	assert_bool(day.buy_upgrade(Upgrades.NEW_SHOP_ID)).is_false()
	assert_int(day.shops.size()).is_equal(2)


## Finite le otto della strada principale, i negozi vanno nelle traverse che il retrobottega apre: 14 in
## tutto col 5, 20 col 6 (§9.0).
func test_the_cross_streets_make_room_for_more_shops() -> void:
	for backroom: int in [5, 6]:
		var run := _evening(100_000_000_00, backroom)
		while run.buy_upgrade(Upgrades.NEW_SHOP_ID):
			pass
		assert_int(run.shops.size()).is_equal(14 if backroom == 5 else 20)


## Il livello massimo di un negozio è quello del retrobottega (§9.0), finché ci sono i dati.
func test_a_shop_never_goes_above_the_backroom() -> void:
	var run := _evening(100_000_00, 1)
	assert_int(run.max_shop_level()).is_equal(1)
	assert_bool(run.shop_level_up_open(0)).is_false()
	assert_bool(run.level_up_shop(0)).is_false()
	run.backroom_level = 2
	assert_int(run.max_shop_level()).is_equal(2)
	assert_bool(run.level_up_shop(0)).is_true()
	assert_bool(run.level_up_shop(0)).is_false()
	run.backroom_level = 3
	assert_bool(run.level_up_shop(0)).is_true()
	assert_int(run.shops[0].level()).is_equal(3)
	# Fino al Megastore, e non oltre anche se il retrobottega continua a crescere.
	run.backroom_level = 6
	run.money = 1_000_000_00
	for level in [4, 5, 6]:
		assert_bool(run.level_up_shop(0)).is_true()
		assert_int(run.shops[0].level()).is_equal(level)
	run.backroom_level = 8
	assert_int(run.max_shop_level()).is_equal(ShopData.top_level()).is_equal(6)
	assert_bool(run.level_up_shop(0)).is_false()


func test_levelling_up_costs_by_how_many_shops_got_there_first() -> void:
	var run := _evening(100_000_00, 3)
	for i in 2:
		run.buy_upgrade(Upgrades.NEW_SHOP_ID)
	run.backroom_level = 3
	var to_two: Array[int] = []
	for shop in 4:
		to_two.append(run.shop_level_up_price(shop))
		# Tutti i negozi di livello 1 costano uguale: il prezzo è del prossimo che arriva.
		assert_int(run.cheapest_shop_level_up()).is_equal(to_two[-1])
		assert_bool(run.level_up_shop(shop)).is_true()
	assert_array(to_two).is_equal([60_00, 150_00, 150_00, 300_00])
	assert_int(run.shop_level_up_price(0)).is_equal(500_00)
	run.level_up_shop(0)
	assert_int(run.shop_level_up_price(1)).is_equal(1_000_00)


func test_the_shop_grows_with_its_level() -> void:
	var run := _evening(100_000_00, 3)
	run.level_up_shop(0)
	var shop := run.shops[0]
	assert_that(shop.data.size).is_equal(Vector2(10, 10))
	assert_int(shop.stock()).is_equal(80)
	run.level_up_shop(0)
	assert_that(shop.data.size).is_equal(Vector2(12, 14))
	assert_int(shop.stock()).is_equal(150)
	assert_array(shop.data.clerks).contains_exactly(ShopData.clerks_for_level(3))


## Il primo negozio che arriva a un livello porta il primo set, il secondo l'altro, i successivi
## si alternano (§7.1).
func test_the_first_shop_at_a_level_brings_one_set_the_second_the_other() -> void:
	var run := _evening(100_000_00, 2)
	run.buy_upgrade(Upgrades.NEW_SHOP_ID)
	assert_str(run.shops[0].card_set.id).is_equal("CON")
	assert_array(run.released_sets(2)).is_empty()
	run.level_up_shop(1)
	run.level_up_shop(0)
	run.level_up_shop(2)
	assert_str(run.shops[1].card_set.id).is_equal("VER")
	assert_str(run.shops[0].card_set.id).is_equal("PAR")
	assert_str(run.shops[2].card_set.id).is_equal("VER")
	assert_array(run.released_sets(2).map(func(s: CardSetData) -> String: return s.id)) \
			.is_equal(["VER", "PAR"])
	run.backroom_level = 3
	run.level_up_shop(0)
	assert_str(run.shops[0].card_set.id).is_equal("ELE")
	# Le bustine vendute sono del set del negozio.
	assert_str(run.shops[1].pack_at(0).card_set.id).is_equal("VER")


## Il Megastore tiene il set che il negozio aveva al livello 5 (§7.1), e non lo mette mai anche tra le
## Vecchie edizioni.
func test_the_megastore_keeps_its_level_5_set() -> void:
	var run := _evening(100_000_000_00, 6)
	for shop in 2:
		for i in 4:
			run.level_up_shop(shop)
	var sold := run.shops[1].card_set
	assert_int(sold.level).is_equal(5)
	assert_bool(run.level_up_shop(1)).is_true()
	assert_int(run.shops[1].stock()).is_equal(1600)
	assert_int(run.shops[1].box_stock()).is_equal(20)
	assert_object(run.shops[1].card_set).is_same(sold)
	for i in 60:
		assert_object(run._pick_old_set(6, sold)).is_not_same(sold)


func test_level_1_shops_have_no_old_editions() -> void:
	var run := Run.new_game(63)
	assert_object(run.shops[0].old_set).is_null()
	assert_int(run.shops[0].stock_of(true)).is_equal(0)
	assert_int(run.whole_shelf_lines(0).size()).is_equal(1)


## Dal livello 2 il 20% degli scaffali è "Vecchie edizioni" (§3.7, §7.1).
func test_old_editions_hold_a_fifth_of_the_shelves() -> void:
	assert_int(ShopData.for_level(1).old_edition_packs()).is_equal(0)
	assert_int(ShopData.for_level(2).old_edition_packs()).is_equal(16)
	assert_int(ShopData.for_level(3).old_edition_packs()).is_equal(30)
	var run := _evening(100_000_00, 2)
	run.level_up_shop(0)
	var shop := run.shops[0]
	assert_int(shop.stock_of(true)).is_equal(16)
	assert_int(shop.stock_of(false)).is_equal(64)
	assert_bool(shop.is_old_spot(63)).is_false()
	assert_bool(shop.is_old_spot(64)).is_true()
	# A un negozio di livello 2 resta solo il set base, l'unico di un livello più basso.
	assert_str(shop.old_set.id).is_equal("CON")
	assert_str(shop.pack_at(70).card_set.id).is_equal("CON")


## Ogni mattina un set solo, a caso tra quelli già usciti dei livelli più bassi (§7.1).
func test_old_editions_pick_one_released_lower_set_each_morning() -> void:
	var run := _evening(100_000_00, 3)
	run.buy_upgrade(Upgrades.NEW_SHOP_ID)
	run.level_up_shop(1)
	run.level_up_shop(0)
	run.level_up_shop(0)
	var seen := {}
	for i in 40:
		run.open_shop()
		run.close_shops()
		run.arrive_home()
		var old := run.shops[0].old_set
		seen[old.id] = true
		# Tutte le bustine delle Vecchie edizioni di oggi sono dello stesso set.
		for spot in run.shops[0].filled_spots_of(true):
			assert_object(run.shops[0].pack_at(spot).card_set).is_same(old)
	# Il negozio di livello 3 ha visto il base e i due set del livello 2 già usciti, mai il suo.
	assert_array(seen.keys()).contains_exactly_in_any_order(["CON", "VER", "PAR"])


func test_old_editions_cost_what_their_set_costs() -> void:
	var run := _evening(100_000_00, 2)
	run.level_up_shop(0)
	run.open_shop()
	var shop := run.shops[0]
	var old_spot := shop.filled_spots_of(true)[0]
	var new_spot := shop.filled_spots_of(false)[0]
	assert_int(run.spot_price(0, old_spot)).is_equal(shop.old_set.pack_price())
	assert_int(run.spot_price(0, new_spot)).is_equal(10_00)
	run.upgrades["shopping_cart"] = 1
	assert_bool(run.grab_pack(0, new_spot)).is_true()
	assert_bool(run.grab_pack(0, old_spot)).is_true()
	assert_int(run.held_price()).is_equal(10_00 + shop.old_set.pack_price())


func test_whole_shelf_has_a_line_for_the_old_editions() -> void:
	var run := _evening(100_000_00, 2)
	run.level_up_shop(0)
	run.open_shop()
	run.upgrades[Upgrades.WHOLE_SHELF_ID] = 1
	var lines := run.whole_shelf_lines(0)
	# L'ultima è quella dei box (§3.6), dal livello 2.
	assert_int(lines.size()).is_equal(3)
	assert_bool(lines[2].boxes).is_true()
	assert_bool(lines[0].old).is_false()
	assert_int(lines[0].stock).is_equal(64)
	assert_bool(lines[1].old).is_true()
	assert_int(lines[1].stock).is_equal(16)
	assert_object(lines[1].card_set).is_same(run.shops[0].old_set)
	var counts: Array[int] = [0, 5, 0]
	assert_bool(run.buy_whole_shelf(0, counts)).is_true()
	assert_int(run.shops[0].stock_of(true)).is_equal(11)
	assert_int(run.shops[0].stock_of(false)).is_equal(64)
	for pack in run.deposit:
		assert_object(pack.card_set).is_same(run.shops[0].old_set)


func test_sets_and_old_editions_survive_a_save() -> void:
	var run := _evening(100_000_00, 3)
	run.buy_upgrade(Upgrades.NEW_SHOP_ID)
	run.level_up_shop(1)
	run.level_up_shop(0)
	run.level_up_shop(0)
	var again := Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))
	assert_object(again).is_not_null()
	for i in run.shops.size():
		assert_object(again.shops[i].data).is_same(run.shops[i].data)
		assert_object(again.shops[i].card_set).is_same(run.shops[i].card_set)
		assert_object(again.shops[i].old_set).is_same(run.shops[i].old_set)
	assert_int(again.upgrade_level(Upgrades.NEW_SHOP_ID)).is_equal(1)


func test_saves_from_before_keep_the_set_of_the_level() -> void:
	var run := Run.new_game(63)
	var saved := run.to_dict()
	for shop: Dictionary in saved["shops"]:
		shop.erase("card_set")
		shop.erase("old_set")
	var again := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_object(again).is_not_null()
	assert_str(again.shops[0].card_set.id).is_equal("CON")
	assert_object(again.shops[0].old_set).is_null()


## Le bustine nelle tasche di chi gioca ai tavoli (§3.7): fuori dalla scorta, nuove ogni mattina.
func test_pockets_at_the_tables() -> void:
	var run := Run.new()
	var shop := run.add_shop(ShopData.for_level(1))
	var here := run.shop_at(shop)
	assert_int(here.seat_packs()).is_equal(ShopData.PLAYERS_PER_TABLE)
	assert_int(here.stock()).is_equal(40)
	assert_bool(run.can_pick_pocket(shop, 4)).is_false()
	assert_bool(run.pick_pocket(shop, 2)).is_true()
	assert_bool(run.pick_pocket(shop, 2)).is_false()
	assert_int(run.stats.packs_stolen).is_equal(1)
	while not run.pockets_full():
		run.pockets.append(Pack.new(here.card_set, 1))
	assert_bool(run.can_pick_pocket(shop, 0)).is_false()

	var saved := run.to_dict()
	var again := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_int(again.shop_at(shop).seat_packs()).is_equal(3)
	assert_bool(again.shop_at(shop).has_seat_pack(2)).is_false()
	# Un salvataggio di prima dei tavoli: ognuno ha la sua bustina.
	saved.shops[shop].erase("seats")
	again = Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_int(again.shop_at(shop).seat_packs()).is_equal(ShopData.PLAYERS_PER_TABLE)
	here.restock(99)
	assert_int(here.seat_packs()).is_equal(ShopData.PLAYERS_PER_TABLE)


## La carta rara di un tavolo (§3.7) prende un posto in tasca, si salva, e dallo Scivolo va nel vassoio.
func test_a_table_card_goes_from_the_pocket_to_the_tray() -> void:
	var run := Run.new()
	var shop := run.add_shop(ShopData.for_level(4))
	var here := run.shop_at(shop)
	var mornings := 0
	for morning in 400:
		here.restock(morning)
		mornings += 1 if here.has_table_card(0) else 0
	assert_int(mornings).is_between(60, 140)
	var morning := 0
	while here.rare_seat(0) < 0 or here.rare_seat(1) >= 0:
		morning += 1
		here.restock(morning)
	var card := here.monster_of(here.rare_seat(0))
	assert_int(card.rarity()).is_between(CardSetData.Rarity.RARE, CardSetData.Rarity.SECRET)
	var room := run.room()
	assert_bool(run.steal_table_card(shop, 1)).is_false()
	assert_bool(run.steal_table_card(shop, 0)).is_true()
	assert_bool(run.steal_table_card(shop, 0)).is_false()
	assert_int(run.room()).is_equal(room - 1)

	var saved := run.to_dict()
	var again := Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_bool(again.shop_at(shop).has_table_card(0)).is_false()
	assert_bool(again.pocket_cards[0].same_as(card)).is_true()
	assert_bool(again.can_empty_pockets()).is_true()
	assert_int(again.empty_pockets()).is_equal(1)
	assert_array(again.pocket_cards).is_empty()
	assert_bool(again.tray.back().same_as(card)).is_true()
	# Un salvataggio di prima: niente carte rubate, e al livello 4 nessun posto ai tavoli.
	saved.erase("pocket_cards")
	saved.shops[shop].erase("table_cards")
	saved.shops[shop]["seats"] = ""
	again = Run.from_dict(JSON.parse_string(JSON.stringify(saved)))
	assert_int(again.shop_at(shop).seat_packs()).is_equal(8)
	assert_array(again.pocket_cards).is_empty()
