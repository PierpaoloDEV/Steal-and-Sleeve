extends Control
## Galleria delle Polaroid (SPEC §2.3): tutte le pose, coi negozi di più livelli e gli obiettivi di
## ogni città, su un foglio solo. Si lancia con la finestra (non headless):
##   godot --path . res://scenes/sandbox/polaroid_gallery.tscn -- [--only=siren,goal] [--shot=C:/tmp/foto.png]
## `--shot` salva il foglio quando sono tutte pronte e chiude.

const CELL := 320.0
const COLUMNS := 6

var _studio: PolaroidStudio
var _photos: Array[Polaroid] = []
var _rects: Array[TextureRect] = []
var _shot := ""


func _ready() -> void:
	var only := PackedStringArray()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			_shot = arg.trim_prefix("--shot=")
		if arg.begins_with("--only="):
			only = arg.trim_prefix("--only=").split(",")
	_studio = PolaroidStudio.new()
	add_child(_studio)
	_studio.setup(Run.new_game(83))
	for photo in samples():
		if only.is_empty() or PolaroidSet.pose_name(photo) in only:
			_photos.append(photo)
	for i in _photos.size():
		var rect := TextureRect.new()
		rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		rect.size = Vector2.ONE * (CELL - 6)
		@warning_ignore("integer_division")
		rect.position = Vector2(i % COLUMNS, i / COLUMNS) * CELL
		add_child(rect)
		_rects.append(rect)


## Una foto per ogni posa, e le varianti che cambiano la scena.
static func samples() -> Array[Polaroid]:
	var out: Array[Polaroid] = []
	var base := CardSets.base_set()
	for level in [1, 3, 6]:
		for moment: Polaroid.Moment in Polaroid.IN_SHOP:
			out.append(Polaroid.in_shop(moment, 0, level))
	var secret := Card.new(base, base.first_index(CardSetData.Rarity.SECRET))
	var legendary := Card.new(base, base.first_index(CardSetData.Rarity.LEGENDARY))
	for who: Polaroid.Who in Polaroid.Who.values():
		out.append(Polaroid.with_cards(Polaroid.Moment.SECRET, [secret], who))
	var five: Array[Card] = []
	for i in 4:
		five.append(Card.new(base, base.first_index(CardSetData.Rarity.ULTRA_RARE) + i))
	five.append(legendary)
	for who: Polaroid.Who in [Polaroid.Who.PLAYER, Polaroid.Who.UNPACKER, Polaroid.Who.ARM]:
		out.append(Polaroid.with_cards(Polaroid.Moment.GOLDEN, five, who))
	out.append(Polaroid.with_cards(Polaroid.Moment.AUCTION, [legendary]))
	out.append(Polaroid.with_cards(Polaroid.Moment.SET, [secret]))
	for id: String in [BackroomSim.LOADING_BAY_ID, BackroomSim.CARD_BOX_ID]:
		out.append(Polaroid.of_machine(id))
	for moment: Polaroid.Moment in [Polaroid.Moment.UNPACKER, Polaroid.Moment.RICH, Polaroid.Moment.BACKROOM]:
		out.append(Polaroid.new(moment))
	for city in range(1, 5):
		var goal := Polaroid.new(Polaroid.Moment.GOAL)
		goal.city = city
		out.append(goal)
	return out


func _process(_delta: float) -> void:
	var all_ready := true
	for i in _photos.size():
		_rects[i].texture = _studio.texture(_photos[i])
		all_ready = all_ready and _rects[i].texture != null
	if all_ready and not _shot.is_empty():
		_save()


func _save() -> void:
	@warning_ignore("integer_division")
	var rows := (_photos.size() + COLUMNS - 1) / COLUMNS
	var sheet := Image.create_empty(int(CELL) * mini(COLUMNS, _photos.size()), int(CELL) * rows, false, Image.FORMAT_RGBA8)
	for i in _photos.size():
		var image := _rects[i].texture.get_image()
		image.clear_mipmaps()
		image.resize(int(CELL) - 6, int(CELL) - 6, Image.INTERPOLATE_LANCZOS)
		sheet.blit_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), Vector2i(_rects[i].position))
	sheet.save_png(_shot)
	print("Salvato ", _shot)
	_shot = ""
	get_tree().quit()
