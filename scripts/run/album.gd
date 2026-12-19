class_name Album
extends RefCounted
## L'Album (SPEC §7.4): un posto per ogni numero di ogni set. Qui ci sono solo i numeri già
## messi, quanto basta al banco da lavoro per scrivere "NUOVA!" sulle carte che mancano
## (§6.2); il librone sul leggio, le varianti e il Raccoglitore arrivano coi loro ticket.

## I numeri messi, per set: id del set → numeri (da 0) in ordine.
var _numbers := {}


## Se il numero di `card` manca nell'album. Conta solo il numero: un errore di stampa di una
## carta che hai già non risulta nuovo, altrimenti "NUOVA!" svelerebbe l'errore (§6.2).
func is_missing(card: Card) -> bool:
	return not _numbers.has(card.card_set.id) or not card.index in (_numbers[card.card_set.id] as Array)


## Mette `card` nell'album, se il suo numero mancava. Le copie non entrano mai (§6.8).
## False se non è entrata.
func add(card: Card) -> bool:
	if card.is_copy or not is_missing(card):
		return false
	var numbers: Array = _numbers.get_or_add(card.card_set.id, [])
	numbers.append(card.index)
	numbers.sort()
	return true


## Quanti numeri ci sono, in tutti i set.
func count() -> int:
	var total := 0
	for numbers: Array in _numbers.values():
		total += numbers.size()
	return total


func to_dict() -> Dictionary:
	return _numbers.duplicate(true)


## L'album di `to_dict`, riletto dal salvataggio. Numeri fuori dal set o set sconosciuti
## segnano `data` come rovinato.
static func from_reader(data: SaveReader) -> Album:
	var album := Album.new()
	for set_id: String in data.keys():
		if CardSets.find(set_id) == null:
			data.fail()
			continue
		for item: Variant in data.list(set_id):
			# Il JSON dà i numeri come float: vanno bene solo interi.
			if not (item is int or (item is float and item == floorf(item))) \
					or item < 0 or item >= CardSetData.CARD_COUNT:
				data.fail()
				continue
			album.add(Card.new(CardSets.find(set_id), int(item)))
	return album
