extends GdUnitTestSuite
## Tutti i comandi del giocatore stanno nell'Input Map con i tasti di §10.1,
## e nessuno script del gioco legge un tasto direttamente.

const DEFAULTS := {
	"move_forward": [KEY_W], "move_back": [KEY_S], "move_left": [KEY_A], "move_right": [KEY_D],
	"sprint": [KEY_SHIFT], "jump": [KEY_SPACE], "crouch": [KEY_C, KEY_CTRL], "interact": [KEY_E],
	"grab": [KEY_F], "pause": [KEY_ESCAPE], "tablet": [KEY_TAB], "glasses": [KEY_V], "coin": [KEY_T],
	"rotate": [KEY_R], "put_away": [KEY_Q],
	"note": [KEY_J], "grenade": [KEY_G], "burst": [KEY_SPACE], "auto_open": [KEY_R],
}


func test_actions_have_default_keys() -> void:
	for action: String in DEFAULTS:
		assert_bool(InputMap.has_action(action)).override_failure_message(action).is_true()
		var keys := []
		for event in InputMap.action_get_events(action):
			keys.append((event as InputEventKey).physical_keycode)
		assert_array(keys).override_failure_message(action).contains_exactly_in_any_order(DEFAULTS[action])


func test_the_vacuum_is_on_the_right_mouse_button() -> void:
	var events := InputMap.action_get_events("vacuum")
	assert_int(events.size()).is_equal(1)
	assert_int((events[0] as InputEventMouseButton).button_index).is_equal(MOUSE_BUTTON_RIGHT)


func test_prompt_shows_current_key() -> void:
	assert_str(InputKeys.label_for("interact")).is_equal("E")
	assert_str(InputKeys.label_for("no_such_action")).is_equal("?")


func test_no_script_reads_keys_directly() -> void:
	var offenders := []
	for path in _scripts("res://scripts"):
		var source := FileAccess.get_file_as_string(path)
		for forbidden in ["is_key_pressed", "is_physical_key_pressed", "is_key_label_pressed"]:
			if forbidden in source:
				offenders.append("%s: %s" % [path, forbidden])
	assert_array(offenders).is_empty()


func _scripts(dir: String) -> Array:
	var found := []
	for file in DirAccess.get_files_at(dir):
		if file.ends_with(".gd"):
			found.append(dir.path_join(file))
	for sub in DirAccess.get_directories_at(dir):
		found.append_array(_scripts(dir.path_join(sub)))
	return found
