extends RefCounted
## Il retrobottega del simulatore: monta davvero i macchinari nel `Run`, con moduli già pronti messi
## dove ci stanno. Un modulo è una fila completa, dalle bustine del Deposito alle carte vendute, coi
## pezzi accostati e pochi nastri: così quello che si apre in un giorno lo decide `BackroomSim`.
## - **Senza automazione** (retrobottega 2 e 3): baia, scrivania, due nastri e due cassette, che il
##   giocatore svuota la sera.
## - **Automatico** (dal 4): in fondo ci sono i Nastri al veicolo, e la Centralina fa partire tutto.
## - **Col Duplicatore**: uno smistatore per rarità gli manda solo le carte sopra una soglia.

const BAY := "loading_bay"
const DESK := "unpacker_desk"
const BOX := "card_box"
const SORTER := "rarity_sorter"
const TO_VEHICLE := "vehicle_belt"
const HUB := "shipping_hub"
const DUPLICATOR := "duplicator"
const ARM := "robot_arm"
const LINE := "unpacking_line"
## Il nastro di ogni modulo: il più veloce che il retrobottega apre.
const ANY_BELT := "belt"

## I moduli, come `[pezzo, x, z, verso]` con la merce che va verso +Z (`BackroomLayout.DIRS`).
const BY_HAND: Array = [[BAY, 0, 0, 0], [DESK, 0, 2, 0], [ANY_BELT, 0, 4, 0], [ANY_BELT, 1, 4, 0],
		[BOX, 0, 5, 0], [BOX, 1, 5, 0]]
const DESK_ALONE: Array = [[BAY, 0, 0, 0], [DESK, 0, 2, 0], [ANY_BELT, 0, 4, 0], [ANY_BELT, 1, 4, 0],
		[TO_VEHICLE, 0, 5, 1]]
const DESKS_AND_DUPLICATOR: Array = [
		[BAY, 0, 0, 0], [DESK, 0, 2, 0], [ANY_BELT, 0, 4, 0], [ANY_BELT, 1, 4, 0], [SORTER, 0, 5, 0],
		[TO_VEHICLE, 0, 7, 1],
		[BAY, 4, 0, 0], [DESK, 4, 2, 0], [ANY_BELT, 4, 4, 0], [ANY_BELT, 5, 4, 0], [SORTER, 4, 5, 0],
		[TO_VEHICLE, 4, 7, 1],
		[ANY_BELT, 2, 5, 0], [ANY_BELT, 2, 6, 0], [ANY_BELT, 3, 5, 0], [ANY_BELT, 3, 6, 0],
		[DUPLICATOR, 2, 7, 0]]
const ARM_ALONE: Array = [[BAY, 0, 0, 0], [ARM, 0, 2, 0], [TO_VEHICLE, 0, 4, 1]]
const ARMS_AND_DUPLICATOR: Array = [
		[BAY, 0, 0, 0], [ARM, 0, 2, 0], [SORTER, 0, 4, 0], [TO_VEHICLE, 0, 6, 1],
		[BAY, 4, 0, 0], [ARM, 4, 2, 0], [SORTER, 4, 4, 0], [TO_VEHICLE, 4, 6, 1],
		[ANY_BELT, 2, 4, 0], [ANY_BELT, 2, 5, 0], [ANY_BELT, 3, 4, 0], [ANY_BELT, 3, 5, 0],
		[DUPLICATOR, 2, 6, 0]]
const LINE_ALONE: Array = [[LINE, 0, 0, 0], [TO_VEHICLE, 0, 5, 1], [TO_VEHICLE, 2, 5, 0]]
const LINE_AND_DUPLICATOR: Array = [[LINE, 1, 0, 0], [SORTER, 0, 5, 0], [SORTER, 3, 5, 0],
		[ANY_BELT, 2, 5, 0], [ANY_BELT, 2, 6, 0], [ANY_BELT, 2, 7, 0],
		[TO_VEHICLE, 0, 7, 1], [TO_VEHICLE, 3, 7, 1],
		[SORTER, 2, 8, 0], [TO_VEHICLE, 2, 10, 1], [DUPLICATOR, 4, 8, 1]]

## Quello che il giocatore vuole montato.
class Plan:
	var desks := 0
	var arms := 0
	var lines := 0
	var duplicators := 0
	var automatic := false

	func copy() -> Plan:
		var out := Plan.new()
		out.desks = desks
		out.arms = arms
		out.lines = lines
		out.duplicators = duplicators
		out.automatic = automatic
		return out

	func key() -> int:
		return desks + 100 * arms + 10_000 * lines + 100_000 * duplicators + (10_000_000 if automatic else 0)


## Le disposizioni già cercate, per retrobottega e piano: null se il piano non ci sta.
var _found := {}


## I pezzi da piazzare per `plan` nel retrobottega `level`, come `[pezzo, cella, verso]`; null se non ci
## stanno.
func blueprint(level: int, plan: Plan) -> Variant:
	var key := level * 100_000_000 + plan.key()
	if not _found.has(key):
		_found[key] = _pack(level, plan)
	return _found[key]


## Quanto costa comprare quello che manca per montare `plan`, in centesimi; -1 se non ci sta o
## se manca una scrivania, che arriva solo con lo sbustatore.
func missing_price(run: Run, plan: Plan) -> int:
	var pieces: Variant = blueprint(run.backroom_level, plan)
	if pieces == null:
		return -1
	var needed := {}
	for piece: Array in pieces:
		needed[piece[0]] = needed.get(piece[0], 0) + 1
	var total := 0
	for id: String in needed:
		var missing := maxi(0, needed[id] - _owned(run, id))
		if missing > 0 and not Machines.find(id).for_sale():
			return -1
		total += missing * run.machine_price(id)
	return total


## Smonta tutto e rimonta il retrobottega secondo `plan`, comprando quello che manca. False se non ci
## sta o non bastano i soldi.
func build(run: Run, plan: Plan) -> bool:
	var price := missing_price(run, plan)
	if price < 0 or price > run.money:
		return false
	for piece in run.layout.pieces.duplicate():
		run.dismantle(piece.origin)
	for piece: Array in blueprint(run.backroom_level, plan):
		if run.part_count(piece[0]) == 0 and not run.buy_machine(piece[0], 1, true):
			return false
		if run.place_part(piece[0], piece[1], piece[2]) == null:
			push_error("Il pezzo %s non ci sta in %s" % [piece[0], piece[1]])
			return false
	return true


## La rarità da cui le carte vanno al Duplicatore: la più bassa che i Duplicatori riescono a smaltire,
## se no gli smistatori si fermano ad aspettarli.
static func threshold(packs_per_minute: float, copies_per_minute: float) -> CardSetData.Rarity:
	for rarity: int in [CardSetData.Rarity.ULTRA_RARE, CardSetData.Rarity.SECRET]:
		var share := 0.0
		for above in range(rarity, CardSetData.Rarity.size()):
			share += Pack.WILDCARD_ODDS[above] + Pack.RARE_SLOT_ODDS[above]
		if packs_per_minute * share < 0.8 * copies_per_minute:
			return rarity as CardSetData.Rarity
	return CardSetData.Rarity.LEGENDARY


static func _owned(run: Run, id: String) -> int:
	return run.part_count(id) + run.layout.pieces.filter(func(p: BackroomLayout.Piece) -> bool:
		return p.id == id).size()


func _pack(level: int, plan: Plan) -> Variant:
	var modules: Array[Array] = []
	var desks := plan.desks
	var arms := plan.arms
	var lines := plan.lines
	var duplicators := plan.duplicators
	while duplicators > 0 and lines > 0:
		modules.append(LINE_AND_DUPLICATOR)
		duplicators -= 1
		lines -= 1
	while lines > 0:
		modules.append(LINE_ALONE)
		lines -= 1
	while duplicators > 0 and arms > 1:
		modules.append(ARMS_AND_DUPLICATOR)
		duplicators -= 1
		arms -= 2
	while duplicators > 0 and desks > 1:
		modules.append(DESKS_AND_DUPLICATOR)
		duplicators -= 1
		desks -= 2
	if duplicators > 0:
		return null
	for i in arms:
		modules.append(ARM_ALONE)
	for i in desks:
		modules.append(DESK_ALONE if plan.automatic else BY_HAND)
	if plan.automatic:
		modules.append([[HUB, 0, 0, 0]])
	var belt := "express_belt" if level >= 5 else "fast_belt" if level >= 3 else "belt"
	var free := {}
	var size := Backroom.cells(level)
	for x in size.x:
		for z in size.y:
			free[Vector2i(x - Backroom.left_cells(level), z)] = true
	for cell in Backroom.fixed_cells(level):
		free.erase(cell)
	var out: Array = []
	for module in modules:
		if not _place(module, level, belt, free, out):
			return null
	return out


## Mette `module` nel primo posto libero, girandolo o specchiandolo se serve.
func _place(module: Array, level: int, belt: String, free: Dictionary, out: Array) -> bool:
	var size := Backroom.cells(level)
	for way in 8:
		var turn := way % 4
		var mirrored := way >= 4
		var turned: Array = []
		var cells: Array[Vector2i] = []
		for piece: Array in module:
			var id: String = belt if piece[0] == ANY_BELT else piece[0]
			var own: Array[Vector2i] = []
			for cell in BackroomLayout.cells_of(Machines.find(id), Vector2i(piece[1], piece[2]), piece[3]):
				own.append(_turned(Vector2i(-cell.x, cell.y) if mirrored else cell, turn))
			var origin := own[0]
			for cell in own:
				origin = origin.min(cell)
			var facing: int = posmod(-piece[3], 4) if mirrored else piece[3]
			turned.append([id, origin, (facing + turn) % 4])
			cells.append_array(own)
		var low := cells[0]
		for cell in cells:
			low = low.min(cell)
		for z in size.y:
			for x in size.x:
				var move := Vector2i(x - Backroom.left_cells(level), z) - low
				if cells.all(func(c: Vector2i) -> bool: return free.has(c + move)):
					for cell in cells:
						free.erase(cell + move)
					for piece: Array in turned:
						out.append([piece[0], piece[1] + move, piece[2]])
					return true
	return false


static func _turned(cell: Vector2i, turns: int) -> Vector2i:
	for i in turns:
		cell = Vector2i(cell.y, -cell.x)
	return cell
