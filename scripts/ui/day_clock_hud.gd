class_name DayClockHud
extends Control
## Orologio e soldi su un post-it in alto a sinistra (SPEC §3.2, §10, Cartoleria): il giorno
## della settimana e il numero del giorno ("Lun · Giorno 6"), sotto il tempo che manca
## alla chiusura ("3:42"), e i soldi. A negozi chiusi dice quanti secondi restano per rientrare;
## la sera dice "Sera". Quando i soldi cambiano il numero si riscrive con un tremolio e accanto sale la
## differenza ("+350 €" in verde, "−2.400 €" in rosso). In alto al centro, per qualche
## secondo, gli avvisi della giornata: la campanella, la chiusura e le bustine perse.
## Legge lo stato dal Run in corso; senza un Run è nascosto.

## Per quanto resta a schermo un avviso.
const NOTICE_SECONDS := 4.0
const NOTICE_GAP := 12.0
const WEEKDAYS: Array[String] = [
	"WEEKDAY_MON", "WEEKDAY_TUE", "WEEKDAY_WED", "WEEKDAY_THU", "WEEKDAY_FRI", "WEEKDAY_SAT",
	"WEEKDAY_SUN",
]

var _note: PanelContainer
var _day: Label
var _time: Label
var _money: Label
## I soldi già scritti e di quale Run: cambiando Run (partita caricata) si scrive senza
## tremolio.
var _shown_money := 0
var _shown_run: Run
var _notice: PanelContainer
var _notice_text: Label
var _notice_left := 0.0


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	# Se cambia lo spazio (la finestra, la scala dell'interfaccia §10.2) torna al suo posto da solo.
	resized.connect(_place)
	EventBus.closing_bell.connect(_on_closing_bell)
	EventBus.shops_closed.connect(_on_shops_closed)
	EventBus.evening_started.connect(_on_evening_started)
	EventBus.day_started.connect(_on_day_started)
	show_run(null)


## Cambiata la lingua, i soldi si riscrivono nel suo formato, senza tremolio.
func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_shown_run = null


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
	var closing_soon := run.phase == Run.Phase.DAY and run.bell_rung
	var urgent := run.phase == Run.Phase.CLOSING or closing_soon
	# Dopo la campanella il tempo è rosso e ha anche un punto esclamativo (§10.2).
	_time.text = time_text(run) + (" !" if closing_soon else "")
	_time.add_theme_color_override("font_color", Cartoleria.STAMP_RED if urgent else Cartoleria.INK)
	_show_money(run)


## I soldi che si leggono sul post-it.
func shown_money() -> String:
	return _money.text if _note.visible else ""


func _show_money(run: Run) -> void:
	if run == _shown_run and run.money == _shown_money:
		return
	var change := run.money - _shown_money
	var same_run := run == _shown_run
	_shown_run = run
	_shown_money = run.money
	if not same_run:
		_money.text = MoneyText.text(run.money)
		return
	Cartoleria.rewrite(_money, MoneyText.text(run.money))
	Cartoleria.float_text(_money, MoneyText.delta(change), change > 0)


## "Lun · Giorno 6", nella lingua del gioco.
func day_text(run: Run) -> String:
	return tr("DAY_LABEL") % [tr(WEEKDAYS[run.weekday()]), run.day]


## La riga sotto il giorno: quanto manca alla chiusura, poi i secondi per rientrare, poi "Sera".
func time_text(run: Run) -> String:
	match run.phase:
		Run.Phase.DAY:
			var seconds := run.seconds_left()
			return "%d:%02d" % [seconds / 60, seconds % 60]
		Run.Phase.CLOSING:
			return tr("GO_HOME_SECONDS") % run.seconds_left()
	return tr("EVENING")


## L'avviso che si legge adesso; vuoto se non ce n'è.
func shown_notice() -> String:
	return _notice_text.text if _notice.visible else ""


## Mostra un avviso per qualche secondo.
func notify(text: String) -> void:
	_notice_text.text = text
	_notice.visible = true
	_notice_left = NOTICE_SECONDS
	Audio.paper.tape()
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
	# Il post-it giallo, un po' storto e attaccato col nastro, come nel prototipo.
	_note = Cartoleria.sheet(Vector2(18, 8), Cartoleria.POST_IT, -2.5)
	_note.name = "ClockNote"
	_note.custom_minimum_size = Vector2(190, 0)
	_note.position = Vector2(24, 22)
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", -4)
	_note.add_child(column)
	_day = Cartoleria.ink_label(17)
	_day.name = "Day"
	column.add_child(_day)
	_time = Cartoleria.ink_label(34)
	_time.name = "Time"
	column.add_child(_time)
	_money = Cartoleria.ink_label(24)
	_money.name = "Money"
	column.add_child(_money)
	add_child(_note)

	_notice = PanelContainer.new()
	_notice.name = "Notice"
	_notice.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_notice.rotation_degrees = 1.5
	var paper := Cartoleria.paper(Vector2(12, 6))
	paper.border_color = Cartoleria.STAMP_RED
	paper.set_border_width_all(2)
	_notice.add_theme_stylebox_override("panel", paper)
	Cartoleria.tape(_notice)
	_notice_text = Cartoleria.ink_label(22, Cartoleria.STAMP_RED)
	_notice_text.name = "Text"
	_notice.add_child(_notice_text)
	_notice.visible = false
	add_child(_notice)


## L'avviso in alto al centro.
func _place() -> void:
	_notice.reset_size()
	_notice.pivot_offset = _notice.size / 2.0
	# Al centro, ma con l'interfaccia ingrandita (§10.2) mai sopra l'orologio o la minimappa.
	var left := _note.position.x + _note.size.x + NOTICE_GAP
	var right := size.x - Minimap.CARD.x - 28.0 - NOTICE_GAP
	var fit := UiFit.scale_for(Vector2(_notice.size.x, 1.0), Vector2(maxf(right - left, 1.0), 1.0))
	var half := _notice.size.x * fit / 2.0
	var middle := clampf(size.x / 2.0, left + half, maxf(left + half, right - half))
	_notice.scale = Vector2.ONE * fit
	_notice.position = Vector2(middle - _notice.size.x / 2.0, 22.0)
