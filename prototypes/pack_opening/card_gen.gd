# PROTOTIPO USA E GETTA. Genera i dati di una carta da (set, numero, rarità): stesso seed = stessa carta.
class_name CardGen

const RARITIES := ["Comune", "Non comune", "Rara", "Ultra rara", "Segreta", "Leggendaria"]
const RAR_COL := [Color("9aa3ad"), Color("4caf6a"), Color("3b82e0"), Color("9b4fe0"), Color("e0433f"), Color("f5b921")]
const TYPES := ["Fritto", "Gommoso", "Elettrico", "Polveroso", "Cosmico", "Bagnato"]
const TYPE_COL := [Color("e8952e"), Color("ec6fa9"), Color("f2cf2c"), Color("a58a6b"), Color("6a55c9"), Color("3fa7d6")]
const SETS := [
	{name = "Mostri del Condominio", code = "CON", bg = [Color("f2c9a0"), Color("d9906a")],
		pal = [Color("c4563f"), Color("7a6bb0"), Color("d9a441"), Color("5f8f86"), Color("b5657c")],
		titles = ["del Terzo Piano", "senza Ascensore", "dell'Assemblea", "il Moroso", "del Sottoscala"],
		moves = ["Trapano alle 7", "Voto contrario", "Citofono a vuoto", "Perdita dal soffitto"]},
	{name = "Verdure Arrabbiate", code = "VER", bg = [Color("dcecae"), Color("8fbf5a")],
		pal = [Color("e0662f"), Color("c8333a"), Color("6a9a3a"), Color("7d4a8c"), Color("e3c04a")],
		titles = ["il Furibondo", "Mai Lessato", "dell'Orto Nero", "il Permaloso", "Fuori Stagione"],
		moves = ["Soffritto", "Buccia di scorta", "Minestrone", "Insulto al dente"]},
	{name = "Leggende del Parcheggio", code = "PAR", bg = [Color("c3cbd6"), Color("7d8aa0")],
		pal = [Color("e2574c"), Color("3f78b5"), Color("e8b63a"), Color("50585f"), Color("58a87a")],
		titles = ["in Doppia Fila", "senza Ticket", "il Tamponatore", "delle Strisce Blu", "col Motore Acceso"],
		moves = ["Retromarcia", "Multa a sorpresa", "Colpo di clacson", "Cinque minuti soli"]},
	{name = "Spazio Profondo Low-Cost", code = "SPA", bg = [Color("4a3f86"), Color("1f1b46")],
		pal = [Color("58c9b9"), Color("e06fa8"), Color("8fd14f"), Color("f09a3e"), Color("7fa5f0")],
		titles = ["senza Bagaglio", "in Offerta", "della Classe Z", "il Rimborsabile", "con Scalo"],
		moves = ["Raggio usato", "Gravità a noleggio", "Ritardo cosmico", "Buco quasi nero"]},
]
const SYL_A := ["Bron", "Gru", "Zum", "Pat", "Sgra", "Mor", "Cic", "Fro", "Bla", "Tru", "Gno", "Spe"]
const SYL_B := ["to", "bi", "la", "fo", "cco", "ga", "ru", "zzi", "mba", "ne"]
const SYL_C := ["lauro", "zilla", "pone", "gnac", "tto", "dorso", "mino", "brax", "nocchio", "ldo"]

static func make(set_i: int, num: int, rarity: int, salt: int, flags := {}) -> Dictionary:
	var r := RandomNumberGenerator.new()
	r.seed = hash([set_i, num, rarity, salt])
	var s: Dictionary = SETS[set_i]
	var c := {
		set_i = set_i, num = num, rarity = rarity, seed = r.seed,
		name = _pick(r, SYL_A) + _pick(r, SYL_B) + _pick(r, SYL_C),
		title = _pick(r, s.titles), move = _pick(r, s.moves),
		type = r.randi() % TYPES.size(),
		hp = (3 + rarity * 2 + r.randi() % 4) * 10, atk = (1 + rarity + r.randi() % 4) * 10,
		body = r.randi() % 5, eyes = r.randi() % 5, mouth = r.randi() % 5,
		horns = r.randi() % 5, acc = r.randi() % 2, pattern = r.randi() % 3, arms = r.randi() % 3,
		angry = r.randf() < 0.6, wide = r.randf_range(0.85, 1.2), tall = r.randf_range(0.85, 1.15),
		holo = flags.get("holo", false), full = flags.get("full", false), err = flags.get("err", false),
		misprint = flags.get("misprint", ""), copy = flags.get("copy", false),
	}
	var k := r.randi() % 5
	c["col"] = s.pal[k]
	c["col2"] = s.pal[(k + 1 + r.randi() % 4) % 5]
	if c.err:
		var n: String = c.name # nome sbagliato: due lettere scambiate, una ripetuta
		c.name = n[0] + n[2] + n[1] + n[3] + n[3] + n.substr(5)
	return c

static func _pick(r: RandomNumberGenerator, a: Array) -> String:
	return a[r.randi() % a.size()]
