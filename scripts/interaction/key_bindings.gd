class_name KeyBindings
extends RefCounted
## I tasti di ogni comando (SPEC §10.1), comuni alle 3 partite. Parte da quelli di
## `project.godot`; dalle impostazioni se ne cambia uno alla volta (`rebind`) e `apply` li mette
## nell'Input Map, da cui legge tutto il gioco. Nel file delle impostazioni finiscono solo i
## comandi cambiati. Due comandi sullo stesso tasto sono permessi ma segnalati (`conflicts`),
## tranne quando non si usano mai insieme, come il salto in strada e la raffica al banco: lo
## dicono i posti di `ACTIONS`.
## Un tasto si scrive "key:69" (il tasto fisico) o "mouse:2" (il pulsante del mouse).

## Dove si usa un comando: per strada e nei negozi, di sera a casa, seduti al banco.
enum { DAY = 1, HOME = 2, BENCH = 4 }

const SECTION := "keys"
## I comandi che si rimappano, nell'ordine in cui si vedono, e dove si usano.
const ACTIONS := {
	"move_forward": DAY | HOME, "move_back": DAY | HOME,
	"move_left": DAY | HOME, "move_right": DAY | HOME,
	"sprint": DAY | HOME, "jump": DAY | HOME, "crouch": DAY | HOME,
	"interact": DAY | HOME | BENCH, "grab": DAY | HOME,
	"vacuum": DAY, "grenade": DAY, "glasses": DAY | HOME, "coin": DAY | HOME,
	"tablet": DAY | HOME, "note": DAY | HOME,
	"bundle_previous": DAY | HOME, "bundle_next": DAY | HOME,
	"build_place": HOME, "rotate": HOME, "put_away": DAY | HOME, "build_remove": HOME,
	"burst": BENCH, "auto_open": BENCH, "pause": DAY | HOME | BENCH,
}
## Al banco il pulsante sinistro strappa la bustina: non è un comando che si cambia, ma chi gli
## finisce sopra va segnalato.
const BENCH_TEAR := "bench_tear"
const BENCH_TEAR_INPUT := "mouse:1"
## I pulsanti del mouse che si possono scegliere per tutti i comandi.
const MOUSE_BUTTONS: Array[int] = [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE,
		MOUSE_BUTTON_XBUTTON1, MOUSE_BUTTON_XBUTTON2]
## La rotella non si tiene premuta: va solo ai comandi che vanno a scatti.
const WHEEL: Array[int] = [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]
const WHEEL_ACTIONS: Array[String] = ["bundle_previous", "bundle_next"]

## Comando -> i suoi tasti scritti come testo; accovacciarsi ne ha due.
var _inputs := {}


func _init() -> void:
	reset()


## Torna ai tasti di partenza.
func reset() -> void:
	for action: String in ACTIONS:
		_inputs[action] = defaults(action)


## I tasti di partenza di `action`, da `project.godot`.
static func defaults(action: String) -> PackedStringArray:
	var out := PackedStringArray()
	var setting: Dictionary = ProjectSettings.get_setting("input/" + action, {})
	for event: InputEvent in setting.get("events", []):
		out.append(encode(event))
	return out


## I tasti di `action` adesso.
func inputs(action: String) -> PackedStringArray:
	return _inputs.get(action, PackedStringArray())


func is_default() -> bool:
	return ACTIONS.keys().all(func(action: String) -> bool: return inputs(action) == defaults(action))


## Se `input` è un tasto che `action` può avere.
static func accepts(action: String, input: String) -> bool:
	var event := decode(input)
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index in WHEEL:
		return action in WHEEL_ACTIONS
	return event != null


## Mette `input` al posto del tasto numero `slot` di `action`. False, senza cambiare niente, se il
## comando, il posto o il tasto non esistono.
func rebind(action: String, slot: int, input: String) -> bool:
	if not ACTIONS.has(action) or slot < 0 or slot >= inputs(action).size() or not accepts(action, input):
		return false
	var changed := inputs(action).duplicate()
	changed[slot] = input
	_inputs[action] = changed
	return true


## I comandi che si scontrano col tasto numero `slot` di `action`: stesso tasto, e si usano nello
## stesso posto. Può esserci `BENCH_TEAR`.
func conflicts(action: String, slot: int) -> Array[String]:
	var out: Array[String] = []
	var input := inputs(action)[slot]
	for other: String in ACTIONS:
		if other != action and ACTIONS[other] & ACTIONS[action] and input in inputs(other):
			out.append(other)
	if input == BENCH_TEAR_INPUT and ACTIONS[action] & BENCH:
		out.append(BENCH_TEAR)
	return out


## Se c'è almeno uno scontro.
func has_conflicts() -> bool:
	for action: String in ACTIONS:
		for slot in inputs(action).size():
			if not conflicts(action, slot).is_empty():
				return true
	return false


## Mette i tasti nell'Input Map. Un tasto tenuto premuto mentre cambia si considera lasciato.
func apply() -> void:
	for action: String in ACTIONS:
		var now := PackedStringArray()
		for event in InputMap.action_get_events(action):
			now.append(encode(event))
		if now == inputs(action):
			continue
		Input.action_release(action)
		InputMap.action_erase_events(action)
		for input in inputs(action):
			InputMap.action_add_event(action, decode(input))


## Rilegge i comandi cambiati. Uno rovinato, o con un numero di tasti sbagliato, resta quello di
## partenza.
func load_from(cfg: ConfigFile) -> void:
	reset()
	for action: String in ACTIONS:
		if not cfg.has_section_key(SECTION, action):
			continue
		var saved: Variant = cfg.get_value(SECTION, action)
		if not (saved is PackedStringArray or saved is Array) or saved.size() != inputs(action).size():
			continue
		var good := true
		for input: Variant in saved:
			good = good and input is String and accepts(action, input)
		if good:
			_inputs[action] = PackedStringArray(saved)


## Scrive solo i comandi cambiati.
func save_to(cfg: ConfigFile) -> void:
	for action: String in ACTIONS:
		if inputs(action) != defaults(action):
			cfg.set_value(SECTION, action, inputs(action))


## Il testo di un tasto; vuoto se non si può usare per un comando (un controller).
static func encode(event: InputEvent) -> String:
	if event is InputEventKey:
		var key := event as InputEventKey
		var code := key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode
		return "key:%d" % code if code != KEY_NONE else ""
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index in MOUSE_BUTTONS + WHEEL:
		return "mouse:%d" % (event as InputEventMouseButton).button_index
	return ""


## Il tasto scritto in `input`; null se il testo non vuol dire niente.
static func decode(input: String) -> InputEvent:
	var parts := input.split(":")
	if parts.size() != 2 or not parts[1].is_valid_int():
		return null
	var code := parts[1].to_int()
	if parts[0] == "key" and code > 0:
		var key := InputEventKey.new()
		key.device = -1
		key.physical_keycode = code as Key
		return key
	if parts[0] == "mouse" and code in MOUSE_BUTTONS + WHEEL:
		var button := InputEventMouseButton.new()
		button.device = -1
		button.button_index = code as MouseButton
		return button
	return null
