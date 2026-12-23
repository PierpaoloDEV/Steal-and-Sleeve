class_name PressOnce
extends RefCounted
## "Premi una volta invece di tenere premuto" (SPEC §10.2): dice se un'azione da tenere premuta è
## in corso. Con l'opzione spenta è semplicemente il tasto tenuto giù; accesa, una pressione la
## comincia e la successiva la ferma. Chi la usa chiama `stop` quando l'azione finisce da sola (il
## furto riuscito, l'uscita dal negozio): per ricominciare serve un'altra pressione.

## La voce delle impostazioni che l'accende.
var setting: String

var _on := false


func _init(p_setting: String) -> void:
	setting = p_setting


## Se l'opzione è accesa.
func enabled() -> bool:
	return Settings.get_value(setting)


## Lo stato di adesso, da chiedere una volta per fotogramma: `held` se il tasto è giù, `pressed` se
## è stato premuto in questo fotogramma.
func update(held: bool, pressed: bool) -> bool:
	if not enabled():
		_on = false
		return held
	if pressed:
		_on = not _on
	return _on


## Come `update`, leggendo l'azione `action` dell'Input Map.
func read(action: StringName) -> bool:
	return update(Input.is_action_pressed(action), Input.is_action_just_pressed(action))


## L'azione è finita: serve un'altra pressione. Senza l'opzione non cambia niente.
func stop() -> void:
	_on = false
