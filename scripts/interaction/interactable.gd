class_name Interactable
extends Node
## Rende interagibile il corpo fisico che lo contiene (SPEC §12.4): il giocatore lo mira
## con il raggio della camera, vede il prompt "[E] …" e premendo l'azione lo usa.
## Va messo come figlio diretto del `CollisionObject3D` che il raggio colpisce.
## Ogni `Interactable` ha una sola azione; il verbo ("Ruba", "Paga", "Svuota tasche"…) sta in
## `prompt_key`. Con `hold_seconds` l'azione va tenuta premuta, come il furto (§3.5 B).
## Un oggetto mostra un solo prompt, quello del suo primo `Interactable` attivo. Gli altri
## hanno `show_prompt` spento: funzionano col loro tasto ma non compaiono a schermo, come
## afferrare una bustina con F per comprarla (§3.5 A).

## Emesso quando il giocatore usa l'oggetto.
signal interacted(by: Node)
## Emesso quando il giocatore lascia a metà un'azione da tenere premuta: molla, guarda altrove o si
## allontana. Non se lo ferma un commesso.
signal given_up(by: Node)

## Chiave di traduzione del verbo mostrato nel prompt.
@export var prompt_key := "INTERACT_GENERIC"
## Valori che riempiono i `%s` del verbo tradotto, come il prezzo in "Paga %s".
var prompt_args: Array = []
## Una nota da aggiungere dopo il verbo, già tradotta, chiesta ogni volta che si mostra (la
## lettura del Radar sulla bustina mirata, §9.1.2); vuota o non valida, niente nota.
var prompt_note := Callable()
## Azione dell'Input Map che lo usa: il suo tasto attuale finisce nel prompt.
@export var input_action := "interact"
## Secondi da tenere premuto il tasto; 0 basta premerlo.
@export var hold_seconds := 0.0
## Spento, il raggio lo ignora.
@export var enabled := true
## Spento, l'azione funziona ma non compare a schermo.
@export var show_prompt := true
## Acceso, usarlo è un furto: mentre la barra si riempie i commessi possono coglierti sul
## fatto (§4.1).
@export var is_theft := false
## Acceso, serve arrivarci con la mano: i Guanti calamita non lo prendono da lontano (§9.1.4).
@export var by_hand := false


## Il tasto attuale dell'azione, "E" con i comandi di default.
func key_label() -> String:
	return InputKeys.label_for(input_action)


## Il verbo nella lingua del gioco, "Interagisci".
func verb() -> String:
	var text := tr(prompt_key) % prompt_args if not prompt_args.is_empty() else tr(prompt_key)
	var note: String = prompt_note.call() if prompt_note.is_valid() else ""
	return text if note.is_empty() else "%s · %s" % [text, note]


## Il prompt in una riga: "[E] Interagisci". Sul foglietto il tasto sta in un quadratino.
func prompt_text() -> String:
	return "[%s] %s" % [key_label(), verb()]


func interact(by: Node) -> void:
	if enabled:
		interacted.emit(by)


## L'`Interactable` attivo col prompt di un oggetto colpito dal raggio, o null.
static func find_on(collider: Object) -> Interactable:
	for interactable in all_on(collider):
		if interactable.show_prompt:
			return interactable
	return null


## Tutti gli `Interactable` attivi di un oggetto colpito dal raggio, anche quelli nascosti.
static func all_on(collider: Object) -> Array[Interactable]:
	var found: Array[Interactable] = []
	if collider is Node:
		for child in (collider as Node).get_children():
			if child is Interactable and child.enabled:
				found.append(child)
	return found
