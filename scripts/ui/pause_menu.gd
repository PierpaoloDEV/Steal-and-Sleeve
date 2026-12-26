class_name PauseMenu
extends Control
## Il menu di pausa nello stile Cartoleria (SPEC §10, §12.5): Esc ferma il Run e tutta la
## scena e apre un foglio con "Ultimo salvataggio: 20 secondi fa" e le voci Riprendi,
## Impostazioni, Esci al menu ed Esci dal gioco. Nessun tasto "Salva": si salva da solo.
## Uscendo di giorno avvisa che la giornata ricomincerà da capo; di sera salva ed esce.
## Esc di nuovo (o Riprendi) torna a giocare.
## Va messo prima della città tra i figli di chi lo mostra: così Esc arriva prima ai foglietti
## della città (la domanda del Cartello), che lo usano per dire di no.

## Esci al menu principale (dopo il salvataggio, se di sera).
signal quit_to_menu_requested
## Esci dal gioco (dopo il salvataggio, se di sera).
signal quit_game_requested

## Ogni quanto si riscrive "Ultimo salvataggio: …".
const REFRESH_SECONDS := 0.5

var _sheet: PanelContainer
var _last_save: Label
var _resume: Button
var _confirm: ConfirmNote
var _settings: SettingsSheet
var _since_refresh := 0.0
## Cosa fare se si risponde sì all'avviso dell'uscita di giorno.
var _leaving := Callable()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = Cartoleria.theme()
	_build()
	visible = false


func is_open() -> bool:
	return visible


## Mette in pausa: si ferma il Run (`Game.paused`) e tutta la scena.
func open() -> void:
	if visible or Game.run == null:
		return
	visible = true
	Game.paused = true
	get_tree().paused = true
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()
	_resume.grab_focus.call_deferred()
	# Il foglio cade quando il contenitore l'ha già messo al centro.
	await get_tree().process_frame
	if visible:
		Cartoleria.drop_in([_sheet])


## Torna a giocare.
func resume() -> void:
	if not visible:
		return
	_settings.close()
	_confirm.answer(false)
	visible = false
	Audio.paper.sheet()
	Game.paused = false
	get_tree().paused = false
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


## Esci al menu: di giorno prima avvisa.
func quit_to_menu() -> void:
	_leave(quit_to_menu_requested.emit)


## Esci dal gioco: di giorno prima avvisa.
func quit_game() -> void:
	_leave(quit_game_requested.emit)


## Quello che si legge sotto il titolo: "Ultimo salvataggio: 20 secondi fa".
static func last_save_text(seconds: float) -> String:
	return TranslationServer.translate("PAUSE_LAST_SAVE") % ago_text(seconds)


## Da quanto: "adesso", "20 secondi fa", "un minuto fa", "5 minuti fa", "più di un'ora fa".
## Negativo se non si è ancora salvato.
static func ago_text(seconds: float) -> String:
	if seconds < 0.0:
		return TranslationServer.translate("SAVE_NEVER")
	if seconds < 5.0:
		return TranslationServer.translate("SAVE_AGO_NOW")
	if seconds < 60.0:
		return TranslationServer.translate("SAVE_AGO_SECONDS") % floori(seconds)
	if seconds < 120.0:
		return TranslationServer.translate("SAVE_AGO_MINUTE")
	if seconds < 3600.0:
		return TranslationServer.translate("SAVE_AGO_MINUTES") % floori(seconds / 60.0)
	return TranslationServer.translate("SAVE_AGO_HOURS")


## La domanda che si legge, se l'avviso dell'uscita di giorno è aperto; vuota se no.
func shown_warning() -> String:
	return _confirm.shown_text()


## Risponde all'avviso dell'uscita di giorno come se avesse cliccato.
func answer_warning(yes: bool) -> void:
	_confirm.answer(yes)


func _process(delta: float) -> void:
	if not visible:
		return
	_since_refresh += delta
	if _since_refresh >= REFRESH_SECONDS:
		_refresh()


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed("pause") or (not visible and Game.run == null):
		return
	if visible:
		resume()
	else:
		open()
	get_viewport().set_input_as_handled()


func _refresh() -> void:
	_since_refresh = 0.0
	_last_save.text = last_save_text(SaveSystem.seconds_since_save())


## Di sera si salva ed esce; di giorno la giornata ricomincerebbe, quindi prima si chiede.
func _leave(then: Callable) -> void:
	if Game.run != null and not Game.run.is_evening():
		_leaving = then
		_confirm.ask("PAUSE_DAY_WARNING", "MENU_QUIT", "CONFIRM_STAY")
		return
	then.call()


func _on_warning_answered(yes: bool) -> void:
	var then := _leaving
	_leaving = Callable()
	if yes and then.is_valid():
		then.call()
	elif visible:
		_resume.grab_focus.call_deferred()


func _build() -> void:
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.4)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	_sheet = Cartoleria.sheet(Vector2(56, 34), Cartoleria.PAPER, -1.2)
	_sheet.name = "Sheet"
	_sheet.custom_minimum_size = Vector2(440, 0)
	center.add_child(_sheet)
	UiFit.keep_inside(center, _sheet)
	var items := VBoxContainer.new()
	items.add_theme_constant_override("separation", 10)
	items.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sheet.add_child(items)
	var title := Cartoleria.ink_label(44)
	title.text = "PAUSE_TITLE"
	items.add_child(title)
	_last_save = Cartoleria.ink_label(19, Cartoleria.FADED_INK)
	_last_save.name = "LastSave"
	items.add_child(_last_save)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 14)
	items.add_child(gap)
	_resume = _item(items, "Resume", "PAUSE_RESUME")
	_resume.pressed.connect(resume)
	_item(items, "SettingsButton", "MENU_SETTINGS").pressed.connect(func() -> void: _settings.open())
	_item(items, "ToMenu", "PAUSE_TO_MENU").pressed.connect(quit_to_menu)
	_item(items, "QuitGame", "PAUSE_QUIT_GAME").pressed.connect(quit_game)

	_settings = SettingsSheet.new()
	_settings.name = "Settings"
	add_child(_settings)
	_settings.closed.connect(func() -> void: _resume.grab_focus.call_deferred())
	_confirm = ConfirmNote.new()
	_confirm.name = "Confirm"
	add_child(_confirm)
	_confirm.answered.connect(_on_warning_answered)


func _item(parent: Control, node_name: String, key: String) -> Button:
	var b := Cartoleria.button(key, 28)
	b.name = node_name
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	parent.add_child(b)
	return b
