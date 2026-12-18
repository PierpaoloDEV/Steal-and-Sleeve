extends Node
## Impostazioni comuni alle 3 partite, in un file a parte (SPEC §12.2).
## Per ora solo la lingua: quella del sistema, se è tra quelle del gioco, altrimenti l'inglese.

const PATH := "user://settings.cfg"
const LANGUAGES: PackedStringArray = ["it", "en", "es", "fr", "de", "pt_BR"]
const FALLBACK_LANGUAGE := "en"

var language := ""


func _ready() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) == OK:
		language = cfg.get_value("general", "language", "")
	if language.is_empty():
		language = pick_language(OS.get_locale())
	TranslationServer.set_locale(language)


## Cambia lingua subito e la ricorda.
func set_language(code: String) -> void:
	language = code if code in LANGUAGES else FALLBACK_LANGUAGE
	TranslationServer.set_locale(language)
	var cfg := ConfigFile.new()
	cfg.load(PATH)
	cfg.set_value("general", "language", language)
	cfg.save(PATH)


## Sceglie la lingua del gioco a partire da quella del sistema ("pt_BR", "it_IT", "de"…).
static func pick_language(system_locale: String) -> String:
	if system_locale in LANGUAGES:
		return system_locale
	if system_locale.begins_with("pt"):
		return "pt_BR"
	var base := system_locale.get_slice("_", 0)
	return base if base in LANGUAGES else FALLBACK_LANGUAGE
