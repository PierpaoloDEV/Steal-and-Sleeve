class_name DayClockHud
extends Control
## L'orologio della giornata in alto al centro (SPEC §3.2, §10, Cartoleria): un foglietto con
## il giorno della settimana e il numero del giorno ("Lun · Giorno 6") e sotto l'ora, dalle
## 9:00 alle 19:00. A negozi chiusi dice quanti secondi restano per rientrare; la sera dice
## "Sera". Sotto, per qualche secondo, gli avvisi della giornata: la campanella, la chiusura
## e le bustine perse. Legge lo stato dal Run in corso; senza un Run è nascosto.

## Per quanto resta a schermo un avviso.
const NOTICE_SECONDS := 4.0
const WEEKDAYS: Array[String] = [
	"WEEKDAY_MON", "WEEKDAY_TUE", "WEEKDAY_WED", "WEEKDAY_THU", "WEEKDAY_FRI", "WEEKDAY_SAT",
	"WEEKDAY_SUN",
]

var _note: PanelContainer
var _day: Label
var _time: Label
var _notice: PanelContainer
var _notice_text: Label
var _notice_left := 0.0


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	EventBus.closing_bell.connect(_on_closing_bell)
	EventBus.shops_closed.connect(_on_shops_closed)
	EventBus.evening_started.connect(_on_evening_started)
	EventBus.day_started.connect(_on_day_started)
	show_run(null)


func _process(delta: float) -> void:
	show_run(Game.run)
	if _notice_left > 0.0:
		_notice_left -= delta
		if _notice_left <= 0.0:
			_notice.visible = false


## Mostra giorno e ora del Run; senza Run il foglietto è nascosto.
func show_run(run: Run) -> void:
	_note.visible = run != null
	if run == null:
		return
	_day.text = day_text(run)
	_time.text = time_text(run)
	var urgent := run.phase == Run.Phase.CLOSING or (run.phase == Run.Phase.DAY and run.bell_rung)
	_time.add_theme_color_override("font_color", Cartoleria.STAMP_RED if urgent else Cartoleria.INK)
	_place.call_deferred()


## "Lun · Giorno 6", nella lingua del gioco.
func day_text(run: Run) -> String:
	return tr("DAY_LABEL") % [tr(WEEKDAYS[run.weekday()]), run.day]


## La riga sotto il giorno: l'ora di giorno, i secondi per rientrare alla chiusura, "Sera".
func time_text(run: Run) -> String:
	match run.phase:
		Run.Phase.DAY:
			var minute := run.clock_minute()
			return "%02d:%02d" % [minute / 60, minute % 60]
		Run.Phase.CLOSING:
			return tr("GO_HOME_SECONDS") % ceili(float(run.ticks_left) / TickClock.TICKS_PER_SECOND)
	return tr("EVENING")


## L'avviso che si legge adesso; vuoto se non ce n'è.
func shown_notice() -> String:
	return _notice_text.text if _notice.visible else ""


## Mostra un avviso per qualche secondo.
func notify(text: String) -> void:
	_notice_text.text = text
	_notice.visible = true
	_notice_left = NOTICE_SECONDS
	_place.call_deferred()


func _on_closing_bell() -> void:
	notify(tr("CLOSING_BELL"))


func _on_shops_closed() -> void:
	notify(tr("SHOPS_CLOSED_GO_HOME"))


func _on_evening_started(lost: int) -> void:
	if lost > 0:
		notify(tr("PACKS_LOST") % lost)
	else:
		_notice.visible = false


func _on_day_started(_day_number: int) -> void:
	_notice.visible = false


func _build() -> void:
	_note = PanelContainer.new()
	_note.name = "ClockNote"
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.rotation_degrees = -1.0
	_note.add_theme_stylebox_override("panel", Cartoleria.paper(Vector2(14, 6)))
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 0)
	_note.add_child(column)
	_day = Cartoleria.ink_label(18)
	_day.name = "Day"
	_day.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_day)
	_time = Cartoleria.ink_label(28)
	_time.name = "Time"
	_time.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_time)
	add_child(_note)

	_notice = PanelContainer.new()
	_notice.name = "Notice"
	_notice.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_notice.rotation_degrees = 1.5
	var paper := Cartoleria.paper(Vector2(12, 6))
	paper.border_color = Cartoleria.STAMP_RED
	paper.set_border_width_all(2)
	_notice.add_theme_stylebox_override("panel", paper)
	_notice_text = Cartoleria.ink_label(22, Cartoleria.STAMP_RED)
	_notice_text.name = "Text"
	_notice.add_child(_notice_text)
	_notice.visible = false
	add_child(_notice)


## In alto al centro, con l'avviso appena sotto.
func _place() -> void:
	_note.reset_size()
	_note.pivot_offset = _note.size / 2.0
	_note.position = Vector2((size.x - _note.size.x) / 2.0, 16.0)
	_notice.reset_size()
	_notice.pivot_offset = _notice.size / 2.0
	_notice.position = Vector2((size.x - _notice.size.x) / 2.0, _note.position.y + _note.size.y + 12.0)
