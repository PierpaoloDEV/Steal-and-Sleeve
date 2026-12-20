class_name WholeShelfLine
extends RefCounted
## Una fila della schermata di Tutto lo scaffale (SPEC §3.5): un set esposto nel negozio, con
## quante bustine ci sono e quanto costa l'una al bancone adesso, già scontata. Si sceglie
## quante, non quali.

var card_set: CardSetData
var stock := 0
var unit_price := 0
