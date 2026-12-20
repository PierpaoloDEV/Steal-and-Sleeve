class_name BackroomSim
extends RefCounted
## La logistica del retrobottega che lavora da sola (SPEC §6.7): una sola simulazione a 10 tick/s
## dentro il `Run`, uguale dentro e fuori dal retrobottega, di giorno e di sera. Niente a parte
## quando non guardi: quello che trovi rientrando è quello che avresti visto restando lì.
## - **I nastri** hanno 2 posti a cella; una bustina o una carta ne occupa uno. La merce avanza di
##   `CELL_STEPS` passi interi a cella (niente float: stessi input, stesso risultato su ogni
##   macchina) e tra due oggetti restano almeno `SPACING` passi. Il nastro normale fa 1 cella/s,
##   cioè 2 oggetti/s; il veloce e l'express 2 e 4 celle/s, cioè 4 e 8 oggetti/s.
## - **La baia di carico** prende le bustine dal Deposito, dalla prima, e le mette sul nastro
##   davanti appena c'è posto.
## - **La scrivania sbustatore** prende una bustina alla volta da un nastro che punta dentro, la
##   apre in base alla scala "Velocità sbustatori" (§9.6) e ne dà le 5 carte, una per tick, ai
##   nastri accanto che vanno via, a turno. Mentre le carte escono prende già la bustina dopo;
##   le sue carte escono quando quelle di prima sono andate via. Lavora solo se ha uno
##   sbustatore: gli sbustatori assunti (§6.5) vanno alle scrivanie nell'ordine in cui sono
##   state piazzate.
## - **La cassetta carte** raccoglie le carte fino a `CARD_BOX_SLOTS`; piena, il nastro si ferma.
## - Gli altri macchinari arriveranno coi loro ticket: fino ad allora non prendono merce e il
##   nastro che ci punta si ferma.
## **Colli di bottiglia solo a vista** (§6.1): la merce si accumula, lo sbustatore dorme senza
## bustine o si guarda intorno se l'uscita è bloccata (`desk_state`).

## Passi in cui si divide una cella, e passi minimi tra due oggetti sullo stesso nastro.
const CELL_STEPS := 20
const SPACING := CELL_STEPS / 2
## Posti per cella su un nastro (§6.7).
const BELT_SLOTS := 2
## Il lavoro per aprire una bustina: a ogni tick la scrivania ne fa quante bustine al minuto apre
## il suo sbustatore, così 600 di lavoro sono un minuto diviso per quel ritmo.
const WORK_PER_PACK := 60 * TickClock.TICKS_PER_SECOND
## Bustine al minuto per scrivania a ogni tier di "Velocità sbustatori" (§9.6).
const UNPACK_RATES: Array[int] = [4, 6, 8, 11, 15]
## Quante carte tiene una cassetta prima di fermare il nastro.
const CARD_BOX_SLOTS := 100

const LOADING_BAY_ID := "loading_bay"
const DESK_ID := "unpacker_desk"
const CARD_BOX_ID := "card_box"

## Che cosa sta facendo una scrivania, da vedere senza indicatori (§6.1).
enum DeskState { NO_WORKER, SLEEPING, WORKING, BLOCKED }

var _layout: BackroomLayout
var _deposit: Array[Pack]
var _staffed := {}
var _rate := UNPACK_RATES[0]


## Un tick di logistica sulla disposizione `layout`: le baie pescano da `deposit`, le prime
## `unpackers` scrivanie lavorano al ritmo del tier `speed_tier` di "Velocità sbustatori".
static func advance(layout: BackroomLayout, deposit: Array[Pack], unpackers: int,
		speed_tier: int) -> void:
	if layout.pieces.is_empty():
		return
	var sim := BackroomSim.new()
	sim._layout = layout
	sim._deposit = deposit
	sim._rate = unpack_rate(speed_tier)
	for desk in staffed_desks(layout, unpackers):
		sim._staffed[desk] = true
	sim._tick()


## Bustine al minuto di uno sbustatore al tier `tier` di "Velocità sbustatori".
static func unpack_rate(tier: int) -> int:
	return UNPACK_RATES[clampi(tier, 0, UNPACK_RATES.size() - 1)]


## Quanti passi fa in un tick la merce sul nastro `data`.
static func steps_per_tick(data: MachineData) -> int:
	return data.speed * CELL_STEPS / TickClock.TICKS_PER_SECOND


## Le scrivanie che hanno uno sbustatore: le prime `unpackers`, nell'ordine in cui sono state
## piazzate.
static func staffed_desks(layout: BackroomLayout, unpackers: int) -> Array[BackroomLayout.Piece]:
	var out: Array[BackroomLayout.Piece] = []
	for piece in layout.pieces:
		if out.size() >= unpackers:
			break
		if piece.id == DESK_ID:
			out.append(piece)
	return out


## Che cosa fa la scrivania `piece`, con o senza sbustatore (`staffed`).
static func desk_state(piece: BackroomLayout.Piece, staffed: bool) -> DeskState:
	if not staffed:
		return DeskState.NO_WORKER
	if piece.goods.is_empty():
		return DeskState.SLEEPING
	if not piece.goods[0].is_pack() and piece.stuck:
		return DeskState.BLOCKED
	return DeskState.WORKING


## Se la merce dentro `piece` è possibile, per controllare un salvataggio: i nastri non oltre i
## loro posti, la baia con una bustina al massimo, la scrivania con le carte di una bustina e
## dietro al massimo la prossima, la cassetta con sole carte e non oltre la sua capienza.
static func holds_valid(piece: BackroomLayout.Piece) -> bool:
	var data := piece.data()
	var goods := piece.goods
	var packs := goods.filter(func(g: Goods) -> bool: return g.is_pack()).size()
	if piece.work < 0 or piece.work > WORK_PER_PACK or piece.next_output < 0:
		return false
	if data.belt:
		return goods.size() <= BELT_SLOTS
	match piece.id:
		LOADING_BAY_ID:
			return goods.size() == packs and packs <= 1
		DESK_ID:
			return packs <= 1 and goods.size() - packs <= Pack.CARD_COUNT \
					and (packs == 0 or goods.back().is_pack())
		CARD_BOX_ID:
			return packs == 0 and goods.size() <= CARD_BOX_SLOTS
	return goods.is_empty()


func _tick() -> void:
	var order := _layout.flow_order()
	for piece in order:
		for goods in piece.goods:
			goods.last_progress = goods.progress
	# Dai pezzi più a valle: così una fila piena scorre tutta insieme, senza buchi.
	for piece in order:
		if piece.data().belt:
			_move(piece)
		_hand_off(piece)
	for piece in order:
		match piece.id:
			LOADING_BAY_ID:
				if piece.goods.is_empty() and not _deposit.is_empty():
					piece.goods.append(Goods.of_pack(_deposit.pop_front()))
			DESK_ID:
				_work(piece)


## La merce pronta in un macchinario passa al nastro accanto, se lui la prende (dai nastri passa
## già muovendosi, `_move`).
func _hand_off(piece: BackroomLayout.Piece) -> void:
	if piece.goods.is_empty() or piece.data().belt:
		return
	match piece.id:
		LOADING_BAY_ID:
			for pair in _layout.handoffs_of(piece):
				if _offer(pair[0], pair[1], piece.goods[0]):
					piece.goods.clear()
					return
		DESK_ID:
			if piece.goods[0].is_pack():
				return
			# Una carta per tick, al prossimo nastro in uscita che la prende, a turno.
			var outputs := _layout.handoffs_of(piece)
			piece.stuck = true
			for i in outputs.size():
				var pick := (piece.next_output + i) % outputs.size()
				if _offer(outputs[pick][0], outputs[pick][1], piece.goods[0]):
					piece.goods.pop_front()
					piece.next_output = (pick + 1) % outputs.size()
					piece.stuck = false
					return


## Offre `goods` dalla cella `from` alla cella accanto `cell`: true se lì c'è chi la prende, e
## allora ce l'ha già.
func _offer(from: Vector2i, cell: Vector2i, goods: Goods) -> bool:
	var piece := _layout.piece_at(cell)
	if piece == null:
		return false
	var data := piece.data()
	if data.belt:
		# Un nastro prende da dietro e dai lati, non dalla cella verso cui va.
		if cell + piece.facing() == from or piece.goods.size() >= BELT_SLOTS:
			return false
		if not piece.goods.is_empty() and piece.goods.back().progress < SPACING:
			return false
		goods.progress = 0
		goods.last_progress = 0
		goods.entered = BackroomLayout.turns_of(cell - from)
		piece.goods.append(goods)
		return true
	match piece.id:
		DESK_ID:
			if goods.is_pack() and _staffed.has(piece) \
					and (piece.goods.is_empty() or not piece.goods.back().is_pack()):
				piece.goods.append(goods)
				piece.work = 0
				return true
		CARD_BOX_ID:
			if not goods.is_pack() and piece.goods.size() < CARD_BOX_SLOTS:
				piece.goods.append(goods)
				return true
	return false


## Il nastro sulla cella `cell` che prende la merce dalla cella accanto `from`; null se lì non
## c'è un nastro o va proprio verso `from`.
func _belt_into(from: Vector2i, cell: Vector2i) -> BackroomLayout.Piece:
	var piece := _layout.piece_at(cell)
	if piece == null or not piece.data().belt or cell + piece.facing() == from:
		return null
	return piece


## La merce sul nastro `piece` avanza senza avvicinarsi troppo a quella che ha davanti, anche se
## sta già sul nastro dopo. Da nastro a nastro passa senza fermarsi: il passo che avanza oltre il
## bordo continua sul nastro dopo, così la portata è esatta a ogni velocità. Verso un macchinario
## (o il vuoto) si ferma sul bordo.
func _move(piece: BackroomLayout.Piece) -> void:
	var step := steps_per_tick(piece.data())
	var next := _belt_into(piece.origin, piece.origin + piece.facing())
	var i := 0
	while i < piece.goods.size():
		var goods := piece.goods[i]
		var limit := CELL_STEPS
		if i > 0:
			limit = piece.goods[i - 1].progress - SPACING
		elif next != null:
			var ahead: int = next.goods.back().progress if not next.goods.is_empty() else CELL_STEPS
			limit = CELL_STEPS + ahead - SPACING
		var moved := maxi(goods.progress, mini(goods.progress + step, limit))
		if i == 0 and moved >= CELL_STEPS:
			if next != null and next.goods.size() < BELT_SLOTS:
				piece.goods.remove_at(0)
				goods.last_progress = goods.progress - CELL_STEPS
				goods.progress = moved - CELL_STEPS
				goods.entered = piece.turns
				next.goods.append(goods)
				continue
			# Al bordo, il macchinario davanti la prende subito, nello stesso passo.
			goods.progress = CELL_STEPS
			if next == null and _offer(piece.origin, piece.origin + piece.facing(), goods):
				piece.goods.remove_at(0)
				continue
		goods.progress = mini(moved, CELL_STEPS)
		i += 1


## Lo sbustatore lavora sulla bustina della scrivania; finita, al suo posto ci sono le sue carte.
func _work(piece: BackroomLayout.Piece) -> void:
	if not _staffed.has(piece) or piece.goods.is_empty() or not piece.goods.back().is_pack():
		return
	piece.work = mini(piece.work + _rate, WORK_PER_PACK)
	# Finita la bustina, le carte escono solo quando quelle di prima sono andate via.
	if piece.work < WORK_PER_PACK or piece.goods.size() > 1:
		return
	var pack: Pack = piece.goods.back().pack
	piece.goods.clear()
	piece.work = 0
	piece.stuck = false
	for card in pack.cards:
		piece.goods.append(Goods.of_card(card))
