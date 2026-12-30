class_name PackOpening
extends RefCounted
## Come si aprono a mano le bustine al banco da lavoro (SPEC §6.2): quali carte arrivano
## scoperte e quali coperte, in che ordine fanno la scalata, quanto dura ogni stella e se la
## raffica si ferma. Solo regole e tempi: le carte sono già nel vassoio del Run quando la
## bustina si strappa (`Run.open_packs`), il banco le fa solo vedere.
##
## - Le 3 Comuni e il jolly arrivano scoperti; il jolly Raro o superiore arriva coperto e fa
##   la sua scalata prima dello slot raro. Una Bustina d'oro ha tutte e 5 le carte coperte,
##   con 5 scalate in fila dalla meno rara alla più rara.
## - Con più bustine insieme le scalate vanno a giri: all'ultimo giro salgono insieme tutti
##   gli slot rari, a quelli prima i jolly coperti (e le carte delle Bustine d'oro).

## Mani da prestigiatore (§6.2): velocità delle animazioni e bustine aperte insieme per
## livello, da 0 (nessun potenziamento) a 4.
const SPEEDS: Array[float] = [1.0, 1.4, 1.9, 2.2, 2.6]
const PACKS_AT_ONCE: Array[int] = [1, 1, 1, 3, 5]
const MAX_SLEIGHT_LEVEL := 4
## Dal livello 2 si apre a raffica.
const BURST_LEVEL := 2
## In raffica le animazioni corrono ancora di più (ritmo del prototipo: ~0,9 s a bustina al
## livello 2).
const BURST_SPEED := 2.4
## L'attesa dopo ogni stella della scalata, in secondi a velocità normale: si allunga a ogni
## stella (circa 0,15 s alla prima, 1 s alla sesta).
const STAR_SECONDS: Array[float] = [0.15, 0.22, 0.34, 0.5, 0.72, 1.0]
## Da Ultra rara in su la scena va sempre a velocità normale (§6.2).
const FULL_SCENE_FROM := CardSetData.Rarity.ULTRA_RARE
## La Leggendaria: buio e mezzo secondo di silenzio prima di girarsi.
const LEGENDARY_SILENCE := 0.5
## Dove si ferma la raffica se non si cambia nelle impostazioni.
const DEFAULT_BURST_STOP := CardSetData.Rarity.ULTRA_RARE
## L'apertura automatica (§6.2): quanto aspetta prima dello strappo e quanto lascia guardare le
## carte, in secondi a velocità normale. È il ritmo di chi clicca.
const AUTO_TEAR_SECONDS := 0.3
const AUTO_LOOK_SECONDS := 0.6

var packs: Array[Pack] = []
var sleight_level := 0


func _init(p_packs: Array[Pack] = [], p_sleight_level := 0) -> void:
	packs = p_packs
	sleight_level = clampi(p_sleight_level, 0, MAX_SLEIGHT_LEVEL)


## Quante bustine si aprono insieme col livello `level` di Mani da prestigiatore.
static func packs_at_once(level: int) -> int:
	return PACKS_AT_ONCE[clampi(level, 0, MAX_SLEIGHT_LEVEL)]


## Se col livello `level` si apre a raffica.
static func can_burst(level: int) -> bool:
	return level >= BURST_LEVEL


## Quanto corrono le animazioni col livello `level`, più veloci in raffica.
static func speed(level: int, bursting := false) -> float:
	return SPEEDS[clampi(level, 0, MAX_SLEIGHT_LEVEL)] * (BURST_SPEED if bursting else 1.0)


## Se le bustine si aprono più d'una alla volta: le carte scoperte piovono nel vassoio.
func is_many() -> bool:
	return packs.size() > 1


## Se tra le bustine c'è una Bustina d'oro.
func has_golden() -> bool:
	return packs.any(func(p: Pack) -> bool: return p.golden)


## Le carte di `pack` che arrivano già scoperte: le 3 Comuni e il jolly sotto Rara.
## Nessuna, in una Bustina d'oro.
static func dealt(pack: Pack) -> Array[Card]:
	var out: Array[Card] = []
	if pack.golden:
		return out
	for slot in Pack.COMMONS + 1:
		if not _covered(pack, slot):
			out.append(pack.cards[slot])
	return out


## Le carte di `pack` che arrivano coperte, nell'ordine delle loro scalate: il jolly Raro o
## superiore e poi lo slot raro; in una Bustina d'oro tutte e 5, dalla meno rara alla più rara.
static func climbs(pack: Pack) -> Array[Card]:
	var out: Array[Card] = []
	for slot in Pack.CARD_COUNT:
		if _covered(pack, slot):
			out.append(pack.cards[slot])
	if pack.golden:
		out.sort_custom(func(a: Card, b: Card) -> bool: return a.rarity() < b.rarity())
	return out


## I giri delle scalate: in ogni giro le carte salgono insieme, una accanto all'altra.
## Con una bustina sola ogni giro ha una carta; con più bustine l'ultimo giro ha tutti gli
## slot rari.
func rounds() -> Array[Array]:
	var lists: Array[Array] = []
	var longest := 0
	for pack in packs:
		var list := climbs(pack)
		lists.append(list)
		longest = maxi(longest, list.size())
	var out: Array[Array] = []
	for turn in longest:
		var cards: Array[Card] = []
		for list in lists:
			var at := turn - (longest - list.size())
			if at >= 0:
				cards.append(list[at])
		out.append(cards)
	return out


## L'attesa dopo la stella `star` (da 0, la prima) di una scalata, in secondi. Dalla stella
## dell'Ultra rara in su va a velocità normale anche con Mani da prestigiatore e raffica.
func star_seconds(star: int, bursting := false) -> float:
	var seconds := STAR_SECONDS[star]
	if star >= FULL_SCENE_FROM:
		return seconds
	return seconds / speed(sleight_level, bursting)


## Quanto dura la scalata di una carta di rarità `rarity`, dalla prima stella a quando si
## gira, senza l'effetto della rivelazione.
func climb_seconds(rarity: CardSetData.Rarity, bursting := false) -> float:
	var total := LEGENDARY_SILENCE if rarity == CardSetData.Rarity.LEGENDARY else 0.0
	for star in rarity + 1:
		total += star_seconds(star, bursting)
	return total


## La carta più rara uscita dal jolly o dallo slot raro (in una Bustina d'oro, da tutte).
func best_rarity() -> CardSetData.Rarity:
	var best := CardSetData.Rarity.COMMON
	for pack in packs:
		for card in pack.cards:
			best = maxi(best, card.rarity()) as CardSetData.Rarity
	return best


## Se la raffica, o l'apertura automatica, si ferma su queste bustine: è uscita una carta da `stop_at` in su, o c'è una
## Bustina d'oro, che la ferma sempre.
func stops_burst(stop_at: CardSetData.Rarity) -> bool:
	return has_golden() or best_rarity() >= stop_at


## Se la carta allo slot `slot` arriva coperta.
static func _covered(pack: Pack, slot: int) -> bool:
	if pack.golden or slot == Pack.COMMONS + 1:
		return true
	return slot == Pack.COMMONS and pack.cards[slot].rarity() >= CardSetData.Rarity.RARE
