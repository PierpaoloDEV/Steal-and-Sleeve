class_name BackroomLayout
extends RefCounted
## La disposizione del retrobottega (SPEC §6.1): i macchinari e i nastri piazzati sulla griglia,
## ognuno con la sua cella e il suo verso. Vive nel `Run` e si salva con lui.
## - **Le celle** sono quelle di `Backroom`: non cambiano quando la stanza si allarga, così i
##   pezzi restano dove sono.
## - **Il verso** è in quarti di giro (`turns`, 0–3): 0 guarda il fondo della stanza, poi a
##   destra, verso il muro di mezzo e a sinistra, come girando in senso orario visti dall'alto.
## - **Un pezzo ci sta** se tutte le sue celle sono nella stanza, fuori dalle celle fisse e da
##   quelle degli altri pezzi; un macchinario non va sulla cella dove sei in piedi, un nastro sì.
## - **Le curve** dei nastri non si comprano: si vedono da sole quando un nastro riceve la merce
##   da un lato invece che da dietro (`belt_shape`).
## - **Gli incastri** coi macchinari nemmeno: un nastro che dà a un macchinario, o ne riceve, si allunga da
##   solo fin dentro la bocca o contro lo scivolo (`belt_joints`).
## - **La merce dentro** (`Piece.goods`) è quella della simulazione (`BackroomSim`, §6.7): resta
##   nel pezzo quando lo si ruota e si salva con lui.
## Qui ci sono solo i fatti; soldi, Pezzi da montare e quando si costruisce li decide il Run.

## Come appare un nastro: dritto, o curvo perché la merce gli arriva da sinistra o da destra.
enum BeltShape { STRAIGHT, FROM_LEFT, FROM_RIGHT }
## Che cosa tocca un lato di un nastro: niente da raggiungere, la bocca o lo scivolo di un macchinario, o un
## altro nastro che gli si immette di fianco.
enum Joint { NONE, MOUTH, CHUTE, BELT }

## Il passo di una cella per ogni verso, nell'ordine di `turns`.
const DIRS: Array[Vector2i] = [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0)]
## Una cella che non c'è: "non sei in piedi nel retrobottega".
const NOWHERE := Vector2i(-9999, -9999)


## Un pezzo piazzato: quale macchinario, la cella più in alto a sinistra del suo ingombro e il
## verso in cui guarda.
class Piece:
	extends RefCounted
	var id := ""
	var origin := Vector2i.ZERO
	var turns := 0
	## La merce dentro (§6.7): sui nastri dalla più avanti alla più indietro, al massimo
	## `BackroomSim.BELT_SLOTS`; nella baia la bustina che aspetta di uscire; nella scrivania la
	## bustina che si apre o le sue carte che escono (il braccio lo stesso, e la linea ne ha di più);
	## nella cassetta le carte raccolte.
	var goods: Array[Goods] = []
	## Il cestino della scrivania (§6.1): le carte pronte, quando non ha nastri in uscita. Restano lì
	## finché non le prendi, anche se intanto le metti accanto un nastro.
	var basket: Array[Goods] = []
	## Il lavoro fatto sulla bustina della scrivania, in unità di `BackroomSim.WORK_PER_PACK`; per
	## bracci e linee, di `BackroomSim.FINE_WORK_PER_PACK`.
	var work := 0
	## La prossima uscita a cui la scrivania, lo splitter o lo smistatore danno la merce, a turno
	## (§6.1); per l'unione, il lato da cui ha preso l'ultima volta.
	var next_output := 0
	## La scrivania non è riuscita a dare via le sue carte nell'ultimo tick: l'uscita è bloccata.
	var stuck := false
	## La soglia dello smistatore per rarità (§6.4): le carte da questa rarità in su vanno ai lati.
	var threshold := CardSetData.Rarity.RARE
	## Le regole dello Smistatore programmabile (§6.4); null per gli altri pezzi.
	var rules: SorterRules
	var _data: MachineData

	func _init(p_id := "", p_origin := Vector2i.ZERO, p_turns := 0) -> void:
		id = p_id
		origin = p_origin
		turns = posmod(p_turns, 4)
		if id == BackroomSim.PROGRAMMABLE_SORTER_ID:
			rules = SorterRules.new()

	func data() -> MachineData:
		if _data == null:
			_data = Machines.find(id)
		return _data

	## Le carte che aspettano che tu le prenda con E: quelle della cassetta o del cestino della
	## scrivania; vuoto per gli altri pezzi.
	func collected() -> Array[Goods]:
		return goods if id == BackroomSim.CARD_BOX_ID else basket

	## Le celle che occupa.
	func cells() -> Array[Vector2i]:
		return BackroomLayout.cells_of(data(), origin, turns)

	## Il verso in cui esce la merce, come passo di una cella.
	func facing() -> Vector2i:
		return BackroomLayout.DIRS[turns]


var pieces: Array[Piece] = []
## Sale a ogni cambiamento: chi disegna la disposizione si rimette in pari solo quando cambia.
var version := 0

## Cella → pezzo e ordine della merce, rifatti solo quando `version` cambia.
var _by_cell := {}
var _by_cell_version := -1
var _flow: Array[Piece] = []
var _flow_version := -1
## Pezzo → le sue uscite (`handoffs_of`), rifatte solo quando `version` cambia.
var _handoffs := {}
var _handoffs_version := -1


## Le celle occupate da `data` con la cella in alto a sinistra in `origin`, girato di `turns`.
static func cells_of(data: MachineData, origin: Vector2i, turns: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var size := data.size_turned(turns)
	for dx in size.x:
		for dz in size.y:
			out.append(origin + Vector2i(dx, dz))
	return out


## Dove va la cella in alto a sinistra di `data` girato di `turns` perché il suo ingombro stia
## intorno alla cella mirata `aimed`.
static func origin_for(data: MachineData, aimed: Vector2i, turns: int) -> Vector2i:
	var size := data.size_turned(turns)
	return aimed - Vector2i((size.x - 1) / 2, (size.y - 1) / 2)


## Il verso (0–3) del passo `step` fra due celle accanto; -1 se non sono accanto.
static func turns_of(step: Vector2i) -> int:
	return DIRS.find(step)


## Da che lato di `piece` sta la cella accanto `outside`, guardando dalla sua cella `own`: 0
## davanti, 1 a destra, 2 dietro, 3 a sinistra (come `turns`, ma rispetto al verso del pezzo).
static func side_of(piece: Piece, own: Vector2i, outside: Vector2i) -> int:
	return posmod(turns_of(outside - own) - piece.turns, 4)


## Le celle in fila da `from` (esclusa) a `to` (compresa), una accanto all'altra: prima nel
## verso in cui ci si è spostati di più, poi nell'altro. Serve a stendere i nastri quando lo
## sguardo salta più di una cella in un colpo.
static func steps_between(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var at := from
	var delta := to - from
	var across_first := absi(delta.x) >= absi(delta.y)
	for leg in 2:
		if (leg == 0) == across_first:
			while at.x != to.x:
				at.x += signi(delta.x)
				out.append(at)
		else:
			while at.y != to.y:
				at.y += signi(delta.y)
				out.append(at)
	return out


## Il pezzo che occupa la cella `cell`; null se è libera.
func piece_at(cell: Vector2i) -> Piece:
	if _by_cell_version != version:
		_by_cell.clear()
		for piece in pieces:
			for own in piece.cells():
				_by_cell[own] = piece
		_by_cell_version = version
	return _by_cell.get(cell)


## Dove `piece` passa la merce (§6.1, §6.7), come coppie [cella sua, cella accanto]: un nastro
## alla cella davanti, un macchinario alle sue uscite, la scrivania sbustatore a ogni nastro
## accanto che non punta dentro di lei.
func handoffs_of(piece: Piece) -> Array[Array]:
	if _handoffs_version != version:
		_handoffs.clear()
		_handoffs_version = version
	if not _handoffs.has(piece):
		_handoffs[piece] = _find_handoffs(piece)
	return _handoffs[piece]


func _find_handoffs(piece: Piece) -> Array[Array]:
	var out: Array[Array] = []
	var data := piece.data()
	if data.belt:
		out.append([piece.origin, piece.origin + piece.facing()])
		return out
	if data.ports in [MachineData.Ports.IN_ANY, MachineData.Ports.NONE]:
		return out
	var own := piece.cells()
	for next in outputs_of(piece):
		var from := Vector2i.ZERO
		for step in DIRS:
			if next - step in own:
				from = next - step
				break
		if data.ports == MachineData.Ports.FREE:
			var there := piece_at(next)
			if there == null or not there.data().belt or next + there.facing() in own:
				continue
		out.append([from, next])
	return out


## I pezzi nell'ordine in cui la simulazione li fa passare la merce: ognuno dopo quelli a cui la
## passa, così in un solo giro per tick la merce scorre su tutta una fila di nastri senza buchi.
## Dove la merce gira in tondo, il cerchio si spezza in un punto qualsiasi ma sempre lo stesso.
## Si ricalcola solo quando la disposizione cambia.
func flow_order() -> Array[Piece]:
	if _flow_version == version:
		return _flow
	_flow.clear()
	var seen := {}
	for root in pieces:
		if seen.has(root):
			continue
		seen[root] = true
		# Visita in profondità senza ricorsione: una fila di nastri può essere lunghissima.
		var stack: Array[Array] = [[root, _downstream(root), 0]]
		while not stack.is_empty():
			var top: Array = stack.back()
			var next_ones: Array[Piece] = top[1]
			if top[2] < next_ones.size():
				var next: Piece = next_ones[top[2]]
				top[2] += 1
				if not seen.has(next):
					seen[next] = true
					stack.append([next, _downstream(next), 0])
			else:
				_flow.append(top[0])
				stack.pop_back()
	_flow_version = version
	return _flow


func _downstream(piece: Piece) -> Array[Piece]:
	var out: Array[Piece] = []
	for pair in handoffs_of(piece):
		var there := piece_at(pair[1])
		if there != null and there != piece and not there in out:
			out.append(there)
	return out


## Se `data` girato di `turns` ci sta con la cella in alto a sinistra in `origin`, nel
## retrobottega di livello `level`, col giocatore in piedi su `standing`. `ignore` è un pezzo
## che non conta (quello che si sta ruotando).
func fits(data: MachineData, origin: Vector2i, turns: int, level: int, standing := NOWHERE,
		ignore: Piece = null) -> bool:
	if data == null:
		return false
	var fixed := Backroom.fixed_cells(level)
	for cell in cells_of(data, origin, turns):
		if not Backroom.in_room(level, cell) or cell in fixed:
			return false
		if not data.belt and cell == standing:
			return false
		var there := piece_at(cell)
		if there != null and there != ignore:
			return false
	return true


## Mette il pezzo, senza controllare se ci sta (lo fa chi lo chiede, con `fits`).
func add(id: String, origin: Vector2i, turns: int) -> Piece:
	var piece := Piece.new(id, origin, turns)
	pieces.append(piece)
	version += 1
	return piece


## Toglie il pezzo `piece`.
func remove(piece: Piece) -> void:
	pieces.erase(piece)
	version += 1


## Gira il pezzo di un quarto di giro in senso orario sul posto, intorno al suo centro. False,
## senza cambiare niente, se girato non ci sta più (§6.1).
func rotate(piece: Piece, level: int, standing := NOWHERE) -> bool:
	var data := piece.data()
	var size := data.size_turned(piece.turns)
	var center := piece.origin + Vector2i((size.x - 1) / 2, (size.y - 1) / 2)
	var turns := (piece.turns + 1) % 4
	var origin := origin_for(data, center, turns)
	if not fits(data, origin, turns, level, standing, piece):
		return false
	piece.origin = origin
	piece.turns = turns
	version += 1
	return true


## Gira il pezzo `piece` verso `turns` così com'è, senza controllare se ci sta: per i nastri, che
## occupano una cella sola.
func turn(piece: Piece, turns: int) -> void:
	piece.turns = posmod(turns, 4)
	version += 1


## Se dalla cella `from` la merce esce verso la cella `cell`: un nastro che ci punta, o un
## macchinario che ha lì davanti la sua uscita.
func feeds(from: Vector2i, cell: Vector2i) -> bool:
	var piece := piece_at(from)
	if piece == null:
		return false
	if piece.data().belt:
		return from + piece.facing() == cell
	return cell in outputs_of(piece)


## Le celle davanti alle uscite di `piece`, dove mette la merce (§6.1): davanti, e ai lati per
## splitter e smistatori. La scrivania sbustatore dà su ogni nastro accanto.
func outputs_of(piece: Piece) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var data := piece.data()
	var sides: Array[int] = []
	match data.ports:
		MachineData.Ports.STRAIGHT, MachineData.Ports.MERGE, MachineData.Ports.OUT_ONLY:
			sides = [piece.turns]
		MachineData.Ports.SPLIT:
			sides = [piece.turns, (piece.turns + 1) % 4, (piece.turns + 3) % 4]
		MachineData.Ports.FREE:
			sides = [0, 1, 2, 3]
	var own := piece.cells()
	for side in sides:
		for cell in own:
			var next := cell + DIRS[side]
			if not next in own and not next in out:
				out.append(next)
	return out


## Se `piece` prende la merce che gli arriva dalla cella `from`, accanto alla sua cella `cell`
## (§6.1): dietro entra, e per l'unione anche dai lati. Chi prende da ogni lato (cassetta,
## scrivania) e i nastri hanno le loro regole e qui dicono sempre sì.
func takes_from(piece: Piece, from: Vector2i, cell: Vector2i) -> bool:
	match piece.data().ports:
		MachineData.Ports.STRAIGHT, MachineData.Ports.SPLIT:
			return side_of(piece, cell, from) == 2
		MachineData.Ports.MERGE:
			return side_of(piece, cell, from) != 0
		MachineData.Ports.OUT_ONLY, MachineData.Ports.NONE:
			return false
	return true


## Dove lo Smistatore programmabile `piece` passa la merce verso la sua uscita `exit` (§6.4,
## come `SorterRules.EXIT_SIDES`): le coppie [cella sua, cella accanto] di quel lato con un
## nastro che va via. Vuoto se l'uscita non ha nastro e non si può usare.
func exit_handoffs(piece: Piece, exit: int) -> Array[Array]:
	var out: Array[Array] = []
	for pair in handoffs_of(piece):
		var belt := piece_at(pair[1])
		if side_of(piece, pair[0], pair[1]) == SorterRules.EXIT_SIDES[exit] and belt != null \
				and belt.data().belt and pair[1] + belt.facing() != pair[0]:
			out.append(pair)
	return out


## Per ogni uscita dello Smistatore programmabile `piece`, se ha un nastro (§6.4).
func usable_exits(piece: Piece) -> Array[bool]:
	var out: Array[bool] = []
	for exit in SorterRules.BOXES:
		out.append(not exit_handoffs(piece, exit).is_empty())
	return out


## Il primo macchinario che incontra il nastro dell'uscita `exit` dello Smistatore programmabile
## `piece`, come id (§6.4): conta anche se poi lascia proseguire le carte. "" se l'uscita non ha
## nastro, o il nastro finisce nel vuoto o gira in tondo.
func exit_destination(piece: Piece, exit: int) -> String:
	var pairs := exit_handoffs(piece, exit)
	if pairs.is_empty():
		return ""
	var at: Piece = piece_at(pairs[0][1])
	var seen := {}
	while at != null and at.data().belt and not seen.has(at):
		seen[at] = true
		at = piece_at(at.origin + at.facing())
	return at.id if at != null and not at.data().belt and at != piece else ""


## Come appare il nastro `piece`: dritto se la merce gli arriva da dietro (o da nessuna parte, o
## da tutti e due i lati), curvo se gli arriva da un lato solo (§6.1).
func belt_shape(piece: Piece) -> BeltShape:
	var cell := piece.origin
	if feeds(cell - piece.facing(), cell):
		return BeltShape.STRAIGHT
	var left := cell + DIRS[(piece.turns + 3) % 4]
	var right := cell + DIRS[(piece.turns + 1) % 4]
	var from_left := feeds(left, cell)
	var from_right := feeds(right, cell)
	if from_left and not from_right:
		return BeltShape.FROM_LEFT
	if from_right and not from_left:
		return BeltShape.FROM_RIGHT
	return BeltShape.STRAIGHT


## Come il nastro `piece` si incastra nei macchinari accanto (§6.1), un `Joint` per lato: davanti, a destra,
## dietro, a sinistra (come `side_of`). Davanti entra nella bocca di chi prende la sua merce; dagli altri lati
## parte dallo scivolo di chi gliene dà, o dalla bocca della scrivania, che non ha scivoli. Di fianco conta anche
## un nastro che ci si immette.
func belt_joints(piece: Piece) -> Array[Joint]:
	var out: Array[Joint] = [Joint.NONE, Joint.NONE, Joint.NONE, Joint.NONE]
	var cell := piece.origin
	for side in 4:
		var beside := cell + DIRS[(piece.turns + side) % 4]
		var there := piece_at(beside)
		if there == null:
			continue
		if there.data().belt:
			if side in [1, 3] and feeds(beside, cell):
				out[side] = Joint.BELT
		elif side == 0:
			if takes_from(there, cell, beside):
				out[side] = Joint.MOUTH
		elif feeds(beside, cell):
			out[side] = Joint.MOUTH if there.data().ports == MachineData.Ports.FREE else Joint.CHUTE
	return out


## La disposizione come dati semplici, per il salvataggio.
func to_list() -> Array:
	return pieces.map(func(piece: Piece) -> Dictionary:
		var out := {"id": piece.id, "x": piece.origin.x, "z": piece.origin.y, "turns": piece.turns}
		if not piece.goods.is_empty():
			out["goods"] = piece.goods.map(func(g: Goods) -> Dictionary: return g.to_dict())
		if not piece.basket.is_empty():
			out["basket"] = piece.basket.map(func(g: Goods) -> Dictionary: return g.to_dict())
		if piece.work > 0:
			out["work"] = piece.work
		if piece.next_output > 0:
			out["next"] = piece.next_output
		if piece.id == BackroomSim.RARITY_SORTER_ID:
			out["threshold"] = piece.threshold
		if piece.rules != null:
			out["rules"] = piece.rules.to_dict()
		return out)


## La disposizione di `to_list`, riletta; un pezzo sconosciuto o storto rovina il salvataggio.
static func from_list(data: SaveReader, items: Array) -> BackroomLayout:
	var layout := BackroomLayout.new()
	for item: Variant in items:
		var piece := data.child(item)
		var id := piece.text("id")
		var turns := piece.integer("turns")
		if Machines.find(id) == null or turns < 0 or turns > 3:
			data.fail()
			continue
		var added := layout.add(id, Vector2i(piece.integer("x"), piece.integer("z")), turns)
		# La merce è arrivata con la simulazione: i salvataggi di prima hanno i pezzi vuoti.
		if piece.optional("goods") != null:
			for saved: Variant in piece.list("goods"):
				var goods := Goods.from_reader(piece.child(saved))
				if goods != null:
					added.goods.append(goods)
		if piece.optional("basket") != null:
			for saved: Variant in piece.list("basket"):
				var card := Goods.from_reader(piece.child(saved))
				if card != null:
					added.basket.append(card)
		if piece.optional("work") != null:
			added.work = piece.integer("work")
		if piece.optional("next") != null:
			added.next_output = piece.integer("next")
		if piece.optional("threshold") != null:
			added.threshold = piece.integer("threshold") as CardSetData.Rarity
		if added.rules != null and piece.optional("rules") != null:
			added.rules = SorterRules.from_reader(piece.child(piece.optional("rules")))
		if not BackroomSim.holds_valid(added):
			data.fail()
	return layout


## Se nessun pezzo si sovrappone a un altro o a una cella fissa e tutti stanno nella stanza del
## livello `level`: un salvataggio che dice altrimenti è rovinato.
func is_valid(level: int) -> bool:
	var taken := {}
	var fixed := Backroom.fixed_cells(level)
	for piece in pieces:
		for cell in piece.cells():
			if taken.has(cell) or cell in fixed or not Backroom.in_room(level, cell):
				return false
			taken[cell] = true
	return true
