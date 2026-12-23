class_name PackFace
extends Control
## La faccia della bustina di un set (SPEC §7.2): la confezione cambia con lo stile, e dice da
## quale set viene col nome, il colore principale e una creatura del set. Una confezione per
## stile, tutte nella scena `pack_face.tscn`: qui si sceglie quale si vede, si mettono nome e
## colori. `CardArt` la fotografa una volta per set.
## I nodi con `metadata/paint` prendono un colore del set: "main" il colore principale della
## bustina, "bg" il fondo del set, "velvet" il velluto del Museo, "neon" il tubo al Neon,
## "neon_text" le scritte al Neon.

## La confezione di ogni stile, nell'ordine di `CardSetData.Style`.
const STYLE_NODES: Array[StringName] = [&"Classic", &"Comic", &"Pixel", &"Neon", &"Museum", &"Sketch"]
## La scritta "5 carte" di ogni stile: lo scoppio del Fumetto e la scritta a mano dello Schizzo
## sono diverse.
const COUNT_KEYS: Array[String] = ["PACK_FIVE_CARDS", "PACK_FIVE_CARDS_COMIC", "PACK_FIVE_CARDS",
		"PACK_FIVE_CARDS", "PACK_FIVE_CARDS", "PACK_FIVE_CARDS_SKETCH"]
## La parte della foto della creatura da mostrare: il quadrato centrale, come nella carta.
const ART_REGION := Rect2(0, 102, 512, 512)


## Mostra la confezione del set `card_set`, con la foto `art` di una sua creatura (fatta
## come per una carta normale, 512×716: se ne prende il quadrato centrale).
func show_set(card_set: CardSetData, art: Texture2D) -> void:
	var style := card_set.style()
	var shown: Control
	for child: Control in get_children():
		child.visible = child.name == STYLE_NODES[style]
		if child.visible:
			shown = child
	var lines := split_name(card_set.display_name().to_upper() if style != CardSetData.Style.SKETCH \
			else card_set.display_name())
	_set_text(shown.get_node("Name1") as Label, lines[0])
	_set_text(shown.get_node("Name2") as Label, lines[1])
	_set_text(shown.get_node("Count") as Label, tr(COUNT_KEYS[style]))
	var cropped: AtlasTexture = null
	if art != null:
		cropped = AtlasTexture.new()
		cropped.atlas = art
		cropped.region = ART_REGION
	(shown.find_child("Art", true, false) as TextureRect).texture = cropped
	var main := card_set.pack_color()
	var backdrop := card_set.place.background_colors if card_set.place != null else PackedColorArray()
	var bg := backdrop[0] if backdrop.size() > 0 else main.lightened(0.5)
	var dark := backdrop[1] if backdrop.size() > 1 else main.darkened(0.3)
	var velvet := dark.darkened(0.45) if dark.get_luminance() > 0.3 else dark.lightened(0.06)
	for node in shown.find_children("*", "CanvasItem", true, false):
		match node.get_meta("paint", ""):
			"main":
				_paint(node, Color(main, (node as CanvasItem).self_modulate.a))
			"bg":
				_paint(node, bg)
			"velvet":
				_paint(node, velvet)
			"neon":
				(node as CanvasItem).modulate = main.lightened(0.1)
			"neon_text":
				(node as Label).add_theme_color_override("font_color", main.lerp(Color.WHITE, 0.7))
				(node as Label).add_theme_color_override("font_outline_color", Color(main, 0.6))


## Il nome del set su due righe, spezzato allo spazio che le fa più pari ("SPAZIO PROFONDO" /
## "LOW-COST"); un nome di una parola sola resta sulla prima.
static func split_name(text: String) -> PackedStringArray:
	var best := -1
	var best_gap := INF
	for i in text.length():
		if text[i] == " ":
			var gap := absf(i - (text.length() - i - 1))
			if gap < best_gap:
				best_gap = gap
				best = i
	if best < 0:
		return PackedStringArray([text, ""])
	return PackedStringArray([text.left(best), text.substr(best + 1)])


static func _paint(node: Node, color: Color) -> void:
	if node is ColorRect:
		(node as ColorRect).color = color
	elif node is Polygon2D:
		(node as Polygon2D).color = color
	elif node is Line2D:
		(node as Line2D).default_color = color


## Mette `text` in `label` rimpicciolendo il carattere finché ci sta in larghezza.
static func _set_text(label: Label, text: String) -> void:
	label.text = text
	# Lo scoppio del Fumetto va a capo da solo: ci deve stare la parola più larga, dentro le punte.
	var wraps := label.autowrap_mode != TextServer.AUTOWRAP_OFF
	var room := label.size.x - (16.0 if wraps else 0.0)
	var parts := text.split(" ") if wraps else PackedStringArray([text])
	var font := label.get_theme_font("font")
	var size: int = label.get_meta("font_size", label.get_theme_font_size("font_size"))
	label.set_meta("font_size", size)
	for part in parts:
		while size > 12 and font.get_string_size(part, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x > room:
			size -= 1
	label.add_theme_font_size_override("font_size", size)
