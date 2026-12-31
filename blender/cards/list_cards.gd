extends SceneTree
## Elenca le carte di un set, per scrivere le scene: numero, nome, titolo e rarità.
##     godot --headless --path . -s res://blender/cards/list_cards.gd -- VER


func _init() -> void:
	var code: String = OS.get_cmdline_user_args()[0]
	TranslationServer.set_locale("it")
	var card_set: CardSetData = load("res://data/card_sets/set_%s.tres" % code.to_lower())
	print(card_set.display_name())
	for i in 120:
		var info: Object = Card.new(card_set, i).info()
		var values: Array[String] = []
		for property in info.get_property_list():
			if property.usage & PROPERTY_USAGE_SCRIPT_VARIABLE:
				values.append(str(info.get(property.name)))
		print(i + 1, " | ", " | ".join(values))
	quit()
