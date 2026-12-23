class_name Achievements
extends RefCounted
## I 32 traguardi della partita (SPEC §2.4): 12 dei set della prima città e 20 scherzosi. Non danno
## vantaggi. Ognuno si sblocca una volta sola e resta anche nelle città dopo.
## **Come si sbloccano:** il Run dice quello che succede; chi dipende da un fatto lo segna con `unlock`,
## chi dipende da com'è la partita (set, giorni, cacciate, Statua, Rogiti) si guarda con `check`.
## Gli sblocchi nuovi si prendono con `take_news` e la città li dice all'EventBus.

const HONEST := "honest"
const NEW_LIFE := "new_life"
const VELVET := "velvet"
const CLOSE_CALL := "close_call"
const KNOWN_FACE := "known_face"
const GOLDEN := "golden"
const MISPRINT := "misprint"
const SPRING_CLEANING := "spring_cleaning"
const SEVEN_SECONDS := "seven_seconds"
const GRENADED := "grenaded"
const BLACK_MARKET := "black_market"
const BIG_FISH := "big_fish"
const VIRAL := "viral"
const JAM := "jam"
const DUPLICATES := "duplicates"
const MONUMENT := "monument"
const LONE_WOLF := "lone_wolf"
const LIGHTNING := "lightning"
const TOURIST := "tourist"
const SLEEPLESS := "sleepless"
## Quelli dei set: `set_` più la sigla, e quello di averli completati tutti.
const SET_PREFIX := "set_"
const ALL_SETS := "all_sets"

## I 20 scherzosi, nell'ordine della tabella di §2.4.
const JOKES: Array[String] = [HONEST, NEW_LIFE, VELVET, CLOSE_CALL, KNOWN_FACE, GOLDEN, MISPRINT,
		SPRING_CLEANING, SEVEN_SECONDS, GRENADED, BLACK_MARKET, BIG_FISH, VIRAL, JAM, DUPLICATES,
		MONUMENT, LONE_WOLF, LIGHTNING, TOURIST, SLEEPLESS]

## Quanta parte dell'incasso della città deve venire da merce comprata, per "Ho cambiato vita".
const NEW_LIFE_SHARE := 0.7
const VELVET_PACKS := 50
const KNOWN_FACE_EJECTIONS := 25
const DUPLICATES_COPIES := 50
const SLEEPLESS_DAYS := 100

## Quelli sbloccati, dal primo.
var unlocked: Array[String] = []
## Di quelli, quali non hai ancora guardato da vicino: sulla Lavagnetta sono in gessetto colorato.
var unseen: Array[String] = []
## Le cacciate di tutta la partita.
var ejections := 0
## I richiami presi oggi, e quante bustine avevi già rubato in questa città stamattina.
var strikes_today := 0
var stolen_at_dawn := 0
## Quali traverse di questa città hai visitato il giorno in cui si sono aperte.
var streets_on_time: Array[bool] = [false, false]

## Sbloccati e non ancora annunciati. Non si salvano.
var _news: Array[String] = []


## Tutti i 32, nell'ordine della Lavagnetta: prima i set, poi gli scherzosi.
static func all() -> Array[String]:
	var out: Array[String] = []
	for id in CardSets.FIRST_CITY_IDS:
		out.append(SET_PREFIX + id)
	out.append(ALL_SETS)
	out.append_array(JOKES)
	return out


## Il nome di `id` nella lingua del gioco; quelli dei set si chiamano come il set.
static func title(id: String) -> String:
	if id.begins_with(SET_PREFIX):
		return CardSets.find(id.trim_prefix(SET_PREFIX)).display_name()
	return TranslationServer.translate("ACHIEVEMENT_%s" % id.to_upper())


## La frase buffa sotto il nome.
static func joke(id: String) -> String:
	return TranslationServer.translate("ACHIEVEMENT_%s_JOKE" % id.to_upper())


func has(id: String) -> bool:
	return unlocked.has(id)


## Sblocca `id`. False se era già sbloccato.
func unlock(id: String) -> bool:
	if has(id):
		return false
	unlocked.append(id)
	unseen.append(id)
	_news.append(id)
	return true


## Gli sblocchi da annunciare: dopo, la lista è vuota.
func take_news() -> Array[String]:
	var out := _news
	_news = []
	return out


## Hai guardato la Lavagnetta da vicino: i nuovi tornano in gessetto bianco. False se non ce n'erano.
func see_all() -> bool:
	if unseen.is_empty():
		return false
	unseen.clear()
	return true


# --- quello che succede (lo dice il Run) ------------------------------------------------------

func begin_day(run: Run) -> void:
	strikes_today = 0
	stolen_at_dawn = run.stats.packs_stolen
	check(run)


## Le bustine rubate da te sono al sicuro o perse: la giornata si può giudicare. Vale anche per i box
## messi nello Scivolo la sera.
func end_day(run: Run) -> void:
	if strikes_today == 0 and run.stats.packs_stolen - stolen_at_dawn >= VELVET_PACKS:
		unlock(VELVET)
	check(run)


## È uscita `pack` da una bustina strappata, da chiunque.
func opened(pack: Pack) -> void:
	if pack.golden:
		unlock(GOLDEN)


## `card` è entrata nell'Album. Un errore di stampa si scopre qui: prima il gioco non lo dice (§7.2).
func filed(card: Card) -> void:
	if card.misprint != Card.Misprint.NONE:
		unlock(MISPRINT)


## Sei entrato nella traversa `street`; `opening_day` se si è aperta oggi.
func visited(street: int, opening_day: bool) -> void:
	streets_on_time[street] = opening_day
	if not streets_on_time.has(false):
		unlock(TOURIST)


## Il grossista ha comprato: conta le copie del Duplicatore vendute oggi (§6.8).
func sold(market: Market) -> void:
	if market.most_duplicates_today() >= DUPLICATES_COPIES:
		unlock(DUPLICATES)


## Hai appena comprato l'obiettivo finale.
func bought_goal(run: Run) -> void:
	if run.stats.bought_share() >= NEW_LIFE_SHARE:
		unlock(NEW_LIFE)
	if Perks.thieves(run) == 0:
		unlock(LONE_WOLF)
	check(run)


## I traguardi che si leggono da com'è la partita adesso.
func check(run: Run) -> void:
	if run.stats.packs_bought > 0:
		unlock(HONEST)
	if ejections >= KNOWN_FACE_EJECTIONS:
		unlock(KNOWN_FACE)
	if run.prestige.statue_place() == Prestige.StatuePlace.MONUMENT:
		unlock(MONUMENT)
	for deed in run.deeds:
		if Notoriety.bonus_percent(deed.city, deed.day) == Notoriety.FAST_PERCENT:
			unlock(LIGHTNING)
	# Il giorno di oggi conta da quando è finito.
	if run.past_days + run.day - (0 if run.is_evening() else 1) >= SLEEPLESS_DAYS:
		unlock(SLEEPLESS)
	var complete := 0
	for card_set in CardSets.first_city():
		if run.album.is_complete(card_set):
			complete += 1
			unlock(SET_PREFIX + card_set.id)
	if complete == CardSets.FIRST_CITY_IDS.size():
		unlock(ALL_SETS)


# --- cambio città e salvataggio ----------------------------------------------------------------

## Quelli da portare nella città dopo: una copia, così la partita che si lascia non cambia. Le
## traverse sono altre.
func for_next_city() -> Achievements:
	var out := Achievements.new()
	out.unlocked = unlocked.duplicate()
	out.unseen = unseen.duplicate()
	out.ejections = ejections
	out._news = _news.duplicate()
	return out


func to_dict() -> Dictionary:
	return {
		"unlocked": unlocked.duplicate(),
		"unseen": unseen.duplicate(),
		"ejections": ejections,
		"strikes_today": strikes_today,
		"stolen_at_dawn": stolen_at_dawn,
		"streets_on_time": streets_on_time.duplicate(),
	}


## I traguardi di `to_dict`. I dati sbagliati segnano `data`.
static func from_reader(data: SaveReader) -> Achievements:
	var out := Achievements.new()
	var known := all()
	for id: Variant in data.list("unlocked"):
		if not id is String or not known.has(id) or out.unlocked.has(id):
			data.fail()
			continue
		out.unlocked.append(id)
	for id: Variant in data.list("unseen"):
		if not id is String or not out.unlocked.has(id) or out.unseen.has(id):
			data.fail()
			continue
		out.unseen.append(id)
	out.ejections = data.integer("ejections")
	out.strikes_today = data.integer("strikes_today")
	out.stolen_at_dawn = data.integer("stolen_at_dawn")
	var streets := data.list("streets_on_time")
	if streets.size() != out.streets_on_time.size() \
			or not streets.all(func(s: Variant) -> bool: return s is bool):
		data.fail()
	else:
		out.streets_on_time.assign(streets)
	if mini(out.ejections, mini(out.strikes_today, out.stolen_at_dawn)) < 0:
		data.fail()
	return out


## I traguardi di una partita salvata prima che esistessero: quelli che si leggono da com'è `run`,
## già tuoi e senza annunci, perché un set non si completa due volte. Gli altri si contano da adesso.
static func from_old_save(run: Run) -> Achievements:
	var out := Achievements.new()
	out.ejections = run.stats.ejections
	for deed in run.deeds:
		if deed.city != run.city:
			out.ejections += deed.stats.ejections
	out.stolen_at_dawn = run.stats.packs_stolen
	out.check(run)
	out.take_news()
	return out
