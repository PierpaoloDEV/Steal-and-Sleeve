class_name Backroom
extends RefCounted
## Le misure del retrobottega (SPEC §6.1): una griglia di celle da 1,5 m che cresce a ogni
## espansione. Ogni livello ha la sua stanza (`backroom_l<n>.tscn`), grande quanto dice qui: il
## tuo negozio la attacca dietro il muro di mezzo e, quando la compri, sposta i muri da una
## all'altra (`YourShop`). Le stanze dal livello 4 arriveranno col loro ticket: fino ad allora
## resta l'ultima che c'è.

## Il lato di una cella, in metri.
const CELL := 1.5
## Le celle di ogni livello, larghezza × profondità.
const CELLS := {
	1: Vector2i(4, 4), 2: Vector2i(6, 6), 3: Vector2i(10, 8),
	4: Vector2i(14, 11), 5: Vector2i(20, 15), 6: Vector2i(24, 19),
}
## Le stanze che ci sono già: `backroom_l<n>.tscn`. L'elenco è scritto qui, non letto dalla
## cartella, così funziona anche nel gioco esportato.
const SCENE := "res://scenes/home/visual/backroom_l%d.tscn"
const SCENE_LEVELS: Array[int] = [1, 2, 3]
## I muri che si spostano quando la stanza si allarga, nella scena di ogni livello.
const MOVING_WALLS: Array[String] = ["LeftWall", "RightWall", "BackWall"]
## I pezzi davanti che chiudono la stanza dove è più larga del locale: scorrono col loro muro.
const FRONT_STUBS := {"FrontWallLeft": "LeftWall", "FrontWallRight": "RightWall"}


## Le celle del livello `level` (larghezza × profondità); dal 7 in poi +4 per lato a livello.
static func cells(level: int) -> Vector2i:
	if CELLS.has(level):
		return CELLS[level]
	if level > 6:
		return CELLS[6] + Vector2i(4, 4) * (level - 6)
	return Vector2i.ZERO


## Quanto è grande la stanza del livello `level`, in metri (larghezza × profondità).
static func size(level: int) -> Vector2:
	return Vector2(cells(level)) * CELL


## Il livello della stanza da mostrare per un retrobottega di livello `level`: il suo, o
## l'ultimo che c'è già.
static func scene_level(level: int) -> int:
	var best := SCENE_LEVELS[0]
	for have in SCENE_LEVELS:
		if have <= level:
			best = have
	return best


## La stanza per un retrobottega di livello `level`.
static func scene(level: int) -> PackedScene:
	return load(SCENE % scene_level(level)) as PackedScene
