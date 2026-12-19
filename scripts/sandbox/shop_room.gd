extends Node3D
## Stanza di prova del furto e dell'acquisto: un Run nuovo con un negozio di livello 1 e il
## giocatore davanti alla porta. Si entra, si mira una bustina e si tiene premuto il tasto
## d'interazione per rubarla, oppure la si afferra con F e la si paga al bancone.

const LEVEL_1 := preload("res://data/shops/shop_level_1.tres")
## Una partita vera comincia con 0 € (SPEC §8); qui ce n'è per comprare due bustine e
## vedere il bancone rifiutare la terza.
const SANDBOX_MONEY := 1000


func _ready() -> void:
	var run := Run.new()
	run.money = SANDBOX_MONEY
	Game.start(run)
	$Shop.setup(run, run.add_shop(LEVEL_1))
