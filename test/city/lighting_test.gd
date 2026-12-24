extends GdUnitTestSuite
## La luce della città (guida di stile §6): i quattro preset di `res://assets/environments/`,
## scelti dall'ora e dal posto, e il passaggio giorno→sera senza scatti.

const CITY := "res://scenes/city/city.tscn"
const PRESETS: Array[String] = [
	"res://assets/environments/street_day.tres",
	"res://assets/environments/street_evening.tres",
	"res://assets/environments/shop_interior.tres",
	"res://assets/environments/your_shop.tres",
]

var _runner: GdUnitSceneRunner
var _city: City
var _player: Player
var _run: Run


func _load() -> void:
	_run = Run.new_game()
	Game.start(_run)
	_runner = scene_runner(CITY)
	_city = _runner.scene() as City
	_player = _runner.find_child("Player") as Player
	await _frames(3)


func after_test() -> void:
	Game.run = null


func _frames(count: int) -> void:
	for i in count:
		await get_tree().physics_frame
		await get_tree().process_frame


func _put_player(at: Vector3) -> void:
	_player.global_position = at
	_player.velocity = Vector3.ZERO
	await _frames(3)


## Aspetta che la luce arrivi al preset (al massimo qualche secondo).
func _settle() -> void:
	for i in 600:
		if _city.lighting._settled:
			return
		await get_tree().process_frame


func _sun() -> DirectionalLight3D:
	return _city.get_node("Sun") as DirectionalLight3D


func test_four_presets_with_agx_and_the_effects_of_the_style_guide() -> void:
	for path in PRESETS:
		var preset := load(path) as LightPreset
		assert_object(preset).override_failure_message(path).is_not_null()
		var env := preset.environment
		assert_int(env.tonemap_mode).override_failure_message(path) \
				.is_equal(Environment.TONE_MAPPER_AGX)
		assert_bool(env.ssao_enabled and env.ssil_enabled and env.glow_enabled) \
				.override_failure_message(path).is_true()
		assert_bool(preset.lamps.is_empty()).override_failure_message(path).is_false()


func test_the_city_starts_with_the_day_street_preset() -> void:
	await _load()
	var world := _city.get_node("Environment") as WorldEnvironment
	assert_object(world.environment).is_same(_city.lighting.environment)
	# Il giocatore parte nel suo negozio: l'ambiente è quello del tuo negozio, il sole del giorno.
	var day := CityLighting.STREET_DAY
	assert_float(_sun().light_energy).is_equal_approx(day.sun_energy, 0.01)
	assert_float(world.environment.ambient_light_energy) \
			.is_equal_approx(CityLighting.YOUR_SHOP.environment.ambient_light_energy, 0.01)
	for lamp: Light3D in get_tree().get_nodes_in_group(&"street_lamps"):
		assert_float(lamp.light_energy).is_equal(0.0)


func test_walking_out_and_into_a_shop_changes_the_environment() -> void:
	await _load()
	var env := _city.lighting.environment
	await _put_player(City.YOUR_DOOR + Vector3(3, 0, -3))
	await _settle()
	assert_float(env.ambient_light_energy) \
			.is_equal_approx(CityLighting.STREET_DAY.environment.ambient_light_energy, 0.01)
	await _put_player(_city.shops[0].door_inside())
	await _settle()
	var shop := CityLighting.SHOP_INTERIOR
	assert_float(env.ambient_light_energy) \
			.is_equal_approx(shop.environment.ambient_light_energy, 0.01)
	assert_float(env.ambient_light_sky_contribution).is_equal_approx(0.0, 0.01)
	# Il cielo resta quello dell'ora: dalla porta si vede il giorno.
	assert_float(_sun().light_energy).is_equal_approx(CityLighting.STREET_DAY.sun_energy, 0.01)
	var lamp := get_tree().get_nodes_in_group(&"shop_lamps")[0] as Light3D
	assert_float(lamp.light_energy).is_equal_approx(shop.lamps[0].energy, 0.01)


func test_day_turns_into_evening_without_jumps() -> void:
	await _load()
	var day := CityLighting.STREET_DAY
	var evening := CityLighting.STREET_EVENING
	_run.close_shops()
	_run.arrive_home()
	# Un fotogramma dopo la sera il sole è appena sceso: nessuno scatto.
	await get_tree().process_frame
	await get_tree().process_frame
	var energies: Array[float] = [_sun().light_energy]
	assert_float(energies[0]).is_greater(day.sun_energy - 0.5)
	for i in 30:
		await get_tree().process_frame
		energies.append(_sun().light_energy)
	for i in range(1, energies.size()):
		assert_float(energies[i]).is_less_equal(energies[i - 1])
		assert_float(energies[i - 1] - energies[i]).is_less(0.5)
	await _settle()
	assert_float(_sun().light_energy).is_equal_approx(evening.sun_energy, 0.01)
	for lamp: Light3D in get_tree().get_nodes_in_group(&"street_lamps"):
		assert_float(lamp.light_energy).is_equal_approx(evening.lamps[0].energy, 0.01)
	var sky := _city.lighting.environment.sky.sky_material as ProceduralSkyMaterial
	var evening_sky := evening.environment.sky.sky_material as ProceduralSkyMaterial
	assert_bool(sky.sky_top_color.is_equal_approx(evening_sky.sky_top_color)).is_true()
	# Il giorno dopo torna il sole.
	_run.open_shop()
	await _frames(2)
	await _settle()
	assert_float(_sun().light_energy).is_equal_approx(day.sun_energy, 0.01)


## In qualità Bassa niente occlusione, luce rimbalzata e bagliore; rialzandola tornano subito.
func test_low_quality_turns_the_effects_off() -> void:
	await _load()
	var environment := _city.lighting.environment
	var before: Variant = Settings.values.get_value("quality")
	assert_bool(environment.ssao_enabled and environment.ssil_enabled and environment.glow_enabled).is_true()
	Settings.values.set_value("quality", 0)
	Settings.changed.emit("quality")
	assert_bool(environment.ssao_enabled or environment.ssil_enabled or environment.glow_enabled).is_false()
	Settings.values.set_value("quality", before)
	Settings.changed.emit("quality")
	assert_bool(environment.ssao_enabled and environment.ssil_enabled and environment.glow_enabled).is_true()
