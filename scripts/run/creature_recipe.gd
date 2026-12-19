class_name CreatureRecipe
extends RefCounted
## Com'è fatta la creatura di una carta (SPEC §7.2): quali parti comuni monta, con che
## proporzioni, posa e colori del set. Viene tutta dal seed della carta, quindi la stessa
## carta ha sempre la stessa creatura; la rarità non la cambia. La monta `CreatureStudio`.
## Gli accessori in testa e lo sfondo di ogni set arriveranno con gli 11 set (#59).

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
	var colors := card_set.creature_colors
	if colors.is_empty():
		colors = PackedColorArray([Color("c4563f"), Color("d9a441")])
	var main := rng.randi_range(0, colors.size() - 1)
	recipe.body_color = colors[main]
	recipe.accent_color = colors[(main + rng.randi_range(1, maxi(colors.size() - 1, 1))) % colors.size()]
	var background := card_set.background_colors
	if background.size() < 2:
		background = PackedColorArray([Color("f2c9a0"), Color("d9906a")])
	recipe.background_color = background[0].lerp(background[1], 0.3)
	recipe.stage_color = background[1]
	return recipe


## Tutto quello che decide l'aspetto, per confrontare due ricette.
func to_array() -> Array:
	return [body, eyes, mouth, horns, arms, belly, angry, width, height, turn, body_color,
			accent_color, stage_color, background_color]
