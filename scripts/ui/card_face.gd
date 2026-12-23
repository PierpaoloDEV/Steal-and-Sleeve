class_name CardFace
extends Panel
## Il fronte di una carta, 512×716 (SPEC §7.2): tutta del colore della rarità, in alto nome e
## icona del tipo, al centro l'illustrazione in una finestra quadrata con la cornice dello
## stile, sotto Attacco, stelle e Difesa, in fondo sigla e numero del set e titolo.
## Lo stile del set (§7.2) cambia solo la cornice dell'illustrazione: il resto della carta
## resta nel colore della rarità, così la carta dice quanto è rara.
## `CardArt` lo disegna una volta per carta dentro un `SubViewport` e ne fa una texture.
## L'aspetto è tutto nella scena `card_face.tscn`; qui si mettono solo testi, colori e quali
## pezzi si vedono. L'olografica non è qui: è un effetto di chi mostra la carta
## (`assets/shaders/card_holo*.gdshader`), solo sull'illustrazione. Le copie del Duplicatore
## (§6.8) hanno un grosso timbro rosso e storto "COPIA" sull'illustrazione.

## Colore di ogni rarità (§7.2): Comune grigio, Non comune verde, Rara blu, Ultra rara
## viola, Segreta rosso, Leggendaria oro.
const RARITY_COLORS: Array[Color] = [Color("9aa3ad"), Color("4caf6a"), Color("3b82e0"),
		Color("9b4fe0"), Color("e0433f"), Color("f5b921")]
## Colore dell'icona di ogni tipo, nell'ordine di `CardSetData.Element`.
const ELEMENT_COLORS: Array[Color] = [Color("e8952e"), Color("ec6fa9"), Color("f2cf2c"),
		Color("a58a6b"), Color("6a55c9"), Color("3fa7d6")]
const SIZE := Vector2(512, 716)
## La finestra dell'illustrazione in una carta normale.
const ART_RECT := Rect2(32, 96, 448, 448)
## Fin dove arrivano i riflessi dell'olografica in una Full art: sotto ci sono stelle e
## statistiche, che non devono cambiare colore (§7.2).
const FULL_ART_HOLO_END := 0.62
## Il nodo della cornice di ogni stile, figlio di `Frame`, nell'ordine di `CardSetData.Style`.
const FRAME_NODES: Array[StringName] = [&"Classic", &"Comic", &"Pixel", &"Neon", &"Museum", &"Sketch"]

## La foto della creatura da mostrare nella finestra (o su tutta la carta, se Full art).
var art: Texture2D:
	set(value):
		art = value
		_art.texture = value

@onready var _art: TextureRect = $Art
@onready var _art_blank: ColorRect = $ArtBlank
@onready var _frame: Control = $Frame
@onready var _name: Label = $Name
@onready var _type: Node2D = $Type
@onready var _stats: Node2D = $Stats
@onready var _attack: Label = $Stats/Attack/Value
@onready var _defense: Label = $Stats/Defense/Value
@onready var _stars: HBoxContainer = $Stars
@onready var _big_stars: HBoxContainer = $BigStars
@onready var _number: Label = $Number
@onready var _title: Label = $Title
@onready var _copy_stamp: Label = $CopyStamp
@onready var _stats_spot := _stats.position
@onready var _full_art_stats_spot: Vector2 = ($FullArtStatsSpot as Marker2D).position


## La carta `card` come è stampata: errori di stampa compresi, che nessuno segnala (§7.2).
func show_card(card: Card) -> void:
	var info := card.info()
	var rarity := card.rarity()
	_paint(rarity, not card.full_art)
	_art.visible = true
	_art_blank.visible = false
	_frame.visible = not card.full_art
	_show_frame(card.card_set.style(), rarity)
	_art.position = Vector2.ZERO if card.full_art else ART_RECT.position
	_art.size = SIZE if card.full_art else ART_RECT.size
	_art.flip_v = card.misprint == Card.Misprint.ART
	_set_text(_name, card.printed_name())
	_name.visible = true
	_type.visible = true
	for glyph in _type.get_children():
		if glyph.name.begins_with("Glyph"):
			glyph.visible = glyph.name == "Glyph%d" % info.element
	(_type.get_node("Disc") as Polygon2D).color = ELEMENT_COLORS[info.element]
	var stats := card.printed_stats()
	_attack.text = str(stats.x)
	_defense.text = str(stats.y)
	_stats.visible = true
	_stats.position = _full_art_stats_spot if card.full_art else _stats_spot
	_show_stars(rarity, card.full_art)
	_set_text(_number, "%s %d/%d" % [card.card_set.code(), card.index + 1, CardSetData.CARD_COUNT])
	_set_text(_title, tr(card.card_set.title_key(info.title)))
	_number.visible = true
	_title.visible = true
	_copy_stamp.visible = card.is_copy


## La faccia semplificata (§12.4), finché l'immagine vera non è pronta: colore della
## rarità, stelle e cornice dello stile, uguale per tutte le carte di quella rarità e stile.
func show_placeholder(rarity: CardSetData.Rarity, style := CardSetData.Style.CLASSIC) -> void:
	_paint(rarity, true)
	_art.visible = false
	_art_blank.visible = true
	_art_blank.color = RARITY_COLORS[rarity].darkened(0.25)
	_frame.visible = true
	_show_frame(style, rarity)
	for node: CanvasItem in [_name, _type, _stats, _number, _title, _copy_stamp]:
		node.visible = false
	_show_stars(rarity, false)


## Dove sta l'illustrazione nella carta, in UV (da 0 a 1): lì e solo lì vanno i riflessi
## dell'olografica.
static func art_area(card: Card) -> Rect2:
	if card.full_art:
		return Rect2(0, 0, 1, FULL_ART_HOLO_END)
	return Rect2(ART_RECT.position / SIZE, ART_RECT.size / SIZE)


## Prepara per `card` un materiale con lo shader dell'olografica (`card_holo.gdshader` o
## `card_holo_3d.gdshader`): accende i riflessi solo se è olografica, e solo sull'illustrazione.
static func set_holo(material: ShaderMaterial, card: Card) -> void:
	var area := art_area(card)
	material.set_shader_parameter("holo", 1.0 if card.holo else 0.0)
	material.set_shader_parameter("area", Vector4(area.position.x, area.position.y, area.size.x, area.size.y))
	material.set_shader_parameter("fade", 0.12 if card.full_art else 0.0)


## Accende la cornice dello stile `style`; quella al Neon prende il colore della rarità.
func _show_frame(style: CardSetData.Style, rarity: CardSetData.Rarity) -> void:
	var shown := FRAME_NODES[style]
	for child: CanvasItem in _frame.get_children():
		child.visible = child.name == shown
	if style == CardSetData.Style.NEON:
		(_frame.get_node("Neon/Tube") as CanvasItem).modulate = RARITY_COLORS[rarity].lightened(0.15)


func _paint(rarity: CardSetData.Rarity, with_border: bool) -> void:
	var style := get_theme_stylebox("panel") as StyleBoxFlat
	style.bg_color = RARITY_COLORS[rarity] if with_border else Color.BLACK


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
		var star := row.get_child(i) as Control
		star.visible = i <= rarity
		if big:
			(star.get_node("Fill") as Polygon2D).color = RARITY_COLORS[rarity]


## Mette `text` in `label` rimpicciolendo il carattere finché ci sta in larghezza.
func _set_text(label: Label, text: String) -> void:
	label.text = text
	var font := label.get_theme_font("font")
	var size: int = label.get_meta("font_size", label.get_theme_font_size("font_size"))
	while size > 12 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x > label.size.x:
		size -= 1
	label.add_theme_font_size_override("font_size", size)
