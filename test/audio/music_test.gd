extends GdUnitTestSuite
## La musica dei luoghi (SPEC §10.3): un brano per ogni posto, il passaggio con una dissolvenza e la
## radio che si sente solo dentro il negozio.

const CITY := "res://scenes/city/city.tscn"
const CityWalk := preload("res://tools/city_walk/city_walk.gd")

var _city: City
var _run: Run


func after_test() -> void:
	Engine.time_scale = 1.0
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


## Una musica per volta (#181): in strada non arrivano le radio, dentro un negozio non arriva quella dei vicini.
func test_only_one_music_plays_at_a_time() -> void:
	await _load_whole_city()
	var spots: Dictionary[Vector3, StringName] = {
		City.lot_front(1) - City.lot_inward(1) * 1.5: &"music_street_province",
		Vector3(88, 0, 0): &"music_street_province",
		# La piazza della Fiera passa a est del cancello della villa, ma non è la villa.
		_city.fair.global_transform * Vector3(-22, 0, 20): &"music_street_province",
		_city.fair.global_position: &"music_radio_fair",
		Vector3(150, 8, 0): &"music_villa",
	}
	for i: int in [0, 5, 17, 19]:
		spots[_city.shops[i].global_position] = StringName("music_radio_%d" % _city.shops[i].data.level)
	for spot in spots:
		var until := Time.get_ticks_msec() + int((PlaceMusic.FADE_SECONDS + 0.5) * 1000.0 / Engine.time_scale)
		while Time.get_ticks_msec() < until:
			_player().global_position = spot + Vector3(0, 0.1, 0)
			await get_tree().process_frame
		assert_array(_heard()).override_failure_message("a %s: %s" % [spot, _heard()]).is_equal([spots[spot]])


## La prima città tutta aperta, di domenica con la Fiera e la villa comprata, col tempo accelerato.
func _load_whole_city() -> void:
	_run = CityWalk._open_city()
	Game.start(_run)
	_city = scene_runner(CITY).scene() as City
	_run.open_shop()
	Engine.time_scale = 5.0
	await _wait(1.0)


## I brani che si sentono adesso, della strada e delle radio.
func _heard() -> Array[StringName]:
	var out: Array[StringName] = []
	for id: StringName in Audio.music._gains:
		out.append(id)
	for shop in _city.all_shops():
		if Audio.is_on(shop.radio.player):
			out.append(&"music_radio_fair" if shop == _city.fair else StringName("music_radio_%d" % shop.data.level))
	return out


## La radio va finché sei dentro, anche dopo la chiusura; appena esci si spegne piano.
func test_the_radio_plays_only_while_you_are_inside() -> void:
	await _load()
	var shop := _city.shops[0]
	_player().global_position = shop.global_position + Vector3(0, 0.1, 0)
	await _wait(ShopRadio.FADE_SECONDS + 0.4)
	assert_bool(shop.radio.player.playing).is_true()
	_run.close_shops()
	await _wait(ShopRadio.FADE_SECONDS + 0.4)
	assert_bool(shop.radio.player.playing).is_true()
	_player().global_position = City.lot_front(1) - City.lot_inward(1) * 2.0
	await _wait(ShopRadio.FADE_SECONDS / 2.0)
	assert_bool(shop.radio.player.playing).is_true()
	await _wait(ShopRadio.FADE_SECONDS / 2.0 + 0.4)
	assert_bool(Audio.is_on(shop.radio.player)).is_false()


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
