extends Control
## Galleria delle carte (#56, #59): carte di un set di ogni rarità e con le varianti, grandi e
## piccole, preparate da `CardArt`. Il mouse inclina le olografiche. In alto i tempi.
## Si lancia con la finestra (non headless):
##   godot --path . res://scenes/sandbox/card_gallery.tscn -- [--set=VER] [--shot=C:/tmp/carte.png] [--bench]
## `--set` sceglie il set (il set base se manca); `--shot` salva lo schermo quando tutte le
## carte sono pronte e chiude; `--sheets=<cartella>` salva invece cinque fogli grandi (rarità,
## varianti, Full art olografiche con ogni errore di stampa, una carta per ognuno degli 11 set e le loro bustine) e chiude; `--bench` fotografa tutte le 120
## carte del set, stampa il tempo medio per carta e chiude.

const HOLO := preload("res://assets/shaders/card_holo.gdshader")
const BIG_SCALE := 0.42
const SMALL_COLUMNS := 24

var _cards: Array[Card] = []
var _big: Array[TextureRect] = []
var _small: Array[TextureRect] = []
var _info: Label
var _shot := ""
var _set_id := CardSets.BASE_ID
## Una carta per ognuno degli 11 set della prima città, per il foglio dei set.
var _set_cards: Array[Card] = []
## Full art olografiche con ogni errore di stampa, per il foglio delle combinazioni.
var _combo_cards: Array[Card] = []
var _sheets := ""
var _bench := false
var _bench_cards: Array[Card] = []
var _frames := 0
var _worst_frame := 0.0
var _slow_frames := 0
## Quando è partito il benchmark: il tempo da lì diviso per le carte è quanto ci vuole a
## preparare una carta, attese tra un fotogramma e l'altro comprese.
var _bench_start := 0


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			_shot = arg.trim_prefix("--shot=")
		if arg.begins_with("--sheets="):
			_sheets = arg.trim_prefix("--sheets=")
		if arg.begins_with("--set="):
			_set_id = arg.trim_prefix("--set=")
		_bench = _bench or arg == "--bench"
	var background := ColorRect.new()
	background.color = Color("3a3644")
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(background)
	_info = Label.new()
	_info.position = Vector2(12, 6)
	add_child(_info)
	var base := _gallery_set()
	var picks := [
		[0, {}], [50, {}], [82, {}], [104, {}], [112, {}], [118, {}],
		[7, {"holo": true}], [96, {"holo": true}], [115, {"full_art": true}],
		[119, {"full_art": true, "holo": true}], [21, {"misprint": Card.Misprint.NAME}],
		[63, {"misprint": Card.Misprint.STATS}], [88, {"misprint": Card.Misprint.ART}],
		[0, {"holo": true}],
	]
	for i in picks.size():
		var card := Card.new(base, picks[i][0])
		for key: String in picks[i][1]:
			card.set(key, picks[i][1][key])
		_cards.append(card)
		var rect := TextureRect.new()
		rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		rect.size = CardFace.SIZE * BIG_SCALE
		rect.position = Vector2(12 + (i % 7) * (rect.size.x + 10), 34 + (i / 7) * (rect.size.y + 10))
		var material := ShaderMaterial.new()
		material.shader = HOLO
		CardFace.set_holo(material, card)
		rect.material = material
		add_child(rect)
		_big.append(rect)
	for i in 48:
		var rect := TextureRect.new()
		rect.size = Vector2(CardArt.SMALL_SIZE) * 0.4
		rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		rect.position = Vector2(12 + (i % SMALL_COLUMNS) * (rect.size.x + 4),
				34 + 2 * (CardFace.SIZE.y * BIG_SCALE + 10) + (i / SMALL_COLUMNS) * (rect.size.y + 4))
		add_child(rect)
		_small.append(rect)
	if _bench:
		for index in CardSetData.CARD_COUNT:
			_bench_cards.append(Card.new(base, index))
		CardArt.prepare(_bench_cards)
		_bench_start = Time.get_ticks_msec()
	elif not _sheets.is_empty():
		for index in [113, 119]:
			for misprint: int in Card.Misprint.values():
				var card := Card.new(base, index)
				card.full_art = true
				card.holo = true
				card.misprint = misprint
				_combo_cards.append(card)
		var sets := CardSets.all()
		for i in sets.size():
			# carte diverse, così si vedono accessori diversi
			_set_cards.append(Card.new(sets[i], [3, 40, 77, 90, 105, 1, 8, 66, 114, 31, 99][i]))


func _gallery_set() -> CardSetData:
	var found := CardSets.find(_set_id)
	return found if found != null else CardSets.base_set()


func _process(delta: float) -> void:
	_frames += 1
	if _frames > 30:
		_worst_frame = maxf(_worst_frame, delta)
		if delta > 1.0 / 50.0:
			_slow_frames += 1
	var tilt := get_local_mouse_position().x / maxf(size.x, 1.0) * 2.0 - 1.0
	for i in _cards.size():
		_big[i].texture = CardArt.big_texture(_cards[i])
		(_big[i].material as ShaderMaterial).set_shader_parameter("tilt", tilt)
	var base := _gallery_set()
	for card in _set_cards + _combo_cards:
		CardArt.big_texture(card)
	var all_ready := _cards.all(func(c: Card) -> bool: return CardArt.is_ready(c)) \
			and (_set_cards + _combo_cards).all(func(c: Card) -> bool: return CardArt.is_ready(c))
	for card in _set_cards:
		CardArt.pack_material(card.card_set)
		all_ready = all_ready and CardArt.is_pack_ready(card.card_set)
	# le miniature si rileggono dalla scheda video: nel benchmark no, falserebbero i tempi
	for i in 0 if _bench else _small.size():
		var card := Card.new(base, i * 2 + 20)
		var layer := CardArt.small_layer(card)
		if CardArt.small_cards != null and (_small[i].texture == null or _small[i].get_meta("layer", -1) != layer):
			_small[i].texture = ImageTexture.create_from_image(CardArt.small_cards.get_layer_data(layer))
			_small[i].set_meta("layer", layer)
		all_ready = all_ready and CardArt.is_ready(card, false)
	_info.text = "Carte fotografate: %d — in media %.1f ms l'una — in coda: %d — fotogramma peggiore: %.1f ms" \
			% [CardArt.rendered, CardArt.average_ms, CardArt.pending(), _worst_frame * 1000.0]
	# le grandi in memoria sono al massimo 64: per le 120 del set basta che siano state fatte
	if _bench and CardArt.pending() == 0 and _bench_cards.all(func(c: Card) -> bool: return CardArt.is_ready(c, false)):
		var wall := (Time.get_ticks_msec() - _bench_start) / float(maxi(CardArt.rendered, 1))
		print("BENCH set=%s stile=%s carte=%d media=%.2f ms a_carta=%.1f ms fotogrammi=%d sopra_20ms=%d peggiore=%.1f ms" % [
				base.id, CardSetData.Style.keys()[base.style()], CardArt.rendered, CardArt.average_ms, wall,
				_frames, _slow_frames, _worst_frame * 1000.0])
		get_tree().quit()
	elif not _shot.is_empty() and all_ready and not _bench:
		_shot_once()
	elif not _sheets.is_empty() and all_ready and not _bench:
		_save_sheets()


## Salva in `--sheets=<cartella>` i fogli grandi, da guardare anche sul telefono: le 6
## rarità, le varianti, i set e le combinazioni, con l'olografica ferma a metà inclinazione.
func _save_sheets() -> void:
	var dir := _sheets
	_sheets = ""
	var cards := _cards.duplicate()
	cards.append_array(_set_cards)
	cards.append_array(_combo_cards)
	var groups := {"rarita": [0, 1, 2, 3, 4, 5], "varianti": [6, 7, 8, 9, 10, 11, 12, 13],
			"set": range(_cards.size(), _cards.size() + _set_cards.size()),
			"combinazioni": range(_cards.size() + _set_cards.size(), cards.size())}
	var columns := {"rarita": 3, "varianti": 4, "set": 4, "combinazioni": 4}
	var cell := Vector2(CardFace.SIZE) * 0.75
	var gap := 24.0
	for sheet_name: String in groups:
		var picks: Array = groups[sheet_name]
		var cols: int = columns[sheet_name]
		var rows := ceili(picks.size() / float(cols))
		var viewport := SubViewport.new()
		viewport.size = Vector2i(cols * (cell.x + gap) + gap, rows * (cell.y + gap) + gap)
		viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
		var background := ColorRect.new()
		background.color = Color("3a3644")
		background.size = viewport.size
		viewport.add_child(background)
		for i in picks.size():
			var rect := TextureRect.new()
			rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			rect.size = cell
			rect.position = Vector2(gap + (i % cols) * (cell.x + gap), gap + (i / cols) * (cell.y + gap))
			rect.texture = CardArt.big_texture(cards[picks[i]])
			var material := ShaderMaterial.new()
			material.shader = HOLO
			CardFace.set_holo(material, cards[picks[i]])
			material.set_shader_parameter("tilt", 0.3)
			rect.material = material
			viewport.add_child(rect)
		add_child(viewport)
		await RenderingServer.frame_post_draw
		var path := dir.path_join(sheet_name + ".png")
		viewport.get_texture().get_image().save_png(path)
		print("Salvato ", path)
		viewport.queue_free()
	await _save_packs(dir)
	get_tree().quit()


## Il foglio delle bustine: la faccia di ognuno degli 11 set.
func _save_packs(dir: String) -> void:
	var cell := Vector2(CardArt.PACK_FACE_SIZE) * 0.5
	var gap := 20.0
	var viewport := SubViewport.new()
	viewport.size = Vector2i(6 * (cell.x + gap) + gap, 2 * (cell.y + gap) + gap)
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	var background := ColorRect.new()
	background.color = Color("3a3644")
	background.size = viewport.size
	viewport.add_child(background)
	for i in _set_cards.size():
		var rect := TextureRect.new()
		rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		rect.size = cell
		rect.position = Vector2(gap + (i % 6) * (cell.x + gap), gap + (i / 6) * (cell.y + gap))
		rect.texture = CardArt.pack_material(_set_cards[i].card_set).get_shader_parameter("face")
		viewport.add_child(rect)
	add_child(viewport)
	await RenderingServer.frame_post_draw
	var path := dir.path_join("bustine.png")
	viewport.get_texture().get_image().save_png(path)
	print("Salvato ", path)


func _shot_once() -> void:
	var shot := _shot
	_shot = ""
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(shot)
	print("Salvato ", shot)
	get_tree().quit()
