class_name GrenadeHud
extends Control
## Il foglietto della Granata risucchiatutto (SPEC §3.8 B, §10, Cartoleria). Mentre miri dice quante
## bustine prenderai, in quanti ti sentiranno e quante cariche hai, o perché non si può lanciare;
## dopo, quante bustine sono finite nello Scivolo e, con la sirena, quanto manca alla saracinesca.
## Conta solo chi **sente**: se qualcuno ti sta guardando non lo dice, come sempre (§4.1).

const DONE_SECONDS := 4.0
const TILT_DEGREES := -1.0

var _note: PanelContainer
var _title: Label
var _lines: Label
var _shown := ""
var _shown_title := ""
var _done := ""
var _done_left := 0.0

@onready var _aim: GrenadeAim = get_node("../../GrenadeAim")


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	# Se cambia lo spazio (la finestra, la scala dell'interfaccia §10.2) torna al suo posto da solo.
	resized.connect(_place)
	EventBus.vortex_opened.connect(_on_vortex_opened)


func _process(delta: float) -> void:
	_done_left = maxf(0.0, _done_left - delta)
	refresh()


## Riscrive il foglietto; senza niente da dire è nascosto.
func refresh() -> void:
	var title := ""
	var lines := PackedStringArray()
	var siren := _siren()
	if siren != null:
		title = tr("SIREN_RUN") % ceili(siren.siren_left)
	if _aim.aiming:
		var problem := _aim.problem()
		if not problem.is_empty():
			title = tr(problem)
		else:
			var haul := Game.run.grenade_haul(_aim.shop.index)
			title = tr("GRENADE_AIM_HAUL") % haul.total()
			var staff := _aim.shop.staff().size()
			var heard := _aim.shop.grenade.hearers(_aim.landing).size()
			lines.append(tr("GRENADE_AIM_HEARD") % [heard, staff] if heard > 0 else tr("GRENADE_NOBODY"))
			lines.append(tr("GRENADE_CHARGES") % [Game.run.grenades_left(), Perks.grenade_charges(Game.run)])
		lines.append(tr("GRENADE_CANCEL") % InputKeys.label_for("put_away"))
	elif _done_left > 0.0:
		if title.is_empty():
			title = _done
		else:
			lines.append(_done)
	_show(title, "\n".join(lines))


## Quello che si legge adesso; vuoto se il foglietto è nascosto.
func shown_text() -> String:
	return (_title.text + "\n" + _lines.text).strip_edges() if _note.visible else ""


## La granata del negozio dove suona la sirena; null se non ce n'è.
func _siren() -> ShopGrenade:
	for shop: Shop in get_tree().get_nodes_in_group(Shop.GROUP):
		if shop.grenade != null and shop.grenade.siren_on():
			return shop.grenade
	return null


func _on_vortex_opened(_shop: int, packs: int, boxes: int) -> void:
	_done = tr("GRENADE_DONE") % (packs + boxes * Box.PACKS)
	_done_left = DONE_SECONDS


func _show(title: String, lines: String) -> void:
	if title == _shown_title and lines == _shown:
		return
	_shown_title = title
	_shown = lines
	_note.visible = not title.is_empty()
	_title.text = title
	_lines.text = lines
	_lines.visible = not lines.is_empty()
	_place.call_deferred()


func _build() -> void:
	_note = PanelContainer.new()
	_note.name = "GrenadeNote"
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.rotation_degrees = TILT_DEGREES
	_note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(18, 12)))
	Cartoleria.tape(_note)
	_note.visible = false
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 4)
	_note.add_child(column)
	_title = Cartoleria.ink_label(26)
	_title.name = "Title"
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_title)
	_lines = Cartoleria.ink_label(19)
	_lines.name = "Lines"
	_lines.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_lines)
	add_child(_note)


## In alto al centro: il mirino e il prompt restano liberi.
func _place() -> void:
	_note.reset_size()
	_note.pivot_offset = _note.size / 2.0
	_note.position = Vector2((size.x - _note.size.x) / 2.0, 28.0)
