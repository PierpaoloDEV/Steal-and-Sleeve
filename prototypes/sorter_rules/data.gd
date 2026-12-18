extends RefCounted
## PROTOTIPO USA E GETTA. Carte, condizioni e configurazioni pronte, uguali per tutte le varianti.

const RAR := ["Comune", "Non comune", "Rara", "Ultra rara", "Segreta", "Leggendaria"]
const RAR_COL := [Color("9aa3ad"), Color("4caf6a"), Color("3b82e0"), Color("9b4fe0"), Color("e0433f"), Color("f5b921")]
const RAR_VAL := [0.05, 0.25, 1.5, 8.0, 40.0, 250.0]
const RAR_W := [34.0, 26.0, 20.0, 12.0, 6.0, 2.0] # gonfiate: qui servono carte diverse da guardare
const SETS := ["Mostri del Condominio", "Verdure Arrabbiate", "Leggende del Parcheggio", "Spazio Profondo Low-Cost"]
const SET_MUL := [1.0, 2.5, 6.0, 15.0]
const VARS := ["Olografica", "Full art", "Errore di stampa"]
const SYL_A := ["Bron", "Gru", "Zum", "Pat", "Sgra", "Mor", "Cic", "Fro", "Bla", "Tru", "Gno", "Spe"]
const SYL_B := ["to", "bi", "la", "fo", "cco", "ga", "ru", "zzi", "mba", "ne"]
const SYL_C := ["lauro", "zilla", "pone", "gnac", "tto", "dorso", "mino", "brax", "nocchio", "ldo"]

const OUT := ["Collezione", "Negozio", "Ingrosso"]
const OUT_COL := [Color("f08a3c"), Color("22b5a5"), Color("e065a5")]
const OUT_SYM := ["●", "▲", "■"]
const EURO := [1, 2, 5, 10, 25, 50, 100]
const EURO_T := ["1 €", "2 €", "5 €", "10 €", "25 €", "50 €", "100 €"]

# testo, valori possibili
const CONDS := [
	["Manca nell'album", []],
	["È già nell'album", []],
	["Rarità almeno", RAR],
	["Rarità al massimo", RAR],
	["È del set", SETS],
	["Variante:", ["qualsiasi", "Olografica", "Full art", "Errore di stampa"]],
	["Vale almeno", EURO_T],
	["Vale al massimo", EURO_T],
	["È in tendenza oggi", []],
	["È una copia", []],
	["È un originale", []],
	["Originale non ancora duplicato", []],
]
const DEFVAL := [0, 0, 3, 1, 0, 0, 2, 0, 0, 0, 0, 0]

const PRESETS := [
	{"name": "Prima l'album", "rules": [[[[0, 0]], 0], [[[6, 2]], 1]], "rest": 2},
	{"name": "Vetrina ricca", "rules": [[[[2, 2]], 1], [[[0, 0]], 0]], "rest": 2},
	{"name": "Tieni i tesori", "rules": [[[[2, 4]], 0], [[[5, 0]], 0]], "rest": 2},
	{"name": "Via tutto", "rules": [], "rest": 2},
]


static func matches(c: Dictionary, cond: Array) -> bool:
	var v: int = cond[1]
	match int(cond[0]):
		0: return c.missing
		1: return not c.missing and not c.copy
		2: return c.rar >= v
		3: return c.rar <= v
		4: return c.set_i == v
		5: return (c.vari >= 0) if v == 0 else (c.vari == v - 1)
		6: return c.val >= EURO[v]
		7: return c.val <= EURO[v]
		8: return c.trend
		9: return c.copy
		10: return not c.copy
		11: return not c.copy and not c.dup
	return false


static func text(cond: Array) -> String:
	var d: Array = CONDS[cond[0]]
	return d[0] if d[1].is_empty() else "%s %s" % [d[0], d[1][cond[1]]]


static func step_val(cond: Array, s: int) -> void:
	var n: int = CONDS[cond[0]][1].size()
	if n > 0:
		cond[1] = posmod(cond[1] + s, n)


static func make_card(album: Dictionary) -> Dictionary:
	var r := randf() * 100.0
	var rar := 0
	while rar < 5 and r > RAR_W[rar]:
		r -= RAR_W[rar]
		rar += 1
	var s := randi() % 4
	var num := randi() % 12 + rar * 12
	var c := {"rar": rar, "set_i": s, "num": num, "key": "%d-%d" % [s, num]}
	var h := hash(c.key)
	c["name"] = SYL_A[h % 12] + SYL_B[(h / 12) % 10] + SYL_C[(h / 120) % 10]
	c["vari"] = -1
	if randf() < 0.14:
		c.vari = 0
	elif rar >= 4 and randf() < 0.3:
		c.vari = 1
	elif randf() < 0.03:
		c.vari = 2
	c["copy"] = randf() < 0.1
	c["dup"] = not c.copy and randf() < 0.05
	c["trend"] = h % 7 == 0
	c["val"] = RAR_VAL[rar] * SET_MUL[s] * [1.0, 2.0, 3.0, 5.0][c.vari + 1] * (0.4 if c.copy else 1.0) * (1.3 if c.trend else 1.0)
	# ~55% dell'album già pieno all'avvio, deciso dalla chiave
	c["missing"] = not c.copy and not album.has(c.key) and (h / 7) % 100 >= 55
	return c


static func euro(v: float) -> String:
	return ("%.2f €" % v).replace(".", ",") if v < 10 else "%d €" % roundi(v)


static func tags(c: Dictionary) -> String:
	var a: PackedStringArray = []
	if c.missing: a.append("MANCA")
	if c.copy: a.append("COPIA")
	if c.vari >= 0: a.append(VARS[c.vari])
	if c.trend: a.append("tendenza")
	return " · ".join(a)
