extends Node
## Prepara e tiene in memoria le immagini delle carte (SPEC §7.2, §12.4).
##
## Le illustrazioni disegnate stanno in `ILLUSTRATIONS` (`illustration_path`) e si caricano in
## sottofondo; per le carte che non ce l'hanno la creatura si fotografa in `creature_studio.tscn`.
## Ogni carta si prepara una volta sola: l'illustrazione o la foto dentro la
## faccia `card_face.tscn`, in due `SubViewport` uno dentro l'altro. Ne escono:
## - la **grande** (512×716, con mipmap), per la carta in mano, l'Album, gli espositori e
##   l'asta: `big_texture(card)`. Ne restano al massimo 64, poi si butta la usata meno di
##   recente;
## - la **piccola** (128×178), uno strato della pila `small_cards` (`Texture2DArray`), per
##   nastri, vassoi, cassette e mazzetti: `small_layer(card)`.
## Le immagini si preparano in sottofondo, una carta ogni 2 fotogrammi al massimo, a tappe
## perché nessun fotogramma rallenti: la foto, la lettura dalla scheda video (asincrona),
## rimpicciolimento e mipmap (in un thread), il caricamento delle texture. Finché una carta
## non è pronta, si ha la sua **faccia semplificata** (colore della rarità, cornice e stelle):
## la grande è una texture per rarità, a metà risoluzione, la piccola sono i primi 6 strati.
## Quando un'immagine è pronta parte `art_ready`. Niente si salva su disco: dopo un
## caricamento le immagini si rifanno.
## Senza scheda video (i test, `--headless`) non si fotografa niente e le richieste restano
## in coda.
##
## Prepara anche la **faccia della bustina** di ogni set (§7.2): la confezione dello stile del
## set (`pack_face.tscn`) con una sua creatura, fotografata una volta sola e stesa sulle due
## facce della bustina 3D da `pack_material(card_set)`, condiviso da tutte le sue bustine.
## Finché non è pronta, la bustina ha il colore principale del set.

## Un'immagine è pronta: chi mostra la carta con chiave `key` (`Card.art_key()`) la riprenda.
signal art_ready(key: String)

## Le illustrazioni disegnate della §7.2, una cartella per set: "set_con/083.webp" e, se la creatura
## esce dalla finestra, "set_con/083_out.webp" con la sola creatura.
const ILLUSTRATIONS := "res://assets/cards/"
const FACE_SCENE := preload("res://scenes/ui/visual/card_face.tscn")
const STUDIO_SCENE := preload("res://scenes/ui/visual/creature_studio.tscn")
const PACK_FACE_SCENE := preload("res://scenes/ui/visual/pack_face.tscn")
const PACK_SHADER := preload("res://assets/shaders/pack_face.gdshader")
## La faccia della bustina, con le proporzioni della bustina (15 × 22 cm).
const PACK_FACE_SIZE := Vector2i(512, 752)
const BIG_SIZE := Vector2i(512, 716)
const SMALL_SIZE := Vector2i(128, 178)
## Fotogrammi tra una carta e l'altra (§12.4): la preparazione non si sente.
const FRAMES_PER_CARD := 2
## Le facce semplificate grandi si tengono a metà risoluzione: durano poco.
const PLACEHOLDER_SIZE := Vector2i(256, 358)

## La pila delle carte piccole: lo strato di una carta lo dà `small_layer(card)`. Ha subito
## tutti i suoi strati (~160 MB): allargarla dopo vorrebbe dire rileggerla tutta.
var small_cards: Texture2DArray
## Quante carte sono state fotografate e quanto lavoro sul thread principale è costata
## ciascuna in media, in millisecondi (montare la creatura, caricare le texture).
var rendered := 0
var average_ms := 0.0

var _cache := CardArtCache.new()
var _enabled := false
var _placeholders: Array[Texture2D] = []
var _face_viewport: SubViewport
var _studio_viewport: SubViewport
var _face: CardFace
var _studio: CreatureStudio
var _device: RenderingDevice
## Una foto sta occupando i viewport.
var _shooting := false
var _next_frame := 0
## La prossima carta e i suoi file (`_illustrations`), che arrivano dal disco mentre si prepara
## quella prima.
var _waiting: CardArtCache.Job
var _waiting_files: Array[String] = []
## Le carte fotografate che stanno finendo le loro tappe.
var _flights: Array[Flight] = []
## I materiali delle bustine, uno per set (`_pack_key`), e i set la cui faccia va fotografata.
var _pack_materials := {}
var _pack_sets := {}
var _pack_queue: Array[CardSetData] = []
var _pack_viewport: SubViewport
var _pack_face: PackFace


func _ready() -> void:
	_enabled = DisplayServer.get_name() != "headless"
	if not _enabled:
		return
	_device = RenderingServer.get_rendering_device()
	_face_viewport = SubViewport.new()
	_face_viewport.name = "Face"
	_face_viewport.size = BIG_SIZE
	_face_viewport.transparent_bg = true
	_face_viewport.disable_3d = true
	_face_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_face_viewport)
	_face = FACE_SCENE.instantiate()
	_face_viewport.add_child(_face)
	# lo studio sta dentro la faccia: un viewport figlio si disegna prima del padre, così
	# nello stesso fotogramma la faccia trova la foto già fatta
	_studio_viewport = SubViewport.new()
	_studio_viewport.name = "Studio"
	_studio_viewport.size = BIG_SIZE
	_studio_viewport.own_world_3d = true
	_studio_viewport.msaa_3d = Viewport.MSAA_4X
	_studio_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_face_viewport.add_child(_studio_viewport)
	_studio = STUDIO_SCENE.instantiate()
	_studio_viewport.add_child(_studio)
	var blank := Image.create_empty(SMALL_SIZE.x, SMALL_SIZE.y, true, Image.FORMAT_RGBA8)
	var layers: Array[Image] = []
	for i in CardArtCache.PLACEHOLDER_LAYERS + CardArtCache.SMALL_LIMIT:
		layers.append(blank)
	small_cards = Texture2DArray.new()
	small_cards.create_from_images(layers)
	_make_placeholders()


## Cambiata la lingua si rifanno le facce col testo leggibile: carte grandi e bustine.
func _notification(what: int) -> void:
	if what != NOTIFICATION_TRANSLATION_CHANGED or not _enabled:
		return
	_cache.redo_big()
	_pack_queue.assign(_pack_sets.values())


## La carta grande da mostrare per `card`: la sua immagine, o la faccia semplificata della
## sua rarità mentre la si prepara (null senza scheda video).
func big_texture(card: Card) -> Texture2D:
	var texture := _cache.big(card.art_key())
	if texture != null:
		return texture
	_cache.request(card, true)
	if card.rarity() < _placeholders.size():
		return _placeholders[card.rarity()]
	return null


## Lo strato di `small_cards` da mostrare per `card`: il suo, o quello della faccia
## semplificata della sua rarità mentre la si prepara.
func small_layer(card: Card) -> int:
	var layer := _cache.small_layer(card.art_key())
	if layer >= 0:
		return layer
	_cache.request(card, false)
	return card.rarity()


## Il materiale delle bustine del set `card_set` (§7.2), lo stesso per tutte: la confezione
## del suo stile sulle due facce, il colore principale sui bordi. La faccia si prepara la
## prima volta che lo si chiede; fino ad allora (e senza scheda video) c'è solo il colore.
func pack_material(card_set: CardSetData) -> ShaderMaterial:
	var key := _pack_key(card_set)
	if _pack_materials.has(key):
		return _pack_materials[key]
	var material := ShaderMaterial.new()
	material.shader = PACK_SHADER
	material.set_shader_parameter("edge_color", card_set.pack_color())
	_pack_materials[key] = material
	_pack_sets[key] = card_set
	_pack_queue.append(card_set)
	return material


## Se la faccia della bustina di `card_set` è pronta.
func is_pack_ready(card_set: CardSetData) -> bool:
	var material: ShaderMaterial = _pack_materials.get(_pack_key(card_set))
	return material != null and material.get_shader_parameter("has_face") == 1.0


static func _pack_key(card_set: CardSetData) -> String:
	var place := card_set.place.id if card_set.place != null else ""
	return "%s/%s/%d/%d" % [card_set.id, place, card_set.level, card_set.card_seed]


## Prepara subito, grandi, le carte `cards`: quelle di una bustina quando arriva in mano
## (il contenuto si sa da quando è comparsa sullo scaffale), così all'apertura sono pronte.
func prepare(cards: Array[Card]) -> void:
	for i in range(cards.size() - 1, -1, -1):
		_cache.request(cards[i], true, true)


## Se l'immagine di `card` è pronta, grande se `big`.
func is_ready(card: Card, big := true) -> bool:
	if big:
		return _cache.big(card.art_key()) != null
	return _cache.small_layer(card.art_key()) >= 0


## Quante carte aspettano di essere preparate o finite.
func pending() -> int:
	return _cache.pending() + _flights.size() + (0 if _waiting == null else 1)


func _process(_delta: float) -> void:
	if not _enabled:
		return
	_finish_flights()
	if _waiting == null:
		_waiting = _cache.next_job()
		if _waiting != null:
			_waiting_files = _illustrations(_waiting.card)
			for path in _waiting_files:
				ResourceLoader.load_threaded_request(path)
	if _shooting or Engine.get_process_frames() < _next_frame:
		return
	if not _pack_queue.is_empty():
		_shoot_pack(_pack_queue.pop_front())
		return
	if _waiting != null and _waiting_files.all(func(path: String) -> bool:
			return ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_IN_PROGRESS):
		var job := _waiting
		_waiting = null
		_shoot(job, _waiting_files)


## Il file dell'illustrazione disegnata di una carta, che può non esserci ancora: la scena intera o,
## con `overflow`, la sola creatura che esce dalla finestra. Nella cartella c'è "set_" perché su
## Windows "con" è un nome riservato.
static func illustration_path(card_set: CardSetData, index: int, overflow := false) -> String:
	return "%sset_%s/%03d%s.webp" % [ILLUSTRATIONS, card_set.id.to_lower(), index + 1, "_out" if overflow else ""]


## I file da caricare per `card`: nessuno se non è ancora disegnata.
static func _illustrations(card: Card) -> Array[String]:
	var out: Array[String] = []
	for overflow: bool in [false, true]:
		var path := illustration_path(card.card_set, card.index, overflow)
		if ResourceLoader.exists(path):
			out.append(path)
	return out


## Prima tappa: monta creatura e faccia, le fa disegnare al prossimo fotogramma e ne chiede
## l'immagine alla scheda video.
func _shoot(job: CardArtCache.Job, files: Array[String]) -> void:
	_shooting = true
	var start := Time.get_ticks_usec()
	var card := job.card
	_face.drawn = not files.is_empty()
	_face.overflow = ResourceLoader.load_threaded_get(files[1]) as Texture2D if files.size() > 1 else null
	if _face.drawn:
		_face.art = ResourceLoader.load_threaded_get(files[0])
	else:
		_studio.show_recipe(CreatureRecipe.for_card(card.card_set, card.index), card.full_art,
				float(BIG_SIZE.y) / BIG_SIZE.x)
		_face.art = _studio_viewport.get_texture()
		_studio_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	_face.show_card(card)
	var flight := Flight.new()
	flight.job = job
	flight.language = TranslationServer.get_locale()
	flight.work_usec = Time.get_ticks_usec() - start
	_flights.append(flight)
	_face_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	_read(flight)
	_shooting = false
	_next_frame = Engine.get_process_frames() + FRAMES_PER_CARD


## La faccia della bustina di `card_set`: l'illustrazione della sua prima Leggendaria, o la foto
## della creatura, poi la confezione intorno. Succede una volta per set, quindi le immagini si leggono senza
## tappe.
func _shoot_pack(card_set: CardSetData) -> void:
	_shooting = true
	if _pack_viewport == null:
		_pack_viewport = SubViewport.new()
		_pack_viewport.name = "PackFace"
		_pack_viewport.size = PACK_FACE_SIZE
		_pack_viewport.disable_3d = true
		_pack_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
		add_child(_pack_viewport)
		_pack_face = PACK_FACE_SCENE.instantiate()
		_pack_viewport.add_child(_pack_face)
	var index := card_set.first_index(CardSetData.Rarity.LEGENDARY)
	var art: Texture2D
	var path := illustration_path(card_set, index)
	if ResourceLoader.exists(path):
		ResourceLoader.load_threaded_request(path)
		while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			await get_tree().process_frame
		art = ResourceLoader.load_threaded_get(path)
	else:
		_studio.show_recipe(CreatureRecipe.for_card(card_set, index), false, float(BIG_SIZE.y) / BIG_SIZE.x)
		_studio_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		art = ImageTexture.create_from_image(_studio_viewport.get_texture().get_image())
	_pack_face.show_set(card_set, art)
	_pack_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	var image := _pack_viewport.get_texture().get_image()
	image.convert(Image.FORMAT_RGBA8)
	image.generate_mipmaps()
	var material: ShaderMaterial = _pack_materials[_pack_key(card_set)]
	material.set_shader_parameter("face", ImageTexture.create_from_image(image))
	material.set_shader_parameter("has_face", 1.0)
	_shooting = false
	_next_frame = Engine.get_process_frames() + FRAMES_PER_CARD


## Seconda tappa: legge l'immagine. Con Vulkan o D3D la copia arriva qualche fotogramma
## dopo senza fermare niente; altrimenti la si aspetta.
func _read(flight: Flight) -> void:
	var texture := RenderingServer.texture_get_rd_texture(_face_viewport.get_texture().get_rid()) \
			if _device != null else RID()
	if texture.is_valid() and _device.texture_get_format(texture).format == RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM:
		_device.texture_get_data_async(texture, 0, func(data: PackedByteArray) -> void:
			_process_image(flight, Image.create_from_data(BIG_SIZE.x, BIG_SIZE.y, false, Image.FORMAT_RGBA8, data)))
	else:
		var image := _face_viewport.get_texture().get_image()
		image.convert(Image.FORMAT_RGBA8)
		_process_image(flight, image)


## Terza tappa, in un thread: la piccola e le mipmap.
func _process_image(flight: Flight, image: Image) -> void:
	flight.image = image
	flight.task = WorkerThreadPool.add_task(_prepare_images.bind(flight), false, "Immagini di una carta")


static func _prepare_images(flight: Flight) -> void:
	var small := flight.image.duplicate() as Image
	small.resize(SMALL_SIZE.x, SMALL_SIZE.y, Image.INTERPOLATE_CUBIC)
	small.generate_mipmaps()
	flight.small = small
	if flight.job.big:
		flight.image.generate_mipmaps()


## Ultima tappa, sul thread principale: carica le texture delle carte pronte, una per
## fotogramma.
func _finish_flights() -> void:
	for flight in _flights:
		if flight.task < 0 or not WorkerThreadPool.is_task_completed(flight.task):
			continue
		WorkerThreadPool.wait_for_task_completion(flight.task)
		_flights.erase(flight)
		var start := Time.get_ticks_usec()
		var key := flight.job.key
		small_cards.update_layer(flight.small, _cache.take_layer(key))
		if flight.job.big:
			# Rifatta in un'altra lingua, si riscrive la stessa texture: chi la mostra non se ne accorge.
			var texture := _cache.big(key) as ImageTexture
			if texture != null:
				texture.update(flight.image)
			else:
				texture = ImageTexture.create_from_image(flight.image)
			_cache.store_big(key, texture, flight.job.card)
			if flight.language != TranslationServer.get_locale():
				_cache.redo(key)
		_record(flight.work_usec + Time.get_ticks_usec() - start)
		art_ready.emit(key)
		return


## Le facce semplificate delle 6 rarità, grandi e nei primi strati delle piccole: sono le prime
## cose che si fotografano, all'avvio.
func _make_placeholders() -> void:
	_shooting = true
	_face.art = null
	for rarity in CardSetData.Rarity.size():
		_face.show_placeholder(rarity)
		_face_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var image := _face_viewport.get_texture().get_image()
		image.convert(Image.FORMAT_RGBA8)
		var small := image.duplicate() as Image
		small.resize(SMALL_SIZE.x, SMALL_SIZE.y, Image.INTERPOLATE_CUBIC)
		small.generate_mipmaps()
		small_cards.update_layer(small, rarity)
		image.resize(PLACEHOLDER_SIZE.x, PLACEHOLDER_SIZE.y, Image.INTERPOLATE_CUBIC)
		image.generate_mipmaps()
		_placeholders.append(ImageTexture.create_from_image(image))
	_shooting = false


func _record(usec: int) -> void:
	rendered += 1
	average_ms += (usec / 1000.0 - average_ms) / rendered


## Una carta fotografata, tra una tappa e l'altra.
class Flight:
	extends RefCounted
	var job: CardArtCache.Job
	## La lingua in cui è scritta.
	var language := ""
	var work_usec := 0
	var image: Image
	var small: Image
	## Il compito nel `WorkerThreadPool`, -1 finché l'immagine non è arrivata.
	var task := -1
