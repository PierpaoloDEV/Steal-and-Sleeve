extends GdUnitTestSuite
## Le regole dei file audio (`assets/audio/README.md`): cartella, formato, mono, loop e picco.

const DIR := "res://assets/audio"
const FORMATS := {"world": "wav", "voices": "wav", "flat": "wav", "music": "ogg"}
const MONO: Array[String] = ["world", "voices"]


## I file audio sotto `dir`, compresi quelli nelle sottocartelle.
func _files(dir: String) -> PackedStringArray:
	var out := PackedStringArray()
	for file in DirAccess.get_files_at(dir):
		if file.get_extension() in ["wav", "ogg", "mp3"]:
			out.append(dir.path_join(file))
	for sub in DirAccess.get_directories_at(dir):
		out.append_array(_files(dir.path_join(sub)))
	return out


## Il picco di un WAV a 16 bit, in dBFS, letto dal file originale; NAN se non è un WAV a 16 bit.
func _peak_db(path: String) -> float:
	var bytes := FileAccess.get_file_as_bytes(path)
	var at := 12
	var bits := 0
	while at + 8 <= bytes.size():
		var tag := bytes.slice(at, at + 4).get_string_from_ascii()
		var length := bytes.decode_u32(at + 4)
		if tag == "fmt ":
			bits = bytes.decode_u16(at + 22)
		elif tag == "data" and bits == 16:
			var peak := 0
			for i in range(at + 8, mini(at + 8 + length, bytes.size()) - 1, 2):
				peak = maxi(peak, absi(bytes.decode_s16(i)))
			return linear_to_db(peak / 32768.0)
		at += 8 + length + length % 2
	return NAN


func test_every_file_follows_the_rules() -> void:
	var files := _files(DIR)
	assert_array(files).is_not_empty()
	for path in files:
		var folder := path.trim_prefix(DIR + "/").get_slice("/", 0)
		assert_str(path.get_extension()).override_failure_message("%s: cartella o formato sbagliato" % path) \
				.is_equal(FORMATS.get(folder, "nessuno"))
		var stream: AudioStream = load(path)
		var loops := folder == "music" or path.get_basename().ends_with("_loop")
		assert_bool(SoundSpec.loops(stream)).override_failure_message("%s: loop" % path).is_equal(loops)
		if folder in MONO:
			assert_bool((stream as AudioStreamWAV).stereo).override_failure_message("%s: non è mono" % path).is_false()
		if path.get_extension() == "wav":
			assert_float(_peak_db(path)).override_failure_message("%s: picco %.1f dBFS" % [path, _peak_db(path)]) \
					.is_between(-12.0, -0.5)
