class_name RareRadar
extends RefCounted
## Il Radar delle rare (SPEC §9.1.2): legge il contenuto di una bustina chiusa, deciso quando è
## comparsa sullo scaffale, e mostra una **probabilità** che contenga una carta di valore (Ultra
## rara o meglio), mai una certezza.
## - **La lettura** parte da quanto vale davvero la bustina (`truth`) e ci aggiunge un errore,
##   più piccolo a ogni livello. L'errore viene dal seed della bustina: guardarla due volte dà
##   lo stesso numero, e ricaricare non lo cambia.
## - **Il livello 1** mostra solo una fascia (Bassa, Media, Alta), con l'errore più grande.
## - **Dove funziona:** ai livelli 1 e 2 nel retrobottega, sul Deposito; dal 3 anche nei negozi;
##   al 4 dice qual è la migliore dello scaffale; al 5 anche la rarità più alta probabile.

enum Band { LOW, MEDIUM, HIGH }

## L'errore massimo della lettura, in punti percentuali, per livello (da 1).
const ERRORS: Array[int] = [25, 15, 10, 10, 5]
## Le soglie delle fasce del livello 1: sotto la prima Bassa, dalla seconda Alta.
const MEDIUM_FROM := 34
const HIGH_FROM := 67
## La lettura non dice mai "sicuro sì" né "sicuro no".
const MIN_READING := 1
const MAX_READING := 99
## Quanto vale davvero una bustina, dalla carta migliore: comuni e non comuni, una rara, poi
## Ultra rara, Segreta e Leggendaria; la Bustina d'oro più di tutte.
const TRUTH_BY_RARITY: Array[int] = [8, 12, 25, 70, 82, 90]
const TRUTH_GOLDEN := 95
## Il primo livello che funziona anche nei negozi, quello che indica la migliore dello
## scaffale e quello che dice la rarità.
const IN_SHOPS_FROM := 3
const BEST_ON_SHELF_FROM := 4
const RARITY_FROM := 5
## Le chiavi delle fasce, nell'ordine di `Band`.
const BAND_KEYS: Array[String] = ["RADAR_LOW", "RADAR_MEDIUM", "RADAR_HIGH"]


## Quanto vale davvero `pack`, da 0 a 100: alto se ha una carta di valore.
static func truth(pack: Pack) -> int:
	if pack.golden:
		return TRUTH_GOLDEN
	return TRUTH_BY_RARITY[best_rarity(pack)]


## Se `pack` ha davvero una carta di valore: Ultra rara o meglio.
static func is_valuable(pack: Pack) -> bool:
	return pack.golden or best_rarity(pack) >= CardSetData.Rarity.ULTRA_RARE


## La rarità più alta tra le carte di `pack`.
static func best_rarity(pack: Pack) -> CardSetData.Rarity:
	var best := CardSetData.Rarity.COMMON
	for card in pack.cards:
		best = maxi(best, card.rarity()) as CardSetData.Rarity
	return best


## L'errore massimo al livello `level` (da 1); 0 senza Radar.
static func error_of(level: int) -> int:
	return ERRORS[clampi(level, 1, ERRORS.size()) - 1] if level > 0 else 0


## La percentuale che il Radar di livello `level` legge su `pack`: il valore vero più un errore
## entro `error_of(level)`, sempre lo stesso per quella bustina e quel livello.
static func reading(pack: Pack, level: int) -> int:
	var spread := error_of(level)
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([pack.pack_seed, level, "radar"])
	var off := dice.randi_range(-spread, spread)
	return clampi(truth(pack) + off, MIN_READING, MAX_READING)


## La fascia di una lettura (il livello 1 mostra solo questa).
static func band_of(percent: int) -> Band:
	if percent >= HIGH_FROM:
		return Band.HIGH
	if percent >= MEDIUM_FROM:
		return Band.MEDIUM
	return Band.LOW


## Se il Radar di livello `level` funziona nei negozi.
static func works_in_shops(level: int) -> bool:
	return level >= IN_SHOPS_FROM


## Tra le bustine `packs`, l'indice di quella che il Radar di livello `level` legge più alta;
## -1 se non ce ne sono. A parità vince la prima.
static func best_of(packs: Array[Pack], level: int) -> int:
	var best := -1
	var best_reading := -1
	for i in packs.size():
		var r := reading(packs[i], level)
		if r > best_reading:
			best = i
			best_reading = r
	return best


## Il testo del Radar di livello `level` su `pack`, già tradotto: la fascia al livello 1, poi la
## percentuale; al 5 anche "forse una Segreta!" se la carta migliore è di valore. Vuoto senza
## Radar.
static func text(pack: Pack, level: int) -> String:
	if level <= 0:
		return ""
	var percent := reading(pack, level)
	if level == 1:
		return TranslationServer.translate("RADAR_BAND") % TranslationServer.translate(BAND_KEYS[band_of(percent)])
	var out := TranslationServer.translate("RADAR_PERCENT") % percent
	if level >= RARITY_FROM and is_valuable(pack):
		var rarity := TranslationServer.translate(CardSetData.RARITY_KEYS[best_rarity(pack)])
		out += " · " + TranslationServer.translate("RADAR_MAYBE") % rarity
	return out
