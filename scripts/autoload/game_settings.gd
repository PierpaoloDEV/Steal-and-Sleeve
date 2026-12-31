class_name GameSettings
extends RefCounted
## I valori delle impostazioni (SPEC §10.2), comuni alle 3 partite e scritti in un file a
## parte (§12.5). Qui ci sono solo i valori, i limiti e il file: chi li applica al gioco è
## l'autoload `Settings`. Ogni voce sta in una scheda, che è anche la sua sezione nel file.

## Le schede delle impostazioni, nell'ordine in cui si vedono.
const TABS: PackedStringArray = ["general", "audio", "video", "controls", "accessibility"]
## La sezione delle voci che si ricordano ma non si vedono in nessuna scheda.
const HIDDEN := "hidden"
const LANGUAGES: PackedStringArray = ["it", "en", "es", "fr", "de", "pt_BR"]
const RESOLUTIONS: PackedStringArray = ["1280x720", "1600x900", "1920x1080", "2560x1440"]
## 0 vuol dire senza limite.
const FPS_LIMITS: Array[int] = [0, 30, 60, 120, 144, 240]
## Bassa, media, alta.
const QUALITIES: Array[int] = [0, 1, 2]
## Le ombre: spente, ridotte (non quelle di chi si muove, `MovingShadow`), complete.
const SHADOWS_OFF := 0
const SHADOWS_REDUCED := 1
const SHADOWS_FULL := 2
const SHADOWS: Array[int] = [SHADOWS_OFF, SHADOWS_REDUCED, SHADOWS_FULL]
## Le rarità dove può fermarsi la raffica: Rara, Ultra rara, Segreta, Leggendaria.
const BURST_STOPS: Array[int] = [2, 3, 4, 5]

## Ogni voce: scheda, valore di partenza e, per i numeri, i limiti e il passo; per le scelte,
## la lista. L'ordine è quello in cui si vedono nella scheda.
const FIELDS := {
	"language": {"tab": "general", "default": "", "choices": LANGUAGES},
	# La raffica al banco da lavoro si ferma da questa rarità in su (§6.2): da Rara a
	# Leggendaria, all'inizio Ultra rara. È un `CardSetData.Rarity`.
	"burst_stop": {"tab": "general", "default": PackOpening.DEFAULT_BURST_STOP,
			"choices": BURST_STOPS},
	# L'apertura automatica al banco (§6.2): si accende anche col suo tasto, da seduti.
	"auto_open": {"tab": "general", "default": false},
	# Se il suo suggerimento è già comparso: si ricorda ma non è una voce da mostrare.
	"auto_open_tip": {"tab": HIDDEN, "default": false},
	"master_volume": {"tab": "audio", "default": 0.8, "min": 0.0, "max": 1.0, "step": 0.05},
	"music_volume": {"tab": "audio", "default": 0.7, "min": 0.0, "max": 1.0, "step": 0.05},
	"effects_volume": {"tab": "audio", "default": 1.0, "min": 0.0, "max": 1.0, "step": 0.05},
	"voices_volume": {"tab": "audio", "default": 1.0, "min": 0.0, "max": 1.0, "step": 0.05},
	"fullscreen": {"tab": "video", "default": false},
	"resolution": {"tab": "video", "default": "1280x720", "choices": RESOLUTIONS},
	"vsync": {"tab": "video", "default": true},
	"max_fps": {"tab": "video", "default": 0, "choices": FPS_LIMITS},
	# -1: non ancora scelta, la decide `Settings` dalla scheda video (`VideoCard`).
	"quality": {"tab": "video", "default": -1, "choices": QUALITIES},
	# -1: non ancora scelte, partono come la qualità.
	"shadows": {"tab": "video", "default": -1, "choices": SHADOWS},
	"fov": {"tab": "video", "default": 75, "min": 70, "max": 100, "step": 1},
	"mouse_sensitivity": {"tab": "controls", "default": 1.0, "min": 0.25, "max": 3.0, "step": 0.05},
	"invert_y": {"tab": "controls", "default": false},
	"ui_scale": {"tab": "accessibility", "default": 1.0, "min": 1.0, "max": 1.5, "step": 0.1},
	"sound_captions": {"tab": "accessibility", "default": false},
	"voice_captions": {"tab": "accessibility", "default": false},
	"crosshair_always": {"tab": "accessibility", "default": true},
	"head_bob": {"tab": "accessibility", "default": true},
	"camera_shake": {"tab": "accessibility", "default": true},
	# Il video dietro al menu principale; spento resta un'immagine ferma (`MenuBackdrop`).
	"menu_motion": {"tab": "accessibility", "default": true},
	"reduce_flashes": {"tab": "accessibility", "default": false},
	# "Premi una volta invece di tenere premuto", un'azione alla volta (`PressOnce`).
	"once_steal": {"tab": "accessibility", "default": false},
	"once_vacuum": {"tab": "accessibility", "default": false},
	"once_grenade": {"tab": "accessibility", "default": false},
	"once_burst": {"tab": "accessibility", "default": false},
	"once_belts": {"tab": "accessibility", "default": false},
	"once_sprint": {"tab": "accessibility", "default": false},
	"once_crouch": {"tab": "accessibility", "default": false},
	"once_skip": {"tab": "accessibility", "default": false},
}

## I tasti dei comandi (§10.1), nella loro sezione dello stesso file.
var keys := KeyBindings.new()

var _values := {}


func _init() -> void:
	for key: String in FIELDS:
		_values[key] = FIELDS[key].default


## Le voci della scheda `tab`, in ordine.
static func keys_in(tab: String) -> Array[String]:
	var keys: Array[String] = []
	for key: String in FIELDS:
		if FIELDS[key].tab == tab:
			keys.append(key)
	return keys


func has(key: String) -> bool:
	return FIELDS.has(key)


func get_value(key: String) -> Variant:
	return _values.get(key)


## Cambia una voce. I numeri finiscono dentro i loro limiti; una scelta che non è nella lista,
## un tipo sbagliato o una voce che non esiste vengono rifiutati (false) e non cambia niente.
func set_value(key: String, value: Variant) -> bool:
	if not FIELDS.has(key):
		return false
	var field: Dictionary = FIELDS[key]
	var default: Variant = field.default
	if field.has("choices"):
		if typeof(value) == TYPE_FLOAT and typeof(default) == TYPE_INT and value == floorf(value):
			value = int(value)
		if typeof(value) != typeof(default) or not value in field.choices:
			return false
	elif default is bool:
		if not value is bool:
			return false
	elif default is int:
		if not (value is int or value is float):
			return false
		value = clampi(roundi(value), field.min, field.max)
	elif default is float:
		if not (value is int or value is float):
			return false
		value = clampf(float(value), field.min, field.max)
	_values[key] = value
	return true


## Rilegge il file `path`. Le voci che mancano o sono sbagliate restano come sono.
func load(path: String) -> void:
	var cfg := ConfigFile.new()
	if cfg.load(path) != OK:
		return
	for key: String in FIELDS:
		var section: String = FIELDS[key].tab
		if cfg.has_section_key(section, key):
			set_value(key, cfg.get_value(section, key))
	keys.load_from(cfg)


## Scrive tutte le voci nel file `path`.
func save(path: String) -> Error:
	var cfg := ConfigFile.new()
	for key: String in FIELDS:
		cfg.set_value(FIELDS[key].tab, key, _values[key])
	keys.save_to(cfg)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	return cfg.save(path)
