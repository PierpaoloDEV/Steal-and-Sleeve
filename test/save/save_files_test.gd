extends GdUnitTestSuite
## I file delle partite (SPEC §12.5): versione, scrittura sicura, copie delle ultime 3 mattine
## usate solo se il file è rovinato, e il salvataggio automatico di `SaveSystem`: la mattina
## girando il cartello, la sera ogni minuto, di giorno mai.

const DIR := "user://test_saves/"

var _files: SaveFiles
var _old_files: SaveFiles


func before_test() -> void:
	_files = SaveFiles.new(DIR)
	for slot in range(1, SaveFiles.SLOT_COUNT + 1):
		_files.erase(slot)
	_old_files = SaveSystem.files
	SaveSystem.files = _files


func after_test() -> void:
	for slot in range(1, SaveFiles.SLOT_COUNT + 1):
		_files.erase(slot)
	SaveSystem.files = _old_files
	SaveSystem.slot = 0
	Game.run = null
	Game.paused = false


func _end_day(run: Run) -> void:
	# L'orologio fermo del primo giorno (§2.2) lo prova run_first_day_test: qui corre.
	if run.first_day != null:
		run.first_day.release_clock()
	for i in run.ticks_left:
		run.advance_tick()
	run.arrive_home()


func test_a_saved_run_comes_back() -> void:
	var run := Run.new_game(11)
	run.money = 500
	assert_bool(_files.write(2, run)).is_true()
	var found := _files.read(2)
	assert_bool(found.recovered).is_false()
	assert_dict(found.run.to_dict()).is_equal(run.to_dict())
	assert_bool(_files.exists(2)).is_true()
	assert_bool(_files.exists(1)).is_false()
	assert_dict(_files.read(1)).is_empty()


func test_the_three_games_are_separate() -> void:
	for slot in range(1, 4):
		var run := Run.new_game(slot)
		run.money = slot * 100
		_files.write(slot, run)
	for slot in range(1, 4):
		assert_int(_files.read(slot).run.money).is_equal(slot * 100)
	_files.erase(2)
	assert_bool(_files.exists(2)).is_false()
	assert_bool(_files.exists(3)).is_true()


func test_the_file_has_a_version_and_no_temp_file_is_left() -> void:
	_files.write(1, Run.new_game(1))
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(_files.path(1)))
	assert_int(int(doc.version)).is_equal(SaveFiles.VERSION)
	assert_bool(FileAccess.file_exists(_files.path(1) + ".tmp")).is_false()
	# Si può riscrivere sopra un file che c'è già.
	var run := Run.new_game(1)
	run.money = 900
	assert_bool(_files.write(1, run)).is_true()
	assert_int(_files.read(1).run.money).is_equal(900)


func test_a_file_from_a_newer_game_is_not_read() -> void:
	var doc := {"version": SaveFiles.VERSION + 1, "run": Run.new_game(1).to_dict()}
	assert_object(SaveFiles.parse(JSON.stringify(doc))).is_null()
	assert_object(SaveFiles.parse("{ non è json")).is_null()
	assert_object(SaveFiles.parse("")).is_null()


func test_the_last_three_mornings_are_kept() -> void:
	var run := Run.new_game(3)
	for day in range(1, 6):
		_files.write(1, run, true)
		_end_day(run)
		run.open_shop()
	for copy in range(1, 4):
		var text := FileAccess.get_file_as_string(_files.morning_path(1, copy))
		assert_int(SaveFiles.parse(text).day).is_equal(6 - copy)
	assert_bool(FileAccess.file_exists(_files.morning_path(1, 4))).is_false()


func test_a_damaged_file_resumes_from_the_last_good_morning() -> void:
	var run := Run.new_game(3)
	for day in range(1, 3):
		_files.write(1, run, true)
		_end_day(run)
		run.open_shop()
	# Sera del giorno 2, poi il file buono si rovina.
	_end_day(run)
	_files.write(1, run)
	var file := FileAccess.open(_files.path(1), FileAccess.WRITE)
	file.store_string("{\"version\": 1, \"run\": {\"day\": ")
	file.close()
	var found := _files.read(1)
	assert_bool(found.recovered).is_true()
	assert_int(found.run.day).is_equal(2)
	assert_int(found.run.phase).is_equal(Run.Phase.DAY)
	# Anche la copia più recente rovinata: si va a quella prima.
	file = FileAccess.open(_files.morning_path(1, 1), FileAccess.WRITE)
	file.store_string("rovinato")
	file.close()
	assert_int(_files.read(1).run.day).is_equal(1)


func test_leaving_during_the_day_restarts_it_from_the_morning() -> void:
	SaveSystem.new_game(1)
	var run := Game.run
	_end_day(run)
	assert_bool(SaveSystem.save_now()).is_true()
	assert_bool(run.open_shop()).is_true()
	EventBus.day_started.emit(run.day)
	# La giornata va avanti: furti, un richiamo, l'orologio che corre. Niente si salva.
	for spot in 3:
		run.steal_pack(0, spot)
	run.catch_red_handed(1)
	for i in 100:
		run.advance_tick()
	assert_bool(SaveSystem.save_now()).is_false()
	SaveSystem._notification(NOTIFICATION_WM_CLOSE_REQUEST)
	# Esci e rientri: la giornata ricomincia dal cartello.
	Game.run = null
	assert_dict(SaveSystem.load_game(1)).is_not_empty()
	var again := Game.run
	assert_int(again.day).is_equal(2)
	assert_int(again.phase).is_equal(Run.Phase.DAY)
	assert_int(again.ticks_left).is_equal(again.day_ticks)
	assert_int(again.pockets.size()).is_equal(0)
	assert_int(again.shops[0].stock()).is_equal(again.shops[0].data.packs)
	assert_int(again.shops[1].strikes).is_equal(0)


func test_leaving_in_the_evening_resumes_from_the_exact_point() -> void:
	SaveSystem.new_game(1)
	var run := Game.run
	for spot in 2:
		run.steal_pack(0, spot)
	_end_day(run)
	EventBus.evening_started.emit(0)
	run.remember_player(Vector3(2, 0, 9), 1.0)
	run.empty_pockets()
	SaveSystem._notification(NOTIFICATION_WM_CLOSE_REQUEST)
	Game.run = null
	SaveSystem.load_game(1)
	assert_int(Game.run.phase).is_equal(Run.Phase.EVENING)
	assert_int(Game.run.deposit.size()).is_equal(2)
	assert_vector(Game.run.player_position).is_equal(Vector3(2, 0, 9))


func test_in_the_evening_it_saves_every_minute() -> void:
	SaveSystem.new_game(1)
	var run := Game.run
	_end_day(run)
	EventBus.evening_started.emit(0)
	run.money = 777
	SaveSystem._process(SaveSystem.EVENING_INTERVAL - 1.0)
	assert_int(_files.read(1).run.money).is_equal(0)
	# In pausa il minuto non corre.
	Game.paused = true
	SaveSystem._process(5.0)
	Game.paused = false
	assert_int(_files.read(1).run.money).is_equal(0)
	SaveSystem._process(1.0)
	assert_int(_files.read(1).run.money).is_equal(777)
	assert_float(SaveSystem.seconds_since_save()).is_less(1.0)


func test_without_a_chosen_game_nothing_is_written() -> void:
	SaveSystem.slot = 0
	var run := Run.new_game(1)
	Game.start(run)
	_end_day(run)
	assert_bool(SaveSystem.save_now()).is_false()
	assert_bool(SaveSystem.save_morning()).is_false()
	for slot in range(1, 4):
		assert_bool(_files.exists(slot)).is_false()


func test_a_damaged_save_is_repaired_from_the_morning_copy() -> void:
	SaveSystem.new_game(3)
	var file := FileAccess.open(_files.path(3), FileAccess.WRITE)
	file.store_string("??")
	file.close()
	var found := SaveSystem.load_game(3)
	assert_bool(found.recovered).is_true()
	assert_int(Game.run.day).is_equal(1)
	assert_bool(_files.read(3).recovered).is_false()
