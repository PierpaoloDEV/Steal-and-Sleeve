class_name PaperSounds
extends Node
## I suoni dell'interfaccia (SPEC §10.3), tutti di carta e cancelleria: `Audio.paper`.
## - **I pulsanti** suonano da soli, dovunque siano: quando il mouse o i tasti ci arrivano sopra e
##   quando li si preme. Chi fa una schermata non deve collegare niente.
## - **Fogli, penna, nastro, timbro e scontrino** li chiede chi li muove.
## Ogni suono ha un altoparlante solo: ripetuto in fretta riparte, non si somma a se stesso.
## Resta acceso anche in pausa, perché il menu di pausa è un foglio.

## È partito il suono `id`.
signal played(id: StringName)

## Quanto passa almeno tra una voce sfiorata e la prossima, in secondi: scorrendo in fretta si sente
## un fruscio, non una raffica.
const TOUCH_GAP := 0.07
## Quanto passa almeno tra due fogli: quelli che cadono insieme sono un fruscio solo.
const SHEET_GAP := 0.15
## Un numero si sente scrivere solo se era fermo da `NUMBER_STILL` secondi e se la penna non ha già
## scritto da meno di `NUMBER_GAP`: uno che cambia di continuo non gratta di continuo.
const NUMBER_STILL := 1.5
const NUMBER_GAP := 3.0
const NAVIGATION: Array[StringName] = [&"ui_up", &"ui_down", &"ui_left", &"ui_right", &"ui_focus_next",
		&"ui_focus_prev"]

## I pulsanti: sfiorarli e premerli usano lo stesso altoparlante, così il secondo copre il primo.
var _button: AudioStreamPlayer
var _sheet: AudioStreamPlayer
var _pen: AudioStreamPlayer
var _tape: AudioStreamPlayer
var _stamp: AudioStreamPlayer
var _printer: AudioStreamPlayer
var _tear: AudioStreamPlayer
var _now := 0.0
var _touched_at := -INF
var _sheet_at := -INF
var _number_changed_at := -INF
var _number_heard_at := -INF
## Dov'era il mouse all'ultima voce sfiorata: se una lista si ridisegna sotto un mouse fermo, tace.
var _mouse_at := Vector2.INF
var _print_left := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_button = Audio.flat(self, "Button", &"ui_touch")
	_sheet = Audio.flat(self, "Sheet", &"ui_sheet")
	_pen = Audio.flat(self, "Pen", &"ui_pen")
	_tape = Audio.flat(self, "Tape", &"ui_tape")
	_stamp = Audio.flat(self, "Stamp", &"stamp")
	_printer = Audio.flat(self, "Printer", &"receipt_print")
	_tear = Audio.flat(self, "Tear", &"receipt_tear")
	get_tree().node_added.connect(_on_node_added)


func _process(delta: float) -> void:
	_now += delta
	if _print_left > 0.0:
		_print_left -= delta
		if _print_left <= 0.0:
			stop_printing()


# --- i pulsanti -----------------------------------------------------------------------------

## Il mouse o i tasti sono arrivati su una voce.
func touch() -> void:
	if _now - _touched_at < TOUCH_GAP:
		return
	_touched_at = _now
	_play(_button, &"ui_touch")


## Una voce premuta.
func press() -> void:
	_touched_at = _now
	_play(_button, &"ui_press")


func _on_node_added(node: Node) -> void:
	if node is BaseButton:
		var button := node as BaseButton
		if button.pressed.is_connected(press):
			return
		button.pressed.connect(press)
		button.mouse_entered.connect(_on_pointed.bind(button))
		button.focus_entered.connect(_on_focused)
		if button is OptionButton:
			(button as OptionButton).get_popup().id_focused.connect(touch.unbind(1))
			(button as OptionButton).item_selected.connect(press.unbind(1))
	elif node is Slider:
		var slider := node as Slider
		if not slider.value_changed.is_connected(_on_slid):
			slider.value_changed.connect(_on_slid.bind(slider))
			slider.focus_entered.connect(_on_focused)


func _on_pointed(button: BaseButton) -> void:
	var mouse := button.get_global_mouse_position()
	if button.disabled or mouse == _mouse_at:
		return
	_mouse_at = mouse
	touch()


## Chi apre una schermata sceglie da solo la prima voce: suona solo se ci si arriva coi tasti.
func _on_focused() -> void:
	if NAVIGATION.any(func(action: StringName) -> bool: return Input.is_action_pressed(action)):
		touch()


## Un cursore mosso dal giocatore; quelli messi a posto dal codice tacciono.
func _on_slid(_value: float, slider: Slider) -> void:
	if slider.has_focus():
		number()


# --- carta e cancelleria --------------------------------------------------------------------

## Un foglio che arriva, si gira o se ne va.
func sheet() -> void:
	if _now - _sheet_at < SHEET_GAP:
		return
	_sheet_at = _now
	_play(_sheet, &"ui_sheet")


## Un tratto di penna.
func pen() -> void:
	_play(_pen, &"ui_pen")


## Una firma, lunga quanto ci vuole a scriverla.
func signature() -> void:
	_play(_pen, &"ui_signature")


## Un numero riscritto a penna; se continua a cambiare tace.
func number() -> void:
	var still := _now - _number_changed_at >= NUMBER_STILL
	_number_changed_at = _now
	if still and _now - _number_heard_at >= NUMBER_GAP:
		_number_heard_at = _now
		pen()


## Un foglietto che si appiccica.
func tape() -> void:
	_play(_tape, &"ui_tape")


## Il timbro che sbatte.
func stamp() -> void:
	_play(_stamp, &"stamp")


# --- lo scontrino ---------------------------------------------------------------------------

## La stampante scrive una riga per `seconds` secondi, poi tace.
func print_row(seconds: float) -> void:
	_print_left = seconds
	_play(_printer, &"receipt_print")


func stop_printing() -> void:
	_print_left = 0.0
	Audio.stop(_printer)


func is_printing() -> bool:
	return _print_left > 0.0


## Lo scontrino strappato.
func tear() -> void:
	_play(_tear, &"receipt_tear")


func _play(player: AudioStreamPlayer, id: StringName) -> void:
	if player.get_meta(Audio.META) != id:
		Audio.load_sound(player, id)
	Audio.play(player)
	played.emit(id)
