class_name StreetLoot
extends RefCounted
## Quello che sporge dalla tasca di un passante (SPEC §3.9): una bustina o una carta rara, del set
## nuovo di uno dei negozi che hai già in città. Non si salva: di giorno non si salva niente (§12.5).

## Quanti passanti hanno qualcosa che sporge, e quante volte è una carta invece di una bustina.
const CHANCE := 0.25
const CARD_CHANCE := 0.2

## Una delle due è null.
var pack: Pack
var card: Card


## Cosa ha in tasca un passante appena arrivato, col caso `dice`; null se niente. Il caso del Run
## non si tocca.
static func roll(run: Run, dice: RandomNumberGenerator) -> StreetLoot:
	if run.shops.is_empty() or dice.randf() >= CHANCE:
		return null
	var card_set := run.shops[dice.randi_range(0, run.shops.size() - 1)].card_set
	var loot := StreetLoot.new()
	if dice.randf() < CARD_CHANCE:
		loot.card = RunShop.rare_card(card_set, dice)
	else:
		loot.pack = Pack.new(card_set, dice.randi())
	return loot
