class_name RunShop
extends RefCounted
## Un negozio della città nel Run: il suo livello e quali posti degli scaffali hanno ancora
## la bustina (SPEC §3.7). Il posto `i` è lo stesso che la scena mette sullo scaffale.
## Tiene anche i richiami presi lì (§4.3): sono del negozio, non del singolo commesso.
## Le bustine della mattina vengono tutte da `stock_seed` (§12.4): il contenuto di ognuna è
## deciso quando compare sullo scaffale, e per salvarle basta quel numero.
## Vende un solo set nuovo (`card_set`, §7.1), lo stesso finché resta al suo livello; dal
## livello 2 gli ultimi posti sono lo scaffale "Vecchie edizioni", con un set vecchio diverso
## ogni mattina (`old_set`), scelto dal Run.
## I box (§3.6) stanno in vetrinette chiuse finché oggi non le apri (`cabinet_open`); dov'è la
## chiave viene da `stock_seed`, come il loro contenuto. I box sono sempre del set nuovo.
## Chi gioca ai tavoli (§3.7) ha una bustina del set nuovo, sua, in tasca o sul tavolo: non è della
## scorta. Certe mattine a un tavolo uno dei mostri in campo è una carta rara, che si può rubare.

## I richiami sono sempre 3, qualunque sia il livello del negozio (§4.3).
const MAX_STRIKES := 3
## I nomi dei negozi, sempre questi e in quest'ordine: il negozio `i` del Run si chiama
## `NAMES[i]`, e dopo l'ultimo si ricomincia dal primo. Sono nomi propri: non si traducono.
const NAMES: Array[String] = [
	"Il Mazzo", "Carte & Co.", "Pianeta Carte", "Jolly Carte", "Il Collezionista",
	"Mondo Figurine", "Carta Vincente", "Asso Pigliatutto", "Il Doppione", "Bottega delle Carte",
]
## Quante mattine, a ogni tavolo, uno dei mostri in campo è una carta rara, e di che rarità è.
const TABLE_CARD_CHANCE := 0.25
const TABLE_CARD_ODDS: Array[float] = [0.0, 0.0, 0.5, 0.4, 0.1, 0.0]
## Quante volte la bustina di chi gioca sta sul tavolo invece che in tasca.
const ON_TABLE_CHANCE := 0.35
## La Fiera non è nella lista: il suo nome si traduce.
const FAIR_NAME := "FAIR_NAME"

var data: ShopData
## Il nome del negozio, da `NAMES`: lo leggono resoconto serale e insegne.
var shop_name := ""
## Richiami presi oggi in questo negozio, da 0 a `MAX_STRIKES`.
var strikes := 0
## Cacciato oggi (§4.2): il negozio resta chiuso per te fino a fine giornata.
var banned := false
## Il seed delle bustine messe sugli scaffali stamattina.
var stock_seed := 0
## Il set nuovo che vende (§7.1): lo decide il Run quando il negozio sale di livello.
var card_set: CardSetData
## Il set dello scaffale Vecchie edizioni di oggi; null se il negozio non ce l'ha.
var old_set: CardSetData
## Oggi le vetrinette sono state aperte, con la chiave o col Grimaldello: restano aperte fino a
## domattina.
var cabinet_open := false
## Oggi qui è già stata lanciata una Granata risucchiatutto (§3.8 B): se ne lancia una al giorno.
var grenaded := false
## Il passaggio della sua stanza segreta è già stato trovato, e per sempre: la leva non si finge più
## una bustina. Conta solo nei negozi che ne hanno una (`Run.has_secret_room`).
var secret_found := false
## Oggi il passaggio è aperto: si richiude da solo la mattina.
var secret_open := false
## La Leggendaria unica non è più nella teca della sua stanza segreta, e non ci torna fino al cambio
## città; se la perdi prima di metterla al sicuro torna al suo posto (`Run._return_uniques`).
var unique_taken := false

## Quante volte gli scaffali sono cambiati: la scena si rimette in pari anche se una bustina va via e
## un'altra torna nello stesso momento. Non si salva.
var shelf_changes := 0

var _on_shelf := PackedByteArray()
## I posti delle vetrinette che hanno ancora il box.
var _boxes := PackedByteArray()
## I giocatori ai tavoli che hanno ancora la bustina in tasca.
var _seats := PackedByteArray()
## I tavoli dove oggi nessuno ha ancora rubato la carta rara, anche se non c'era.
var _table_cards := PackedByteArray()


func _init(shop_data: ShopData, p_name := "", p_stock_seed := 0) -> void:
	data = shop_data
	shop_name = p_name
	card_set = data.sold_set()
	_on_shelf.resize(data.packs)
	_boxes.resize(data.boxes)
	_seats.resize(data.table_seats())
	_table_cards.resize(data.table_spots.size())
	restock(p_stock_seed)


## Il nome del negozio `index` del Run: sempre lo stesso, dalla lista `NAMES`.
static func name_for(index: int) -> String:
	return NAMES[posmod(index, NAMES.size())]


## Il livello del negozio (§3.7).
func level() -> int:
	return data.level


## Il primo posto dello scaffale Vecchie edizioni: da qui alla fine; `data.packs` se non c'è.
func first_old_spot() -> int:
	return data.packs - data.old_edition_packs() if old_set != null else data.packs


## Se il posto `spot` è sullo scaffale Vecchie edizioni.
func is_old_spot(spot: int) -> bool:
	return spot >= first_old_spot() and spot < data.packs


## Il set della bustina al posto `spot`: quello vecchio di oggi sulle Vecchie edizioni, il set
## nuovo altrove.
func set_at(spot: int) -> CardSetData:
	return old_set if is_old_spot(spot) else card_set


## Il prezzo pieno al bancone della bustina al posto `spot`, in centesimi: quello del suo set
## (§7.1), anche sulle Vecchie edizioni.
func price_at(spot: int) -> int:
	return old_set.pack_price() if is_old_spot(spot) else data.pack_price


## Bustine ancora sugli scaffali.
func stock() -> int:
	return _on_shelf.count(1)


## Bustine ancora sugli scaffali del set nuovo (`old` falso) o sulle Vecchie edizioni.
func stock_of(old: bool) -> int:
	return filled_spots_of(old).size()


## I posti degli scaffali che hanno ancora la bustina, in ordine.
func filled_spots() -> PackedInt32Array:
	var out := PackedInt32Array()
	for spot in _on_shelf.size():
		if _on_shelf[spot] == 1:
			out.append(spot)
	return out


## Se il posto `spot` ha ancora la sua bustina.
func has_pack(spot: int) -> bool:
	return spot >= 0 and spot < _on_shelf.size() and _on_shelf[spot] == 1


## I posti che hanno ancora la bustina, solo del set nuovo (`old` falso) o solo delle Vecchie
## edizioni, in ordine.
func filled_spots_of(old: bool) -> PackedInt32Array:
	var out := PackedInt32Array()
	for spot in filled_spots():
		if is_old_spot(spot) == old:
			out.append(spot)
	return out


## La bustina al posto `spot`, con il contenuto deciso stamattina: chiederla di nuovo dà le
## stesse carte. Serve al Radar, e a chi la prende.
func pack_at(spot: int) -> Pack:
	return Pack.new(set_at(spot), hash([stock_seed, spot]))


## Toglie la bustina dal posto `spot` e la restituisce. Chi chiama ha già controllato
## `has_pack`.
func take(spot: int) -> Pack:
	_on_shelf[spot] = 0
	shelf_changes += 1
	return pack_at(spot)


## Rimette la bustina al posto `spot`, rimasto vuoto quando è stata afferrata.
func put_back(spot: int) -> void:
	_on_shelf[spot] = 1
	shelf_changes += 1


## Box ancora nelle vetrinette.
func box_stock() -> int:
	return _boxes.count(1)


## Se il posto `spot` delle vetrinette ha ancora il suo box.
func has_box(spot: int) -> bool:
	return spot >= 0 and spot < _boxes.size() and _boxes[spot] == 1


## Il primo posto delle vetrinette che ha un box; -1 se sono vuote.
func first_box() -> int:
	return _boxes.find(1)


## Toglie il box dal posto `spot` e lo restituisce, col contenuto deciso stamattina. Chi chiama
## ha già controllato `has_box`.
func take_box(spot: int) -> Box:
	_boxes[spot] = 0
	return Box.new(card_set, hash([stock_seed, "box", spot]))


## Rimette il box al posto `spot` della vetrinetta.
func put_back_box(spot: int) -> void:
	if spot >= 0 and spot < _boxes.size():
		_boxes[spot] = 1


## Quanti giocatori ai tavoli hanno ancora la loro bustina.
func seat_packs() -> int:
	return _seats.count(1)


## Se il giocatore al posto `seat` dei tavoli ha ancora la sua bustina.
func has_seat_pack(seat: int) -> bool:
	return seat >= 0 and seat < _seats.size() and _seats[seat] == 1


## Se stamattina il giocatore `seat` tiene la bustina sul tavolo invece che in tasca.
func is_seat_pack_on_table(seat: int) -> bool:
	return _roller("seat place", seat).randf() < ON_TABLE_CHANCE


## Toglie la bustina al giocatore `seat` e la restituisce, col contenuto deciso
## stamattina. Chi chiama ha già controllato `has_seat_pack`.
func take_seat_pack(seat: int) -> Pack:
	_seats[seat] = 0
	return Pack.new(card_set, hash([stock_seed, "seat", seat]))


## La carta che il giocatore `seat` ha in campo stamattina: di solito una Comune o una Non comune, che
## non interessa a nessuno; la carta rara del tavolo se tocca a lui.
func monster_of(seat: int) -> Card:
	@warning_ignore("integer_division")
	var table := seat / ShopData.PLAYERS_PER_TABLE
	if seat == rare_seat(table):
		return _rare_card(table)
	var dice := _roller("monster", seat)
	return Card.new(card_set, dice.randi_range(0, card_set.first_index(CardSetData.Rarity.RARE) - 1))


## Chi al tavolo `table` ha in campo la carta rara stamattina, anche se l'hanno già rubata; -1 se
## oggi lì non ce n'è.
func rare_seat(table: int) -> int:
	if table < 0 or table >= _table_cards.size():
		return -1
	var dice := _roller("rare", table)
	if dice.randf() >= TABLE_CARD_CHANCE:
		return -1
	return table * ShopData.PLAYERS_PER_TABLE + dice.randi_range(0, ShopData.PLAYERS_PER_TABLE - 1)


## Se al tavolo `table` c'è ancora una carta rara da rubare.
func has_table_card(table: int) -> bool:
	return rare_seat(table) >= 0 and _table_cards[table] == 1


## Quante carte rare ci sono ancora sui tavoli.
func table_cards() -> int:
	return range(_table_cards.size()).filter(has_table_card).size()


## Toglie la carta rara dal tavolo `table` e la restituisce. Chi chiama ha già controllato
## `has_table_card`.
func take_table_card(table: int) -> Card:
	_table_cards[table] = 0
	return _rare_card(table)


func _rare_card(table: int) -> Card:
	return rare_card(card_set, _roller("rare card", table))


## Una carta rara di `from_set` a caso, come quelle dei tavoli (§3.7) e dei passanti (§3.9).
static func rare_card(from_set: CardSetData, dice: RandomNumberGenerator) -> Card:
	var rarity := Pack._roll_rarity(dice, TABLE_CARD_ODDS)
	var card := Card.new(from_set, from_set.first_index(rarity) + dice.randi_range(0, from_set.rarity_count(rarity) - 1))
	card.holo = dice.randf() < Pack.HOLO_CHANCE
	return card


## Il caso di stamattina per la cosa `what` numero `number`: sempre lo stesso fino a domani.
func _roller(what: String, number: int) -> RandomNumberGenerator:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([stock_seed, what, number])
	return dice


## In quale dei punti di `ShopData.key_spots` è nascosta oggi la chiave (§3.6); -1 se il negozio
## non ne ha.
func key_spot() -> int:
	return -1 if data.key_spots.is_empty() else posmod(hash([stock_seed, "key"]), data.key_spots.size())


## Un richiamo in più (flagrante). False, senza cambiare niente, se sono già tutti presi.
func add_strike() -> bool:
	if strikes >= MAX_STRIKES:
		return false
	strikes += 1
	return true


## La mattina il negozio si rifornisce (§3.7): ogni posto degli scaffali ha di nuovo una
## bustina, nuova, che viene da `p_stock_seed`; le Vecchie edizioni mettono `p_old_set`, se il
## negozio le ha.
func restock(p_stock_seed: int, p_old_set: CardSetData = null) -> void:
	stock_seed = p_stock_seed
	old_set = p_old_set if data.old_edition_packs() > 0 else null
	_on_shelf.fill(1)
	_boxes.fill(1)
	_seats.fill(1)
	_table_cards.fill(1)
	cabinet_open = false
	grenaded = false
	secret_open = false


## Il negozio sale al livello di `new_data` (§9.4): più grande, con più scaffali, e vende il
## set nuovo `new_set` (§7.1). Gli scaffali tornano pieni, col seed di stamattina; le Vecchie
## edizioni mettono `p_old_set`.
func level_up(new_data: ShopData, new_set: CardSetData, p_old_set: CardSetData) -> void:
	data = new_data
	card_set = new_set
	_on_shelf.resize(data.packs)
	_boxes.resize(data.boxes)
	_seats.resize(data.table_seats())
	_table_cards.resize(data.table_spots.size())
	restock(stock_seed, p_old_set)


## I richiami si azzerano ogni giornata (§4.3), e il negozio riapre anche per te.
func reset_strikes() -> void:
	strikes = 0
	banned = false


## Il negozio come dati semplici per il salvataggio: il livello si scrive col percorso della
## sua risorsa, gli scaffali come una riga di 0 e 1, il seed come testo.
func to_dict() -> Dictionary:
	return {
		"data": data.resource_path,
		"strikes": strikes,
		"banned": banned,
		"on_shelf": "".join(Array(_on_shelf).map(func(b: int) -> String: return str(b))),
		"boxes": "".join(Array(_boxes).map(func(b: int) -> String: return str(b))),
		"seats": "".join(Array(_seats).map(func(b: int) -> String: return str(b))),
		"table_cards": "".join(Array(_table_cards).map(func(b: int) -> String: return str(b))),
		"cabinet_open": cabinet_open,
		"grenaded": grenaded,
		"secret_found": secret_found,
		"secret_open": secret_open,
		"unique_taken": unique_taken,
		"stock_seed": str(stock_seed),
		"card_set": card_set.id if card_set != null else "",
		"old_set": old_set.id if old_set != null else "",
	}


## Il negozio di `to_dict`, riletto dal salvataggio. Se i dati non tornano, segna `data`
## come rovinato e restituisce comunque un negozio, che il Run scarterà.
static func from_reader(saved: SaveReader) -> RunShop:
	var path := saved.text("data")
	var shop_data: ShopData = null
	if path.begins_with("res://") and ResourceLoader.exists(path):
		shop_data = load(path) as ShopData
	if shop_data == null:
		saved.fail()
		shop_data = ShopData.new()
	var shop := RunShop.new(shop_data, "", saved.big_integer("stock_seed"))
	# Il set nuovo e le Vecchie edizioni sono arrivati coi negozi che salgono di livello: i
	# salvataggi di prima non li hanno, e il negozio vende il set del suo livello.
	var sold: Variant = saved.optional("card_set")
	if sold != null:
		shop.card_set = CardSets.find(sold) if sold is String else null
		if shop.card_set == null:
			saved.fail()
			shop.card_set = shop_data.sold_set()
	var old: Variant = saved.optional("old_set")
	if old is String and not (old as String).is_empty():
		shop.old_set = CardSets.find(old)
		if shop.old_set == null or shop_data.old_edition_packs() == 0:
			saved.fail()
			shop.old_set = null
	elif old != null and not old is String:
		saved.fail()
	shop.strikes = saved.integer("strikes")
	shop.banned = saved.boolean("banned")
	if shop.strikes < 0 or shop.strikes > MAX_STRIKES:
		saved.fail()
	_read_spots(saved, "on_shelf", shop._on_shelf)
	# I box sono arrivati con le vetrinette: i salvataggi di prima le hanno chiuse e piene.
	if saved.optional("boxes") != null:
		_read_spots(saved, "boxes", shop._boxes)
		shop.cabinet_open = saved.boolean("cabinet_open")
	# I giocatori ai tavoli sono arrivati dopo: nei salvataggi di prima hanno tutti la loro bustina. Le
	# carte rare sono arrivate coi tavoli ai livelli 4–6: senza di loro i posti di prima non tornano.
	var with_cards := saved.optional("table_cards") != null
	if with_cards:
		_read_spots(saved, "table_cards", shop._table_cards)
	var seats: Variant = saved.optional("seats")
	if seats != null and (with_cards or str(seats).length() == shop._seats.size()):
		_read_spots(saved, "seats", shop._seats)
	# La Granata è arrivata dopo: nei salvataggi di prima non è stata lanciata.
	if saved.optional("grenaded") != null:
		shop.grenaded = saved.boolean("grenaded")
	# Le stanze segrete sono arrivate dopo: nei salvataggi di prima sono ancora da trovare.
	if saved.optional("secret_found") != null:
		shop.secret_found = saved.boolean("secret_found")
		shop.secret_open = saved.boolean("secret_open")
	# Anche le Leggendarie uniche: la teca è ancora piena.
	if saved.optional("unique_taken") != null:
		shop.unique_taken = saved.boolean("unique_taken")
	return shop


## Legge in `spots` una riga di 0 e 1 lunga quanto i posti; se non torna, segna `saved`.
static func _read_spots(saved: SaveReader, key: String, spots: PackedByteArray) -> void:
	var line := saved.text(key)
	if line.length() != spots.size() or not line.replace("0", "").replace("1", "").is_empty():
		saved.fail()
		return
	for i in line.length():
		spots[i] = 1 if line[i] == "1" else 0
