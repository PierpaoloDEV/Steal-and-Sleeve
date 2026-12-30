extends GdUnitTestSuite
## L'esportazione (export_presets.cfg): convertendo le risorse di testo in binario, Godot 4.8
## svuota gli elenchi dei dati (prezzi, livelli) e nell'exe tutto risulta "Al massimo".


func test_text_resources_are_exported_as_they_are() -> void:
	assert_bool(ProjectSettings.get_setting(
			"editor/export/convert_text_resources_to_binary", true)).is_false()
