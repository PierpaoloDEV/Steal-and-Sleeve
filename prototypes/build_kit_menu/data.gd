extends RefCounted
## PROTOTIPO USA E GETTA. I pezzi della Ferramenta (SPEC §6.3) e quanti ne hai all'inizio.

const CATS := ["Nastri", "Flusso", "Aprire", "Smistare", "Arrivi"]
const CAT_COL := [Color("5f6670"), Color("3f74ad"), Color("b86f2e"), Color("8152ad"), Color("3f8f5e")]
const LEVEL_NAMES := ["", "Stanzetta", "Stanza", "Piccolo magazzino", "Magazzino", "Grande magazzino", "Capannone"]

# chiave, nome, categoria, larghezza, profondità (celle), livello retrobottega, prezzo, quanti ne hai
const RAW := [
	["belt", "Nastro", 0, 1, 1, 2, 10, 18],
	["belt2", "Nastro veloce", 0, 1, 1, 3, 40, 6],
	["belt3", "Nastro express", 0, 1, 1, 5, 150, 0],
	["bay", "Baia di carico", 1, 1, 2, 2, 100, 1],
	["split", "Splitter", 1, 1, 1, 3, 80, 2],
	["merge", "Unione", 1, 1, 1, 3, 80, 1],
	["desk", "Scrivania sbustatore", 2, 2, 2, 2, 120, 2],
	["arm", "Braccio meccanico", 2, 2, 2, 5, 8000, 0],
	["line", "Linea di spacchettamento", 2, 3, 5, 6, 120000, 0],
	["rsort", "Smistatore per rarità", 3, 2, 2, 3, 600, 1],
	["psort", "Smistatore programmabile", 3, 2, 3, 4, 4000, 0],
	["dup", "Duplicatore di carte", 3, 2, 3, 4, 40000, 0],
	["crate", "Cassetta carte", 4, 1, 1, 2, 40, 2],
	["coll", "Raccoglitore", 4, 1, 2, 3, 300, 0],
	["veh", "Nastro al veicolo", 4, 1, 2, 4, 1500, 0],
	["shop", "Alimentatore espositori", 4, 1, 2, 4, 2500, 0],
	["hub", "Centralina di spedizione", 4, 1, 1, 4, 10000, 0],
]


static func make() -> Array:
	var out := []
	for r in RAW:
		out.append({"k": r[0], "n": r[1], "cat": r[2], "w": r[3], "d": r[4], "lv": r[5], "price": r[6], "own": r[7]})
	return out


static func euro(v: int) -> String:
	var s := str(v)
	var o := ""
	while s.length() > 3:
		o = "." + s.substr(s.length() - 3) + o
		s = s.substr(0, s.length() - 3)
	return s + o + " €"


static func is_belt(p: Dictionary) -> bool:
	return p.cat == 0
