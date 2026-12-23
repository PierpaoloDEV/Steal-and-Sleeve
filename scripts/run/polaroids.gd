class_name Polaroids
extends RefCounted
## Le Polaroid della partita (SPEC §2.3): quelle sulla Bacheca, coi loro 12 posti, e quelle nella
## scatola lì accanto. Vengono con te da una città all'altra.
## **Uno scatto in due tempi:** chi vede succedere qualcosa lo propone (`offer`), e alla fine
## dell'azione o del tick il Run scatta (`shoot`). Dei momenti proposti insieme resta solo il più
## raro; gli altri tornano disponibili per la prossima volta.
## Ogni momento si fotografa una volta nella partita, l'obiettivo finale una volta per città.

## I posti della Bacheca; il Foglietto ha il suo angolo e non ne occupa.
const SPOTS := 12

## Tutte le foto, nell'ordine in cui sono state scattate.
var photos: Array[Polaroid] = []

## Il più raro dei momenti proposti e non ancora scattati.
var _offered: Polaroid = null
## Le foto scattate di sera che la Bacheca non ha ancora sviluppato. Non si salvano: ricaricando
## sono già appese.
var _fresh: Array[Polaroid] = []


## Se `moment` è già stato fotografato: nella partita, o in `city` per l'obiettivo finale.
func has(moment: Polaroid.Moment, city := 0) -> bool:
	return photos.any(func(p: Polaroid) -> bool:
		return p.moment == moment and (moment != Polaroid.Moment.GOAL or p.city == city))


## È successo il momento di `photo`: se è il più raro finora, sarà lui la foto.
func offer(photo: Polaroid) -> void:
	if photo.moment != Polaroid.Moment.GOAL and has(photo.moment):
		return
	if _offered == null or photo.moment > _offered.moment:
		_offered = photo


## `who` ha aperto la bustina `pack`: propone i momenti delle sue carte.
func offer_pack(pack: Pack, who := Polaroid.Who.PLAYER) -> void:
	if pack.golden:
		offer(Polaroid.with_cards(Polaroid.Moment.GOLDEN, pack.cards, who))
	for card in pack.cards:
		var alone: Array[Card] = [card]
		if card.full_art:
			offer(Polaroid.with_cards(Polaroid.Moment.FULL_ART, alone, who))
		match card.rarity():
			CardSetData.Rarity.SECRET:
				offer(Polaroid.with_cards(Polaroid.Moment.SECRET, alone, who))
			CardSetData.Rarity.LEGENDARY:
				offer(Polaroid.with_cards(Polaroid.Moment.LEGENDARY, alone, who))


## Clic: il momento proposto diventa una foto del giorno `day` nella città `city`, nel primo posto
## libero o nella scatola. Con `now` si sviluppa sotto i tuoi occhi (`take_fresh`). Null se non c'è
## niente da fotografare.
func shoot(day: int, city: int, now := false) -> Polaroid:
	var photo := _offered
	_offered = null
	if photo == null or has(photo.moment, city):
		return null
	photo.day = day
	photo.city = city
	photo.spot = _first_free()
	photos.append(photo)
	if now:
		_fresh.append(photo)
	return photo


## Le foto appena scattate da sviluppare sulla Bacheca: dopo, la lista è vuota.
func take_fresh() -> Array[Polaroid]:
	var out := _fresh
	_fresh = []
	return out


## Se c'è una foto appena scattata che aspetta il suo lampo.
func has_fresh() -> bool:
	return not _fresh.is_empty()


## Se `photo` è stata scattata e aspetta ancora il lampo.
func is_fresh(photo: Polaroid) -> bool:
	return _fresh.has(photo)


## La foto al posto `spot` della Bacheca; null se è vuoto.
func at(spot: int) -> Polaroid:
	for photo in photos:
		if photo.spot == spot and spot != Polaroid.IN_BOX:
			return photo
	return null


## Le foto nella scatola, dalla prima scattata.
func boxed() -> Array[Polaroid]:
	return photos.filter(func(p: Polaroid) -> bool: return p.spot == Polaroid.IN_BOX)


## Sposta `photo` al posto `spot`, o nella scatola con `Polaroid.IN_BOX`. Se lì ce n'è già una le due
## si scambiano, anche tra Bacheca e scatola. False, senza cambiare niente, se non si può.
func move(photo: Polaroid, spot: int) -> bool:
	if not photos.has(photo) or spot < Polaroid.IN_BOX or spot >= SPOTS or spot == photo.spot:
		return false
	var other := at(spot)
	if other != null:
		other.spot = photo.spot
	photo.spot = spot
	return true


func _first_free() -> int:
	for spot in SPOTS:
		if at(spot) == null:
			return spot
	return Polaroid.IN_BOX


func to_list() -> Array:
	return photos.map(func(p: Polaroid) -> Dictionary: return p.to_dict())


## Le foto di `to_list`. Due foto nello stesso posto, o dello stesso momento, segnano `data`.
static func from_list(data: SaveReader, list: Array) -> Polaroids:
	var out := Polaroids.new()
	for item: Variant in list:
		var photo := Polaroid.from_reader(data.child(item))
		if out.at(photo.spot) != null or out.has(photo.moment, photo.city):
			data.fail()
		out.photos.append(photo)
	return out
