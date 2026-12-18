extends GdUnitTestSuite
## Il Run è un oggetto di dati che avanza a tick, senza scene.


func test_run_is_plain_data() -> void:
	var run: Object = Run.new()
	assert_bool(run is RefCounted).is_true()
	assert_bool(run is Node).is_false()


func test_run_advances_one_tick_at_a_time() -> void:
	var run := Run.new()
	for i in 25:
		run.advance_tick()
	assert_int(run.tick_count).is_equal(25)
