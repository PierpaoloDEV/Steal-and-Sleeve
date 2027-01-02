class_name Album
extends RefCounted
## L'Album (SPEC §7.4): un posto per ogni numero di ogni set, che raccoglie anche le varianti
## di quella carta. Una carta entra solo se porta qualcosa che manca: il numero oppure una
## variante. Le varianti si contano una per una, non le combinazioni: olografica, Full art
## ed errore di stampa (uno solo, di qualunque tipo). Le copie non entrano mai (§6.8) e una
## carta messa ci resta per sempre: qui non c'è niente per toglierla.
## Le varianti non servono a completare il set: basta un posto pieno per ogni numero.

## Le carte messe, per set e per posto: id del set → numero (da 0) → carte, nell'ordine in
## cui sono entrate.
var _slots := {}


## Se il numero di `card` manca nell'album. Conta solo il numero: un errore di stampa di una
## carta che hai già non risulta nuovo, altrimenti "NUOVA!" svelerebbe l'errore (§6.2).
func is_missing(card: Card) -> bool:
	return cards_at(card.card_set.id, card.index).is_empty()


## Se `card` porta qualcosa che manca al suo posto: il numero, o una variante che nessuna
## carta del posto ha già. Le copie mai.
func can_add(card: Card) -> bool:
	if card.is_copy:
		return false
	var placed := cards_at(card.card_set.id, card.index)
	if placed.is_empty():
		return true
	return (card.holo and not placed.any(func(c: Card) -> bool: return c.holo)) \
			or (card.full_art and not placed.any(func(c: Card) -> bool: return c.full_art)) \
			or (card.misprint != Card.Misprint.NONE \
					and not placed.any(func(c: Card) -> bool: return c.misprint != Card.Misprint.NONE))


## Mette `card` nell'album, se porta qualcosa che manca. False se non è entrata.
func add(card: Card) -> bool:
	if not can_add(card):
		return false
	var slots: Dictionary = _slots.get_or_add(card.card_set.id, {})
	(slots.get_or_add(card.index, []) as Array).append(card)
	return true


## Le carte al posto `index` del set `set_id`, dalla più preziosa: quella che si vede è la
## prima, un clic sfoglia le altre (§7.4). Vuoto se il posto è vuoto.
func cards_at(set_id: String, index: int) -> Array[Card]:
	var out: Array[Card] = []
	if _slots.has(set_id) and (_slots[set_id] as Dictionary).has(index):
		out.assign(_slots[set_id][index])
	out.sort_custom(func(a: Card, b: Card) -> bool: return Market.base_price(a) > Market.base_price(b))
	return out


## Le sigle dei set con almeno una carta.
func set_ids() -> Array[String]:
	var out: Array[String] = []
	out.assign(_slots.keys())
	return out


## Quanti posti pieni ha il set `card_set`.
func filled(card_set: CardSetData) -> int:
	return (_slots.get(card_set.id, {}) as Dictionary).size()


## Se il set `card_set` è completo: tutti i 120 posti pieni (§7.4). La pagina delle Leggendarie uniche
## non è un set e non si completa (§7.5).
func is_complete(card_set: CardSetData) -> bool:
	return not card_set.is_unique() and filled(card_set) >= card_set.card_count()


## Quanti posti pieni ci sono, in tutti i set.
func count() -> int:
	var total := 0
	for slots: Dictionary in _slots.values():
		total += slots.size()
	return total


## Le carte di `cards` nell'ordine della griglia del mazzetto (§7.4): prima le "NUOVA!",
## poi le altre, ognuna dalla più preziosa (errore di stampa compreso).
func book_order(cards: Array[Card]) -> Array[Card]:
	var out := cards.duplicate()
	out.sort_custom(func(a: Card, b: Card) -> bool:
		var a_new := is_missing(a) and not a.is_copy
		var b_new := is_missing(b) and not b.is_copy
		if a_new != b_new:
			return a_new
		return Market.base_price(a) > Market.base_price(b))
	return out


## Le carte di `cards` che "Metti tutte le nuove" mette (§7.4), nell'ordine in cui le
## metterebbe: quelle col numero mancante, dalla più preziosa, una sola per numero.
func new_cards(cards: Array[Card]) -> Array[Card]:
	var out: Array[Card] = []
	var seen := {}
	for card in book_order(cards):
		var key := Market.key(card)
		if card.is_copy or not is_missing(card) or seen.has(key):
			continue
		seen[key] = true
		out.append(card)
	return out


## L'album come dati semplici: per set, la lista delle carte messe.
func to_dict() -> Dictionary:
	var out := {}
	for set_id: String in _slots:
		var cards: Array = []
		var slots: Dictionary = _slots[set_id]
		var numbers := slots.keys()
		numbers.sort()
		for index: int in numbers:
			for card: Card in slots[index]:
				cards.append(card.to_dict())
		out[set_id] = cards
	return out


## L'album di `to_dict`, riletto dal salvataggio. I salvataggi di prima delle varianti hanno
## solo i numeri: diventano carte normali. Numeri fuori dal set, set sconosciuti, carte di un
## altro set o copie segnano `data` come rovinato.
static func from_reader(data: SaveReader) -> Album:
	var album := Album.new()
	for set_id: String in data.keys():
		var card_set := CardSets.find(set_id)
		if card_set == null:
			data.fail()
			continue
		for item: Variant in data.list(set_id):
			if item is Dictionary:
				var card := Card.from_reader(data.child(item))
				if card.card_set != card_set or card.is_copy or not album.add(card):
					data.fail()
				continue
			# Il JSON dà i numeri come float: vanno bene solo interi.
			if not (item is int or (item is float and item == floorf(item))) \
					or item < 0 or item >= card_set.card_count():
				data.fail()
				continue
			album.add(Card.new(card_set, int(item)))
	return album
