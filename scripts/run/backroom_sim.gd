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
##   nastri accanto che vanno via, a turno. Se non ne ha nessuno le mette nel suo **cestino**, fino
##   a `BASKET_SLOTS`, e da lì le prendi tu; pieno, si ferma. Mentre le carte escono prende già la bustina dopo;
##   le sue carte escono quando quelle di prima sono andate via. Lavora solo se ha uno
##   sbustatore: gli sbustatori assunti (§6.5) vanno alle scrivanie nell'ordine in cui sono
##   state piazzate.
## - **La cassetta carte** raccoglie le carte fino a `CARD_BOX_SLOTS`; piena, il nastro si ferma.
## - **Splitter, unione, smistatore per rarità e Raccoglitore** (§6.3, §6.4, §7.4) tengono un
##   oggetto alla volta e lo danno via al tick dopo, uno per tick:
##   - lo **splitter** prende da dietro e dà a turno alle sue uscite (davanti e ai lati) che hanno
##     chi prende: un oggetto di qua e uno di là. Se un'uscita è piena salta il suo turno e va
##     tutto dalle altre;
##   - l'**unione** prende da dietro e dai lati e dà davanti; se due ingressi hanno merce che
##     aspetta, prende a turno, così nessuno resta fermo;
##   - lo **smistatore per rarità** prende da dietro e manda ai lati (a turno, se ci sono nastri
##     da tutti e due) le carte dalla sua soglia in su, davanti il resto e le bustine. Se l'uscita
##     scelta è piena si ferma e aspetta, non manda la carta altrove;
##   - lo **Smistatore programmabile** decide appena prende la carta in quale delle tre cassette
##     va (`SorterRules`) e le colora il vassoio (`Goods.tray`): da lì la carta va verso
##     quell'uscita anche se intanto le regole cambiano. Se l'uscita è piena aspetta; se la
##     carta non ha un'uscita con un nastro, non la prende. Una carta che parte per un adesivo
##     "manca nell'album" prenota il suo posto (`Goods.reserved`): finché è nel retrobottega la
##     prossima uguale non risulta mancante. Entrando in un altro macchinario (non splitter o
##     unione) vassoio e prenotazione si tolgono;
##   - il **Raccoglitore** mette subito nell'album le carte che portano qualcosa che manca
##     (numero o variante): una carta entrata ha già il suo posto, quella dopo uguale non risulta
##     più mancante. Le altre, doppioni, copie e bustine, le tiene finché il nastro davanti non le
##     prende: senza nastro, o col nastro pieno, si ferma alla prima e non prende altro.
## - Il **Nastro al veicolo** (§5.2) carica ogni oggetto che riceve, da qualunque lato, sul
##   veicolo che si sta caricando (`Fleet`): se è in viaggio o pieno, il nastro si ferma.
## - La **Centralina di spedizione** non prende merce: basta che ci sia (§5.3, `Run`).
## - Il **Duplicatore di carte** (§6.8, `Duplicator`) prende da dietro una carta alla volta e la
##   tiene quanto serve alla sua velocità; poi, se è un originale mai fotocopiato, tira i dadi:
##   se va bene accanto all'originale c'è la copia. Copie, originali già fotocopiati e bustine
##   passano e basta, senza aspettare. Dà via un oggetto per tick, prima l'originale e poi la
##   copia, a turno alle sue uscite (davanti e ai lati) come lo splitter; prende la carta dopo
##   solo quando è vuoto.
## - Il **braccio meccanico** (§6.5) apre le bustine come la scrivania ma da solo, al ritmo della
##   sua scala (§9.6): prende da dietro e dà le carte davanti, una per tick a ognuna delle sue due
##   celle. Mentre le carte escono apre già la bustina dopo.
## - La **linea di spacchettamento automatica** (§6.5) pesca da sola dal Deposito: ha
##   `LINE_STATIONS` bustine in lavorazione insieme e dà le carte alle sue 3 uscite affiancate,
##   una per tick a ognuna. Con 3 nastri express la fermano i nastri: 24 carte/s.
## - **L'Overclock** (§9.6) dà +10% a livello a bracci e linee; quello che avanza di un tick passa
##   alla bustina dopo, così il ritmo è esatto anche quando non è un numero intero di tick.
## - L'**Alimentatore espositori** (§5.4) mette ogni carta che riceve, da qualunque lato, negli
##   espositori del tuo negozio (`YourShopSales`), e le bustine nello Scaffale sigillati se c'è.
##   Se gli espositori sono pieni il nastro si ferma: il rimedio è uno Splitter (§6.4).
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
## I ritmi di bracci e linee sono in decimi di bustina al minuto, perché l'Overclock ne aggiunge
## un decimo a livello: anche il lavoro per bustina è in decimi.
const FINE := 10
const FINE_WORK_PER_PACK := WORK_PER_PACK * FINE
## Quante bustine lavora insieme la linea, e con quante carte in uscita smette di aprirne.
const LINE_STATIONS := 5
const LINE_BUFFER := 10
## Quante carte tiene una cassetta prima di fermare il nastro.
const CARD_BOX_SLOTS := 100
## Quante carte tiene il cestino di una scrivania senza nastri in uscita prima di fermarla.
const BASKET_SLOTS := 100

const LOADING_BAY_ID := "loading_bay"
const DESK_ID := "unpacker_desk"
const CARD_BOX_ID := "card_box"
const SPLITTER_ID := "splitter"
const MERGER_ID := "merger"
const RARITY_SORTER_ID := "rarity_sorter"
const COLLECTOR_ID := "collector"
const PROGRAMMABLE_SORTER_ID := "programmable_sorter"
const VEHICLE_BELT_ID := "vehicle_belt"
const DISPLAY_FEEDER_ID := "display_feeder"
const SHIPPING_HUB_ID := "shipping_hub"
const DUPLICATOR_ID := "duplicator"
const ARM_ID := "robot_arm"
const LINE_ID := "unpacking_line"
## I macchinari che tengono un oggetto alla volta e lo passano avanti.
const RELAYS: Array[String] = [SPLITTER_ID, MERGER_ID, RARITY_SORTER_ID, COLLECTOR_ID,
		PROGRAMMABLE_SORTER_ID]

## Che cosa sta facendo una scrivania, da vedere senza indicatori (§6.1).
enum DeskState { NO_WORKER, SLEEPING, WORKING, BLOCKED }

var _layout: BackroomLayout
var _deposit: Array[Pack]
var _staffed := {}
var _rate := Balance.shared().unpack_rates[0]
var _album: Album
var _filed: Array[Card] = []
var _completed: Array[String] = []
var _market: Market
var _stats: CityStats
var _polaroids: Polaroids
var _achievements: Achievements
var _fleet: Fleet
var _shop: YourShopSales
var _duplicator: Duplicator
var _arm_rate := Balance.shared().arm_rates[0] * FINE
var _line_rate := Balance.shared().line_rate * FINE


## Un tick di logistica sulla disposizione `layout`: le baie pescano da `deposit`, le prime
## `unpackers` scrivanie lavorano al ritmo del tier `speed_tier` di "Velocità sbustatori", i
## Raccoglitori mettono le carte in `album`. Le carte entrate nell'album finiscono in `filed`, i
## set che hanno completato in `completed`. Gli adesivi sul prezzo guardano `market`. I Nastri
## al veicolo caricano `fleet`. I Duplicatori lavorano come dice `duplicator`; senza, non
## prendono carte. I bracci meccanici sono al tier `arm_tier` (0 = Mk1), e bracci e linee hanno
## `overclock` livelli di Overclock. Gli Alimentatori espositori riempiono `shop`. Le carte che escono
## dalle bustine si segnano in `stats`, i momenti da fotografare si propongono a `polaroids` (§2.3) e
## quelli dei traguardi si dicono ad `achievements` (§2.4).
static func advance(layout: BackroomLayout, deposit: Array[Pack], unpackers: int,
		speed_tier: int, album: Album = null, filed: Array[Card] = [],
		completed: Array[String] = [], market: Market = null, fleet: Fleet = null,
		duplicator: Duplicator = null, arm_tier := 0, overclock := 0,
		shop: YourShopSales = null, stats: CityStats = null, polaroids: Polaroids = null,
		achievements: Achievements = null) -> void:
	if layout.pieces.is_empty():
		return
	var sim := BackroomSim.new()
	sim._layout = layout
	sim._market = market
	sim._fleet = fleet
	sim._shop = shop
	sim._stats = stats
	sim._polaroids = polaroids
	sim._achievements = achievements
	sim._duplicator = duplicator
	sim._deposit = deposit
	sim._rate = unpack_rate(speed_tier)
	sim._arm_rate = arm_rate(arm_tier, overclock)
	sim._line_rate = line_rate(overclock)
	sim._album = album if album != null else Album.new()
	sim._filed = filed
	sim._completed = completed
	for desk in staffed_desks(layout, unpackers):
		sim._staffed[desk] = true
	sim._tick()


## Se un macchinario di `layout` potrebbe pescare una bustina dal Deposito adesso: una baia vuota
## o una linea con una stazione libera. Serve a sapere quando aprire un box (`Run.open_box`).
static func wants_packs(layout: BackroomLayout) -> bool:
	return layout.pieces.any(func(p: BackroomLayout.Piece) -> bool:
		return (p.id == LOADING_BAY_ID and p.goods.is_empty()) \
				or (p.id == LINE_ID and p.goods.size() - _cards_ahead(p.goods) < LINE_STATIONS))


## Bustine al minuto di uno sbustatore al tier `tier` di "Velocità sbustatori".
static func unpack_rate(tier: int) -> int:
	return Balance.at(Balance.shared().unpack_rates, tier)


## Decimi di bustina al minuto di un braccio meccanico al tier `tier` (0 = Mk1) con `overclock`
## livelli di Overclock.
static func arm_rate(tier: int, overclock := 0) -> int:
	return Balance.at(Balance.shared().arm_rates, tier) * (FINE + overclock)


## Decimi di bustina al minuto di una linea automatica con `overclock` livelli di Overclock.
static func line_rate(overclock := 0) -> int:
	return Balance.shared().line_rate * (FINE + overclock)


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
## dietro al massimo la prossima (il braccio lo stesso), la linea con le carte davanti e le
## bustine in lavorazione dietro, la cassetta con sole carte e non oltre la sua capienza. Il cestino
## ce l'ha solo la scrivania, con sole carte e non oltre la sua capienza.
static func holds_valid(piece: BackroomLayout.Piece) -> bool:
	var data := piece.data()
	var goods := piece.goods
	var packs := goods.filter(func(g: Goods) -> bool: return g.is_pack()).size()
	var most_work := FINE_WORK_PER_PACK if piece.id in [ARM_ID, LINE_ID] else WORK_PER_PACK
	if piece.work < 0 or piece.work > most_work or piece.next_output < 0:
		return false
	if not piece.basket.is_empty() and (piece.id != DESK_ID or piece.basket.size() > BASKET_SLOTS \
			or piece.basket.any(func(g: Goods) -> bool: return g.is_pack())):
		return false
	if data.belt:
		return goods.size() <= BELT_SLOTS
	match piece.id:
		LOADING_BAY_ID:
			return goods.size() == packs and packs <= 1
		LINE_ID:
			return packs <= LINE_STATIONS \
					and goods.size() - packs < LINE_BUFFER + Pack.CARD_COUNT \
					and _cards_ahead(goods) == goods.size() - packs
		DESK_ID, ARM_ID:
			return packs <= 1 and goods.size() - packs <= Pack.CARD_COUNT \
					and (packs == 0 or goods.back().is_pack())
		CARD_BOX_ID:
			return packs == 0 and goods.size() <= CARD_BOX_SLOTS
		RARITY_SORTER_ID:
			return goods.size() <= 1 and piece.threshold >= CardSetData.Rarity.UNCOMMON \
					and piece.threshold <= CardSetData.Rarity.LEGENDARY
		PROGRAMMABLE_SORTER_ID:
			return goods.size() <= 1 and (goods.is_empty() or goods[0].tray >= 0)
		DUPLICATOR_ID:
			# L'originale e, dietro, la sua copia.
			return goods.size() <= 1 or (goods.size() == 2 and not goods[0].is_pack() \
					and not goods[1].is_pack() and goods[1].card.is_copy)
	if piece.id in RELAYS:
		return goods.size() <= 1
	return goods.is_empty()


## Da che parte lo smistatore per rarità `piece` manda `goods` (§6.4): ai lati (true) le carte
## dalla sua soglia in su, davanti (false) il resto e le bustine.
static func sorts_aside(piece: BackroomLayout.Piece, goods: Goods) -> bool:
	return not goods.is_pack() and goods.card.rarity() >= piece.threshold


func _tick() -> void:
	var order := _layout.flow_order()
	for piece in order:
		for goods in piece.goods:
			goods.last_progress = goods.progress
	# Dai pezzi più a valle: così una fila piena scorre tutta insieme, senza buchi. Chi è vuoto non ha
	# niente da fare, e quasi sempre lo sono quasi tutti.
	for piece in order:
		if piece.goods.is_empty():
			continue
		if piece.data().belt:
			_move(piece)
		else:
			_hand_off(piece)
	for piece in order:
		if piece.data().belt or (piece.goods.is_empty() and piece.id != LOADING_BAY_ID and piece.id != LINE_ID):
			continue
		match piece.id:
			LOADING_BAY_ID:
				if piece.goods.is_empty() and not _deposit.is_empty():
					piece.goods.append(Goods.of_pack(_deposit.pop_front()))
			DESK_ID:
				_work(piece)
			ARM_ID:
				_work_arm(piece)
			LINE_ID:
				_work_line(piece)
			DUPLICATOR_ID:
				_photocopy(piece)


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
			if outputs.is_empty():
				# Senza nastri in uscita vanno nel cestino, finché c'è posto.
				piece.stuck = piece.basket.size() >= BASKET_SLOTS
				if not piece.stuck:
					piece.basket.append(piece.goods.pop_front())
				return
			piece.stuck = true
			for i in outputs.size():
				var pick := (piece.next_output + i) % outputs.size()
				if _offer(outputs[pick][0], outputs[pick][1], piece.goods[0]):
					piece.goods.pop_front()
					piece.next_output = (pick + 1) % outputs.size()
					piece.stuck = false
					return
		ARM_ID, LINE_ID:
			_give_side_by_side(piece, _layout.handoffs_of(piece))
		SPLITTER_ID:
			_pass_in_turn(piece, _layout.handoffs_of(piece))
		MERGER_ID, COLLECTOR_ID:
			# Un'uscita sola, davanti: `next_output` dell'unione è il lato da cui ha preso.
			for pair in _layout.handoffs_of(piece):
				if _offer(pair[0], pair[1], piece.goods[0]):
					piece.goods.pop_front()
					return
		RARITY_SORTER_ID:
			var aside := sorts_aside(piece, piece.goods[0])
			var outputs := _layout.handoffs_of(piece).filter(func(pair: Array) -> bool:
				return (BackroomLayout.side_of(piece, pair[0], pair[1]) != 0) == aside)
			_pass_in_turn(piece, outputs)
		PROGRAMMABLE_SORTER_ID:
			_pass_in_turn(piece, _layout.exit_handoffs(piece, piece.goods[0].tray))
		DUPLICATOR_ID:
			if copied(piece.goods[0]):
				_pass_in_turn(piece, _layout.handoffs_of(piece))


## Se il numero di `card` manca nell'album (§6.4) per lo Smistatore programmabile: non c'è, e
## nessuna carta uguale nel retrobottega gli ha già prenotato il posto.
func missing(card: Card) -> bool:
	if not _album.is_missing(card):
		return false
	for piece in _layout.pieces:
		for goods in piece.goods:
			if goods.reserved and goods.card.card_set == card.card_set \
					and goods.card.index == card.index:
				return false
	return true


## Lo Smistatore programmabile `piece` decide dove va `goods` (§6.4): gli colora il vassoio e, se
## parte per un adesivo "manca nell'album", gli prenota il posto. False se non ha dove mandarlo.
func _sort(piece: BackroomLayout.Piece, goods: Goods) -> bool:
	var card := goods.card if not goods.is_pack() else null
	var is_missing := card != null and missing(card)
	var price := 0
	if card != null:
		price = _market.price(card) if _market != null else roundi(Market.base_price(card))
	var box := piece.rules.box_for(card, is_missing, price, _layout.usable_exits(piece))
	if box < 0:
		return false
	goods.tray = piece.rules.exits[box]
	goods.reserved = is_missing and piece.rules.wants_missing(box)
	return true


## `goods` entra in un macchinario che non è uno splitter o un'unione: perde vassoio e
## prenotazione dello Smistatore programmabile.
static func _arrive(goods: Goods) -> void:
	goods.tray = -1
	goods.reserved = false


## Il macchinario `piece` dà il suo oggetto alla prima delle uscite `outputs` che lo prende,
## partendo dalla sua prossima a turno; quella dopo è la prossima. Se nessuna lo prende, aspetta.
func _pass_in_turn(piece: BackroomLayout.Piece, outputs: Array) -> void:
	for i in outputs.size():
		var pick := (piece.next_output + i) % outputs.size()
		if _offer(outputs[pick][0], outputs[pick][1], piece.goods[0]):
			piece.goods.pop_front()
			piece.next_output = (pick + 1) % outputs.size()
			return


## Il braccio o la linea `piece` dà le sue carte alle uscite affiancate `outputs`: al massimo una
## per uscita a ogni tick, cominciando ogni volta da un'uscita diversa.
func _give_side_by_side(piece: BackroomLayout.Piece, outputs: Array) -> void:
	for i in outputs.size():
		if piece.goods.is_empty() or piece.goods[0].is_pack():
			break
		var pick := (piece.next_output + i) % outputs.size()
		if _offer(outputs[pick][0], outputs[pick][1], piece.goods[0]):
			piece.goods.pop_front()
	piece.next_output = (piece.next_output + 1) % maxi(1, outputs.size())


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
		# Appena c'è lo spazio la merce entra di quel poco che è già avanzato: così anche chi
		# esce da un macchinario riempie il nastro fino alla sua portata esatta.
		var room: int = SPACING if piece.goods.is_empty() else piece.goods.back().progress - SPACING
		if room < 0:
			return false
		goods.progress = room if room < steps_per_tick(data) else 0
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
		ARM_ID:
			if goods.is_pack() and _layout.takes_from(piece, from, cell) \
					and (piece.goods.is_empty() or not piece.goods.back().is_pack()):
				piece.goods.append(goods)
				return true
		CARD_BOX_ID:
			if not goods.is_pack() and piece.goods.size() < CARD_BOX_SLOTS:
				_arrive(goods)
				piece.goods.append(goods)
				return true
		SPLITTER_ID:
			if piece.goods.is_empty() and _layout.takes_from(piece, from, cell):
				piece.goods.append(goods)
				return true
		RARITY_SORTER_ID:
			if piece.goods.is_empty() and _layout.takes_from(piece, from, cell):
				_arrive(goods)
				piece.goods.append(goods)
				return true
		PROGRAMMABLE_SORTER_ID:
			if piece.goods.is_empty() and _layout.takes_from(piece, from, cell) \
					and _sort(piece, goods):
				piece.goods.append(goods)
				return true
		MERGER_ID:
			if piece.goods.is_empty() and _layout.takes_from(piece, from, cell) \
					and not _other_side_waits(piece, from, cell):
				piece.goods.append(goods)
				piece.next_output = BackroomLayout.side_of(piece, cell, from)
				return true
		DUPLICATOR_ID:
			if _duplicator != null and piece.goods.is_empty() \
					and _layout.takes_from(piece, from, cell):
				_arrive(goods)
				piece.goods.append(goods)
				piece.work = 0
				return true
		VEHICLE_BELT_ID:
			if _fleet != null and _fleet.load_goods(goods):
				_arrive(goods)
				return true
		DISPLAY_FEEDER_ID:
			if _shop != null and (_shop.show_pack(goods.pack) if goods.is_pack() \
					else _shop.show_card(goods.card)):
				_arrive(goods)
				return true
			# Il negozio è pieno e la linea si ferma: "Ingorgo".
			if _achievements != null and _shop != null \
					and (_shop.has_sealed_shelf() if goods.is_pack() else _shop.is_open()):
				_achievements.unlock(Achievements.JAM)
		COLLECTOR_ID:
			if not piece.goods.is_empty() or not _layout.takes_from(piece, from, cell):
				return false
			_arrive(goods)
			if not goods.is_pack() and _album.can_add(goods.card):
				_file(goods.card)
			else:
				piece.goods.append(goods)
			return true
	return false


## Se l'unione `piece` deve dire di no a chi arriva da `from` perché dall'ultima volta ha preso
## da quel lato e un altro ingresso ha merce ferma al bordo: così prende a turno.
func _other_side_waits(piece: BackroomLayout.Piece, from: Vector2i, cell: Vector2i) -> bool:
	if BackroomLayout.side_of(piece, cell, from) != piece.next_output:
		return false
	for side in [1, 2, 3]:
		if side == piece.next_output:
			continue
		var other := cell + BackroomLayout.DIRS[(piece.turns + side) % 4]
		var belt := _layout.piece_at(other)
		if belt != null and belt.data().belt and other + belt.facing() == cell \
				and not belt.goods.is_empty() and belt.goods[0].progress >= CELL_STEPS:
			return true
	return false


## Il Raccoglitore mette `card` nell'album (§7.4): se completa il set, il set è in `_completed`.
func _file(card: Card) -> void:
	var was_complete := _album.is_complete(card.card_set)
	_album.add(card)
	_filed.append(card)
	if _achievements != null:
		_achievements.filed(card)
	if not was_complete and _album.is_complete(card.card_set):
		_completed.append(card.card_set.id)
		if _polaroids != null:
			_polaroids.offer(Polaroid.with_cards(Polaroid.Moment.SET, [card]))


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
	_found(pack, Polaroid.Who.UNPACKER)
	for card in pack.cards:
		piece.goods.append(Goods.of_card(card))


## Il braccio meccanico `piece` lavora sulla sua bustina; finita, dietro alle carte non c'è più
## niente e può prendere la prossima. Il lavoro che avanza resta per lei.
func _work_arm(piece: BackroomLayout.Piece) -> void:
	if piece.goods.is_empty() or not piece.goods.back().is_pack():
		return
	piece.work += _arm_rate
	if piece.work < FINE_WORK_PER_PACK:
		return
	# Le carte di prima stanno ancora uscendo: aspetta con la bustina pronta.
	if piece.goods.size() > 1:
		piece.work = FINE_WORK_PER_PACK
		return
	piece.work = mini(piece.work - FINE_WORK_PER_PACK, FINE_WORK_PER_PACK)
	_open(piece, 0)


## La linea automatica `piece` riempie le sue stazioni dal Deposito e apre le bustine una dopo
## l'altra, finché le carte in uscita non sono troppe.
func _work_line(piece: BackroomLayout.Piece) -> void:
	var ahead := _cards_ahead(piece.goods)
	piece.work += _line_rate
	while true:
		while piece.goods.size() - ahead < LINE_STATIONS and not _deposit.is_empty():
			piece.goods.append(Goods.of_pack(_deposit.pop_front()))
		if piece.work < FINE_WORK_PER_PACK or ahead >= LINE_BUFFER or piece.goods.size() == ahead:
			break
		piece.work -= FINE_WORK_PER_PACK
		_open(piece, ahead)
		ahead += Pack.CARD_COUNT
	piece.work = mini(piece.work, FINE_WORK_PER_PACK)


## La bustina al posto `at` dentro `piece` diventa le sue carte.
func _open(piece: BackroomLayout.Piece, at: int) -> void:
	var pack: Pack = piece.goods[at].pack
	piece.goods.remove_at(at)
	_found(pack, Polaroid.Who.ARM if piece.id == ARM_ID else Polaroid.Who.LINE)
	for i in pack.cards.size():
		piece.goods.insert(at + i, Goods.of_card(pack.cards[i]))


## `who` ha aperto la bustina `pack`: le sue carte vanno nelle statistiche e, se ce n'è una da
## ricordare, in posa.
func _found(pack: Pack, who: Polaroid.Who) -> void:
	if _stats != null:
		_stats.found(pack.cards, _market.value_factor if _market != null else 1.0)
	if _polaroids != null:
		_polaroids.offer_pack(pack, who)
	if _achievements != null:
		_achievements.opened(pack)


## Quante carte ci sono in `goods` prima della prima bustina.
static func _cards_ahead(goods: Array[Goods]) -> int:
	for i in goods.size():
		if goods[i].is_pack():
			return i
	return goods.size()


## Se `goods` ha finito col Duplicatore e può uscire: è una bustina, una copia o un originale
## già fotocopiato.
static func copied(goods: Goods) -> bool:
	return goods.is_pack() or not goods.card.can_be_copied()


## Il Duplicatore `piece` lavora sulla carta che ha (§6.8): finito il tempo, la fotocopia, e se
## gli va bene dietro all'originale c'è la copia.
func _photocopy(piece: BackroomLayout.Piece) -> void:
	if _duplicator == null or piece.goods.size() != 1 or copied(piece.goods[0]):
		return
	piece.work = mini(piece.work + _duplicator.rate, WORK_PER_PACK)
	if piece.work < WORK_PER_PACK:
		return
	piece.work = 0
	var copy := _duplicator.copy_of(piece.goods[0].card)
	if copy != null:
		piece.goods.append(Goods.of_card(copy))
