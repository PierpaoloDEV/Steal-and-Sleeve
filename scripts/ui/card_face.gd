class_name CardFace
extends Panel
## Il fronte di una carta, 512×716 (SPEC §7.2), nell'impaginazione Figurina: tutta del colore della
## rarità; a sinistra una colonna con tipo, stelle, Attacco e Difesa, a destra l'illustrazione in
## una finestra alta, sotto una fascia scura col nome, in fondo titolo, sigla e numero del set.
## La cornice è la stessa per ogni set: lo stile si vede solo nell'illustrazione.
## `CardArt` lo disegna una volta per carta dentro un `SubViewport` e ne fa una texture.
## L'aspetto è tutto nella scena `card_face.tscn`; qui si mettono solo testi, colori e quali
## pezzi si vedono. L'olografica non è qui: è un effetto di chi mostra la carta
## (`assets/shaders/card_holo*.gdshader`), solo sull'illustrazione. Le copie del Duplicatore
## (§6.8) hanno un grosso timbro rosso e storto "COPIA" sull'illustrazione, le carte vinte al casinò
## (§3.11) un timbro dorato col moltiplicatore nell'angolo in basso a destra dell'illustrazione.

## Colore di ogni rarità (§7.2): Comune grigio, Non comune verde, Rara blu, Ultra rara
## viola, Segreta rosso, Leggendaria oro.
const RARITY_COLORS: Array[Color] = [Color("9aa3ad"), Color("4caf6a"), Color("3b82e0"),
		Color("9b4fe0"), Color("e0433f"), Color("f5b921")]
## Colore dell'icona di ogni tipo, nell'ordine di `CardSetData.Element`.
const ELEMENT_COLORS: Array[Color] = [Color("e8952e"), Color("ec6fa9"), Color("f2cf2c"),
		Color("a58a6b"), Color("6a55c9"), Color("3fa7d6")]
const SIZE := Vector2(512, 716)
## La finestra dell'illustrazione in una carta normale.
const ART_RECT := Rect2(104, 20, 388, 540)
## Dove sta l'illustrazione disegnata (§7.2): un po' più grande della finestra, così la creatura
## ne può uscire. Ha le proporzioni della carta, quindi va bene anche per le Full art.
const PICTURE_RECT := Rect2(86, -6.5, 424, 593)
## La foto della creatura è più larga della finestra: qui quanto la si ingrandisce, e quale punto
## della foto (da 0 a 1) finisce al centro.
const PHOTO_ZOOM := 1.3
const PHOTO_CENTER := Vector2(0.5, 0.61)
## Fin dove arrivano i riflessi dell'olografica in una Full art: sotto ci sono nome e titolo. Lo
## shader li sfuma anche verso la colonna, che non deve cambiare colore (§7.2).
const FULL_ART_HOLO_END := 0.78
## Il bordo scuro della carta, dove i riflessi non vanno.
const FULL_ART_EDGE := Vector2(8, 8)
## Il raggio della stella dell'Attacco: in una carta normale sporge sull'illustrazione, e i riflessi
## dell'olografica le girano intorno.
const ATTACK_RADIUS := 61.0
const STATS_SPOT := Vector2(55, 436)
const FULL_ART_STATS_SPOT := Vector2(55, 454)
## Le Leggendarie uniche (§7.5) sono color notte coi testi d'oro: da una Leggendaria, che è tutta d'oro,
## si distinguono anche da lontano.
const UNIQUE_COLOR := Color("231542")
## Titolo e numero sui colori chiari sono scuri, sugli altri bianchi.
const INK := Color("1c1424")
const LIGHT_LUMINANCE := 0.45

## La foto della creatura da mostrare nella finestra (o su tutta la carta, se Full art).
var art: Texture2D:
	set(value):
		art = value
		_art.texture = value

## La sola creatura dell'illustrazione disegnata, che esce dalla finestra dalla Rara in su. Se non
## c'è, tutto resta dentro.
var overflow: Texture2D
## `art` è un'illustrazione disegnata e non la foto della creatura.
var drawn := false

@onready var _art: TextureRect = $Window/Art
@onready var _art_blank: ColorRect = $Window/ArtBlank
@onready var _window: Control = $Window
@onready var _frame: Control = $Frame
@onready var _overflow: Control = $Frame/Overflow
@onready var _creature: TextureRect = $Frame/Overflow/Creature
@onready var _full_art_shade: CanvasItem = $FullArtShade
@onready var _name: Label = $Name
@onready var _type: Node2D = $Type
@onready var _stats: Node2D = $Stats
@onready var _attack: Label = $Stats/Attack/Value
@onready var _defense: Label = $Stats/Defense/Value
@onready var _stars: Control = $Stars
@onready var _big_stars: Control = $BigStars
@onready var _number: Label = $Number
@onready var _title: Label = $Title
@onready var _copy_stamp: Label = $CopyStamp
@onready var _gold_stamp: Node2D = $GoldStamp
@onready var _stats_spot := _stats.position
@onready var _full_art_stats_spot: Vector2 = ($FullArtStatsSpot as Marker2D).position


## La carta `card` come è stampata: errori di stampa compresi, che nessuno segnala (§7.2).
func show_card(card: Card) -> void:
	var info := card.info()
	var rarity := card.rarity()
	_paint(rarity, card.full_art, card.is_unique())
	_place_art(card)
	_art.visible = true
	_art_blank.visible = false
	_set_text(_name, card.printed_name())
	_name.visible = true
	_type.visible = true
	for glyph in _type.get_children():
		if glyph.name.begins_with("Glyph"):
			glyph.visible = glyph.name == "Glyph%d" % info.element
	(_type.get_node("Disc") as Polygon2D).color = ELEMENT_COLORS[info.element]
	var stats := card.printed_stats()
	_set_text(_attack, str(stats.x))
	_set_text(_defense, str(stats.y))
	_stats.visible = true
	_stats.position = _full_art_stats_spot if card.full_art else _stats_spot
	_show_stars(rarity, card.full_art)
	_set_text(_number, "%s %d/%d" % [card.card_set.code(), card.index + 1, card.card_set.card_count()])
	_set_text(_title, tr(card.card_set.title_key(info.title)))
	_number.visible = true
	_title.visible = true
	_copy_stamp.visible = card.is_copy
	_gold_stamp.visible = card.stamp > 1
	(_gold_stamp.get_node("Value") as Label).text = NumberText.factor(card.stamp)


## La faccia semplificata (§12.4), finché l'immagine vera non è pronta: colore della rarità,
## cornice e stelle, uguale per tutte le carte di quella rarità.
func show_placeholder(rarity: CardSetData.Rarity) -> void:
	_paint(rarity, false)
	_art.visible = false
	_art_blank.visible = true
	_art_blank.color = RARITY_COLORS[rarity].darkened(0.25)
	for node: CanvasItem in [_name, _type, _stats, _number, _title, _copy_stamp, _gold_stamp, _overflow]:
		node.visible = false
	_show_stars(rarity, false)


## Dove sta l'illustrazione nella carta, in UV (da 0 a 1): lì e solo lì vanno i riflessi
## dell'olografica.
static func art_area(card: Card) -> Rect2:
	if card.full_art:
		return Rect2(FULL_ART_EDGE / SIZE, Vector2(1 - 2 * FULL_ART_EDGE.x / SIZE.x, FULL_ART_HOLO_END))
	return Rect2(ART_RECT.position / SIZE, ART_RECT.size / SIZE)


## Prepara per `card` un materiale con lo shader dell'olografica (`card_holo.gdshader` o
## `card_holo_3d.gdshader`): accende i riflessi solo se è olografica, e solo sull'illustrazione.
static func set_holo(material: ShaderMaterial, card: Card) -> void:
	var area := art_area(card)
	material.set_shader_parameter("holo", 1.0 if card.holo else 0.0)
	material.set_shader_parameter("area", Vector4(area.position.x, area.position.y, area.size.x, area.size.y))
	material.set_shader_parameter("fade", 0.12 if card.full_art else 0.0)
	var stats := FULL_ART_STATS_SPOT if card.full_art else STATS_SPOT
	material.set_shader_parameter("badge", Vector3(stats.x, stats.y, ATTACK_RADIUS))


## Colori, finestra e cornice: nelle Full art l'illustrazione copre tutta la carta (§7.2).
func _paint(rarity: CardSetData.Rarity, full_art: bool, unique := false) -> void:
	var color := Color.BLACK if full_art else UNIQUE_COLOR if unique else RARITY_COLORS[rarity]
	(get_theme_stylebox("panel") as StyleBoxFlat).bg_color = color
	var window := Rect2(Vector2.ZERO, SIZE) if full_art else ART_RECT
	_window.position = window.position
	_window.size = window.size
	_frame.visible = not full_art
	_full_art_shade.visible = full_art
	_name.add_theme_constant_override("outline_size", 16 if full_art else 0)
	var gold := RARITY_COLORS[CardSetData.Rarity.LEGENDARY]
	_name.add_theme_color_override("font_color", gold if unique else Color.WHITE)
	var text := gold if unique else INK if color.get_luminance() > LIGHT_LUMINANCE else Color.WHITE
	_title.add_theme_color_override("font_color", text)
	_number.add_theme_color_override("font_color", text)


## Mette l'illustrazione nella finestra, capovolta se è l'errore di stampa (§7.2), e la creatura
## che ne esce.
func _place_art(card: Card) -> void:
	var upside_down := card.misprint == Card.Misprint.ART
	var place := Rect2(Vector2.ZERO, _window.size)
	if not card.full_art:
		if drawn:
			place = Rect2(PICTURE_RECT.position - ART_RECT.position, PICTURE_RECT.size)
		else:
			place.size *= PHOTO_ZOOM
			place.position = _window.size / 2.0 - PHOTO_CENTER * place.size
	if upside_down:
		place.position.y = _window.size.y - place.end.y
	_art.flip_v = upside_down
	_art.position = place.position
	_art.size = place.size
	_overflow.visible = overflow != null and not card.full_art and not upside_down \
			and card.rarity() >= CardSetData.Rarity.RARE
	_creature.texture = overflow


## Il colore di una carta piccola fatta come istanza (`rarity_card.gdshader`): quello della rarità, e
## in a le stelle.
static func rarity_tint(rarity: CardSetData.Rarity) -> Color:
	return Color(RARITY_COLORS[rarity], (rarity + 1) / 8.0)


## Le stelle di `rarity` in una riga di testo: "★★★".
static func stars_text(rarity: CardSetData.Rarity) -> String:
	return "★".repeat(rarity + 1)


func _show_stars(rarity: CardSetData.Rarity, big: bool) -> void:
	_stars.visible = not big
	_big_stars.visible = big
	var row := _big_stars if big else _stars
	for i in row.get_child_count():
		var star := row.get_child(i) as CanvasItem
		star.visible = i <= rarity
		if big:
			(star.get_node("Fill") as CanvasItem).self_modulate = RARITY_COLORS[rarity]


## Mette `text` in `label` rimpicciolendo il carattere finché ci sta in larghezza.
func _set_text(label: Label, text: String) -> void:
	label.text = text
	var font := label.get_theme_font("font")
	var size: int = label.get_meta("font_size", label.get_theme_font_size("font_size"))
	while size > 12 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x > label.size.x:
		size -= 1
	label.add_theme_font_size_override("font_size", size)
