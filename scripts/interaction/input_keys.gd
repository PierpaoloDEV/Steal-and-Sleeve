class_name InputKeys
extends RefCounted
## Il nome del tasto attuale di un'azione dell'Input Map, da mostrare nei prompt e nel
## Foglietto (SPEC §10.1: mostrano sempre il tasto attuale, anche dopo la rimappatura).


## "E" per `interact` con i tasti di default; "?" se l'azione non ha tasti.
static func label_for(action: StringName) -> String:
	if not InputMap.has_action(action):
		return "?"
	for event in InputMap.action_get_events(action):
		if event is InputEventKey:
			return _key_label(event)
		if event is InputEventMouseButton:
			return event.as_text()
	return "?"


static func _key_label(event: InputEventKey) -> String:
	if event.keycode != KEY_NONE:
		return OS.get_keycode_string(event.keycode)
	# Il tasto fisico, nel nome che ha sulla tastiera di chi gioca (AZERTY, QWERTZ…).
	# Senza finestra (test headless) non c'è una tastiera da interrogare.
	var on_layout := KEY_NONE
	if DisplayServer.get_name() != "headless":
		on_layout = DisplayServer.keyboard_get_keycode_from_physical(event.physical_keycode)
	return OS.get_keycode_string(on_layout if on_layout != KEY_NONE else event.physical_keycode)
