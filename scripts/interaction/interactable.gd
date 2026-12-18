class_name Interactable
extends Node
## Rende interagibile il corpo fisico che lo contiene (SPEC §12.4): il giocatore lo mira
## con il raggio della camera, vede il prompt "[E] …" e premendo l'azione lo usa.
## Va messo come figlio diretto del `CollisionObject3D` che il raggio colpisce.
## C'è una sola azione per oggetto; il verbo ("Ruba", "Paga", "Svuota tasche"…) sta in
## `prompt_key`. Con `hold_seconds` l'azione va tenuta premuta, come il furto (§3.5 B).

## Emesso quando il giocatore usa l'oggetto.
signal interacted(by: Node)

## Chiave di traduzione del verbo mostrato nel prompt.
@export var prompt_key := "INTERACT_GENERIC"
## Azione dell'Input Map che lo usa: il suo tasto attuale finisce nel prompt.
@export var input_action := "interact"
## Secondi da tenere premuto il tasto; 0 basta premerlo.
@export var hold_seconds := 0.0
## Spento, il raggio lo ignora.
@export var enabled := true


## Il tasto attuale dell'azione, "E" con i comandi di default.
func key_label() -> String:
	return InputKeys.label_for(input_action)


## Il verbo nella lingua del gioco, "Interagisci".
func verb() -> String:
	return tr(prompt_key)


## Il prompt in una riga: "[E] Interagisci". Sul foglietto il tasto sta in un quadratino.
func prompt_text() -> String:
	return "[%s] %s" % [key_label(), verb()]


func interact(by: Node) -> void:
	if enabled:
		interacted.emit(by)


## L'`Interactable` attivo di un oggetto colpito dal raggio, o null.
static func find_on(collider: Object) -> Interactable:
	if not collider is Node:
		return null
	for child in (collider as Node).get_children():
		if child is Interactable and child.enabled:
			return child
	return null
