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
## Qui ci sono solo i fatti; soldi, Pezzi da montare e quando si costruisce li decide il Run.

## Come appare un nastro: dritto, o curvo perché la merce gli arriva da sinistra o da destra.
enum BeltShape { STRAIGHT, FROM_LEFT, FROM_RIGHT }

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

	func _init(p_id := "", p_origin := Vector2i.ZERO, p_turns := 0) -> void:
		id = p_id
		origin = p_origin
		turns = posmod(p_turns, 4)

	func data() -> MachineData:
		return Machines.find(id)

	## Le celle che occupa.
	func cells() -> Array[Vector2i]:
		return BackroomLayout.cells_of(data(), origin, turns)

	## Il verso in cui esce la merce, come passo di una cella.
	func facing() -> Vector2i:
		return BackroomLayout.DIRS[turns]


var pieces: Array[Piece] = []
## Sale a ogni cambiamento: chi disegna la disposizione si rimette in pari solo quando cambia.
var version := 0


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
	for piece in pieces:
		if cell in piece.cells():
			return piece
	return null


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


## La disposizione come dati semplici, per il salvataggio.
func to_list() -> Array:
	return pieces.map(func(piece: Piece) -> Dictionary:
		return {"id": piece.id, "x": piece.origin.x, "z": piece.origin.y, "turns": piece.turns})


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
		layout.add(id, Vector2i(piece.integer("x"), piece.integer("z")), turns)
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
