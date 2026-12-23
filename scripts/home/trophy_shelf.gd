class_name TrophyShelf
extends Node3D
## La **Mensola dei trofei** (SPEC §2.1), nel locale davanti: per ogni obiettivo finale comprato il
## modellino, con la targhetta (città e giorno), e il Rogito incorniciato, che mirandolo si rilegge
## (`read_asked`). Ogni ripiano ne tiene tre; quando è pieno se ne aggiunge uno sopra.
## Legge i Rogiti del Run e si rimette in pari quando ce n'è uno nuovo.

## Il giocatore vuole rileggere `deed`.
signal read_asked(deed: Deed)

const SHELF_SCENE := preload("res://scenes/home/visual/trophy_shelf.tscn")
const FRAME_SCENE := preload("res://scenes/home/visual/deed_frame.tscn")
const PER_SHELF := 3
const SHELF_STEP := 0.62

var run: Run
var frames: Array[StaticBody3D] = []

var _shelves: Array[Node3D] = []
## La targhetta di ogni trofeo, nell'ordine dei Rogiti.
var _plates: Array[FittedSign] = []


func setup(p_run: Run) -> void:
	run = p_run
	_add_shelf()
	sync()


func _process(_delta: float) -> void:
	if run != null and frames.size() != run.deeds.size():
		sync()


## Mette sulla mensola i Rogiti che mancano.
func sync() -> void:
	while frames.size() < run.deeds.size():
		_add(run.deeds[frames.size()])


func shelf_count() -> int:
	return _shelves.size()


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED:
		for index in _plates.size():
			_write_plate(index)


func _write_plate(index: int) -> void:
	var deed := run.deeds[index]
	_plates[index].show_text(tr("TROPHY_PLATE") % [deed.city_name(), deed.day])


func _add_shelf() -> void:
	var shelf: Node3D = SHELF_SCENE.instantiate()
	shelf.name = "Shelf%d" % _shelves.size()
	shelf.position.y = SHELF_STEP * _shelves.size()
	add_child(shelf)
	_shelves.append(shelf)


func _add(deed: Deed) -> void:
	var index := frames.size()
	@warning_ignore("integer_division")
	if index / PER_SHELF >= _shelves.size():
		_add_shelf()
	var shelf := _shelves.back() as Node3D
	var trophy: Node3D = (load(CityTheme.of_city(deed.city).trophy) as PackedScene).instantiate()
	trophy.name = "Trophy%d" % index
	(shelf.get_node("TrophySpot%d" % (index % PER_SHELF)) as Marker3D).add_child(trophy)
	_plates.append(trophy.get_node("Words") as FittedSign)
	_write_plate(index)
	var frame: StaticBody3D = FRAME_SCENE.instantiate()
	frame.name = "Deed%d" % index
	(shelf.get_node("FrameSpot%d" % (index % PER_SHELF)) as Marker3D).add_child(frame)
	var use := Interactable.new()
	use.name = "Interactable"
	use.prompt_key = "READ_DEED"
	use.interacted.connect(func(_by: Node) -> void: read_asked.emit(deed))
	frame.add_child(use)
	frames.append(frame)
