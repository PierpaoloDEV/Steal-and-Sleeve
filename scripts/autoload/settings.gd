extends Node
## Impostazioni comuni alle 3 partite, in un file a parte (SPEC §10.2, §12.5): le tiene un
## `GameSettings` e qui si applicano al gioco (lingua, volumi dei bus audio, finestra, fps,
## qualità, scala dell'interfaccia). Campo visivo e mouse li legge il giocatore, che ascolta
## `changed`. La lingua di partenza è quella del sistema, se è tra quelle del gioco, altrimenti
## l'inglese; la qualità di partenza la sceglie la scheda video (`VideoCard`).

## È cambiata la voce `key`; `KEYS` se sono cambiati i tasti dei comandi.
signal changed(key: String)

const KEYS := "keys"

const LANGUAGES := GameSettings.LANGUAGES
const FALLBACK_LANGUAGE := "en"
## I bus audio di ogni volume (`default_bus_layout.tres`).
const BUSES := {
	"master_volume": "Master", "music_volume": "Music", "effects_volume": "Effects",
	"voices_volume": "Voices",
}
## Per qualità bassa, media e alta: quanto è fine l'immagine 3D e l'antialiasing.
const QUALITY_SCALE: Array[float] = [0.7, 0.85, 1.0]
const QUALITY_MSAA: Array[int] = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X]
## Bordi netti alle ombre in Bassa, morbidi nelle altre (SPEC §12.6).
const QUALITY_SHADOWS: Array[int] = [RenderingServer.SHADOW_QUALITY_HARD, RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		RenderingServer.SHADOW_QUALITY_SOFT_LOW]
## Quanto è grande l'immagine con le ombre delle lampade, quella di partenza di Godot.
const LAMP_SHADOW_ATLAS := 4096

## Il file; i test lo cambiano per non toccare quello vero.
var path := "user://settings.cfg"
var values := GameSettings.new()
## La lingua in uso, sempre una di `LANGUAGES`.
var language: String:
	get:
		return values.get_value("language")


func _ready() -> void:
	values.load(path)
	if (values.get_value("language") as String).is_empty():
		values.set_value("language", pick_language(OS.get_locale()))
	fill_quality(values, VideoCard.quality_here())
	for key: String in GameSettings.FIELDS:
		_apply(key)
	values.keys.apply()


## Mette in `settings` la qualità `quality` se non ce n'è ancora una: quella nel file non si tocca.
static func fill_quality(settings: GameSettings, quality: int) -> void:
	if not settings.get_value("quality") in GameSettings.QUALITIES:
		settings.set_value("quality", quality)
	if not settings.get_value("shadows") in GameSettings.SHADOWS:
		settings.set_value("shadows", settings.get_value("quality"))


## I tasti dei comandi (§10.1); per cambiarli `rebind` e `reset_keys`.
func keys() -> KeyBindings:
	return values.keys


## Cambia il tasto numero `slot` del comando `action`, da subito, e lo ricorda. False se non va bene.
func rebind(action: String, slot: int, input: String) -> bool:
	if not values.keys.rebind(action, slot, input):
		return false
	_keys_changed()
	return true


## Rimette i tasti di partenza.
func reset_keys() -> void:
	values.keys.reset()
	_keys_changed()


func _keys_changed() -> void:
	values.keys.apply()
	values.save(path)
	changed.emit(KEYS)


func get_value(key: String) -> Variant:
	return values.get_value(key)


## Cambia una voce, la applica subito e la ricorda. False se il valore non va bene.
func set_value(key: String, value: Variant) -> bool:
	if not values.set_value(key, value):
		return false
	_apply(key)
	values.save(path)
	changed.emit(key)
	return true


## Cambia lingua subito e la ricorda.
func set_language(code: String) -> void:
	set_value("language", code if code in LANGUAGES else FALLBACK_LANGUAGE)


## Sceglie la lingua del gioco a partire da quella del sistema ("pt_BR", "it_IT", "de"…).
static func pick_language(system_locale: String) -> String:
	if system_locale in LANGUAGES:
		return system_locale
	if system_locale.begins_with("pt"):
		return "pt_BR"
	var base := system_locale.get_slice("_", 0)
	return base if base in LANGUAGES else FALLBACK_LANGUAGE


## La sensibilità del mouse del giocatore, in radianti per pixel.
func mouse_radians_per_pixel(base: float) -> float:
	return base * float(values.get_value("mouse_sensitivity"))


func _apply(key: String) -> void:
	var value: Variant = values.get_value(key)
	if BUSES.has(key):
		_set_bus_volume(BUSES[key], value)
		return
	match key:
		"language":
			TranslationServer.set_locale(value)
		"max_fps":
			Engine.max_fps = value
		"quality":
			get_tree().root.scaling_3d_scale = QUALITY_SCALE[value]
			get_tree().root.msaa_3d = QUALITY_MSAA[value] as Viewport.MSAA
			var shadows := QUALITY_SHADOWS[value] as RenderingServer.ShadowQuality
			RenderingServer.directional_soft_shadow_filter_set_quality(shadows)
			RenderingServer.positional_soft_shadow_filter_set_quality(shadows)
		"shadows":
			# Senza atlante le lampade non disegnano ombre; quella del sole la spegne `CityLighting`.
			get_tree().root.positional_shadow_atlas_size = LAMP_SHADOW_ATLAS if has_shadows() else 0
		"ui_scale":
			get_tree().root.content_scale_factor = value
		"fullscreen", "resolution":
			_apply_window()
		"vsync":
			if _has_window():
				DisplayServer.window_set_vsync_mode(
						DisplayServer.VSYNC_ENABLED if value else DisplayServer.VSYNC_DISABLED)


## Se la qualità scelta accende occlusione, luce rimbalzata e bagliore: in Bassa no (guida di stile §6).
func has_effects() -> bool:
	return values.get_value("quality") > 0


## Se sole e lampade fanno ombra.
func has_shadows() -> bool:
	return values.get_value("shadows") != GameSettings.SHADOWS_OFF


func _apply_window() -> void:
	if not _has_window():
		return
	if values.get_value("fullscreen"):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		return
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	var parts := (values.get_value("resolution") as String).split("x")
	var wanted := Vector2i(int(parts[0]), int(parts[1]))
	var screen := DisplayServer.screen_get_usable_rect().size
	var window := Vector2i(mini(wanted.x, screen.x), mini(wanted.y, screen.y))
	DisplayServer.window_set_size(window)
	DisplayServer.window_set_position(DisplayServer.screen_get_usable_rect().position + (screen - window) / 2)


## Nei test (headless) e dentro l'editor non si tocca la finestra.
func _has_window() -> bool:
	return DisplayServer.get_name() != "headless" and not Engine.is_embedded_in_editor()


func _set_bus_volume(bus_name: String, linear: float) -> void:
	var bus := AudioServer.get_bus_index(bus_name)
	if bus < 0:
		bus = AudioServer.bus_count
		AudioServer.add_bus(bus)
		AudioServer.set_bus_name(bus, bus_name)
		AudioServer.set_bus_send(bus, "Master")
	AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(linear, 0.0001)))
	AudioServer.set_bus_mute(bus, linear <= 0.0)
