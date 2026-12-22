class_name WholeShelfLine
extends RefCounted
## Una fila della schermata di Tutto lo scaffale (SPEC §3.5): un set esposto nel negozio, con
## quante bustine ci sono e quanto costa l'una al bancone adesso, già scontata. Si sceglie
## quante, non quali.

var card_set: CardSetData
## Le Vecchie edizioni (§7.1), non il set nuovo del negozio.
var old := false
## La fila dei box (§3.6), presi dalla vetrinetta dal commesso.
var boxes := false
var stock := 0
var unit_price := 0
