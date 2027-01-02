extends GdUnitTestSuite
## Il Run va e torna dal JSON del salvataggio (SPEC §12.5): tutto uguale, seed come testo,
## generatore casuale allo stesso punto; i dati rovinati non danno un Run.


## Un Run a metà serata con un po' di tutto: tasche, Deposito, richiami, negozio cacciato.
func _busy_run() -> Run:
	var run := Run.new_game(0x7FFF_FFFF_FFFF_FFF1)
	run.money = 12_345
	for spot in 3:
		run.steal_pack(0, spot)
	run.empty_pockets()
	assert_bool(run.grab_pack(1, 4)).is_true()
	assert_bool(run.pay_held(1)).is_true()
	run.steal_pack(1, 7)
	for i in RunShop.MAX_STRIKES:
		run.catch_red_handed(0)
	run.catch_red_handed(1)
	for i in 5:
		run.rng.randi()
	run.close_shops()
	run.arrive_home()
	run.remember_player(Vector3(1.5, 0.25, -3.75), 2.0)
	return run


func _through_json(run: Run) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(run.to_dict())))


func test_a_run_comes_back_the_same() -> void:
	var run := _busy_run()
	var back := _through_json(run)
	assert_object(back).is_not_null()
	assert_dict(back.to_dict()).is_equal(run.to_dict())
	assert_int(back.phase).is_equal(Run.Phase.EVENING)
	assert_int(back.money).is_equal(run.money)
	assert_int(back.deposit.size()).is_equal(3)
	assert_int(back.pockets.size()).is_equal(2)
	assert_bool(back.pockets[0].paid).is_true()
	assert_bool(back.pockets[1].paid).is_false()
	assert_int(back.shops[0].stock()).is_equal(run.shops[0].stock())
	assert_bool(back.shops[0].has_pack(0)).is_false()
	assert_bool(back.is_banned(0)).is_true()
	assert_int(back.shops[1].strikes).is_equal(1)
	assert_bool(back.has_player_spot).is_true()
	assert_vector(back.player_position).is_equal(Vector3(1.5, 0.25, -3.75))
	assert_float(back.player_yaw).is_equal(2.0)


func test_a_pack_in_hand_comes_back_in_hand() -> void:
	var run := Run.new_game(7)
	run.grab_pack(1, 2)
	var back := _through_json(run)
	assert_object(back.held).is_not_null()
	assert_int(back.held_shop).is_equal(1)
	assert_int(back.held_spot).is_equal(2)
	assert_bool(back.shops[1].has_pack(2)).is_false()


func test_seeds_are_written_as_text() -> void:
	var data := _busy_run().to_dict()
	assert_str(data.seed).is_equal(str(0x7FFF_FFFF_FFFF_FFF1))
	assert_bool(data.rng_state is String).is_true()
	assert_int(_through_json(_busy_run()).game_seed).is_equal(0x7FFF_FFFF_FFFF_FFF1)


func test_reloading_does_not_change_the_luck() -> void:
	var run := _busy_run()
	var back := _through_json(run)
	for i in 20:
		assert_int(back.rng.randi()).is_equal(run.rng.randi())


func test_a_new_game_has_its_own_seed() -> void:
	assert_int(Run.new_game().game_seed).is_not_equal(Run.new_game().game_seed)
	assert_int(Run.new_game(42).rng.randi()).is_equal(Run.new_game(42).rng.randi())


func test_without_a_player_spot_none_comes_back() -> void:
	var back := _through_json(Run.new_game(3))
	assert_bool(back.has_player_spot).is_false()


func test_damaged_data_gives_no_run() -> void:
	var good := Run.new_game(5).to_dict()
	assert_object(Run.from_dict(null)).is_null()
	assert_object(Run.from_dict("run")).is_null()
	# Vassoio, mazzetto, Album e Mani da prestigiatore possono mancare: i salvataggi di prima
	# del banco da lavoro non li hanno (run_bench_test). Lo stesso per il veicolo
	# (run_vehicle_test), per i set completati nell'album (run_album_test) e per retrobottega e
	# potenziamenti (run_upgrades_test), e per carrello, consumabili e Travestimento
	# (run_perks_test), per il primo giorno (run_first_day_test) e per le regole degli
	# smistatori smontati (programmable_sorter_test), per box e chiave (run_boxes_test) e per
	# gli espositori del tuo negozio (your_shop_test) e per l'asta illegale (illegal_auction_test)
	# e per la Banda (gang_test), per il sacco dell'Aspiratore (run_vacuum_test) , per Corriere
	# e droni (couriers_test), per le traverse (cross_streets_test) e per statistiche e Rogiti (villa_test)
	# e per la Notorietà (city_change_test) e per le Polaroid (polaroids_test)
	# e per i traguardi (achievements_test) e per la parola d'ordine del casinò (casino_test).
	var optional := ["tray", "bundle", "album", "sleight_level", "fleet",
			"vehicle_income_since_report", "sets_completed_since_report", "backroom_level",
			"upgrades", "news_level", "held_items", "cart_paid", "supplies", "disguise_used_today",
			"first_day", "pocket_cards", "parts", "layout", "sorter_memory",
			"boxes", "key_shop", "deposit_boxes", "boxes_home_today", "your_shop",
			"last_auction_day", "grenades_used_today", "gang", "bag_boxes", "couriers",
			"cross_street_days", "stats", "prestige", "polaroids", "achievements",
			"casino_password", "roulette", "blackjack"]
	for key in good.keys():
		if good[key] == null or key in optional:
			continue
		var missing := good.duplicate(true)
		missing.erase(key)
		assert_object(Run.from_dict(missing)).override_failure_message("senza " + key).is_null()
	var wrong := {
		"money": "tanti",
		"day": 0,
		"tick_count": 1.5,
		"phase": "NOTTE",
		"seed": "12abc",
		"shops": [{"data": "res://non/esiste.tres", "strikes": 0, "banned": false, "on_shelf": ""}],
		"pockets": [{"paid": 1}],
		"player": {"position": [1, 2], "yaw": 0},
	}
	for key in wrong:
		var broken := good.duplicate(true)
		broken[key] = wrong[key]
		assert_object(Run.from_dict(broken)).override_failure_message(key).is_null()


func test_a_damaged_shelf_gives_no_run() -> void:
	var good := Run.new_game(5).to_dict()
	for shelf in ["10", "1".repeat(39) + "x"]:
		var broken := good.duplicate(true)
		broken.shops[0].on_shelf = shelf
		assert_object(Run.from_dict(broken)).override_failure_message(shelf).is_null()
	var strikes := good.duplicate(true)
	strikes.shops[0].strikes = 4
	assert_object(Run.from_dict(strikes)).is_null()


func test_the_city_comes_back_and_old_files_are_in_the_first() -> void:
	var run := Run.new_game(7)
	run.city = 2
	assert_int(_through_json(run).city).is_equal(2)
	# Un file della versione 1, di prima della città: era la prima.
	var old := run.to_dict()
	old.erase("city")
	var back := SaveFiles.parse(JSON.stringify({"version": 1, "saved_at": 0, "run": old}))
	assert_object(back).is_not_null()
	assert_int(back.city).is_equal(1)


func test_the_evening_receipt_and_records_come_back() -> void:
	# La sera si salva (§12.5): lo scontrino ancora da strappare ricompare uguale.
	var run := _busy_run()
	run.best_packs_home = 1
	run.best_day_total = 50
	var back := _through_json(run)
	assert_object(back.report).is_not_null()
	assert_array(back.report.lines()).is_equal(run.report.lines())
	assert_array(back.ejected_today).is_equal(run.ejected_today)
	assert_int(back.spent_at_counter_today).is_equal(run.spent_at_counter_today)
	assert_int(back.best_packs_home).is_equal(1)
	assert_int(back.best_day_total).is_equal(50)
	assert_str(back.shops[1].shop_name).is_equal(RunShop.name_for(1))
	run.close_report()
	assert_object(_through_json(run).report).is_null()


func test_a_version_3_save_starts_without_records() -> void:
	var old := Run.new_game(9).to_dict()
	for key in ["spent_at_counter_today", "ejected_today", "best_packs_home", "best_day_total", "report"]:
		old.erase(key)
	var back := SaveFiles.parse(JSON.stringify({"version": 3, "saved_at": 0, "run": old}))
	assert_object(back).is_not_null()
	assert_int(back.best_day_total).is_equal(0)
	assert_object(back.report).is_null()
