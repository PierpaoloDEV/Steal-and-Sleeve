class_name SorterRules
extends RefCounted
## Le regole dello Smistatore programmabile (SPEC §6.4): tre cassette, una per uscita, e gli
## adesivi che dicono quali carte vuole ognuna.
## - **Le cassette** sono in fila, da sinistra a destra: la prima sceglie per prima, la seconda
##   tra le carte rimaste, **l'ultima prende tutto il resto** e non ha adesivi. Le bustine non
##   hanno niente da guardare e vanno sempre nell'ultima.
## - **Ogni cassetta porta a un'uscita** (`exits`): sinistra ●, destra ▲, davanti ■, ognuna col
##   suo colore. ◀ ▶ (`swap`) scambiano le uscite di due cassette vicine; gli adesivi restano
##   dove sono, così scambiando non si perde niente.
## - **Più adesivi sulla stessa cassetta** vogliono dire "oppure"; la "e" non esiste.
## - **Un'uscita senza nastro** non si può usare: la sua cassetta non prende niente, e se è
##   l'ultima le carte che nessuno vuole aspettano.
## Le regole valgono subito, senza "Salva"; restano al pezzo quando lo giri e al Run quando lo
## smonti (`Run.sorter_memory`).

## Che cosa guarda un adesivo (§6.4): gli 8 adesivi.
enum Kind { MISSING, IN_ALBUM, RARITY_MIN, RARITY_MAX, VARIANT, PRICE_MIN, PRICE_MAX, COPY }
## Quale variante chiede l'adesivo "variante".
enum Variation { ANY, HOLO, FULL_ART, MISPRINT }
## Le configurazioni pronte (§6.4), un clic ciascuna e poi modificabili.
enum Preset { ALBUM_FIRST, RICH_WINDOW, KEEP_TREASURES, ALL_AWAY }

## Quante cassette (e uscite) ha lo smistatore.
const BOXES := 3
## Le uscite, come lato del pezzo (0 davanti, 1 destra, 3 sinistra, come
## `BackroomLayout.side_of`): l'uscita 0 è la sinistra, la 1 la destra, la 2 davanti.
const EXIT_SIDES: Array[int] = [3, 1, 0]
## Il simbolo di ogni uscita, così non si legge solo dal colore (§13).
const EXIT_SYMBOLS: Array[String] = ["●", "▲", "■"]
## Il colore di ogni uscita: vassoio sotto la carta e cassetta nel pannello.
const EXIT_COLORS: Array[Color] = [Color(0.22, 0.47, 0.86), Color(0.93, 0.55, 0.13),
		Color(0.55, 0.3, 0.7)]
## I prezzi che scorre l'adesivo "vale almeno / al massimo", in centesimi.
const PRICE_STEPS: Array[int] = [100, 200, 500, 1_000, 2_000, 5_000, 10_000, 20_000, 50_000,
		100_000]
## Le chiavi di traduzione.
const KIND_KEYS: Array[String] = ["STICKER_MISSING", "STICKER_IN_ALBUM", "STICKER_RARITY_MIN",
		"STICKER_RARITY_MAX", "STICKER_VARIANT", "STICKER_PRICE_MIN", "STICKER_PRICE_MAX",
		"STICKER_COPY"]
const VARIATION_KEYS: Array[String] = ["VARIATION_ANY", "VARIATION_HOLO", "VARIATION_FULL_ART",
		"VARIATION_MISPRINT"]
const PRESET_KEYS: Array[String] = ["SORTER_PRESET_ALBUM_FIRST", "SORTER_PRESET_RICH_WINDOW",
		"SORTER_PRESET_KEEP_TREASURES", "SORTER_PRESET_ALL_AWAY"]


## Un adesivo: che cosa guarda e il valore (una rarità, una variante o un indice di
## `PRICE_STEPS`; niente per gli altri).
class Sticker:
	extends RefCounted
	var kind := Kind.MISSING
	var value := 0

	func _init(p_kind := Kind.MISSING, p_value := -1) -> void:
		kind = p_kind
		value = p_value if p_value >= 0 else SorterRules.default_value(p_kind)

	## Se l'adesivo ha un valore da cambiare con clic e rotella.
	func has_value() -> bool:
		return SorterRules.value_count(kind) > 1

	## Il valore dopo `delta` passi; il clic gira in tondo (`wrap`), la rotella si ferma ai bordi.
	func shift(delta: int, wrap := true) -> void:
		var count := SorterRules.value_count(kind)
		value = posmod(value + delta, count) if wrap else clampi(value + delta, 0, count - 1)

	## Se la carta `card` va bene: `missing` se il suo numero manca nell'album (contando i posti
	## prenotati), `price` il suo prezzo di mercato di oggi.
	func matches(card: Card, missing: bool, price: int) -> bool:
		match kind:
			Kind.MISSING:
				return missing
			Kind.IN_ALBUM:
				return not missing
			Kind.RARITY_MIN:
				return card.rarity() >= value
			Kind.RARITY_MAX:
				return card.rarity() <= value
			Kind.VARIANT:
				match value:
					Variation.HOLO:
						return card.holo
					Variation.FULL_ART:
						return card.full_art
					Variation.MISPRINT:
						return card.misprint != Card.Misprint.NONE
				return card.holo or card.full_art or card.misprint != Card.Misprint.NONE
			Kind.PRICE_MIN:
				return price >= SorterRules.PRICE_STEPS[value]
			Kind.PRICE_MAX:
				return price <= SorterRules.PRICE_STEPS[value]
			Kind.COPY:
				return card.is_copy
		return false

	## Il testo dell'adesivo, già tradotto: "rarità almeno Rara", "vale almeno 5 €".
	func text() -> String:
		var key := SorterRules.KIND_KEYS[kind]
		match kind:
			Kind.RARITY_MIN, Kind.RARITY_MAX:
				return TranslationServer.translate(key) \
						% TranslationServer.translate(CardSetData.RARITY_KEYS[value])
			Kind.VARIANT:
				return TranslationServer.translate(key) \
						% TranslationServer.translate(SorterRules.VARIATION_KEYS[value])
			Kind.PRICE_MIN, Kind.PRICE_MAX:
				return TranslationServer.translate(key) \
						% MoneyText.text(SorterRules.PRICE_STEPS[value])
		return TranslationServer.translate(key)

	func to_dict() -> Dictionary:
		return {"kind": Kind.keys()[kind], "value": value}


## L'uscita (0–2, come `EXIT_SIDES`) di ogni cassetta, da sinistra a destra.
var exits: Array[int] = [0, 1, 2]
## Gli adesivi delle cassette che ne hanno: tutte tranne l'ultima.
var stickers: Array[Array] = []


func _init() -> void:
	apply(Preset.ALBUM_FIRST)


## Il valore che ha un adesivo appena staccato dal foglio (§6.4): Rara, una variante
## qualsiasi, 5 € per "vale almeno" e 1 € per "al massimo".
static func default_value(kind: Kind) -> int:
	match kind:
		Kind.RARITY_MIN:
			return CardSetData.Rarity.RARE
		Kind.RARITY_MAX:
			return CardSetData.Rarity.UNCOMMON
		Kind.PRICE_MIN:
			return PRICE_STEPS.find(500)
		Kind.PRICE_MAX:
			return PRICE_STEPS.find(100)
	return 0


## Quanti valori può avere un adesivo di tipo `kind`; 1 se non ne ha.
static func value_count(kind: Kind) -> int:
	match kind:
		Kind.RARITY_MIN, Kind.RARITY_MAX:
			return CardSetData.RARITY_KEYS.size()
		Kind.VARIANT:
			return Variation.size()
		Kind.PRICE_MIN, Kind.PRICE_MAX:
			return PRICE_STEPS.size()
	return 1


## Rimette le regole della configurazione pronta `preset` (§6.4). Le uscite restano dove sono:
## "Collezione" è la prima cassetta, qualunque nastro ci sia attaccato.
func apply(preset: Preset) -> void:
	stickers.clear()
	for i in BOXES - 1:
		stickers.append([])
	match preset:
		Preset.ALBUM_FIRST:
			stickers[0].append(Sticker.new(Kind.MISSING))
			stickers[1].append(Sticker.new(Kind.PRICE_MIN, PRICE_STEPS.find(500)))
		Preset.RICH_WINDOW:
			stickers[0].append(Sticker.new(Kind.RARITY_MIN, CardSetData.Rarity.RARE))
			stickers[1].append(Sticker.new(Kind.MISSING))
		Preset.KEEP_TREASURES:
			stickers[0].append(Sticker.new(Kind.RARITY_MIN, CardSetData.Rarity.SECRET))
			stickers[0].append(Sticker.new(Kind.VARIANT, Variation.ANY))


## Attacca un adesivo nuovo di tipo `kind` alla cassetta `box`. Null se è l'ultima, che prende
## tutto il resto e non ha adesivi.
func add(box: int, kind: Kind) -> Sticker:
	if box < 0 or box >= BOXES - 1:
		return null
	var sticker := Sticker.new(kind)
	stickers[box].append(sticker)
	return sticker


## Stacca l'adesivo numero `index` dalla cassetta `box` (clic destro).
func remove(box: int, index: int) -> void:
	if box >= 0 and box < stickers.size() and index >= 0 and index < stickers[box].size():
		stickers[box].remove_at(index)


## ◀ ▶ fra la cassetta `box` e quella dopo: si scambiano le uscite, gli adesivi restano.
func swap(box: int) -> void:
	if box < 0 or box >= BOXES - 1:
		return
	var held := exits[box]
	exits[box] = exits[box + 1]
	exits[box + 1] = held


## La cassetta che prende la carta `card` (null per una bustina): la prima, da sinistra, con un
## adesivo che va bene; se nessuna, l'ultima. Le cassette la cui uscita non si può usare
## (`usable[uscita]` falso) non prendono niente: -1 se la carta non ha dove andare.
func box_for(card: Card, missing: bool, price: int, usable: Array[bool]) -> int:
	if card != null:
		for box in BOXES - 1:
			if not usable[exits[box]]:
				continue
			for sticker: Sticker in stickers[box]:
				if sticker.matches(card, missing, price):
					return box
	return BOXES - 1 if usable[exits[BOXES - 1]] else -1


## Se la cassetta `box` ha un adesivo "manca nell'album": la carta che ci va prenota il suo posto.
func wants_missing(box: int) -> bool:
	return box < stickers.size() and stickers[box].any(func(s: Sticker) -> bool:
		return s.kind == Kind.MISSING)


## Il nome della cassetta che porta all'uscita `exit` dello smistatore `piece` in `layout`, come
## chiave di traduzione (§6.4): viene dal primo macchinario in fondo al suo nastro. Raccoglitore
## → Collezione, Alimentatore espositori → Negozio, Nastro al veicolo → Ingrosso, gli altri col
## loro nome; "Nastro" se il nastro finisce nel vuoto, "" se l'uscita non ha nastro (grigia).
static func exit_name_key(layout: BackroomLayout, piece: BackroomLayout.Piece, exit: int) -> String:
	if layout.exit_handoffs(piece, exit).is_empty():
		return ""
	var id := layout.exit_destination(piece, exit)
	match id:
		"":
			return "SORTER_DEST_BELT"
		BackroomSim.COLLECTOR_ID:
			return "SORTER_DEST_COLLECTION"
		"display_feeder":
			return "SORTER_DEST_SHOP"
		"vehicle_belt":
			return "SORTER_DEST_WHOLESALE"
	return Machines.find(id).name_key


func to_dict() -> Dictionary:
	return {
		"exits": exits.duplicate(),
		"stickers": stickers.map(func(box: Array) -> Array:
			return box.map(func(s: Sticker) -> Dictionary: return s.to_dict())),
	}


## Le regole di `to_dict`, rilette; i dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> SorterRules:
	var rules := SorterRules.new()
	var exits: Array[int] = []
	for item: Variant in data.list("exits"):
		var exit := int(item) if (item is int or item is float) else -1
		if exit < 0 or exit >= BOXES or exit in exits:
			data.fail()
			return rules
		exits.append(exit)
	if exits.size() != BOXES:
		data.fail()
		return rules
	rules.exits = exits
	var boxes := data.list("stickers")
	if boxes.size() != BOXES - 1:
		data.fail()
		return rules
	for box in boxes.size():
		rules.stickers[box] = []
		if not boxes[box] is Array:
			data.fail()
			continue
		for item: Variant in boxes[box]:
			var saved := data.child(item)
			var kind := saved.choice("kind", Kind) as Kind
			var value := saved.integer("value")
			if value < 0 or value >= value_count(kind):
				data.fail()
				continue
			rules.stickers[box].append(Sticker.new(kind, value))
	return rules
