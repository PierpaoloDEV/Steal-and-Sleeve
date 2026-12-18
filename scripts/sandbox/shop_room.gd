extends Node3D
## Stanza di prova del furto: un Run nuovo con un negozio di livello 1 e il giocatore
## davanti alla porta. Si entra, si mira una bustina e si tiene premuto il tasto d'interazione.

const LEVEL_1 := preload("res://data/shops/shop_level_1.tres")


func _ready() -> void:
	var run := Run.new()
	Game.start(run)
	$Shop.setup(run, run.add_shop(LEVEL_1))
