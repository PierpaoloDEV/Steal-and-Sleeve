extends GdUnitTestSuite
## Il casinò nascosto nel Run (SPEC §3.11): dove sta il biglietto, quando si entra, e la parola d'ordine nel
## salvataggio e nelle città dopo.


## Una sera con la Via delle fumetterie aperta, tutti i negozi al livello 2 e i passaggi aperti.
func _evening(p_seed := 7) -> Run:
	var run := Run.new()
	run.game_seed = p_seed
	for i in Run.SECRET_ROOM_BANDS[-1].y + 1:
		run.add_shop(ShopData.for_level(2))
	for shop in run.secret_shops():
		run.open_secret(shop)
	run.cross_street_days[Run.CrossStreets.COMICS] = 1
	run.phase = Run.Phase.EVENING
	return run


func _reload(saved: Dictionary) -> Run:
	return Run.from_dict(JSON.parse_string(JSON.stringify(saved)))


func test_the_note_is_in_one_of_the_first_three_rooms() -> void:
	var seen := {}
	for p_seed in 60:
		var run := Run.new()
		run.game_seed = p_seed
		var room := run.secret_shops().find(run.password_shop())
		assert_int(room).is_between(0, Run.PASSWORD_ROOMS - 1)
		assert_int(run.password_shop()).is_equal(run.password_shop()).is_less(8)
		seen[room] = true
	assert_int(seen.size()).is_equal(Run.PASSWORD_ROOMS)


func test_only_that_note_teaches_the_password_and_only_once() -> void:
	var run := _evening()
	for shop in run.shops.size():
		if shop != run.password_shop():
			assert_bool(run.read_password(shop)).is_false()
	run.shops[run.password_shop()].secret_open = false
	assert_bool(run.read_password(run.password_shop())).is_false()
	run.shops[run.password_shop()].secret_open = true
	assert_bool(run.casino_password).is_false()
	assert_bool(run.read_password(run.password_shop())).is_true()
	assert_bool(run.casino_password).is_true()
	assert_bool(run.can_read_password(run.password_shop())).is_false()


func test_you_need_the_password_the_evening_and_the_street() -> void:
	var run := _evening()
	assert_bool(run.is_casino_open()).is_true()
	assert_bool(run.can_enter_casino()).is_false()
	run.casino_password = true
	assert_bool(run.can_enter_casino()).is_true()
	run.phase = Run.Phase.DAY
	assert_bool(run.can_enter_casino()).is_false()
	run.phase = Run.Phase.EVENING
	run.cross_street_days[Run.CrossStreets.COMICS] = 0
	assert_bool(run.can_enter_casino()).is_false()


func test_the_password_comes_along_to_the_next_city() -> void:
	for known: bool in [true, false]:
		var run := _evening()
		run.casino_password = known
		var deed := Deed.new()
		deed.city = run.city
		run.deeds.append(deed)
		var next := run.next_city(CityChange.new(run))
		assert_object(next).is_not_null()
		assert_bool(next.casino_password).is_equal(known)


func test_the_password_is_saved_and_old_saves_still_load() -> void:
	var run := _evening()
	run.casino_password = true
	assert_bool(_reload(run.to_dict()).casino_password).is_true()
	var old := run.to_dict()
	old.erase("casino_password")
	assert_bool(_reload(old).casino_password).is_false()
	var broken := run.to_dict()
	broken["casino_password"] = "sì"
	assert_object(_reload(broken)).is_null()
