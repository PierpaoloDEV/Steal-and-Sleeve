# PROTOTIPO USA E GETTA. Dati di una carta da (set, numero, rarità). Gli 11 set e i colori sono quelli di SPEC.md §7.1.
class_name CardGen

const RARITIES := ["Comune", "Non comune", "Rara", "Ultra rara", "Segreta", "Leggendaria"]
const RAR_COL := [Color("9aa3ad"), Color("4caf6a"), Color("3b82e0"), Color("9b4fe0"), Color("e0433f"), Color("f5b921")]
const TYPES := ["Fritto", "Gommoso", "Elettrico", "Polveroso", "Cosmico", "Bagnato"]
const TYPE_COL := [Color("e8952e"), Color("ec6fa9"), Color("f2cf2c"), Color("a58a6b"), Color("6a55c9"), Color("3fa7d6")]
const STYLES := ["Classico", "Fumetto", "Pixel", "Neon", "Museo", "Schizzo"]
const STYLE_SET := [0, 1, 3, 5, 7, 9] # set usato per mostrare ogni stile
static var SETS := [
	_s("Mostri del Condominio", "CON", 0, "c4563f 7a6bb0 d9a441 5f8f86 b5657c f2c9a0 d9906a", ["senza Ascensore", "il Moroso", "dell'Assemblea"]),
	_s("Verdure Arrabbiate", "VER", 1, "e0662f c8333a 6a9a3a 7d4a8c e3c04a dcecae 8fbf5a", ["Mai Lessato", "il Furibondo", "Fuori Stagione"]),
	_s("Leggende del Parcheggio", "PAR", 1, "e2574c 3f78b5 e8b63a 50585f 58a87a c3cbd6 7d8aa0", ["in Doppia Fila", "senza Ticket", "il Tamponatore"]),
	_s("Elettrodomestici in Rivolta", "ELE", 2, "7fcfb0 f3e6c4 d8453e e79a4b 5b6770 bfe3f2 79b6d6", ["in Garanzia", "Scollegato", "Classe G"]),
	_s("Impiegati dell'Oltretomba", "OLT", 2, "7f9183 8c2f3f e6dcc3 4d4a57 c99b3f d9692b 7a2d1a", ["in Pausa Eterna", "dello Sportello 9", "il Timbrato"]),
	_s("Spazio Profondo Low-Cost", "SPA", 3, "58c9b9 e06fa8 8fd14f f09a3e 7fa5f0 4a3f86 1f1b46", ["senza Bagaglio", "della Classe Z", "con Scalo"]),
	_s("Discoteca degli Abissi", "ABI", 3, "3fd6e8 e84fc0 f5dc4a 7d6cf0 4fe0a0 1b3a6b 0b1a38", ["della Pista", "Senza Branchie", "il Ballerino"]),
	_s("Divinità in Pensione", "DIV", 4, "f1e9d8 d9b24a 9cc9e6 c9a9c9 a9b88a d6ecf8 93c4e8", ["della Panchina", "il Dimenticato", "con la Minima"]),
	_s("Nobili al Verde", "NOB", 4, "7c2f6b e8c4c4 b59a55 4a5a86 9a3d3d 3f6b54 213d30", ["il Pignorato", "senza Eredi", "del Debito"]),
	_s("Scarabocchi dell'Ultimo Banco", "SCA", 5, "2f55b5 d83a3a f2c93a 4f9a5a 6b6b6b fbfaf2 c9d8ea", ["Non Giustificato", "il Ripetente", "della Ricreazione"]),
	_s("Invenzioni Mai Funzionate", "INV", 5, "c0723f 5fb8a8 9a4a2a d8b04a 6f7a85 3f6fae 234678", ["da Collaudare", "senza Manuale", "il Brevettato"]),
]
const SYL_A := ["Bron", "Gru", "Zum", "Pat", "Sgra", "Mor", "Cic", "Fro", "Bla", "Tru", "Gno", "Spe"]
const SYL_B := ["to", "bi", "la", "fo", "cco", "ga", "ru", "zzi", "mba", "ne"]
const SYL_C := ["lauro", "zilla", "pone", "gnac", "tto", "dorso", "mino", "brax", "nocchio", "ldo"]

static func _s(n: String, code: String, style: int, cols: String, titles: Array) -> Dictionary:
	var a := []
	for h in cols.split(" "):
		a.append(Color(h))
	return {name = n, code = code, style = style, pal = a.slice(0, 5), bg = a.slice(5), titles = titles}

static func make(set_i: int, num: int, rarity: int, salt: int, mode: int, flags := {}) -> Dictionary:
	var r := RandomNumberGenerator.new()
	r.seed = hash([set_i, num, rarity, salt])
	var s: Dictionary = SETS[set_i]
	var c := {
		set_i = set_i, num = num, rarity = rarity, seed = r.seed, mode = mode, style = flags.get("style", s.style),
		name = _pick(r, SYL_A) + _pick(r, SYL_B) + _pick(r, SYL_C), title = _pick(r, s.titles),
		type = r.randi() % TYPES.size(),
		def = (3 + rarity * 2 + r.randi() % 4) * 10, atk = (1 + rarity + r.randi() % 4) * 10,
		body = r.randi() % 5, eyes = r.randi() % 5, mouth = r.randi() % 5,
		horns = r.randi() % 5, acc = r.randi() % 2, pattern = r.randi() % 3, arms = r.randi() % 3,
		angry = r.randf() < 0.6, wide = r.randf_range(0.85, 1.2), tall = r.randf_range(0.85, 1.15),
		holo = flags.get("holo", false), full = flags.get("full", false), pack = flags.get("pack", false), err = false,
	}
	var k := r.randi() % 5
	c["col"] = s.pal[k]
	c["col2"] = s.pal[(k + 1 + r.randi() % 4) % 5]
	return c

static func _pick(r: RandomNumberGenerator, a: Array) -> String:
	return a[r.randi() % a.size()]
