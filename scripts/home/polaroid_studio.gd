class_name PolaroidStudio
extends Node
## Sviluppa le Polaroid (SPEC §2.3): monta la scena in posa di ognuna (`PolaroidSet`) in un mondo
## tutto suo, la fotografa una volta e tiene l'immagine finché dura la partita. Su disco non va
## niente: dopo un caricamento si rifanno, come le carte.
## Una per volta e in sottofondo: si monta la scena, si aspettano le carte e che i personaggi
## prendano la posa, si scatta e si smonta. Quando è pronta parte `developed`.
## Senza scheda video (i test, `--headless`) non fotografa: `texture` resta null.

## La foto `photo` è pronta: la dà `texture(photo)`.
signal developed(photo: Polaroid)

## L'immagine, senza il bordo bianco.
const SIZE := Vector2i(640, 640)
## Il tempo perché i personaggi prendano la posa; coi fuochi, perché si aprano.
const POSE_SECONDS := 0.45
const FIREWORK_SECONDS := 0.75
## Oltre questo non si aspettano più le immagini delle carte: si scatta con quelle che ci sono.
const CARDS_SECONDS := 6.0

var _textures := {}
var _queue: Array[Polaroid] = []
var _viewport: SubViewport
var _set: PolaroidSet
var _run: Run
var _shooting: Polaroid
var _waited := 0.0
var _enabled := false


func setup(run: Run) -> void:
	_run = run
	process_mode = Node.PROCESS_MODE_ALWAYS
	_enabled = DisplayServer.get_name() != "headless"
	if not _enabled:
		return
	_viewport = SubViewport.new()
	_viewport.name = "Viewport"
	_viewport.size = SIZE
	_viewport.own_world_3d = true
	_viewport.msaa_3d = Viewport.MSAA_4X
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_viewport)


## L'immagine di `photo`, senza bordo; null finché non è pronta, e intanto la mette in coda.
func texture(photo: Polaroid) -> Texture2D:
	if _textures.has(photo):
		return _textures[photo]
	if _enabled and photo != _shooting and not _queue.has(photo):
		_queue.append(photo)
	return null


## Quante foto aspettano di essere sviluppate.
func pending() -> int:
	return _queue.size() + int(_shooting != null)


## Se le foto si sviluppano davvero: no senza scheda video.
func is_working() -> bool:
	return _enabled


func _process(delta: float) -> void:
	if not _enabled:
		return
	if _shooting == null:
		if not _queue.is_empty():
			_set_up(_queue.pop_front())
		return
	if _set == null:
		return
	_waited += delta
	var ready_cards := _set.cards.all(func(c: Card) -> bool: return CardArt.is_ready(c)) \
			and _set.pack_sets.all(func(s: CardSetData) -> bool: return CardArt.is_pack_ready(s))
	var pose_seconds := FIREWORK_SECONDS if _shooting.moment == Polaroid.Moment.GOAL else POSE_SECONDS
	if _waited >= pose_seconds and (ready_cards or _waited >= CARDS_SECONDS):
		_shoot()


func _set_up(photo: Polaroid) -> void:
	_shooting = photo
	_waited = 0.0
	_set = PolaroidSet.of(photo, _shop_set(photo))
	_viewport.add_child(_set)


## Il set sugli scaffali della foto: quello che vende adesso quel negozio, se è di questa città.
func _shop_set(photo: Polaroid) -> CardSetData:
	if photo.city == _run.city and _run.has_shop(photo.shop):
		return _run.shop_at(photo.shop).card_set
	return null


func _shoot() -> void:
	var photo := _shooting
	var pose := _set
	_set = null
	pose.refresh_cards()
	_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	var image := _viewport.get_texture().get_image()
	image.convert(Image.FORMAT_RGBA8)
	image.generate_mipmaps()
	_textures[photo] = ImageTexture.create_from_image(image)
	pose.queue_free()
	_shooting = null
	developed.emit(photo)
