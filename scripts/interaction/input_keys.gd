class_name InputKeys
extends RefCounted
## Il nome del tasto attuale di un'azione dell'Input Map, da mostrare nei prompt e nel
## Foglietto (SPEC §10.1: mostrano sempre il tasto attuale, anche dopo la rimappatura).

## I tasti che non hanno un nome uguale in tutte le lingue: la loro chiave di traduzione.
const NAMED := {
	KEY_SPACE: "KEYCAP_SPACE", KEY_SHIFT: "KEYCAP_SHIFT", KEY_CTRL: "KEYCAP_CTRL",
	KEY_ENTER: "KEYCAP_ENTER", KEY_ESCAPE: "KEYCAP_ESCAPE", KEY_BACKSPACE: "KEYCAP_BACKSPACE",
	KEY_DELETE: "KEYCAP_DELETE", KEY_INSERT: "KEYCAP_INSERT", KEY_HOME: "KEYCAP_HOME", KEY_END: "KEYCAP_END",
	KEY_PAGEUP: "KEYCAP_PAGEUP", KEY_PAGEDOWN: "KEYCAP_PAGEDOWN", KEY_CAPSLOCK: "KEYCAP_CAPSLOCK",
	KEY_UP: "KEYCAP_UP", KEY_DOWN: "KEYCAP_DOWN", KEY_LEFT: "KEYCAP_LEFT", KEY_RIGHT: "KEYCAP_RIGHT",
}
const MOUSE_NAMES := {
	MOUSE_BUTTON_LEFT: "KEYCAP_MOUSE_LEFT", MOUSE_BUTTON_RIGHT: "KEYCAP_MOUSE_RIGHT",
	MOUSE_BUTTON_MIDDLE: "KEYCAP_MOUSE_MIDDLE", MOUSE_BUTTON_XBUTTON1: "KEYCAP_MOUSE_4",
	MOUSE_BUTTON_XBUTTON2: "KEYCAP_MOUSE_5",
	MOUSE_BUTTON_WHEEL_UP: "KEYCAP_WHEEL_UP", MOUSE_BUTTON_WHEEL_DOWN: "KEYCAP_WHEEL_DOWN",
}


## "E" per `interact` con i tasti di default; "?" se l'azione non ha tasti.
static func label_for(action: StringName) -> String:
	if not InputMap.has_action(action):
		return "?"
	for event in InputMap.action_get_events(action):
		var label := event_label(event)
		if not label.is_empty():
			return label
	return "?"


## Il nome di un tasto o di un pulsante del mouse, nella lingua del gioco; vuoto per il resto.
static func event_label(event: InputEvent) -> String:
	if event is InputEventKey:
		return _key_label(event)
	if event is InputEventMouseButton:
		var button := (event as InputEventMouseButton).button_index
		if MOUSE_NAMES.has(button):
			return TranslationServer.translate(MOUSE_NAMES[button])
		return TranslationServer.translate("KEYCAP_MOUSE_OTHER") % button
	return ""


static func _key_label(event: InputEventKey) -> String:
	var key := event.keycode
	if key == KEY_NONE:
		# Il tasto fisico, nel nome che ha sulla tastiera di chi gioca (AZERTY, QWERTZ…).
		# Senza finestra (test headless) non c'è una tastiera da interrogare.
		if DisplayServer.get_name() != "headless":
			key = DisplayServer.keyboard_get_keycode_from_physical(event.physical_keycode)
		if key == KEY_NONE:
			key = event.physical_keycode
	if NAMED.has(key):
		return TranslationServer.translate(NAMED[key])
	return OS.get_keycode_string(key)
