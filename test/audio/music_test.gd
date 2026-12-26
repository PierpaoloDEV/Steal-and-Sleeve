extends GdUnitTestSuite
## La musica dei luoghi (SPEC §10.3): un brano per ogni posto, il passaggio con una dissolvenza e la
## radio che esce dal negozio e si perde in strada.

const CITY := "res://scenes/city/city.tscn"

var _city: City
var _run: Run


func after_test() -> void:
	Game.run = null
	Audio.music.listen({})


func _load(evening := false) -> void:
	_run = Run.new_game(150)
	if evening:
		_run.close_shops()
		_run.arrive_home()
		_run.report = null
	Game.start(_run)
	_city = scene_runner(CITY).scene() as City
	await _wait(0.2)


func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout


func _player() -> Player:
	return get_tree().get_first_node_in_group(Player.GROUP) as Player


func test_every_place_has_its_track() -> void:
	var list := load(MusicList.PATH) as MusicList
	var seen := {}
	for place in MusicList.places():
		var track: AudioStream = list.tracks.get(place)
		assert_object(track).override_failure_message("manca il brano di " + place).is_not_null()
		assert_bool(SoundSpec.loops(track)).is_true()
		assert_bool(seen.has(track)).override_failure_message("brano ripetuto: " + place).is_false()
		seen[track] = true
		var spec := SoundBook.spec(StringName("music_" + place))
		assert_int(spec.kind).is_equal(SoundSpec.Kind.MUSIC)
		assert_object(spec.stream()).is_same(track)
	assert_int(list.tracks.size()).is_equal(MusicList.places().size())


func test_every_track_is_in_the_licence_register() -> void:
	var register := FileAccess.get_file_as_string("res://docs/licenze.md")
	for file in ResourceLoader.list_directory("res://assets/audio/music/"):
		assert_str(register).override_failure_message("manca " + file).contains("`" + file + "`")


func test_what_plays_where() -> void:
	const P = PlaceMusic.Place
	for theme in CityTheme.IDS:
		var street := StringName("music_street_" + theme)
		assert_dict(PlaceMusic.sounds_for(theme, P.STREET, false)).is_equal({street: 0.0})
		assert_dict(PlaceMusic.sounds_for(theme, P.YOUR_SHOP, false)).is_equal({street: PlaceMusic.INDOORS_DB})
	assert_dict(PlaceMusic.sounds_for("sea", P.STREET, true)).is_empty()
	assert_dict(PlaceMusic.sounds_for("sea", P.SHOP, false)).is_empty()
	assert_dict(PlaceMusic.sounds_for("sea", P.VILLA, true)).is_equal({&"music_villa": 0.0})
	assert_dict(PlaceMusic.sounds_for("sea", P.YOUR_SHOP, true)).is_equal({&"music_backroom": 0.0})
	assert_dict(PlaceMusic.sounds_for("sea", P.YOUR_SHOP, true, true)).is_equal({&"music_backroom": PlaceMusic.BENCH_DB})


func test_from_the_street_to_a_shop_without_a_cut() -> void:
	await _load()
	_player().global_position = City.lot_front(1) + Vector3(0, 0, -4)
	await _wait(PlaceMusic.FADE_SECONDS + 0.4)
	assert_float(Audio.music.gain(&"music_street_province")).is_equal_approx(1.0, 0.01)
	var shop := _city.shops[0]
	_player().global_position = shop.global_position + Vector3(0, 0.1, 0)
	var last := 1.0
	var middle := false
	var end := Time.get_ticks_msec() + int((PlaceMusic.FADE_SECONDS + 0.4) * 1000)
	while Time.get_ticks_msec() < end:
		await get_tree().process_frame
		var now := Audio.music.gain(&"music_street_province")
		assert_float(last - now).is_less_equal(get_process_delta_time() / PlaceMusic.FADE_SECONDS + 0.1)
		middle = middle or (now > 0.2 and now < 0.8 and shop.radio.player.playing)
		last = now
	assert_bool(middle).is_true()
	assert_float(last).is_equal(0.0)
	assert_float(shop.radio.player.volume_db).is_equal_approx(SoundBook.spec(&"music_radio_1").db, 0.1)


func test_the_radio_leaves_the_shop_and_fades_down_the_street() -> void:
	await _load()
	var radio := _city.shops[0].radio
	var front := City.lot_front(1)
	var inward := City.lot_inward(1)
	_player().global_position = front - inward * 2.0
	await _wait(ShopRadio.FADE_SECONDS + 0.4)
	assert_bool(radio.player.playing).is_true()
	assert_float(radio.player.volume_db).is_equal_approx(SoundBook.spec(&"music_radio_1").db + ShopRadio.WALLS_DB, 0.1)
	assert_float(radio.player.attenuation_filter_cutoff_hz).is_equal_approx(ShopRadio.WALLS_HZ, 1.0)
	# Lontano non si sente più, e non gira a vuoto.
	_player().global_position = front - inward * 2.0 + Vector3(radio.player.max_distance + 10.0, 0, 0)
	await _wait(0.3)
	assert_bool(Audio.is_on(radio.player)).is_false()
	# A negozi chiusi tace anche da vicino.
	_player().global_position = front - inward * 2.0
	_run.close_shops()
	await _wait(ShopRadio.FADE_SECONDS + 0.4)
	assert_bool(Audio.is_on(radio.player)).is_false()


func test_the_backroom_lowers_at_the_bench() -> void:
	await _load(true)
	_player().global_position = _city.your_shop.home_spot()
	await _wait(PlaceMusic.FADE_SECONDS + 0.4)
	assert_float(Audio.music.gain(&"music_backroom")).is_equal_approx(1.0, 0.01)
	_run.deposit.append(Pack.new(CardSets.base_set(), 1))
	_city.your_shop.workbench.sit(_player())
	assert_bool(_city.your_shop.workbench.is_seated()).is_true()
	await _wait(PlaceMusic.FADE_SECONDS + 0.4)
	assert_float(Audio.music.gain(&"music_backroom")).is_equal_approx(db_to_linear(PlaceMusic.BENCH_DB), 0.01)


func test_a_track_resumes_where_it_was() -> void:
	var fader: PlaceMusic = auto_free(PlaceMusic.new())
	fader.fade_seconds = 0.1
	add_child(fader)
	fader.listen({&"music_villa": 0.0})
	await _wait(1.0)
	fader.listen({})
	await _wait(0.4)
	assert_float(fader._left_at[&"music_villa"]).is_greater(0.3)
	fader.listen({&"music_villa": 0.0})
	await _wait(0.2)
	assert_float(fader._players[&"music_villa"].get_playback_position()).is_greater(0.3)


func test_the_menu_has_its_music() -> void:
	var menu: MainMenu = auto_free(load("res://scenes/ui/main_menu.tscn").instantiate())
	add_child(menu)
	await _wait(0.5)
	assert_float(Audio.music.gain(PlaceMusic.MENU)).is_greater(0.0)
	remove_child(menu)
	await _wait(PlaceMusic.FADE_SECONDS)
	assert_float(Audio.music.gain(PlaceMusic.MENU)).is_equal(0.0)
