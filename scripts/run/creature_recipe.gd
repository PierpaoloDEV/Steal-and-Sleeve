class_name CreatureRecipe
extends RefCounted
## Com'è fatta la creatura di una carta (SPEC §7.2): quali parti comuni monta, con che
## proporzioni, posa e colori del set. Viene tutta dal seed della carta, quindi la stessa
## carta ha sempre la stessa creatura; la rarità non la cambia. In testa porta uno dei 5
## accessori del chi del set, dietro c'è lo sfondo del dove. La monta `CreatureStudio`.

## Quante varianti ha ogni parte comune (§7.2): 8 corpi, 8 paia di occhi, 8 bocche,
## 8 corna/orecchie, ognuna un modello in `assets/models/creature_parts.glb`.
const PART_COUNT := 8
## Le pose delle braccia: giù, su, una su e una giù.
enum Arms { DOWN, UP, WAVE }

var body := 0
var eyes := 0
var mouth := 0
var horns := 0
var arms := Arms.DOWN
## Pancia più chiara.
var belly := false
## Sopracciglia aggrottate.
var angry := false
## Proporzioni del corpo: larghezza e altezza, attorno a 1.
var width := 1.0
var height := 1.0
## Di quanto è girata verso destra (+) o sinistra (−), in gradi.
var turn := 0.0
## Quale dei 5 accessori del chi porta in testa, e come si chiamano in `set_parts.glb`
## l'accessorio e lo sfondo (vuoti per un set senza chi o senza dove).
var accessory := 0
var accessory_part := ""
var background_part := ""
## Lo stile grafico del set (§7.2): come la fotografa `CreatureStudio`.
var style := CardSetData.Style.CLASSIC
var body_color := Color.WHITE
var accent_color := Color.WHITE
var stage_color := Color.WHITE
var background_color := Color.WHITE


## La creatura della carta numero `index` del set `card_set`.
static func for_card(card_set: CardSetData, index: int) -> CreatureRecipe:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([card_set.card_seed, index])
	var recipe := CreatureRecipe.new()
	recipe.body = rng.randi_range(0, PART_COUNT - 1)
	recipe.eyes = rng.randi_range(0, PART_COUNT - 1)
	recipe.mouth = rng.randi_range(0, PART_COUNT - 1)
	recipe.horns = rng.randi_range(0, PART_COUNT - 1)
	recipe.arms = rng.randi_range(0, Arms.size() - 1) as Arms
	recipe.belly = rng.randf() < 0.5
	recipe.angry = rng.randf() < 0.5
	recipe.width = rng.randf_range(0.88, 1.15)
	recipe.height = rng.randf_range(0.88, 1.12)
	recipe.turn = rng.randf_range(12.0, 22.0) * (1.0 if index % 2 else -1.0)
	var colors := card_set.subject.creature_colors if card_set.subject != null else PackedColorArray()
	if colors.is_empty():
		colors = PackedColorArray([Color("c4563f"), Color("d9a441")])
	var main := rng.randi_range(0, colors.size() - 1)
	recipe.body_color = colors[main]
	recipe.accent_color = colors[(main + rng.randi_range(1, maxi(colors.size() - 1, 1))) % colors.size()]
	var background := card_set.place.background_colors if card_set.place != null else PackedColorArray()
	if background.size() < 2:
		background = PackedColorArray([Color("f2c9a0"), Color("d9906a")])
	recipe.background_color = background[0].lerp(background[1], 0.3)
	recipe.stage_color = background[1]
	# tirato per ultimo: le creature di prima degli accessori restano uguali
	recipe.accessory = rng.randi_range(0, SetSubject.ACCESSORY_COUNT - 1)
	if card_set.subject != null:
		recipe.accessory_part = card_set.subject.accessory_part(recipe.accessory)
	if card_set.place != null:
		recipe.background_part = card_set.place.background_part()
	recipe.style = card_set.style()
	return recipe


## Tutto quello che decide l'aspetto, per confrontare due ricette.
func to_array() -> Array:
	return [body, eyes, mouth, horns, arms, belly, angry, width, height, turn, body_color,
			accent_color, stage_color, background_color, accessory_part, background_part, style]
