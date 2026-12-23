class_name InputKeys
extends RefCounted
## Il nome del tasto attuale di un'azione dell'Input Map, da mostrare nei prompt e nel
## Foglietto (SPEC §10.1: mostrano sempre il tasto attuale, anche dopo la rimappatura).

## I tasti col nome da tradurre ("Spazio", "Leertaste"); gli altri si chiamano come la lettera
## o il simbolo che portano scritto, uguale in tutte le lingue.
const KEY_NAMES := {
	KEY_SPACE: "KEY_NAME_SPACE",
	KEY_SHIFT: "KEY_NAME_SHIFT",
	KEY_CTRL: "KEY_NAME_CTRL",
	KEY_ENTER: "KEY_NAME_ENTER",
	KEY_ESCAPE: "KEY_NAME_ESCAPE",
	KEY_BACKSPACE: "KEY_NAME_BACKSPACE",
	KEY_DELETE: "KEY_NAME_DELETE",
	KEY_INSERT: "KEY_NAME_INSERT",
	KEY_HOME: "KEY_NAME_HOME",
	KEY_END: "KEY_NAME_END",
	KEY_PAGEUP: "KEY_NAME_PAGEUP",
	KEY_PAGEDOWN: "KEY_NAME_PAGEDOWN",
	KEY_CAPSLOCK: "KEY_NAME_CAPSLOCK",
	KEY_UP: "KEY_NAME_UP",
	KEY_DOWN: "KEY_NAME_DOWN",
	KEY_LEFT: "KEY_NAME_LEFT",
	KEY_RIGHT: "KEY_NAME_RIGHT",
}
const MOUSE_NAMES := {
	MOUSE_BUTTON_LEFT: "MOUSE_NAME_LEFT",
	MOUSE_BUTTON_RIGHT: "MOUSE_NAME_RIGHT",
	MOUSE_BUTTON_MIDDLE: "MOUSE_NAME_MIDDLE",
	MOUSE_BUTTON_WHEEL_UP: "MOUSE_NAME_WHEEL_UP",
	MOUSE_BUTTON_WHEEL_DOWN: "MOUSE_NAME_WHEEL_DOWN",
}


## "E" per `interact` con i tasti di default; "?" se l'azione non ha tasti.
static func label_for(action: StringName) -> String:
	if not InputMap.has_action(action):
		return "?"
	for event in InputMap.action_get_events(action):
		if event is InputEventKey:
			return _key_label(event)
		if event is InputEventMouseButton:
			return mouse_name(event.button_index)
	return "?"


## Il nome del tasto nella lingua del gioco.
static func key_name(keycode: Key) -> String:
	if KEY_NAMES.has(keycode):
		return TranslationServer.translate(KEY_NAMES[keycode])
	return OS.get_keycode_string(keycode)


## Il nome del tasto del mouse nella lingua del gioco.
static func mouse_name(button: MouseButton) -> String:
	if MOUSE_NAMES.has(button):
		return TranslationServer.translate(MOUSE_NAMES[button])
	return TranslationServer.translate("MOUSE_NAME_OTHER") % button


static func _key_label(event: InputEventKey) -> String:
	if event.keycode != KEY_NONE:
		return key_name(event.keycode)
	# Il tasto fisico, nel nome che ha sulla tastiera di chi gioca (AZERTY, QWERTZ…).
	# Senza finestra (test headless) non c'è una tastiera da interrogare.
	var on_layout := KEY_NONE
	if DisplayServer.get_name() != "headless":
		on_layout = DisplayServer.keyboard_get_keycode_from_physical(event.physical_keycode)
	return key_name(on_layout if on_layout != KEY_NONE else event.physical_keycode)
