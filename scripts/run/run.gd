class_name Run
extends RefCounted
## Tutta la partita in un solo oggetto di dati (SPEC §12.2).
## Le scene non cambiano mai questi campi da sole: chiedono un'azione al Run.

## I negozi da svaligiare all'inizio della partita (§3.1), di livello 1 (§9.4).
const STARTING_SHOPS := 2
## Quanti posti del sacco dell'Aspiratore occupa un box (§3.8 A).
const BOX_BAG_SLOTS := 5
const STARTING_SHOP_DATA := preload("res://data/shops/shop_level_1.tres")
const FAIR_DATA := preload("res://data/shops/fair.tres")
## Il numero della Fiera (§7.1) dove gli altri negozi hanno il loro posto in `shops`: non è uno dei
## negozi della strada, quindi non conta per potenziamenti, prezzi, set usciti e Banda.
const FAIR := 1000
## Le due traverse (§3.1), nell'ordine in cui si aprono, e il retrobottega che apre ognuna.
enum CrossStreets { COMICS, GALLERY }
const CROSS_STREET_BACKROOMS: Array[int] = [5, 6]
## Le stanze segrete (§3.10): una per fascia di negozi, nell'ordine in cui si aprono, così se ne trova
## una subito e le altre man mano che la città cresce. Compaiono da questo livello.
const SECRET_ROOM_BANDS: Array[Vector2i] = [Vector2i(0, 1), Vector2i(2, 4), Vector2i(5, 7), Vector2i(8, 13),
		Vector2i(14, 19)]
const SECRET_ROOM_FROM := 2
## In quante stanze segrete, dalla prima fascia, può stare il biglietto con la parola d'ordine del casinò (§3.11).
const PASSWORD_ROOMS := 3

## Le fasi della giornata (§2): di giorno i negozi sono aperti e l'orologio corre; a tempo
## scaduto chiudono e hai `HOMECOMING_TICKS` per rientrare; la sera non ha timer.
enum Phase { DAY, CLOSING, EVENING }
## Com'è andata una carta messa nell'Album (§7.4): rifiutata (non porta niente, o non è nel
## mazzetto), entrata, o entrata e ha completato il suo set.
enum AlbumResult { REFUSED, ADDED, SET_COMPLETED }

## La campanella dei negozi suona un minuto prima della chiusura (§3.2).
const BELL_TICKS := 60 * TickClock.TICKS_PER_SECOND
## Dopo la chiusura hai 30 s per rientrare nel tuo negozio, o perdi le tasche (§3.2).
const HOMECOMING_TICKS := 30 * TickClock.TICKS_PER_SECOND
const DAYS_PER_WEEK := 7
## La Fiera apre la domenica (§3.2).
const FAIR_WEEKDAY := 6
## Quale macchinario porta l'Apprendista fedele, e da quale retrobottega ci sta (§9.8).
const APPRENTICE_BACKROOM := 2

## Tick eseguiti dall'inizio della partita: sono anche il tempo di gioco, perché la pausa li
## ferma. Ricaricando di giorno si torna alla mattina anche con questi.
var tick_count := 0
## In quale città sei, da 1: il cambio città (§9.8) la fa salire.
var city := 1
## I soldi, in centesimi di euro: all'inizio 0 (SPEC §8). Mai sotto zero: niente debiti.
var money := 0
## Le bustine in tasca, rubate o comprate; quelle oltre `pocket_slots` stanno nel sacco
## dell'Aspiratore, che si somma alle tasche (§3.8 A).
var pockets: Array[Pack] = []
var pocket_slots := Balance.shared().pocket_slots
## Le carte rubate dai tavoli dei giocatori (§3.7): occupano un posto come una bustina e dallo Scivolo
## vanno nel vassoio, perché sono già fuori dalla bustina.
var pocket_cards: Array[Card] = []
## I box aspirati col Bocchettone largo (§3.8 A): stanno nel sacco, non si vedono e nessuno te li
## toglie. Occupano `BOX_BAG_SLOTS` posti l'uno.
var bag_boxes: Array[Box] = []
## I negozi della città, nell'ordine in cui sono stati aperti.
var shops: Array[RunShop] = []
## La Fiera montata oggi in piazza (§7.1): c'è solo la domenica, col suo potenziamento; null gli
## altri giorni. Il suo numero, dove si chiede un negozio, è `FAIR`.
var fair: RunShop = null
## Il giorno in cui si è aperta ogni traversa (§3.1), per `CrossStreets`; 0 finché è chiusa.
var cross_street_days: Array[int] = [0, 0]
## Il nastro con i palloncini di ogni traversa è già stato spezzato.
var ribbons_cut: Array[bool] = [false, false]
## Hai letto la parola d'ordine del casinò (§3.11): vale per sempre, anche nelle città dopo.
var casino_password := false
## Le bustine afferrate per comprarle (SPEC §3.5 A), non ancora pagate, nell'ordine in cui
## sono state prese: tutte dello stesso negozio, dove si pagano e dove tornano. Se ne porta una
## per volta, dieci col Carrello della spesa (§9.1); con qualcosa in mano non si ruba.
var held_items: Array[HeldItem] = []
## L'ultima bustina afferrata, quella che si vede in mano; null a mani vuote.
var held: Pack:
	get:
		return held_items.back().pack if not held_items.is_empty() else null
## Da quale negozio e da quale posto viene l'ultima bustina in mano; -1 a mani vuote.
var held_shop: int:
	get:
		return held_items.back().shop if not held_items.is_empty() else -1
var held_spot: int:
	get:
		return held_items.back().spot if not held_items.is_empty() else -1
## Le bustine pagate che non entravano in tasca e restano nel Carrello (§9.1): si buttano nello
## Scivolo con le tasche, e come le tasche si perdono se non rientri in tempo (§3.2).
var cart_paid: Array[Pack] = []
## I box che hai con te (§3.6), rubati o comprati: in mano, nel Carrello o, il primo, nascosto nel
## Borsone (`boxes_in_hand` dice quali si vedono). Non entrano in tasca: si buttano nello Scivolo.
var boxes: Array[CarriedBox] = []
## Di quale negozio è la chiave della vetrinetta che hai in mano (§3.6); -1 se non ne hai una.
var key_shop := -1
## I consumabili comprati e non ancora usati (Monetina, Travestimento, §9.1), quanti per id.
var supplies := {}
## Oggi hai già usato il Travestimento: si usa una volta al giorno (§9.1).
var disguise_used_today := false
## L'ultimo flagrante è finito senza richiamo grazie allo Scontrino falso (§9.1).
var last_catch_excused := false
## Le Granate risucchiatutto lanciate oggi (§3.8 B): le cariche si ricaricano la mattina.
var grenades_used_today := 0
## Quante volte oggi sei stato cacciato da un negozio: la prima cacciata della giornata ha la
## scena completa, le altre quella lampo (§4.2).
var ejections_today := 0
## Il Deposito del retrobottega (§5.1): bustine arrivate dallo Scivolo, senza limiti di spazio.
var deposit: Array[Pack] = []
## I box del Deposito, ancora sigillati: restano box finché non se ne apre uno (`open_box`).
var deposit_boxes: Array[Box] = []
## Il vassoio del banco da lavoro (§6.2): le carte delle bustine aperte a mano, in ordine.
var tray: Array[Card] = []
## Il mazzetto (§7.4): le carte prese in mano dal vassoio, tutte insieme e senza limite.
var bundle: Array[Card] = []
## Il mazzetto in ordine di valore e la carta in cima (§7.4): si legge da `bundle_in_order`.
var _bundle_order := BundleOrder.new()
## Se la modalità costruzione è accesa (§6.1): il mazzetto non si vede e le carte non si toccano.
## La tiene il `BackroomBuilder`; non si salva, ricaricando è spenta.
var building := false
## L'Album (§7.4): le carte messe, varianti comprese. Ci restano per sempre.
var album := Album.new()
## I set completati nell'album da quando il resoconto è stato messo in pari (`update_report`), come
## id: entrano nel prossimo che si legge (§5.5).
var sets_completed_since_report: Array[String] = []
## Le carte che i Raccoglitori hanno messo nell'album e i set che hanno completato, non ancora
## annunciati: la città li prende con `take_collector_news` e li dice all'EventBus (avviso a
## schermo, anche mentre rubi). Non si salvano: un annuncio perso a gioco chiuso non conta.
var collector_filed: Array[Card] = []
var collector_completed: Array[String] = []
## I veicoli di vendita nel garage (§5.2): il veicolo, il suo gemello se l'hai comprato e le
## regole della Centralina (§5.3).
var fleet := Fleet.new()
## Il veicolo che si sta caricando, quello che usano la vendita a mano e il Nastro al veicolo.
var vehicle: Vehicle:
	get:
		return fleet.current()
## Quanto ha incassato il veicolo dall'ultima volta che il resoconto è stato messo in pari
## (`update_report`), in centesimi: quello che si vende di sera entra nel resoconto di stasera (§5.5).
var vehicle_income_since_report := 0
## Il tuo negozio (§5.4): espositori e clienti, al livello del potenziamento "Il tuo negozio".
var your_shop := YourShopSales.new()
## La Banda (§3.8 C): i colpi di oggi dei ladri assunti, che rubano da soli dentro il tick.
var gang := Gang.new()
## Corriere e droni (§9.5.1): chi è con te e chi sta tornando dallo Scivolo.
var couriers := Couriers.new()
## Il livello di Mani da prestigiatore (§6.2), da 0 (nessuno) a 4: è il livello comprato del
## potenziamento `Upgrades.SLEIGHT_ID`, tenuto qui perché il banco lo legge spesso.
var sleight_level := 0
## Il livello del retrobottega (§6.1), da 1 (la Stanzetta): apre i gruppi di potenziamenti (§9.0).
var backroom_level := 1
## I potenziamenti comprati (§9): quanti livelli di ognuno, per id. Chi non c'è è a 0.
var upgrades := {}
## I Pezzi da montare (§6.1): i macchinari comprati alla Ferramenta e non ancora piazzati,
## quanti per id. Chi non c'è è a 0.
var parts := {}
## La disposizione del retrobottega (§6.1): i pezzi piazzati, ognuno con cella e verso.
var layout := BackroomLayout.new()
## Le regole degli Smistatori programmabili smontati (§6.4), dall'ultimo smontato: quello che
## rimonti riprende le regole dell'ultimo smontato. Quelli comprati nuovi partono da "Prima
## l'album" solo quando qui non c'è più niente.
var sorter_memory: Array[SorterRules] = []
## L'espansione le cui novità il tablet mostra ancora tra le "Mai viste prima" e con l'etichetta
## NUOVO (§9.0); 0 se non ce ne sono. Torna a 0 chiudendo il tablet di sera (`see_news`).
var news_level := 0
## Il numero della giornata, da 1; la partita comincia di lunedì (§3.2).
var day := 1
var phase := Phase.DAY
## Quanto dura una giornata, in tick; "Sveglia presto" la allungherà.
var day_ticks := Balance.shared().day_ticks()
## Tick rimasti prima che i negozi chiudano (di giorno) o per rientrare (alla chiusura).
var ticks_left := Balance.shared().day_ticks()
## Oggi è suonata la campanella.
var bell_rung := false
## Bustine buttate oggi nello Scivolo e bustine perse oggi per non essere rientrato in tempo:
## le leggerà il resoconto serale (§5.5).
var packs_home_today := 0
var boxes_home_today := 0
var packs_lost_today := 0
## Quanto hai pagato oggi al bancone, in centesimi: "Speso al bancone" nel resoconto (§5.5).
var spent_at_counter_today := 0
## I negozi da cui sei stato cacciato oggi, come indici in `shops`, nell'ordine delle cacciate.
var ejected_today: Array[int] = []
## I record personali (§5.5): più bustine portate a casa in un giorno e totale più ricco.
var best_packs_home := 0
var best_day_total := 0
## Il resoconto della giornata appena finita, dall'inizio della sera finché lo scontrino, che si
## legge girando il Cartello, non viene strappato (`close_report`); null se non ce n'è uno da leggere.
var report: DayReport = null
## L'asta illegale di stasera (§5.4), decisa a inizio sera e da guardare prima di tutto il resto; null
## se non c'è o è già finita (`close_auction`).
var auction: IllegalAuction = null
## Il giorno dell'ultima asta illegale; 0 se non ce n'è mai stata una.
var last_auction_day := 0
## Il giro di roulette in corso al casinò (§3.11), con la carta puntata; null se la ruota è ferma.
var roulette: RouletteSpin = null
## La mano di blackjack in corso al casinò (§3.11), con la carta puntata; null se non ce n'è.
var blackjack: BlackjackHand = null
## Il seed della partita e il generatore casuale che ne viene (§12.2, §12.4): tutta la
## casualità passa da `rng`, così ricaricare non cambia la fortuna.
var game_seed := 0
var rng := RandomNumberGenerator.new()
## Il prezzo di mercato delle carte (§7.3): la domanda del giorno e le copie vendute oggi.
var market := Market.new()
## Dove stava il giocatore all'ultimo salvataggio (nel mondo) e dove guardava: ricaricando
## riprendi da lì (§12.5). Lo scrive la città con `remember_player`, prima di salvare.
var has_player_spot := false
var player_position := Vector3.ZERO
var player_yaw := 0.0
## Il primo giorno (§2.2): Foglietto, orologio fermo e Segreta garantita. Solo nelle partite
## nuove, e vale solo nella prima città (`first_day_here`); null nei salvataggi di prima.
var first_day: FirstDay = null
## Le statistiche di questa città (§2.1), dal primo giorno: finiscono sul Rogito.
var stats := CityStats.new()
## I Rogiti degli obiettivi finali comprati (§2.1), uno per città: stanno sulla Mensola dei trofei.
var deeds: Array[Deed] = []
## Hai comprato l'obiettivo finale ma non hai ancora scelto uno dei due post-it: rientrando si
## ritrova il Rogito (§12.5).
var finale_pending := false
## I titoli di coda sono già partiti da soli: succede una volta sola (§2.1).
var credits_seen := false
## La Notorietà e i bonus, che restano da una città all'altra (§9.8).
var prestige := Prestige.new()
## I giorni passati e le bustine rubate nelle città prima di questa, per il Rogito (§2.1).
var past_days := 0
var past_stolen := 0
## Le Polaroid sulla Bacheca e nella scatola (§2.3): restano da una città all'altra.
var polaroids := Polaroids.new()
## I traguardi della partita (§2.4): restano da una città all'altra.
var achievements := Achievements.new()


## Una partita nuova (§3.1): niente soldi e i negozi di partenza in città. Senza `p_seed`
## il seed è a caso.
static func new_game(p_seed := -1) -> Run:
	var run := Run.new()
	if p_seed < 0:
		var dice := RandomNumberGenerator.new()
		dice.randomize()
		p_seed = ((dice.randi() << 31) ^ dice.randi()) & 0x7FFFFFFFFFFFFFFF
	run.game_seed = p_seed
	run.rng.seed = p_seed
	run._start_city()
	# Il primo lunedì comincia subito, coi negozi già aperti (§2.2).
	run.begin_day()
	run.first_day = FirstDay.start(run.rng)
	return run


## Una città comincia da zero (§3.1, §9.8): i negozi di partenza e quello che danno i bonus.
func _start_city() -> void:
	market = Market.new(game_seed)
	_apply_city()
	for i in STARTING_SHOPS:
		add_shop(STARTING_SHOP_DATA)
	money = _bonus_amount(PrestigeBonuses.SUITCASE_ID)
	for bonus in PrestigeBonuses.all():
		var granted := bonus.granted(prestige.level(bonus.id))
		if granted > 0:
			upgrades[bonus.grants] = granted
	sleight_level = upgrade_level(Upgrades.SLEIGHT_ID)
	_apply_fleet_upgrades()
	pocket_slots = Perks.pocket_slots(self)


## Al mercato i moltiplicatori di questa città: quello delle carte e quello di vendita (§9.8).
func _apply_city() -> void:
	market.value_factor = prestige.multiplier() * DifficultyCurve.shared().income(city)


func _bonus_amount(id: String) -> int:
	return PrestigeBonuses.find(id).amount(prestige.level(id))


# --- il cambio città (§9.8) ---------------------------------------------------------------

## Se adesso si può preparare il cambio città: l'obiettivo è tuo ed è sera, dopo l'asta.
func can_change_city() -> bool:
	return is_evening() and auction == null and owns_villa()


## "Parti": la partita alla prima mattina della città dopo, coi bonus scelti in `change`. Restano
## Notorietà, bonus e Statua, Album, Rogiti e tempo giocato; tutto il resto ricomincia. Questo Run non
## cambia. Null se non si può partire.
func next_city(change: CityChange) -> Run:
	if not can_change_city() or change.city != city or change.points() < 0:
		return null
	var next := Run.new()
	next.game_seed = game_seed
	next.city = city + 1
	next.rng.seed = hash([game_seed, next.city, "city"])
	next.tick_count = tick_count
	next.album = album
	next.deeds = deeds.duplicate()
	next.credits_seen = credits_seen
	next.casino_password = casino_password
	next.first_day = first_day
	next.past_days = past_days + day
	next.past_stolen = past_stolen + stats.packs_stolen
	next.prestige = change.result()
	next.polaroids = polaroids
	next.achievements = achievements.for_next_city()
	next._start_city()
	next.begin_day()
	return next


## Quanto costa in questa città ciò che nella prima costa `cents`: potenziamenti, macchinari,
## obiettivo finale (§9.8).
func pricier(cents: int) -> int:
	return roundi(cents * DifficultyCurve.shared().cost(city))


## I set venduti al livello `level`, gli stessi in ogni città (§7.1).
func sets_of_level(level: int) -> Array[CardSetData]:
	return CardSets.for_level(level)


## Le pagine dell'Album (§7.4): gli 11 set e, solo se ne hai già qualche carta nell'Album o nel
## mazzetto, le Leggendarie uniche (§7.5) e i set rimescolati dei salvataggi di prima della #225.
func known_sets() -> Array[CardSetData]:
	var out := CardSets.all()
	var others := album.set_ids()
	for card in bundle:
		others.append(card.card_set.id)
	for id in others:
		var card_set := CardSets.find(id)
		if not out.has(card_set):
			out.append(card_set)
	return out


## Il nome di questa città.
func city_name() -> String:
	return CityNames.name_of(game_seed, city)


## Una giornata nuova: i negozi aprono con le scorte piene di bustine nuove (§3.7), il
## mercato cambia (§7.3), l'orologio riparte, i richiami si azzerano e i negozi da cui
## eri stato cacciato riaprono anche per te (§4.3).
## La chiama `open_shop` girando il Cartello; la partita nuova la chiama per il primo giorno.
func begin_day() -> void:
	_drop_mixed_sets()
	for shop in shops:
		shop.reset_strikes()
		var stock_seed := rng.randi()
		shop.restock(stock_seed, _pick_old_set(shop.level(), shop.card_set))
	_open_cross_streets()
	fair = _new_fair() if weekday() == FAIR_WEEKDAY and has_fair() else null
	market.begin_day(day)
	your_shop.begin_day(rng)
	ejections_today = 0
	disguise_used_today = false
	grenades_used_today = 0
	packs_home_today = 0
	boxes_home_today = 0
	key_shop = -1
	packs_lost_today = 0
	spent_at_counter_today = 0
	ejected_today.clear()
	report = null
	bell_rung = false
	day_ticks = Perks.day_ticks(self)
	ticks_left = day_ticks
	phase = Phase.DAY
	gang.begin_day(self)
	couriers.begin_day(self)
	achievements.begin_day(self)


## Nei salvataggi di prima della #225 un negozio può vendere ancora un set rimescolato: dalla mattina
## dopo vende uno degli 11, coi due del suo livello a turno come in `level_up_shop`.
func _drop_mixed_sets() -> void:
	var met := {}
	for shop in shops:
		var level := shop.card_set.level
		var turn: int = met.get(level, 0)
		met[level] = turn + 1
		if not CardSets.IDS.has(shop.card_set.id):
			var sets := sets_of_level(level)
			shop.card_set = sets[turn % sets.size()]


## Fa avanzare la simulazione di un tick (1/10 di secondo di gioco): di giorno corre
## l'orologio, alla chiusura il tempo per rientrare. La sera il tempo non conta, ma veicolo e
## macchinari del retrobottega lavorano in ogni fase (§6.7).
func advance_tick() -> void:
	tick_count += 1
	stats.ticks += 1
	# Con la Centralina i veicoli partono da soli, di giorno e di sera (§5.3).
	var earned := fleet.advance_tick(market, has_shipping_hub(), wholesale_bonus())
	if earned > 0:
		_sell_wholesale(earned)
	# Finite le bustine sfuse, i macchinari aprono un box alla volta (§3.6).
	if deposit.is_empty() and not deposit_boxes.is_empty() and BackroomSim.wants_packs(layout):
		open_box()
	var completed: Array[String] = []
	BackroomSim.advance(layout, deposit, upgrade_level(Upgrades.UNPACKER_ID),
			upgrade_level(Upgrades.UNPACKER_SPEED_ID), album, collector_filed, completed, market,
			fleet, duplicator(), upgrade_level(Upgrades.ARM_SPEED_ID),
			upgrade_level(Upgrades.OVERCLOCK_ID), your_shop, stats, polaroids, achievements)
	if not completed.is_empty():
		achievements.check(self)
	sets_completed_since_report.append_array(completed)
	collector_completed.append_array(completed)
	couriers.advance_tick()
	_advance_day()
	_shoot()


## La parte della giornata di un tick: orologio, clienti e Banda.
func _advance_day() -> void:
	match phase:
		Phase.DAY:
			# Il primo giorno l'orologio aspetta il primo Scivolo o la prima cacciata (§2.2).
			var first := first_day_here()
			if first != null and first.clock_held:
				return
			# I clienti entrano solo di giorno, col cartello su APERTO (§5.4).
			_earn(your_shop.advance_tick(rng, market), your_shop.bought_income)
			if your_shop.rich_came:
				polaroids.offer(Polaroid.new(Polaroid.Moment.RICH))
				achievements.unlock(Achievements.BIG_FISH)
			if your_shop.influencer_came:
				achievements.unlock(Achievements.VIRAL)
			ticks_left -= 1
			gang.advance_tick(self, day_ticks - ticks_left)
			if ticks_left <= BELL_TICKS:
				bell_rung = true
			if ticks_left <= 0:
				close_shops()
		Phase.CLOSING:
			ticks_left -= 1
			if ticks_left <= 0:
				_stranded()


## Il tempo giocato in questa partita, in secondi.
func play_seconds() -> int:
	return tick_count / TickClock.TICKS_PER_SECOND


## Il grossista, i clienti o gli incappucciati pagano `cents` centesimi, di cui `from_bought` per
## merce comprata al bancone (§3.5).
func _earn(cents: int, from_bought := 0) -> void:
	money += cents
	stats.money_earned += cents
	stats.money_from_bought += from_bought


## La flotta ha appena venduto al grossista per `earned` centesimi.
func _sell_wholesale(earned: int) -> void:
	_earn(earned, fleet.bought_income)
	vehicle_income_since_report += earned
	achievements.sold(market)


## Quanto manca all'obiettivo finale, da 0 a 1: i soldi che hai sul suo prezzo (§9.0); 1 se è già tua.
func villa_fraction() -> float:
	if owns_villa():
		return 1.0
	return clampf(float(money) / villa_price(), 0.0, 1.0)


## Quanto costa l'obiettivo finale di questa città (§2.1, §9.8), in centesimi.
func villa_price() -> int:
	return pricier(Balance.shared().villa_price)


# --- l'obiettivo finale (§2.1) ------------------------------------------------------------

## Se l'obiettivo finale di questa città è già tuo.
func owns_villa() -> bool:
	return not deeds.is_empty() and deeds.back().city == city


## Se si può comprare la villa adesso: di sera, dopo l'asta, e coi soldi.
func can_buy_villa() -> bool:
	return is_evening() and auction == null and not owns_villa() \
			and money >= villa_price()


## Compra la villa: si paga e il Rogito si scrive con le statistiche di oggi. Da qui manca solo la
## scelta tra i due post-it (`finale_pending`). False, senza cambiare niente, se non si può.
func buy_villa() -> bool:
	if not can_buy_villa():
		return false
	money -= villa_price()
	# La giornata più ricca del Rogito conta anche quello che hai venduto stasera.
	update_report()
	var deed := Deed.new()
	deed.city = city
	deed.day = day
	deed.town = city_name()
	deed.total_days = past_days + day
	deed.total_ticks = tick_count
	deed.total_stolen = past_stolen + stats.packs_stolen
	deed.stats = stats.snapshot()
	deeds.append(deed)
	finale_pending = true
	achievements.bought_goal(self)
	# La foto del tuffo si scatta adesso, così c'è anche saltando la festa; si appende domattina.
	polaroids.offer(Polaroid.new(Polaroid.Moment.GOAL))
	_shoot()
	return true


## "Continua in questa città": ti svegli la mattina dopo, un giorno come gli altri. False, senza
## cambiare niente, se non c'è una scelta da fare.
func continue_in_city() -> bool:
	if not finale_pending or not open_shop():
		return false
	finale_pending = false
	return true


## Il giorno della settimana, da 0 (lunedì) a 6 (domenica).
func weekday() -> int:
	return (day - 1) % DAYS_PER_WEEK


## I secondi che si leggono sul timer (§3.2), per eccesso: di giorno quanti ne mancano alla
## chiusura dei negozi, a negozi chiusi quanti ne restano per rientrare.
func seconds_left() -> int:
	return ceili(float(ticks_left) / TickClock.TICKS_PER_SECOND)


## Se i negozi della strada sono aperti: solo di giorno.
func shops_open() -> bool:
	return phase == Phase.DAY


## Se è sera: nel tuo negozio si fa tutto il resto (§2), e si può girare il Cartello.
func is_evening() -> bool:
	return phase == Phase.EVENING


## A tempo scaduto i negozi chiudono (§3.2): la bustina in mano torna sullo scaffale, la chiave
## al suo posto, e parte il tempo per rientrare. I box, come le tasche, restano con te.
func close_shops() -> void:
	if phase != Phase.DAY:
		return
	while held != null:
		put_back_held()
	put_back_key()
	bell_rung = true
	ticks_left = HOMECOMING_TICKS
	phase = Phase.CLOSING


## Sei rientrato nel tuo negozio: dopo la chiusura comincia la sera, e le tasche sono salve.
## Di giorno non cambia niente.
func arrive_home() -> void:
	if phase == Phase.CLOSING:
		_begin_evening()


## Girare il Cartello su APERTO (§2): finisce la sera e comincia la giornata dopo.
## False, senza cambiare niente, se non è sera.
func open_shop() -> bool:
	if phase != Phase.EVENING:
		return false
	close_auction()
	settle_roulette()
	settle_blackjack()
	close_report()
	day += 1
	# La Segreta garantita vale solo il primo giorno e la prima sera (§2.2).
	if first_day != null:
		first_day.secret_pending = false
	begin_day()
	return true


## Il primo giorno, se vale ancora qui: solo nella prima città (§2.2); null dopo il cambio città.
func first_day_here() -> FirstDay:
	return first_day if city == 1 else null


## Se il Foglietto è in mano: c'è ancora qualcosa da cancellare (§2.2).
func note_in_hand() -> bool:
	var first := first_day_here()
	return first != null and not first.finished()


## Cancella dal Foglietto la cosa `task`. False se non c'è un Foglietto o era già cancellata.
func cross_out(task: FirstDay.Task) -> bool:
	var first := first_day_here()
	return first != null and first.cross_out(task)


## Se lo Scivolo ha qualcosa da svuotare: le tasche, o le bustine pagate nel Carrello.
func can_empty_pockets() -> bool:
	return not pockets.is_empty() or not cart_paid.is_empty() or not boxes.is_empty() \
			or not bag_boxes.is_empty() or not pocket_cards.is_empty()


## "Svuota tasche" allo Scivolo (§3.4): tutte le bustine in tasca, e quelle pagate nel
## Carrello, vanno nel Deposito, e con loro i box, anche quelli nel sacco, che restano box. Restituisce quante cose sono
## scese, bustine e box.
func empty_pockets() -> int:
	return _send_down(boxes.size() + bag_boxes.size())


## Se adesso puoi dare il carico al corriere o drone numero `index` (§9.5.1): è lì con te e hai
## qualcosa da dargli. Che tu sia per strada, dove ti aspettano, lo guarda la città.
func can_hand_over(index: int) -> bool:
	return phase != Phase.EVENING and couriers.is_free(index) and can_empty_pockets()


## "Consegna il carico" al corriere o drone numero `index` (§9.5.1): porta via tutto quello che hai in
## tasca, nel sacco e di pagato nel Carrello, più i box che riesce a portare; quelli che avanzano
## restano a te. La roba è subito nel Deposito, lui torna dopo il suo viaggio. Restituisce quante cose
## sono scese, bustine e box; 0 se non si può.
func hand_over(index: int) -> int:
	if not can_hand_over(index):
		return 0
	couriers.trips[index] = Perks.courier_trip_ticks(self)
	return _send_down(Perks.courier_boxes(self))


## Manda nel Deposito tutte le bustine che hai con te e al massimo `box_limit` box: prima quelli in
## vista, che ingombrano, poi il Borsone e il sacco. Le carte rubate vanno nel vassoio. Restituisce
## quante cose sono scese.
func _send_down(box_limit: int) -> int:
	var packs := pockets.size() + cart_paid.size()
	deposit.append_array(pockets)
	deposit.append_array(cart_paid)
	pockets.clear()
	cart_paid.clear()
	var cards := pocket_cards.size()
	tray.append_array(pocket_cards)
	stats.found(pocket_cards, market.value_factor)
	pocket_cards.clear()
	var sent := 0
	while sent < box_limit and not (boxes.is_empty() and bag_boxes.is_empty()):
		if boxes.is_empty():
			deposit_boxes.append(bag_boxes.pop_front())
		else:
			var in_hand := boxes_in_hand()
			var carried: CarriedBox = boxes[0] if in_hand.is_empty() else in_hand[0]
			boxes.erase(carried)
			deposit_boxes.append(carried.box)
		# Un box rubato conta quando è al sicuro: fuori dal negozio può ancora tornare indietro.
		if not (deposit_boxes.back() as Box).paid:
			stats.packs_stolen += Box.PACKS
		sent += 1
	packs_home_today += packs
	boxes_home_today += sent
	if packs + sent + cards > 0 and first_day_here() != null:
		first_day_here().release_clock()
	if is_evening():
		achievements.end_day(self)
	return packs + sent + cards


## Apre il primo box del Deposito (§3.6): le sue 12 bustine si aggiungono a quelle sfuse e la
## carta promo va nel vassoio. False, senza cambiare niente, se non ce ne sono.
func open_box() -> bool:
	if deposit_boxes.is_empty():
		return false
	var box: Box = deposit_boxes.pop_front()
	var promo := box.promo()
	deposit.append_array(box.packs())
	tray.append(promo)
	stats.found([promo], market.value_factor)
	return true


## Se al banco si può aprire un box adesso: di giorno e di sera, finite le bustine sfuse. Prima
## no, così i box da vendere sigillati non si aprono per sbaglio.
func can_open_box() -> bool:
	return deposit.is_empty() and not deposit_boxes.is_empty()


## Se al banco da lavoro si possono aprire bustine adesso: di giorno e di sera, basta
## avere qualcosa nel Deposito (§6.2).
func can_open_packs() -> bool:
	return not deposit.is_empty()


## Le bustine che il banco aprirà alla prossima apertura, senza toglierle dal Deposito:
## una, o 3 e 5 insieme con Mani da prestigiatore (§6.2), finché ce ne sono.
func next_packs() -> Array[Pack]:
	return deposit.slice(0, PackOpening.packs_at_once(sleight_level))


## Strappate le bustine di `next_packs` (§6.2): lasciano il Deposito e le loro carte vanno
## subito nel vassoio, così sono al sicuro anche se il banco non ha finito di mostrarle.
## Restituisce le bustine aperte; nessuna se non si può.
func open_packs() -> Array[Pack]:
	var opened := next_packs()
	for pack in opened:
		deposit.erase(pack)
		_guaranteed_secret(pack)
		tray.append_array(pack.cards)
		stats.found(pack.cards, market.value_factor)
		polaroids.offer_pack(pack)
		achievements.opened(pack)
	_shoot()
	return opened


## La Segreta garantita del primo giorno (§2.2), prima sera compresa: se tocca a `pack` e il suo
## slot raro non ha già una Segreta o di più, ce ne mette una a caso del suo set, con le sue varianti.
func _guaranteed_secret(pack: Pack) -> void:
	var first := first_day_here()
	if first == null or not first.wants_secret(deposit.is_empty()):
		return
	var slot := Pack.COMMONS + 1
	var secret := CardSetData.Rarity.SECRET
	if pack.cards[slot].rarity() < secret and pack.card_set.rarity_count(secret) > 0:
		var card := Card.new(pack.card_set, pack.card_set.first_index(secret) \
				+ rng.randi_range(0, pack.card_set.rarity_count(secret) - 1))
		card.holo = rng.randf() < Pack.HOLO_CHANCE
		card.full_art = rng.randf() < Pack.FULL_ART_CHANCE
		card.paid = pack.paid
		pack.cards[slot] = card
	first.secret_pending = false


## E sul vassoio, di giorno e di sera (§7.4): tutte le carte del vassoio passano nel mazzetto in mano.
## False, senza cambiare niente, se il vassoio è vuoto.
func take_tray() -> bool:
	if tray.is_empty():
		return false
	bundle.append_array(tray)
	tray.clear()
	return true


## F sul vassoio (§7.4): il mazzetto in mano si posa sopra le carte che ci sono già. False a mani vuote.
func put_back_bundle() -> bool:
	if bundle.is_empty():
		return false
	tray.append_array(bundle)
	bundle.clear()
	return true


## Mette nell'Album la carta `card` del mazzetto (§7.4), se porta qualcosa che manca: lascia
## il mazzetto e non si toglie più. Se completa il suo set, il set finisce nel prossimo
## resoconto. Anche un'errata di una carta che hai già entra, se te ne accorgi e la scegli.
func put_in_album(card: Card) -> AlbumResult:
	var was_complete := album.is_complete(card.card_set)
	if not bundle.has(card) or not album.add(card):
		return AlbumResult.REFUSED
	bundle.erase(card)
	achievements.filed(card)
	if not was_complete and album.is_complete(card.card_set):
		sets_completed_since_report.append(card.card_set.id)
		achievements.check(self)
		polaroids.offer(Polaroid.with_cards(Polaroid.Moment.SET, [card]))
		_shoot()
		return AlbumResult.SET_COMPLETED
	return AlbumResult.ADDED


## Il mazzetto in ordine di valore, con la carta in cima, in pari con le carte che hai in mano.
func bundle_in_order() -> BundleOrder:
	_bundle_order.sync(bundle, market)
	return _bundle_order


## Se si possono riempire a mano gli espositori del tuo negozio (§5.4): di giorno e di sera, col
## bancone aperto.
func can_fill_displays() -> bool:
	return your_shop.is_open()


## Mette negli espositori la carta `card` del mazzetto (§5.4). False, senza cambiare niente, se
## non è nel mazzetto, il bancone non c'è o gli espositori sono pieni.
func show_card(card: Card) -> bool:
	if not can_fill_displays() or not bundle.has(card) or not your_shop.show_card(card):
		return false
	bundle.erase(card)
	return true


## Se E su un espositore può esporre la carta in cima al mazzetto (§5.4): serve anche un posto.
func can_show_top_card() -> bool:
	return can_fill_displays() and not bundle.is_empty() and your_shop.card_room() > 0


## Mette negli espositori la carta in cima al mazzetto; in cima resta quella dopo. False, senza
## cambiare niente, se non si può.
func show_top_card() -> bool:
	return can_show_top_card() and show_card(bundle_in_order().top())


## Riprende in mano la carta `card` esposta (§5.4): esce dagli espositori e va in cima al
## mazzetto. False, senza cambiare niente, se non è più lì: un cliente può averla già comprata.
func take_from_display(card: Card) -> bool:
	if not can_fill_displays() or not your_shop.take_card(card):
		return false
	# In pari prima di prenderla: così l'ordine vede che il mazzetto è cresciuto.
	bundle_in_order()
	bundle.append(card)
	return true


## "Riempi con le più care" (§5.4): le carte più care del mazzetto vanno negli espositori finché
## c'è posto. Restituisce quante ne sono andate; 0 se non si può.
func fill_displays_with_priciest() -> int:
	if not can_fill_displays():
		return 0
	return your_shop.fill_with_priciest(bundle, market)


## Mette nello Scaffale sigillati (§5.4, livello 3) la prima bustina del Deposito. False, senza
## cambiare niente, se non si può.
func show_deposit_pack() -> bool:
	if not can_fill_displays() or deposit.is_empty() or not your_shop.show_pack(deposit[0]):
		return false
	deposit.pop_front()
	return true


## Mette nello Scaffale sigillati il primo box del Deposito. False se non si può.
func show_deposit_box() -> bool:
	if not can_fill_displays() or deposit_boxes.is_empty() \
			or not your_shop.show_box(deposit_boxes[0]):
		return false
	deposit_boxes.pop_front()
	return true


## Il veicolo numero `index` della flotta; -1 (o un numero che non c'è) è quello che si sta
## caricando.
func vehicle_at(index := -1) -> Vehicle:
	return fleet.vehicles[index] if index >= 0 and index < fleet.vehicles.size() else vehicle


## Se adesso si può caricare a mano il veicolo `index` (-1: quello che si sta caricando): di
## giorno e di sera (§2), se è in garage e ha posto libero (§5.2).
func can_load_vehicle(index := -1) -> bool:
	var target := vehicle_at(index)
	return not target.is_away() and target.free_slots() > 0


## Carica sul veicolo `index` le carte del mazzetto (§7.4), quante ne entrano: le altre
## restano in mano. Restituisce quante ne sono salite.
func load_bundle(index := -1) -> int:
	if not can_load_vehicle(index):
		return 0
	var target := vehicle_at(index)
	var count := mini(bundle.size(), target.free_slots())
	target.cards.append_array(bundle.slice(0, count))
	bundle = bundle.slice(count)
	return count


## Carica sul veicolo `index` la prima bustina del Deposito, da vendere sigillata (§5.1).
## False, senza cambiare niente, se non si può o il Deposito è vuoto.
func load_deposit_pack(index := -1) -> bool:
	if not can_load_vehicle(index) or deposit.is_empty():
		return false
	vehicle_at(index).packs.append(deposit.pop_front())
	return true


## Se sul veicolo `index` si può caricare un box del Deposito: servono `Vehicle.BOX_SLOTS` posti.
func can_load_box(index := -1) -> bool:
	return can_load_vehicle(index) and not deposit_boxes.is_empty() \
			and vehicle_at(index).free_slots() >= Vehicle.BOX_SLOTS


## Carica sul veicolo `index` il primo box del Deposito, da vendere sigillato (§5.2). False,
## senza cambiare niente, se non si può.
func load_deposit_box(index := -1) -> bool:
	if not can_load_box(index):
		return false
	vehicle_at(index).boxes.append(deposit_boxes.pop_front())
	return true


## Se si può riprendere quello che c'è sul veicolo `index`: se è qui e non è vuoto (§5.2).
func can_unload_vehicle(index := -1) -> bool:
	return can_depart(index)


## Riprende tutto quello che c'è sul veicolo `index`, caricato per sbaglio: le carte tornano nel
## mazzetto, bustine e box in cima al Deposito. Restituisce quanti pezzi erano; 0 se non si può.
func unload_vehicle(index := -1) -> int:
	if not can_unload_vehicle(index):
		return 0
	var target := vehicle_at(index)
	var count := target.cards.size() + target.packs.size() + target.boxes.size()
	bundle.append_array(target.cards)
	deposit = target.packs + deposit
	deposit_boxes = target.boxes + deposit_boxes
	target.cards.clear()
	target.packs.clear()
	target.boxes.clear()
	return count


## Se si può far partire a mano il veicolo `index` ("Parti adesso", anche con la Centralina,
## §5.3): di giorno e di sera, se è in garage e con qualcosa a bordo (§5.2).
func can_depart(index := -1) -> bool:
	var target := vehicle_at(index)
	return not target.is_away() and not target.is_empty()


## "Parti a vendere" confermato (§5.2): il veicolo `index` vende tutto, l'incasso arriva subito
## e finirà nel prossimo resoconto. Restituisce l'incasso in centesimi; 0 se non si può.
func depart_vehicle(index := -1) -> int:
	if not can_depart(index):
		return 0
	var earned := fleet.depart(fleet.vehicles.find(vehicle_at(index)), market, wholesale_bonus())
	_sell_wholesale(earned)
	return earned


## Quanti punti percentuali in più paga il grossista coi Contatti all'ingrosso (§9.2).
func wholesale_bonus() -> int:
	return upgrade_level(Upgrades.WHOLESALE_CONTACTS_ID) * Balance.shared().wholesale_bonus


## Se nel retrobottega c'è una Centralina di spedizione: i veicoli partono da soli (§5.3).
func has_shipping_hub() -> bool:
	return layout.pieces.any(func(p: BackroomLayout.Piece) -> bool:
		return p.id == BackroomSim.SHIPPING_HUB_ID)


## Le partenze automatiche della Centralina da far vedere (§5.3): `[[veicolo, incasso]…]`, poi
## si svuotano.
func take_departures() -> Array[Array]:
	return fleet.take_departures()


## Veicolo successivo e Secondo veicolo comprati (§9.2): i veicoli prendono il tier e quanti sono.
## La qualità delle copie del Duplicatore (§6.8) passa al mercato, che le prezza.
func _apply_fleet_upgrades() -> void:
	fleet.set_tier(upgrade_level(Upgrades.VEHICLE_ID))
	fleet.set_count(1 + upgrade_level(Upgrades.SECOND_VEHICLE_ID))
	market.copy_quality = duplicator().quality
	your_shop.level = upgrade_level(Upgrades.YOUR_SHOP_ID)


## Come lavorano i Duplicatori di carte coi potenziamenti comprati (§6.8, §9.6); la fortuna
## viene dal generatore della partita.
func duplicator() -> Duplicator:
	return Duplicator.of_levels(upgrade_level(Upgrades.DUPLICATOR_CHANCE_ID),
			upgrade_level(Upgrades.DUPLICATOR_QUALITY_ID),
			upgrade_level(Upgrades.DUPLICATOR_SPEED_ID), upgrade_level(Upgrades.HOLO_INK_ID) > 0,
			rng)


## Se hai il macchinario `id`, da montare o già nel retrobottega.
func owns_machine(id: String) -> bool:
	return part_count(id) > 0 or layout.pieces.any(func(p: BackroomLayout.Piece) -> bool:
		return p.id == id)


## Se hai ciò che `data` potenzia (`UpgradeData.requires`): un potenziamento comprato o un
## macchinario; se ne nomina più d'uno ne basta uno. Vero se non serve niente.
func owns_required(data: UpgradeData) -> bool:
	var needed := data.requirements()
	return needed.is_empty() or Array(needed).any(func(id: String) -> bool:
		return owns_machine(id) if Machines.find(id) != null else upgrade_level(id) > 0)


## Quanti livelli hai comprato del potenziamento `id`; 0 per un consumabile. Di "Nuovo negozio"
## sono i negozi aperti oltre a quelli di partenza (§9.4).
func upgrade_level(id: String) -> int:
	if id == Upgrades.NEW_SHOP_ID:
		return shops.size() - STARTING_SHOPS
	return upgrades.get(id, 0)


## Quanti consumabili `id` hai (Monetina, Travestimento).
func supply(id: String) -> int:
	return supplies.get(id, 0)


## Quanto costa il prossimo livello del potenziamento `id`, in centesimi; 0 se non ce n'è un altro.
## Un consumabile costa sempre uguale.
func upgrade_price(id: String) -> int:
	var data := Upgrades.find(id)
	if data == null:
		return 0
	if data.consumable:
		return pricier(data.price(0))
	if id == Upgrades.SHOP_LEVEL_ID:
		return cheapest_shop_level_up()
	if upgrade_level(id) >= data.max_level():
		return 0
	return pricier(data.price(upgrade_level(id)))


## Se il prossimo livello del potenziamento `id` si può comprare col retrobottega che hai
## (§9.0): esiste, il suo gruppo è sbloccato e hai ciò che potenzia (un potenziamento o un
## macchinario, come il Duplicatore). Soldi e ora non contano.
func upgrade_open(id: String) -> bool:
	var data := Upgrades.find(id)
	if data == null:
		return false
	if not owns_required(data):
		return false
	if data.consumable:
		return data.first_backroom() <= backroom_level
	if id == Upgrades.SHOP_LEVEL_ID:
		return range(shops.size()).any(shop_level_up_open)
	var level := upgrade_level(id)
	return level < data.max_level() and data.unlock_level(level) <= backroom_level


## Se adesso si può comprare il prossimo livello di `id`: di sera, ovunque (§9.0), sbloccato e
## con i soldi. "Potenzia un negozio" non si compra da qui: si sceglie il negozio
## (`level_up_shop`).
func can_buy_upgrade(id: String) -> bool:
	return is_evening() and id != Upgrades.SHOP_LEVEL_ID and upgrade_open(id) \
			and money >= upgrade_price(id)


## Compra il prossimo livello del potenziamento `id`: scala i soldi e il livello sale di uno.
## False, senza cambiare niente, se non si può.
func buy_upgrade(id: String) -> bool:
	if not can_buy_upgrade(id):
		return false
	money -= upgrade_price(id)
	if Upgrades.find(id).consumable:
		supplies[id] = supply(id) + 1
		return true
	if id == Upgrades.NEW_SHOP_ID:
		# Il negozio nuovo apre domattina con gli altri: stasera è già sulla strada, pieno.
		add_shop(STARTING_SHOP_DATA)
		return true
	var staffed := _staffed_desks()
	upgrades[id] = upgrade_level(id) + 1
	_give_missing_desks()
	if _staffed_desks() > staffed:
		polaroids.offer(Polaroid.new(Polaroid.Moment.UNPACKER))
		_shoot()
	if id == Upgrades.SLEIGHT_ID:
		sleight_level = upgrades[id]
	_apply_fleet_upgrades()
	pocket_slots = Perks.pocket_slots(self)
	return true


## Lancia una Monetina (§9.1): se ne hai una la consuma. Dove cade e chi si gira lo decide la
## scena. False, senza cambiare niente, se non ne hai o non è giorno.
func throw_coin() -> bool:
	if supply(Upgrades.COIN_ID) <= 0 or phase == Phase.EVENING:
		return false
	supplies[Upgrades.COIN_ID] = supply(Upgrades.COIN_ID) - 1
	return true


## Se adesso puoi rientrare travestito nel negozio `shop` (§9.1): ne sei stato cacciato, hai un
## Travestimento, oggi non l'hai ancora usato e i negozi sono aperti.
func can_disguise(shop: int) -> bool:
	return is_banned(shop) and supply(Upgrades.DISGUISE_ID) > 0 and not disguise_used_today \
			and shops_open()


## Ti travesti davanti al negozio `shop`: il negozio riapre per te coi richiami azzerati e il
## Travestimento è consumato. False, senza cambiare niente, se non si può.
func use_disguise(shop: int) -> bool:
	if not can_disguise(shop):
		return false
	supplies[Upgrades.DISGUISE_ID] = supply(Upgrades.DISGUISE_ID) - 1
	disguise_used_today = true
	shop_at(shop).reset_strikes()
	return true


## Quanto costa la prossima espansione del retrobottega, in centesimi; 0 se è al massimo.
func expansion_price() -> int:
	return pricier(Upgrades.expansion_price(backroom_level))


## Se adesso si può espandere il retrobottega (§9.0): di sera e con i soldi; basta quello, non
## serve aver comprato il resto del gruppo.
func can_expand() -> bool:
	return is_evening() and expansion_price() > 0 and money >= expansion_price()


## Espande il retrobottega di un livello: si apre il gruppo dopo, con le sue novità da mostrare.
## La stanza cresce con lei (`Backroom`), i pezzi piazzati restano dove sono. False se non si può.
func expand_backroom() -> bool:
	if not can_expand():
		return false
	money -= expansion_price()
	backroom_level += 1
	news_level = backroom_level
	# L'Apprendista fedele arriva con la sua scrivania appena ci sta (§9.8).
	if backroom_level == APPRENTICE_BACKROOM and prestige.level(PrestigeBonuses.APPRENTICE_ID) > 0:
		upgrades[Upgrades.UNPACKER_ID] = upgrade_level(Upgrades.UNPACKER_ID) + 1
		_give_missing_desks()
	if backroom_level == Upgrades.MAX_BACKROOM:
		polaroids.offer(Polaroid.new(Polaroid.Moment.BACKROOM))
		_shoot()
	return true


## Ogni sbustatore arriva con la sua scrivania (§6.5): quelle che mancano finiscono nei Pezzi da
## montare. Chi ne ha già una in più, dai salvataggi di quando si compravano a parte, usa quella.
func _give_missing_desks() -> void:
	var desks := part_count(BackroomSim.DESK_ID) + layout.pieces.filter(
			func(p: BackroomLayout.Piece) -> bool: return p.id == BackroomSim.DESK_ID).size()
	var missing := upgrade_level(Upgrades.UNPACKER_ID) - desks
	if missing > 0:
		parts[BackroomSim.DESK_ID] = part_count(BackroomSim.DESK_ID) + missing


## Le novità dell'ultima espansione sono state viste (tablet chiuso di sera): da ora vanno al
## loro posto nella lista.
func see_news() -> void:
	news_level = 0


# --- la Ferramenta e il retrobottega da costruire (§6.1, §6.3) ----------------------------

## Quanti Pezzi da montare `id` hai, non ancora piazzati.
func part_count(id: String) -> int:
	return parts.get(id, 0)


## Se il macchinario `id` è sbloccato dal retrobottega che hai.
func machine_open(id: String) -> bool:
	var data := Machines.find(id)
	return data != null and data.backroom <= backroom_level


## Se adesso si compra e si vende alla Ferramenta: di sera, al suo bancone (`at_counter`) o
## ovunque col Catalogo online (§6.3).
func hardware_open(at_counter: bool) -> bool:
	return is_evening() and (at_counter or upgrade_level(Upgrades.ONLINE_CATALOG_ID) > 0)


## Quanto costa in questa città un macchinario `id`, e quanto rende rivenderlo: la metà (§6.3).
func machine_price(id: String) -> int:
	return pricier(Machines.find(id).price)


func machine_resale(id: String) -> int:
	@warning_ignore("integer_division")
	return machine_price(id) / 2


## Se adesso si possono comprare `count` macchinari `id`: la Ferramenta è aperta per te e lo
## vende, il macchinario è sbloccato e bastano i soldi.
func can_buy_machine(id: String, count: int, at_counter: bool) -> bool:
	return count > 0 and hardware_open(at_counter) and machine_open(id) \
			and Machines.find(id).for_sale() \
			and money >= machine_price(id) * count


## Compra `count` macchinari `id` (§6.3): i soldi scendono e i pezzi finiscono subito nei Pezzi
## da montare. False, senza cambiare niente, se non si può.
func buy_machine(id: String, count: int, at_counter: bool) -> bool:
	if not can_buy_machine(id, count, at_counter):
		return false
	money -= machine_price(id) * count
	parts[id] = part_count(id) + count
	return true


## Se adesso si può rivendere un macchinario `id` dei Pezzi da montare alla Ferramenta.
func can_sell_machine(id: String, at_counter: bool) -> bool:
	return part_count(id) > 0 and Machines.find(id).for_sale() and hardware_open(at_counter)


## Rivende alla Ferramenta un macchinario `id` dei Pezzi da montare, alla metà del prezzo (§6.3).
## False, senza cambiare niente, se non si può.
func sell_machine(id: String, at_counter: bool) -> bool:
	if not can_sell_machine(id, at_counter):
		return false
	parts[id] = part_count(id) - 1
	if parts[id] == 0:
		parts.erase(id)
	# Le regole ricordate sono una per smistatore da montare: va via la più vecchia.
	if id == BackroomSim.PROGRAMMABLE_SORTER_ID and sorter_memory.size() > part_count(id):
		sorter_memory.pop_front()
	money += machine_resale(id)
	return true


## Se adesso si costruisce nel retrobottega: di sera e dalla Stanza in su (§6.1).
func can_build() -> bool:
	return is_evening() and backroom_level >= Machines.FIRST_BACKROOM


## Se adesso si può piazzare un pezzo `id` con la cella in alto a sinistra in `origin`, girato di
## `turns`, col giocatore in piedi su `standing`: ne hai uno da montare e ci sta.
func can_place(id: String, origin: Vector2i, turns: int,
		standing := BackroomLayout.NOWHERE) -> bool:
	return can_build() and part_count(id) > 0 \
			and layout.fits(Machines.find(id), origin, turns, backroom_level, standing)


## Piazza un pezzo `id` dai Pezzi da montare (§6.1). Restituisce il pezzo piazzato; null, senza
## cambiare niente, se non si può.
func place_part(id: String, origin: Vector2i, turns: int,
		standing := BackroomLayout.NOWHERE) -> BackroomLayout.Piece:
	if not can_place(id, origin, turns, standing):
		return null
	parts[id] = part_count(id) - 1
	if parts[id] == 0:
		parts.erase(id)
	var staffed := _staffed_desks()
	var piece := layout.add(id, origin, turns)
	_photograph_placed(piece, _staffed_desks() > staffed)
	# Uno smistatore rimontato ricorda le regole (§6.4).
	if piece.rules != null and not sorter_memory.is_empty():
		piece.rules = sorter_memory.pop_back()
	return piece


## Il pezzo `piece` è appena stato piazzato: è il primo macchinario acceso, se non è un nastro. Una
## scrivania si accende solo quando qualcuno ci si siede (`manned`), e allora è il primo Sbustatore.
func _photograph_placed(piece: BackroomLayout.Piece, manned: bool) -> void:
	if manned:
		polaroids.offer(Polaroid.new(Polaroid.Moment.UNPACKER))
	if manned or (piece.id != BackroomSim.DESK_ID and not piece.data().belt):
		polaroids.offer(Polaroid.of_machine(piece.id))
	_shoot()


## Quante scrivanie hanno uno sbustatore seduto.
func _staffed_desks() -> int:
	return BackroomSim.staffed_desks(layout, upgrade_level(Upgrades.UNPACKER_ID)).size()


## Gira di 90° il pezzo piazzato sulla cella `cell` (§6.1). False, senza cambiare niente, se lì
## non c'è niente, se non si costruisce adesso o se girato non ci sta.
func rotate_part(cell: Vector2i, standing := BackroomLayout.NOWHERE) -> bool:
	var piece := layout.piece_at(cell)
	return piece != null and can_build() and layout.rotate(piece, backroom_level, standing)


## Il nastro sulla cella `cell` cambia verso (stendendo i nastri si gira quello prima, così la
## curva segue). False, senza cambiare niente, se lì non c'è un nastro o il verso non c'è.
func turn_belt(cell: Vector2i, turns: int) -> bool:
	var piece := layout.piece_at(cell)
	if piece == null or not piece.data().belt or not can_build() or turns < 0 or turns > 3:
		return false
	layout.turn(piece, turns)
	return true


## Smonta il pezzo sulla cella `cell` e lo rimette nei Pezzi da montare (§6.1). La merce che
## aveva dentro non si perde: le bustine tornano nel Deposito, le carte nel vassoio del banco.
## Restituisce il suo id; vuoto, senza cambiare niente, se lì non c'è niente o non si costruisce
## adesso.
func dismantle(cell: Vector2i) -> String:
	var piece := layout.piece_at(cell)
	if piece == null or not can_build():
		return ""
	_take_apart(piece)
	return piece.id


## Il pezzo `piece` torna nei Pezzi da montare e la sua merce nel Deposito e nel vassoio.
func _take_apart(piece: BackroomLayout.Piece) -> void:
	layout.remove(piece)
	parts[piece.id] = part_count(piece.id) + 1
	if piece.rules != null:
		sorter_memory.append(piece.rules)
	for goods in piece.basket + piece.goods:
		if goods.is_pack():
			deposit.append(goods.pack)
		else:
			tray.append(goods.card)
	piece.goods.clear()
	piece.basket.clear()


## Che cosa sta facendo la scrivania sbustatore `piece` (§6.1): senza sbustatore, dorme senza
## bustine, lavora, o si guarda intorno perché l'uscita è bloccata.
func desk_state(piece: BackroomLayout.Piece) -> BackroomSim.DeskState:
	var staffed := BackroomSim.staffed_desks(layout, upgrade_level(Upgrades.UNPACKER_ID))
	return BackroomSim.desk_state(piece, piece in staffed)


## E sulla cassetta carte o sulla scrivania della cella `cell`: le carte della cassetta, o del
## cestino, passano nel mazzetto in mano (§7.4), e chi la riempiva riparte. Restituisce quante; 0
## se lì non ce ne sono.
func take_card_box(cell: Vector2i) -> int:
	var piece := layout.piece_at(cell)
	if piece == null:
		return 0
	var cards := piece.collected()
	var count := cards.size()
	for goods in cards:
		bundle.append(goods.card)
	cards.clear()
	return count


## Le notizie dei Raccoglitori da annunciare (§7.4): `{"cards": [Card…], "sets": [id…]}`, poi
## si svuotano.
func take_collector_news() -> Dictionary:
	var out := {"cards": collector_filed.duplicate(), "sets": collector_completed.duplicate()}
	collector_filed.clear()
	collector_completed.clear()
	return out


## E sullo smistatore per rarità della cella `cell` (§6.4): la soglia passa alla rarità dopo,
## da Non comune a Leggendaria e di nuovo da capo. Vale subito, anche per la carta che ha dentro.
## Restituisce la nuova soglia; -1 se lì non c'è uno smistatore per rarità.
func cycle_sorter_threshold(cell: Vector2i) -> int:
	var piece := layout.piece_at(cell)
	if piece == null or piece.id != BackroomSim.RARITY_SORTER_ID:
		return -1
	var next := piece.threshold + 1
	if next > CardSetData.Rarity.LEGENDARY:
		next = CardSetData.Rarity.UNCOMMON
	piece.threshold = next as CardSetData.Rarity
	return piece.threshold


## Lo Smistatore programmabile sulla cella `cell` (§6.4), di cui E apre le regole; null se lì
## non c'è. Le regole si cambiano direttamente su `piece.rules` e valgono subito.
func programmable_sorter(cell: Vector2i) -> BackroomLayout.Piece:
	var piece := layout.piece_at(cell)
	return piece if piece != null and piece.id == BackroomSim.PROGRAMMABLE_SORTER_ID else null


## Apre un negozio con la scorta piena e ne restituisce l'indice in `shops`. Occupa il lotto
## libero più vicino a te (§3.1): i lotti si riempiono nell'ordine dei negozi.
func add_shop(data: ShopData) -> int:
	var shop := RunShop.new(data, RunShop.name_for(shops.size()), rng.randi())
	if city > 1:
		shop.card_set = sets_of_level(data.level)[0]
	shops.append(shop)
	return shops.size() - 1


## Se `shop` è un negozio: uno della strada o, la domenica, la Fiera.
func has_shop(shop: int) -> bool:
	return (shop >= 0 and shop < shops.size()) or (shop == FAIR and fair != null)


## Il negozio numero `shop`, la Fiera compresa. Chi chiama ha già controllato `has_shop`.
func shop_at(shop: int) -> RunShop:
	return fair if shop == FAIR else shops[shop]


## I numeri di tutti i negozi di oggi, la Fiera per ultima.
func shop_ids() -> Array[int]:
	var out: Array[int] = []
	out.assign(range(shops.size()))
	if fair != null:
		out.append(FAIR)
	return out


# --- le traverse e la Fiera (§3.1, §7.1) --------------------------------------------------

## Le traverse si aprono da sole la mattina dopo l'espansione che le sblocca.
func _open_cross_streets() -> void:
	for street in CROSS_STREET_BACKROOMS.size():
		if cross_street_days[street] == 0 and backroom_level >= CROSS_STREET_BACKROOMS[street]:
			cross_street_days[street] = day


func is_cross_street_open(street: CrossStreets) -> bool:
	return cross_street_days[street] > 0


## Passi per la prima volta nella traversa `street` e il nastro si spezza. False, senza cambiare
## niente, se è chiusa o il nastro non c'è più.
func cut_ribbon(street: CrossStreets) -> bool:
	if not is_cross_street_open(street) or ribbons_cut[street]:
		return false
	ribbons_cut[street] = true
	achievements.visited(street, cross_street_days[street] == day)
	return true


## Se hai comprato la Fiera (§9.4): da allora il tendone c'è ogni domenica.
func has_fair() -> bool:
	return upgrade_level(Upgrades.FAIR_ID) > 0


## Il set della Fiera nella settimana di oggi (§7.1): i suoi due si alternano, uno a settimana.
func fair_set() -> CardSetData:
	var sets := sets_of_level(CardSetData.FAIR_LEVEL)
	@warning_ignore("integer_division")
	return sets[(day - 1) / DAYS_PER_WEEK % sets.size()]


func _new_fair() -> RunShop:
	var out := RunShop.new(FAIR_DATA, RunShop.FAIR_NAME, rng.randi())
	out.card_set = fair_set()
	return out


## Fin dove si può potenziare un negozio adesso (§9.0, §9.4): mai oltre il livello del
## retrobottega, né oltre l'ultimo livello che c'è nei dati.
func max_shop_level() -> int:
	return mini(backroom_level, ShopData.top_level())


## Quanti negozi hanno raggiunto il livello `level` (o più): servono a contare chi arriva per
## primo (§7.1) e quanto costa il prossimo (§8.2).
func shops_at_level(level: int) -> int:
	return shops.filter(func(s: RunShop) -> bool: return s.level() >= level).size()


## I set del livello `level` già usciti (§7.1): il base sempre; dal livello 2 il primo quando un
## negozio ci arriva, il secondo quando ci arriva il secondo.
func released_sets(level: int) -> Array[CardSetData]:
	var sets := sets_of_level(level)
	if level <= 1:
		return sets
	return sets.slice(0, mini(sets.size(), shops_at_level(level)))


## Se il negozio `shop` può salire di livello col retrobottega che hai (§9.4). Soldi e ora non
## contano.
func shop_level_up_open(shop: int) -> bool:
	return shop >= 0 and shop < shops.size() and shops[shop].level() < max_shop_level()


## Quanto costa portare il negozio `shop` al livello dopo, in centesimi: dipende da quanti
## negozi ci sono già arrivati (§8.2, §8.3). 0 se non può salire.
func shop_level_up_price(shop: int) -> int:
	if not shop_level_up_open(shop):
		return 0
	var next := shop_at(shop).level() + 1
	return pricier(ShopData.for_level(next).upgrade_price(shops_at_level(next)))


## Il prezzo più basso tra i negozi che possono salire: la riga "Potenzia un negozio" del tablet
## dice "da …" (§9.0). 0 se nessuno può.
func cheapest_shop_level_up() -> int:
	var best := 0
	for shop in shops.size():
		var price := shop_level_up_price(shop)
		if price > 0 and (best == 0 or price < best):
			best = price
	return best


## Se adesso si può potenziare il negozio `shop`: di sera, può salire e ci sono i soldi.
func can_level_up_shop(shop: int) -> bool:
	return is_evening() and shop_level_up_open(shop) and money >= shop_level_up_price(shop)


## Potenzia il negozio `shop` (§9.4): più grande, più scorta, più sorveglianza, e vende un set
## nuovo del suo livello. Il primo negozio che arriva a un livello porta il primo dei due set,
## il secondo l'altro, i successivi si alternano (§7.1). False, senza cambiare niente, se non si
## può.
func level_up_shop(shop: int) -> bool:
	if not can_level_up_shop(shop):
		return false
	money -= shop_level_up_price(shop)
	var next := shop_at(shop).level() + 1
	var sets := sets_of_level(next)
	# Il Megastore non ha set suoi: tiene quello che il negozio aveva al livello 5.
	var new_set: CardSetData = sets[shops_at_level(next) % sets.size()] if not sets.is_empty() \
			else shop_at(shop).card_set
	shop_at(shop).level_up(ShopData.for_level(next), new_set, _pick_old_set(next, new_set))
	return true


## Il set delle Vecchie edizioni per un negozio di livello `level` (§7.1): uno a caso tra quelli
## già usciti dei livelli più bassi. Null se a quel livello lo scaffale non c'è (e allora non
## tira il dado). Mai `sold`, quello che già vende come nuovo: il Megastore ne ha uno del 5.
func _pick_old_set(level: int, sold: CardSetData) -> CardSetData:
	var shop_data := ShopData.for_level(level)
	if shop_data == null or shop_data.old_edition_packs() == 0:
		return null
	var choices: Array[CardSetData] = []
	for lower in range(1, level):
		choices.append_array(released_sets(lower))
	choices.erase(sold)
	if choices.is_empty():
		return null
	return choices[rng.randi_range(0, choices.size() - 1)]


## Se non c'è più posto né in tasca né nel sacco dell'Aspiratore.
func pockets_full() -> bool:
	return room() <= 0


## Quante bustine ci stanno ancora, tra tasche e sacco dell'Aspiratore (§3.8 A).
func room() -> int:
	return pocket_slots + bag_slots() - pockets.size() - pocket_cards.size() \
			- bag_boxes.size() * BOX_BAG_SLOTS


## Quanti posti ha il sacco dell'Aspiratore; 0 senza.
func bag_slots() -> int:
	return Perks.bag_slots(self)


## Quanti posti del sacco sono occupati: i box, e le bustine che non stanno in tasca.
func bag_used() -> int:
	return bag_boxes.size() * BOX_BAG_SLOTS + maxi(0, pockets.size() + pocket_cards.size() - pocket_slots)


## Se la bustina al posto `spot` del negozio `shop` si può rubare adesso.
func can_steal(shop: int, spot: int) -> bool:
	return _hands_free_for(shop, spot)


## Furto riuscito (SPEC §3.5 B): la bustina lascia lo scaffale e va in tasca.
## Restituisce false, senza cambiare niente, se non si può.
func steal_pack(shop: int, spot: int) -> bool:
	if not can_steal(shop, spot):
		return false
	pockets.append(shop_at(shop).take(spot))
	stats.packs_stolen += 1
	_photograph_shop(Polaroid.Moment.STOLEN, shop)
	return true


## Se si può sfilare adesso la bustina, dalla tasca o dal tavolo, al giocatore `seat` del negozio `shop`
## (§3.7): serve quello che serve per rubare dallo scaffale.
func can_pick_pocket(shop: int, seat: int) -> bool:
	return hands_free() and _open_for_you(shop) and shop_at(shop).has_seat_pack(seat) and not pockets_full()


## Borseggio riuscito: la bustina del giocatore `seat` va in tasca a te. False, senza cambiare
## niente, se non si può.
func pick_pocket(shop: int, seat: int) -> bool:
	if not can_pick_pocket(shop, seat):
		return false
	pockets.append(shop_at(shop).take_seat_pack(seat))
	stats.packs_stolen += 1
	return true


## Se si può rubare adesso la carta rara dal tavolo `table` del negozio `shop` (§3.7).
func can_steal_table_card(shop: int, table: int) -> bool:
	return hands_free() and _open_for_you(shop) and shop_at(shop).has_table_card(table) and not pockets_full()


## La carta rara del tavolo `table` va in tasca. False, senza cambiare niente, se non si può.
func steal_table_card(shop: int, table: int) -> bool:
	if not can_steal_table_card(shop, table):
		return false
	pocket_cards.append(shop_at(shop).take_table_card(table))
	return true


# --- i passanti (§3.9) --------------------------------------------------------------------

## Se si può sfilare adesso a un passante quello che gli sporge dalla tasca: finché non è sera, con le
## mani libere e un posto in tasca. Per strada non sorveglia nessuno.
func can_rob_passerby() -> bool:
	return not is_evening() and hands_free() and not pockets_full()


## Quello che sporgeva dalla tasca di un passante va in tasca a te. False, senza cambiare niente,
## se non si può.
func rob_passerby(loot: StreetLoot) -> bool:
	if loot == null or not can_rob_passerby():
		return false
	if loot.card != null:
		pocket_cards.append(loot.card)
	else:
		pockets.append(loot.pack)
		stats.packs_stolen += 1
	return true


# --- l'Aspiratore (§3.8 A) ----------------------------------------------------------------

## Se nel negozio `shop` si può tenere acceso l'Aspiratore adesso: ce l'hai, il negozio è aperto per
## te e hai le mani libere, come per rubare. Il motore gira anche a sacco pieno.
func can_use_vacuum(shop: int) -> bool:
	return Perks.has_vacuum(self) and _open_for_you(shop) and hands_free()


## Aspira la bustina al posto `spot`: da subito è tua, anche se ti beccano mentre vola. False,
## senza cambiare niente, se non si può.
func vacuum_pack(shop: int, spot: int) -> bool:
	return Perks.has_vacuum(self) and steal_pack(shop, spot)


## Se dal negozio `shop` si possono aspirare box adesso: col Bocchettone largo, a vetrinette aperte
## e con abbastanza posto nel sacco (in tasca un box non entra).
func can_vacuum_boxes(shop: int) -> bool:
	return can_use_vacuum(shop) and Perks.vacuums_boxes(self) and shop_at(shop).cabinet_open \
			and mini(room(), bag_slots() - bag_used()) >= BOX_BAG_SLOTS


## Aspira nel sacco il box al posto `spot`. False, senza cambiare niente, se non si può.
func vacuum_box(shop: int, spot: int) -> bool:
	if not can_vacuum_boxes(shop) or not shop_at(shop).has_box(spot):
		return false
	bag_boxes.append(shop_at(shop).take_box(spot))
	return true


# --- la Granata risucchiatutto (§3.8 B) ---------------------------------------------------

## Quante granate puoi ancora lanciare oggi.
func grenades_left() -> int:
	return maxi(0, Perks.grenade_charges(self) - grenades_used_today)


## Se nel negozio `shop` si può lanciare una granata adesso: hai una carica, il negozio è aperto
## per te e oggi non l'hai ancora granatato.
func can_throw_grenade(shop: int) -> bool:
	return grenades_left() > 0 and _open_for_you(shop) and not shop_at(shop).grenaded


## Lancia una granata nel negozio `shop`: la carica è spesa. False, senza cambiare niente, se non
## si può. Il bottino arriva quando si apre il vortice (`open_vortex`).
func throw_grenade(shop: int) -> bool:
	if not can_throw_grenade(shop):
		return false
	grenades_used_today += 1
	shop_at(shop).grenaded = true
	return true


## Quanto prenderebbe adesso il vortice nel negozio `shop`. I box chiusi in vetrinetta contano solo
## col Risucchio potenziato.
func grenade_haul(shop: int) -> GrenadeHaul:
	var here := shop_at(shop)
	var free_boxes := here.cabinet_open or Perks.grenade_breaks_glass(self)
	return GrenadeHaul.of(here.stock(), here.box_stock() if free_boxes else 0,
			Perks.grenade_radius(self), here.data.size.x * here.data.size.y)


## Si apre il vortice nel negozio `shop`: bustine e box vanno dritti nel Deposito dallo Scivolo,
## senza passare dalle tasche. `pack_order` e `box_order` sono i posti dal più vicino al vortice:
## si prendono i primi. Restituisce quelli presi: `{"packs": [posto…], "boxes": [posto…]}`.
func open_vortex(shop: int, pack_order: Array[int], box_order: Array[int]) -> Dictionary:
	var here := shop_at(shop)
	var haul := grenade_haul(shop)
	var packs := pack_order.filter(here.has_pack).slice(0, haul.packs)
	var taken_boxes := box_order.filter(here.has_box).slice(0, haul.boxes)
	for spot: int in packs:
		deposit.append(here.take(spot))
	for spot: int in taken_boxes:
		deposit_boxes.append(here.take_box(spot))
	if not taken_boxes.is_empty() and not here.cabinet_open:
		# Il vetro è rotto: la chiave non serve più.
		here.cabinet_open = true
		if key_shop == shop:
			put_back_key()
	packs_home_today += packs.size()
	boxes_home_today += taken_boxes.size()
	stats.packs_stolen += packs.size() + taken_boxes.size() * Box.PACKS
	if first_day_here() != null:
		first_day_here().release_clock()
	_photograph_shop(Polaroid.Moment.GRENADE, shop)
	return {"packs": packs, "boxes": taken_boxes}


## Sei uscito dal negozio `shop` mentre la sirena suonava (§3.8 B): ce l'hai fatta. Non cambia
## niente, ma la prima volta è una Polaroid (§2.3).
func escape_siren(shop: int) -> void:
	_photograph_shop(Polaroid.Moment.SIREN, shop)
	achievements.unlock(Achievements.SEVEN_SECONDS)


## Un commesso del negozio ti ha visto rubare e hai mollato durante l'attimo di grazia (§4.1): è il
## traguardo "Per un pelo".
func slip_away() -> void:
	achievements.unlock(Achievements.CLOSE_CALL)


## Hai svuotato uno scaffale intero con l'Aspiratore senza spegnerlo: "Pulizie di primavera".
func sweep_shelf() -> void:
	achievements.unlock(Achievements.SPRING_CLEANING)


## Non sei uscito in tempo dopo una granata sentita: il negozio `shop` resta chiuso per te fino a
## domani, come dopo una cacciata ma senza richiami. Tasche e bottino della granata restano tuoi;
## quello che avevi in mano e non hai pagato torna al suo posto. False se era già chiuso per te.
func close_for_grenade(shop: int) -> bool:
	if not has_shop(shop) or shop_at(shop).banned:
		return false
	for carried in unpaid_boxes(shop):
		_return_box(carried)
	_ban(shop)
	achievements.unlock(Achievements.GRENADED)
	return true


# --- box, chiave e vetrinetta (§3.6) ------------------------------------------------------

## I box che si vedono: tutti, tranne quelli che stanno nel Borsone (§9.1). Si nascondono prima
## quelli non pagati, che sono quelli che scottano.
func boxes_in_hand() -> Array[CarriedBox]:
	var room := Perks.hidden_boxes(self)
	var out: Array[CarriedBox] = boxes.duplicate()
	for paid in [false, true]:
		for carried in boxes:
			if room > 0 and carried.box.paid == paid:
				out.erase(carried)
				room -= 1
	return out


## I box non pagati del negozio `shop` che hai in vista: se un commesso li vede è flagrante, e al
## bancone si pagano.
func unpaid_boxes(shop: int) -> Array[CarriedBox]:
	return boxes_in_hand().filter(func(c: CarriedBox) -> bool: return not c.box.paid and c.shop == shop)


## Le bustine del negozio `shop` che hai in mano o nel Carrello e non hai pagato: uscire davanti a un
## commesso con loro è flagrante (§3.5 A).
func unpaid_packs(shop: int) -> Array[HeldItem]:
	return held_items.filter(func(h: HeldItem) -> bool: return h.shop == shop)


## Quante cose hai in mano o nel Carrello: bustine, box in vista e chiave.
func hands_used() -> int:
	return held_items.size() + cart_paid.size() + boxes_in_hand().size() + int(key_shop >= 0)


## Se il negozio `shop` è aperto per te.
func _open_for_you(shop: int) -> bool:
	return has_shop(shop) and not shop_at(shop).banned and shops_open()


## Se quello che hai in mano non viene da un altro negozio: il Carrello è di un negozio solo.
func _same_shop(shop: int) -> bool:
	return (held_items.is_empty() or held_shop == shop) \
			and boxes_in_hand().all(func(c: CarriedBox) -> bool: return c.box.paid or c.shop == shop)


## Se nel negozio `shop` si può prendere adesso la chiave dal punto `spot`: è lì, le vetrinette
## sono ancora chiuse e hai una mano libera.
func can_take_key(shop: int, spot: int) -> bool:
	return _open_for_you(shop) and spot >= 0 and shop_at(shop).key_spot() == spot \
			and not shop_at(shop).cabinet_open and hands_used() < Perks.hands(self)


## Rubata la chiave della vetrinetta (§3.6): resta in mano. False se non si può.
func take_key(shop: int, spot: int) -> bool:
	if not can_take_key(shop, spot):
		return false
	key_shop = shop
	return true


## Rimette la chiave che hai in mano dove l'hai trovata. False se non ne hai.
func put_back_key() -> bool:
	if key_shop < 0:
		return false
	key_shop = -1
	return true


## Se con la chiave in mano si aprono adesso le vetrinette del negozio `shop`.
func can_unlock(shop: int) -> bool:
	return _open_for_you(shop) and key_shop == shop and not shop_at(shop).cabinet_open


## Apre le vetrinette con la chiave, che resta nella serratura: la mano è di nuovo libera.
func unlock_cabinet(shop: int) -> bool:
	if not can_unlock(shop):
		return false
	shop_at(shop).cabinet_open = true
	key_shop = -1
	return true


## Se le vetrinette del negozio `shop` si possono scassinare adesso col Grimaldello (§9.1): sono
## chiuse, c'è qualcosa dentro e hai una mano libera.
func can_pick_lock(shop: int) -> bool:
	return Perks.has_lockpick(self) and _open_for_you(shop) and not shop_at(shop).cabinet_open \
			and shop_at(shop).box_stock() > 0 and hands_used() < Perks.hands(self)


## Le vetrinette sono scassinate (il minigioco lo fa la scena): si aprono senza chiave.
func pick_lock(shop: int) -> bool:
	if not can_pick_lock(shop):
		return false
	shop_at(shop).cabinet_open = true
	return true


# --- le stanze segrete (§3.10) ------------------------------------------------------------

## I negozi con una stanza segreta: uno per ogni fascia di `SECRET_ROOM_BANDS`, a caso ma sempre gli
## stessi in questa città. Anche quelli che non hai ancora aperto.
func secret_shops() -> Array[int]:
	var out: Array[int] = []
	for band in SECRET_ROOM_BANDS:
		var size := band.y - band.x + 1
		out.append(band.x + posmod(hash([game_seed, city, "secret room", band.x]), size))
	return out


## Se il negozio `shop` ha una stanza segreta: compare dal livello 2 e resta anche potenziandolo.
func has_secret_room(shop: int) -> bool:
	return has_shop(shop) and shop_at(shop).level() >= SECRET_ROOM_FROM and secret_shops().has(shop)


## Il numero da cui viene dove sta il passaggio nel negozio `shop`.
func secret_seed(shop: int) -> int:
	return hash([game_seed, city, "secret shelf", shop])


## Se si può tirare adesso la leva del passaggio del negozio `shop`. Finché non l'hai trovata si
## comporta come le bustine accanto: a tasche piene non si tocca, o si tradirebbe.
func can_open_secret(shop: int) -> bool:
	return has_secret_room(shop) and _open_for_you(shop) and hands_free() and not shop_at(shop).secret_open \
			and (shop_at(shop).secret_found or not pockets_full())


## Tirata la leva: il passaggio si apre fino a domattina ed è trovato per sempre. False se non si può.
func open_secret(shop: int) -> bool:
	if not can_open_secret(shop):
		return false
	shop_at(shop).secret_found = true
	shop_at(shop).secret_open = true
	return true


## La Leggendaria unica della stanza segreta del negozio `shop` (§7.5), una per fascia; null se il negozio
## non ha una stanza o la teca è già vuota.
func unique_in_case(shop: int) -> Card:
	if not has_secret_room(shop) or shop_at(shop).unique_taken:
		return null
	return Card.new(CardSets.unique_set(), secret_shops().find(shop))


## Se si può rubare adesso la carta dalla teca del negozio `shop`: serve quello che serve per rubare dallo
## scaffale, e il passaggio aperto.
func can_steal_unique(shop: int) -> bool:
	return unique_in_case(shop) != null and shop_at(shop).secret_open and _open_for_you(shop) \
			and hands_free() and not pockets_full()


## La carta della teca va in tasca. False, senza cambiare niente, se non si può.
func steal_unique(shop: int) -> bool:
	if not can_steal_unique(shop):
		return false
	pocket_cards.append(unique_in_case(shop))
	shop_at(shop).unique_taken = true
	return true


## Le Leggendarie uniche ancora in tasca tornano nella loro teca (§7.5): solo quella del negozio `only`, o
## tutte. Senza, persa una volta non si troverebbe più fino al cambio città.
func _return_uniques(only := -1) -> void:
	var homes := secret_shops()
	for card in pocket_cards.duplicate():
		if card.is_unique() and (only < 0 or homes[card.index] == only):
			pocket_cards.erase(card)
			shop_at(homes[card.index]).unique_taken = false


# --- il casinò nascosto (§3.11) -----------------------------------------------------------

## Il negozio che ha nella stanza segreta il biglietto con la parola d'ordine: uno delle prime
## `PASSWORD_ROOMS` fasce, sempre lo stesso in questa città. Anche se non l'hai ancora aperto.
func password_shop() -> int:
	return secret_shops()[posmod(hash([game_seed, city, "casino password"]), PASSWORD_ROOMS)]


## Se si può leggere adesso il biglietto nella stanza segreta del negozio `shop`. Leggerlo non è un furto.
func can_read_password(shop: int) -> bool:
	return not casino_password and shop == password_shop() and has_secret_room(shop) and shop_at(shop).secret_open


## Letto il biglietto. False, senza cambiare niente, se non si può.
func read_password(shop: int) -> bool:
	if not can_read_password(shop):
		return false
	casino_password = true
	return true


## Il casinò apre solo di sera, da quando c'è la Via delle fumetterie.
func is_casino_open() -> bool:
	return is_evening() and is_cross_street_open(CrossStreets.COMICS)


func can_enter_casino() -> bool:
	return is_casino_open() and casino_password


## Se `card` si può puntare al casinò: è nel mazzetto, non è una copia del Duplicatore e il suo timbro non è
## già al massimo.
func can_wager(card: Card) -> bool:
	return can_enter_casino() and bundle.has(card) and not card.is_copy \
			and card.stamp < Balance.shared().stamp_cap


## Punta `card` alla roulette su `bet` (`Roulette`): la carta lascia il mazzetto e il numero è già deciso. Chi
## la chiama salva subito, prima di far vedere com'è andata; poi `settle_roulette`. False, senza cambiare
## niente, se non si può.
func play_roulette(card: Card, bet: String) -> bool:
	if roulette != null or not can_wager(card) or not Roulette.is_bet(bet):
		return false
	# In pari dopo averla tolta: così l'ordine vede che al ritorno il mazzetto è cresciuto.
	bundle.erase(card)
	bundle_in_order()
	roulette = RouletteSpin.new(card, bet, rng.randi_range(0, Roulette.NUMBERS - 1))
	return true


## La pallina si è fermata: se la puntata ha vinto la carta torna in cima al mazzetto col suo timbro dorato,
## altrimenti è persa. Restituisce la carta tornata; null se ha perso o la ruota era ferma.
func settle_roulette() -> Card:
	if roulette == null:
		return null
	var spin := roulette
	roulette = null
	if not spin.won():
		return null
	return _give_back(spin.card, Roulette.payout(spin.bet))


## Punta `card` al blackjack: la carta lascia il mazzetto e l'ordine del mazzo è già deciso. Poi si gioca su
## `blackjack`, salvando a ogni mossa, e si finisce con `settle_blackjack`. False se non si può.
func deal_blackjack(card: Card) -> bool:
	if blackjack != null or not can_wager(card):
		return false
	bundle.erase(card)
	bundle_in_order()
	blackjack = BlackjackHand.deal(card, rng)
	return true


## La mano è finita: la carta torna in cima al mazzetto, col timbro se hai vinto e com'era se è un pareggio, o è
## persa. Una mano lasciata a metà vale come "sto". Restituisce la carta tornata; null se ha perso o non c'era
## una mano.
func settle_blackjack() -> Card:
	if blackjack == null:
		return null
	var hand := blackjack
	blackjack = null
	hand.stand()
	var multiplier: float = BlackjackHand.PAYOUTS[hand.outcome()]
	return _give_back(hand.card, multiplier) if multiplier > 0.0 else null


func _give_back(card: Card, multiplier: float) -> Card:
	var back := card.with_stamp(card.stamp_after(multiplier))
	bundle.append(back)
	return back


## Se il box al posto `spot` del negozio `shop` si può prendere adesso: la vetrinetta è aperta e
## c'è posto in mano, nel Carrello o nel Borsone.
func can_take_box(shop: int, spot: int) -> bool:
	if not _open_for_you(shop) or not shop_at(shop).cabinet_open or not shop_at(shop).has_box(spot) \
			or key_shop >= 0:
		return false
	# Il Borsone vuoto prende il box anche a mani occupate.
	if boxes.size() < Perks.hidden_boxes(self):
		return true
	return hands_used() < Perks.hands(self) and _same_shop(shop)


## Prende il box dalla vetrinetta: finché non lo paghi, chi ti vede con lui in mano ti coglie in
## flagrante. False, senza cambiare niente, se non si può.
func take_box(shop: int, spot: int) -> bool:
	if not can_take_box(shop, spot):
		return false
	boxes.append(CarriedBox.new(shop_at(shop).take_box(spot), shop, spot))
	return true


## Rimette nella vetrinetta l'ultimo box non pagato del negozio `shop`: prima quelli in vista, poi
## quello nel Borsone. False se non ne hai.
func put_back_box(shop: int) -> bool:
	var mine := unpaid_boxes(shop)
	if mine.is_empty():
		mine = boxes.filter(func(c: CarriedBox) -> bool: return not c.box.paid and c.shop == shop)
	if mine.is_empty():
		return false
	_return_box(mine.back())
	return true


func _return_box(carried: CarriedBox) -> void:
	boxes.erase(carried)
	shop_at(carried.shop).put_back_box(carried.spot)


## Quanto costa un box al bancone del negozio `shop` adesso, in centesimi, già scontato.
func box_price_at(shop: int) -> int:
	return Perks.counter_price(self, Box.price_for(market.shop_price(shop_at(shop).data.pack_price)))


## Se si può chiedere un box al commesso (§3.6): ce n'è uno, bastano i soldi e hai una mano libera.
## La vetrinetta può restare chiusa: la apre lui.
func can_ask_box(shop: int) -> bool:
	return _open_for_you(shop) and shop_at(shop).box_stock() > 0 and hands_used() < Perks.hands(self) \
			and money >= box_price_at(shop)


## Compra un box chiedendolo al commesso: si paga subito e arriva in mano col segno "comprata".
## False, senza cambiare niente, se non si può.
func ask_box(shop: int) -> bool:
	if not can_ask_box(shop):
		return false
	var price := box_price_at(shop)
	money -= price
	spent_at_counter_today += price
	var spot := shop_at(shop).first_box()
	var box := shop_at(shop).take_box(spot)
	box.paid = true
	stats.packs_bought += Box.PACKS
	boxes.append(CarriedBox.new(box, shop, spot))
	achievements.check(self)
	return true


## Di quale negozio la Soffiata dice oggi dov'è la chiave (§9.3): uno a caso tra quelli coi box,
## lo stesso per tutta la giornata. -1 senza Soffiata, se nessuno ha box o se non serve più
## (vetrinette aperte, negozio chiuso per te).
func tipped_shop() -> int:
	if not Perks.has_tip_off(self) or not shops_open():
		return -1
	var choices := shop_ids().filter(func(i: int) -> bool: return shop_at(i).key_spot() >= 0)
	if choices.is_empty():
		return -1
	var shop: int = choices[posmod(hash([game_seed, day, "tip"]), choices.size())]
	return -1 if shop_at(shop).cabinet_open or shop_at(shop).banned else shop


## Se la bustina al posto `spot` del negozio `shop` si può afferrare per comprarla: c'è, il
## negozio è aperto per te e hai una mano libera (dieci col Carrello, tutte dello stesso
## negozio). Senza Carrello serve anche un posto in tasca, dove finirà pagata.
func can_grab(shop: int, spot: int) -> bool:
	if not has_shop(shop) or not shop_at(shop).has_pack(spot) or shop_at(shop).banned \
			or not shops_open():
		return false
	if hands_used() >= Perks.hands(self) or not _same_shop(shop):
		return false
	return Perks.hands(self) > 1 or not pockets_full()


## Afferra la bustina per portarla al bancone (SPEC §3.5 A): lascia lo scaffale e resta in mano.
## Restituisce false, senza cambiare niente, se non si può.
func grab_pack(shop: int, spot: int) -> bool:
	if not can_grab(shop, spot):
		return false
	var item := HeldItem.new()
	item.pack = shop_at(shop).take(spot)
	item.shop = shop
	item.spot = spot
	held_items.append(item)
	return true


## Rimette l'ultima bustina in mano al suo posto sullo scaffale. False a mani vuote.
func put_back_held() -> bool:
	if held_items.is_empty():
		return false
	var item: HeldItem = held_items.pop_back()
	shop_at(item.shop).put_back(item.spot)
	return true


## Quanto costa al bancone una bustina del negozio `shop` adesso, in centesimi: il prezzo pieno
## con lo sconto di Parlantina e Saldi del giovedì (§9.1, §9.3).
func pack_price_at(shop: int) -> int:
	return Perks.counter_price(self, market.shop_price(shop_at(shop).data.pack_price))


## Quanto costa al bancone la bustina al posto `spot` del negozio `shop`, già scontata: quella
## delle Vecchie edizioni ha il prezzo del suo set (§7.1).
func spot_price(shop: int, spot: int) -> int:
	return Perks.counter_price(self, market.shop_price(shop_at(shop).price_at(spot)))


## Se al bancone del negozio `shop` c'è qualcosa da pagare: bustine o box in mano.
func has_to_pay(shop: int) -> bool:
	return (held != null and held_shop == shop) or not unpaid_boxes(shop).is_empty()


## Quanto costano al bancone le bustine e i box in mano, in centesimi, già scontati; 0 a mani
## vuote.
func held_price() -> int:
	var total := 0
	for carried in boxes_in_hand():
		if not carried.box.paid:
			total += box_price_at(carried.shop)
	for item in held_items:
		total += spot_price(item.shop, item.spot)
	return total


## Se al bancone del negozio `shop` si può pagare adesso quello che hai in mano: ci sono i
## soldi, e un posto dove metterle (in tasca o, col Carrello, nel Carrello).
func can_pay(shop: int) -> bool:
	if not has_to_pay(shop) or money < held_price():
		return false
	return Perks.hands(self) > 1 or held_items.size() <= room()


## Paga al bancone (SPEC §3.5 A): scala i soldi e le bustine vanno in tasca col segno
## "comprata"; quelle che non ci stanno restano nel Carrello, i box restano in mano, pagati. Restituisce false, senza cambiare
## niente, se non si può: senza soldi non si paga.
func pay_held(shop: int) -> bool:
	if not can_pay(shop):
		return false
	var price := held_price()
	money -= price
	spent_at_counter_today += price
	stats.packs_bought += held_items.size() + unpaid_boxes(shop).size() * Box.PACKS
	for item in held_items:
		item.pack.paid = true
		if pockets_full():
			cart_paid.append(item.pack)
		else:
			pockets.append(item.pack)
	held_items.clear()
	for carried in unpaid_boxes(shop):
		carried.box.paid = true
	achievements.check(self)
	return true


## Le file di Tutto lo scaffale nel negozio `shop` (§3.5): una per set esposto (il set nuovo e,
## dal livello 2, le Vecchie edizioni), con quante bustine ci sono e quanto costa l'una adesso.
## Se il negozio vende box c'è anche la loro fila, l'ultima.
func whole_shelf_lines(shop: int) -> Array[WholeShelfLine]:
	var lines: Array[WholeShelfLine] = []
	var here := shop_at(shop)
	for old in [false, true]:
		if old and here.old_set == null:
			continue
		var line := WholeShelfLine.new()
		line.old = old
		line.card_set = here.old_set if old else here.card_set
		line.stock = here.stock_of(old)
		line.unit_price = Perks.counter_price(self, market.shop_price(line.card_set.pack_price() if old \
				else here.data.pack_price))
		lines.append(line)
	if here.data.boxes > 0:
		var line := WholeShelfLine.new()
		line.boxes = true
		line.card_set = here.card_set
		line.stock = here.box_stock()
		line.unit_price = box_price_at(shop)
		lines.append(line)
	return lines


## Se adesso al bancone del negozio `shop` si può usare Tutto lo scaffale: l'hai comprato, il
## negozio è aperto per te e hai le mani libere.
func can_whole_shelf(shop: int) -> bool:
	return upgrade_level(Upgrades.WHOLE_SHELF_ID) > 0 and has_shop(shop) \
			and not shop_at(shop).banned and shops_open() and held_items.is_empty() \
			and unpaid_boxes(shop).is_empty()


## Fin dove arriva il cursore della fila `line` di Tutto lo scaffale: quante bustine ci sono,
## e quante ne puoi pagare con `money_left` centesimi, i soldi che restano dopo le altre file.
## Niente debiti.
static func whole_shelf_max(line: WholeShelfLine, money_left: int) -> int:
	if line.unit_price <= 0:
		return line.stock
	@warning_ignore("integer_division")
	return mini(line.stock, money_left / line.unit_price)


## Il totale di Tutto lo scaffale per `counts` bustine, una cifra per fila, già scontato.
func whole_shelf_total(shop: int, counts: Array[int]) -> int:
	var total := 0
	var lines := whole_shelf_lines(shop)
	for i in mini(counts.size(), lines.size()):
		total += lines[i].unit_price * counts[i]
	return total


## Compra con Tutto lo scaffale `counts` bustine nel negozio `shop` (§3.5), una cifra per fila:
## si paga in un colpo solo, il commesso sceglie quali e la merce entra subito nel Deposito,
## col segno "comprata". Gli scaffali restano vuoti fino al mattino. False, senza cambiare
## niente, se non si può o non bastano i soldi o le bustine.
func buy_whole_shelf(shop: int, counts: Array[int]) -> bool:
	if not can_whole_shelf(shop):
		return false
	var lines := whole_shelf_lines(shop)
	var count := 0
	for i in counts.size():
		if i >= lines.size() or counts[i] < 0 or counts[i] > lines[i].stock:
			return false
		count += counts[i]
	var total := whole_shelf_total(shop, counts)
	if count == 0 or total > money:
		return false
	money -= total
	spent_at_counter_today += total
	for l in counts.size():
		if lines[l].boxes:
			for i in counts[l]:
				var box := shop_at(shop).take_box(shop_at(shop).first_box())
				box.paid = true
				stats.packs_bought += Box.PACKS
				deposit_boxes.append(box)
			continue
		var spots := shop_at(shop).filled_spots_of(lines[l].old)
		for i in counts[l]:
			var pick := rng.randi_range(i, spots.size() - 1)
			var spot := spots[pick]
			spots[pick] = spots[i]
			var pack := shop_at(shop).take(spot)
			pack.paid = true
			stats.packs_bought += 1
			deposit.append(pack)
	achievements.check(self)
	return true


## Colto in flagrante nel negozio `shop` (SPEC §4.2, §4.3): +1 richiamo del negozio.
## Le bustine in tasca restano tue; quella che stavi rubando non ha mai lasciato lo
## scaffale. Al terzo richiamo sei cacciato: il negozio resta chiuso per te fino a fine
## giornata, né rubare né comprare, e la bustina afferrata per comprarla torna sullo scaffale.
## I box non pagati che avevi in mano tornano nella vetrinetta, anche se te la cavi con lo
## Scontrino falso; quello nel Borsone resta tuo. Se ti hanno preso mentre uscivi (`leaving`,
## §3.5 A) tornano sullo scaffale anche le bustine non pagate.
## Restituisce false, senza dare richiami, se sono già tutti presi.
func catch_red_handed(shop: int, leaving := false) -> bool:
	last_catch_excused = false
	if not has_shop(shop):
		return false
	for carried in unpaid_boxes(shop):
		_return_box(carried)
	if leaving:
		_return_packs(shop)
	if shop_at(shop).strikes >= RunShop.MAX_STRIKES:
		return false
	# Lo Scontrino falso (§9.1): una volta su due te la cavi senza richiamo.
	if Perks.receipt_chance(self) > 0.0 and rng.randf() < Perks.receipt_chance(self):
		last_catch_excused = true
		return false
	shop_at(shop).add_strike()
	achievements.strikes_today += 1
	if shop_at(shop).strikes >= RunShop.MAX_STRIKES:
		ejections_today += 1
		stats.ejections += 1
		achievements.ejections += 1
		achievements.check(self)
		_ban(shop)
		_photograph_shop(Polaroid.Moment.EJECTED, shop)
	return true


## Il negozio `shop` chiude per te fino a domani: quello che hai in mano e non hai pagato torna al
## suo posto, e con lui la Leggendaria unica della sua teca, se l'hai ancora in tasca.
func _ban(shop: int) -> void:
	shop_at(shop).banned = true
	if first_day_here() != null:
		first_day_here().release_clock()
	ejected_today.append(shop)
	_return_packs(shop)
	_return_uniques(shop)
	if key_shop == shop:
		put_back_key()


## Le bustine non pagate del negozio `shop` tornano sullo scaffale.
func _return_packs(shop: int) -> void:
	while held != null and held_shop == shop:
		put_back_held()


## Se oggi sei stato cacciato dal negozio `shop`.
func is_banned(shop: int) -> bool:
	return has_shop(shop) and shop_at(shop).banned


# --- le Polaroid (§2.3) -------------------------------------------------------------------

## Se `photo` si può già vedere: quelle di oggi compaiono la sera, e quella dell'obiettivo finale
## la mattina dopo la festa. Prima il gioco non dice niente.
func can_see_polaroid(photo: Polaroid) -> bool:
	if photo.city != city or photo.day != day:
		return true
	return is_evening() and not (photo.moment == Polaroid.Moment.GOAL and finale_pending)


## Alla fine di un'azione: dei momenti successi insieme, clic sul più raro. Di sera la foto si
## sviluppa subito, di giorno la trovi già appesa.
func _shoot() -> void:
	polaroids.shoot(day, city, is_evening() and not finale_pending)


## Nel negozio `shop` è successo `moment`.
func _photograph_shop(moment: Polaroid.Moment, shop: int) -> void:
	polaroids.offer(Polaroid.in_shop(moment, shop, shop_at(shop).level()))
	_shoot()


## Ricorda dove sta il giocatore, per ritrovarlo lì ricaricando.
func remember_player(at: Vector3, yaw: float) -> void:
	has_player_spot = true
	player_position = at
	player_yaw = yaw


## Il Run come dati semplici, pronti per il JSON del salvataggio (§12.5). I numeri che non
## stanno in un double (seed e stato del generatore) vanno come testo.
func to_dict() -> Dictionary:
	return {
		"tick_count": tick_count,
		"city": city,
		"money": money,
		"pockets": pockets.map(func(p: Pack) -> Dictionary: return p.to_dict()),
		"pocket_cards": pocket_cards.map(func(c: Card) -> Dictionary: return c.to_dict()),
		"pocket_slots": pocket_slots,
		"bag_boxes": bag_boxes.map(func(b: Box) -> Dictionary: return b.to_dict()),
		"shops": shops.map(func(s: RunShop) -> Dictionary: return s.to_dict()),
		"fair": fair.to_dict() if fair != null else null,
		"cross_street_days": cross_street_days.duplicate(),
		"ribbons_cut": ribbons_cut.duplicate(),
		"casino_password": casino_password,
		"held_items": held_items.map(func(h: HeldItem) -> Dictionary: return h.to_dict()),
		"cart_paid": cart_paid.map(func(p: Pack) -> Dictionary: return p.to_dict()),
		"boxes": boxes.map(func(c: CarriedBox) -> Dictionary: return c.to_dict()),
		"key_shop": key_shop,
		"deposit_boxes": deposit_boxes.map(func(b: Box) -> Dictionary: return b.to_dict()),
		"boxes_home_today": boxes_home_today,
		"supplies": supplies.duplicate(),
		"disguise_used_today": disguise_used_today,
		"grenades_used_today": grenades_used_today,
		"ejections_today": ejections_today,
		"deposit": deposit.map(func(p: Pack) -> Dictionary: return p.to_dict()),
		"tray": tray.map(func(c: Card) -> Dictionary: return c.to_dict()),
		"bundle": bundle.map(func(c: Card) -> Dictionary: return c.to_dict()),
		"album": album.to_dict(),
		"sets_completed_since_report": sets_completed_since_report.duplicate(),
		"sleight_level": sleight_level,
		"backroom_level": backroom_level,
		"upgrades": upgrades.duplicate(),
		"parts": parts.duplicate(),
		"layout": layout.to_list(),
		"sorter_memory": sorter_memory.map(func(r: SorterRules) -> Dictionary: return r.to_dict()),
		"news_level": news_level,
		"fleet": fleet.to_dict(),
		"vehicle_income_since_report": vehicle_income_since_report,
		"your_shop": your_shop.to_dict(),
		"gang": gang.to_list(),
		"couriers": couriers.trips.duplicate(),
		"day": day,
		"phase": Phase.keys()[phase],
		"day_ticks": day_ticks,
		"ticks_left": ticks_left,
		"bell_rung": bell_rung,
		"packs_home_today": packs_home_today,
		"packs_lost_today": packs_lost_today,
		"spent_at_counter_today": spent_at_counter_today,
		"ejected_today": ejected_today.duplicate(),
		"best_packs_home": best_packs_home,
		"best_day_total": best_day_total,
		"report": report.to_dict() if report != null else null,
		"auction": auction.to_dict() if auction != null else null,
		"last_auction_day": last_auction_day,
		"roulette": roulette.to_dict() if roulette != null else null,
		"blackjack": blackjack.to_dict() if blackjack != null else null,
		"seed": str(game_seed),
		"rng_state": str(rng.state),
		"market": market.to_dict(),
		"player": {
			"position": [player_position.x, player_position.y, player_position.z],
			"yaw": player_yaw,
		} if has_player_spot else null,
		"first_day": first_day.to_dict() if first_day != null else null,
		"stats": stats.to_dict(),
		"deeds": deeds.map(func(d: Deed) -> Dictionary: return d.to_dict()),
		"finale_pending": finale_pending,
		"credits_seen": credits_seen,
		"prestige": prestige.to_dict(),
		"past_days": past_days,
		"past_stolen": past_stolen,
		"polaroids": polaroids.to_list(),
		"achievements": achievements.to_dict(),
	}


## Il Run di `to_dict`, riletto dal JSON. Null se i dati sono rovinati o mancano pezzi.
static func from_dict(source: Variant) -> Run:
	var data := SaveReader.new(source)
	var run := Run.new()
	run.tick_count = data.integer("tick_count")
	run.city = data.integer("city")
	run.money = data.integer("money")
	run.pocket_slots = data.integer("pocket_slots")
	run.ejections_today = data.integer("ejections_today")
	run.day = data.integer("day")
	run.day_ticks = data.integer("day_ticks")
	run.ticks_left = data.integer("ticks_left")
	run.bell_rung = data.boolean("bell_rung")
	run.packs_home_today = data.integer("packs_home_today")
	run.packs_lost_today = data.integer("packs_lost_today")
	run.spent_at_counter_today = data.integer("spent_at_counter_today")
	run.best_packs_home = data.integer("best_packs_home")
	run.best_day_total = data.integer("best_day_total")
	for item: Variant in data.list("ejected_today"):
		if item is float and item == floorf(item):
			run.ejected_today.append(int(item))
		elif item is int:
			run.ejected_today.append(item)
		else:
			data.fail()
	if data.optional("report") != null:
		run.report = DayReport.from_reader(data.child(data.optional("report")))
	# L'asta illegale è arrivata dopo: i salvataggi di prima non ne hanno mai avuta una.
	if data.optional("auction") != null:
		run.auction = IllegalAuction.from_reader(data.child(data.optional("auction")))
	if data.optional("last_auction_day") != null:
		run.last_auction_day = data.integer("last_auction_day")
	if data.optional("roulette") != null:
		run.roulette = RouletteSpin.from_reader(data.child(data.optional("roulette")))
	if data.optional("blackjack") != null:
		run.blackjack = BlackjackHand.from_reader(data.child(data.optional("blackjack")))
	run.game_seed = data.big_integer("seed")
	run.rng.seed = run.game_seed
	run.rng.state = data.big_integer("rng_state")
	run.phase = data.choice("phase", Phase)
	run.market = Market.from_reader(data.child(data.optional("market")), run.game_seed, run.day)
	# La Notorietà è arrivata col cambio città: i salvataggi di prima sono tutti nella prima.
	if data.optional("prestige") != null:
		run.prestige = Prestige.from_reader(data.child(data.optional("prestige")))
		run.past_days = data.integer("past_days")
		run.past_stolen = data.integer("past_stolen")
	run._apply_city()
	for item in data.list("pockets"):
		run.pockets.append(Pack.from_reader(data.child(item)))
	# Le carte rubate ai tavoli sono arrivate dopo: i salvataggi di prima non le hanno.
	for item: Variant in _optional_list(data, "pocket_cards"):
		run.pocket_cards.append(Card.from_reader(data.child(item)))
	# Il sacco è arrivato con l'Aspiratore: i salvataggi di prima non l'hanno.
	for item: Variant in _optional_list(data, "bag_boxes"):
		run.bag_boxes.append(Box.from_reader(data.child(item)))
	for item in data.list("deposit"):
		run.deposit.append(Pack.from_reader(data.child(item)))
	# Vassoio, mazzetto, Album e Mani da prestigiatore sono arrivati col banco da lavoro: i
	# salvataggi di prima non li hanno e partono vuoti.
	for item: Variant in _optional_list(data, "tray"):
		run.tray.append(Card.from_reader(data.child(item)))
	for item: Variant in _optional_list(data, "bundle"):
		run.bundle.append(Card.from_reader(data.child(item)))
	if data.optional("album") != null:
		run.album = Album.from_reader(data.child(data.optional("album")))
	# I set completati sono arrivati con l'Album vero: i salvataggi di prima non li hanno.
	for item: Variant in _optional_list(data, "sets_completed_since_report"):
		if item is String and CardSets.find(item) != null:
			run.sets_completed_since_report.append(item)
		else:
			data.fail()
	if data.optional("sleight_level") != null:
		run.sleight_level = data.integer("sleight_level")
	# Retrobottega e potenziamenti sono arrivati col tablet: i salvataggi di prima partono dalla
	# Stanzetta senza niente, e Mani da prestigiatore diventa il potenziamento comprato.
	if data.optional("backroom_level") != null:
		run.backroom_level = data.integer("backroom_level")
	if data.optional("news_level") != null:
		run.news_level = data.integer("news_level")
	var bought: Variant = data.optional("upgrades")
	if bought is Dictionary:
		for id: Variant in bought:
			var level: Variant = bought[id]
			var known := Upgrades.find(id) if id is String else null
			if known == null or known.consumable or not (level is float or level is int) \
					or level != floorf(level) or level < 0 or level > known.max_level():
				data.fail()
			elif level > 0:
				run.upgrades[id] = int(level)
	elif bought != null:
		data.fail()
	elif run.sleight_level > 0:
		run.upgrades[Upgrades.SLEIGHT_ID] = run.sleight_level
	if run.upgrades.has(Upgrades.SLEIGHT_ID):
		run.sleight_level = run.upgrades[Upgrades.SLEIGHT_ID]
	# Pezzi da montare e disposizione sono arrivati con la Ferramenta: i salvataggi di prima
	# hanno il retrobottega vuoto.
	var saved_parts: Variant = data.optional("parts")
	if saved_parts is Dictionary:
		for id: Variant in saved_parts:
			var count: Variant = saved_parts[id]
			if not (id is String and Machines.find(id) != null) \
					or not (count is float or count is int) or count != floorf(count) or count < 0:
				data.fail()
			elif count > 0:
				run.parts[id] = int(count)
	elif saved_parts != null:
		data.fail()
	run.layout = BackroomLayout.from_list(data, _optional_list(data, "layout"))
	# Lo Smistatore programmabile è arrivato dopo: i salvataggi di prima non ricordano regole.
	for item: Variant in _optional_list(data, "sorter_memory"):
		run.sorter_memory.append(SorterRules.from_reader(data.child(item)))
	# Il veicolo è arrivato dopo: i salvataggi di prima hanno il pickup vuoto in garage; quelli
	# di prima del gemello e della Centralina hanno un veicolo solo.
	var tier := run.upgrade_level(Upgrades.VEHICLE_ID)
	if data.optional("fleet") != null:
		run.fleet = Fleet.from_reader(data.child(data.optional("fleet")), tier)
	elif data.optional("vehicle") != null:
		run.fleet.vehicles = [Vehicle.from_reader(data.child(data.optional("vehicle")), tier)]
	if data.optional("fleet") != null or data.optional("vehicle") != null:
		run.vehicle_income_since_report = data.integer("vehicle_income_since_report")
	if run.fleet.vehicles.size() > 1 + run.upgrade_level(Upgrades.SECOND_VEHICLE_ID):
		data.fail()
	# Il tuo negozio è arrivato dopo: i salvataggi di prima hanno gli espositori vuoti.
	if data.optional("your_shop") != null:
		run.your_shop = YourShopSales.from_reader(data.child(data.optional("your_shop")),
				run.upgrade_level(Upgrades.YOUR_SHOP_ID))
	run._apply_fleet_upgrades()
	for item in data.list("shops"):
		var shop := RunShop.from_reader(data.child(item))
		# Il nome non si salva: è sempre quello della lista, dal posto in città (§9.4).
		shop.shop_name = RunShop.name_for(run.shops.size())
		run.shops.append(shop)
	run._read_cross_streets(data)
	# Il casinò è arrivato dopo: nei salvataggi di prima la parola d'ordine è da trovare.
	if data.optional("casino_password") != null:
		run.casino_password = data.boolean("casino_password")
	# La Banda è arrivata dopo: i salvataggi di prima non hanno colpi in corso.
	run.gang = Gang.from_list(data, _optional_list(data, "gang"), run.shops)
	# Corriere e droni sono arrivati dopo: nei salvataggi di prima sono tutti lì con te.
	if data.optional("couriers") != null:
		run.couriers = Couriers.from_list(data, data.list("couriers"), run)
	elif run.phase != Phase.EVENING:
		run.couriers.begin_day(run)
	# Più bustine in mano e il Carrello sono arrivati coi potenziamenti del giocatore: i
	# salvataggi di prima hanno al massimo una bustina in mano, con negozio e posto a parte.
	if data.optional("held_items") != null:
		for item: Variant in data.list("held_items"):
			run.held_items.append(HeldItem.from_reader(data.child(item)))
	elif data.optional("held") != null:
		var old := HeldItem.new()
		old.pack = Pack.from_reader(data.child(data.optional("held")))
		old.shop = data.integer("held_shop")
		old.spot = data.integer("held_spot")
		run.held_items.append(old)
	for item: Variant in _optional_list(data, "cart_paid"):
		run.cart_paid.append(Pack.from_reader(data.child(item)))
	# I box sono arrivati con le vetrinette: i salvataggi di prima non ne hanno.
	for item: Variant in _optional_list(data, "boxes"):
		run.boxes.append(CarriedBox.from_reader(data.child(item)))
	for item: Variant in _optional_list(data, "deposit_boxes"):
		run.deposit_boxes.append(Box.from_reader(data.child(item)))
	if data.optional("key_shop") != null:
		run.key_shop = data.integer("key_shop")
	if data.optional("boxes_home_today") != null:
		run.boxes_home_today = data.integer("boxes_home_today")
	var saved_supplies: Variant = data.optional("supplies")
	if saved_supplies is Dictionary:
		for id: Variant in saved_supplies:
			var count: Variant = saved_supplies[id]
			var known := Upgrades.find(id) if id is String else null
			if known == null or not known.consumable or not (count is float or count is int) \
					or count != floorf(count) or count < 0:
				data.fail()
			elif count > 0:
				run.supplies[id] = int(count)
	elif saved_supplies != null:
		data.fail()
	if data.optional("disguise_used_today") != null:
		run.disguise_used_today = data.boolean("disguise_used_today")
	# La Granata è arrivata dopo: i salvataggi di prima non ne hanno lanciate.
	if data.optional("grenades_used_today") != null:
		run.grenades_used_today = data.integer("grenades_used_today")
	run.pocket_slots = maxi(run.pocket_slots, Perks.pocket_slots(run))
	# Il primo giorno è arrivato col Foglietto: i salvataggi di prima non hanno né Foglietto
	# né aiuti.
	if data.optional("first_day") != null:
		run.first_day = FirstDay.from_reader(data.child(data.optional("first_day")))
	run._read_finale(data)
	# Le Polaroid sono arrivate dopo: nei salvataggi di prima la Bacheca è vuota.
	run.polaroids = Polaroids.from_list(data, _optional_list(data, "polaroids"))
	# Anche i traguardi: quelli che si leggono da com'è la partita sono già tuoi.
	if data.optional("achievements") != null:
		run.achievements = Achievements.from_reader(data.child(data.optional("achievements")))
	else:
		run.achievements = Achievements.from_old_save(run)
	if data.optional("player") != null:
		var player := data.child(data.optional("player"))
		run.remember_player(player.vector3("position"), player.number("yaw"))
	if run.sleight_level < 0 or run.sleight_level > PackOpening.MAX_SLEIGHT_LEVEL:
		return null
	if run.backroom_level < 1 or run.backroom_level > Upgrades.MAX_BACKROOM \
			or run.news_level < 0 or run.news_level > run.backroom_level:
		return null
	# Dal livello 4 la porta del garage è più larga e dal 5 la stanza cresce verso ovest: i pezzi
	# dei salvataggi di prima che stavano dove ora non si può tornano nei Pezzi da montare.
	for piece in run.layout.pieces.duplicate():
		if Backroom.was_buildable(run.backroom_level, piece.cells()):
			run._take_apart(piece)
	if not run.layout.is_valid(run.backroom_level):
		return null
	# La scrivania arriva con lo sbustatore: prima si comprava a parte, e qualcuna può mancare.
	run._give_missing_desks()
	if run.past_days < 0 or run.past_stolen < 0:
		return null
	if data.broken or run.day < 1 or run.city < 1 or run.money < 0 or run.pocket_slots < 0 \
			or run.vehicle_income_since_report < 0:
		return null
	if run.last_auction_day < 0 or run.last_auction_day > run.day \
			or ((run.auction != null or run.roulette != null or run.blackjack != null) and run.phase != Phase.EVENING):
		return null
	for item in run.held_items:
		if not run.has_shop(item.shop) or item.shop != run.held_shop:
			return null
	if run.grenades_used_today < 0 or (run.key_shop != -1 and not run.has_shop(run.key_shop)) or run.boxes_home_today < 0 \
			or run.boxes.any(func(c: CarriedBox) -> bool:
				return not (run.has_shop(c.shop) or c.shop == FAIR) or c.spot < 0):
		return null
	if run.ejected_today.any(func(i: int) -> bool: return not run.has_shop(i)):
		return null
	return run


## Le traverse e la Fiera di `to_dict`. Sono arrivate dopo: nei salvataggi di prima le traverse che il
## retrobottega sblocca si aprono oggi, col nastro ancora da spezzare, e la Fiera arriva domenica.
func _read_cross_streets(data: SaveReader) -> void:
	if data.optional("cross_street_days") == null:
		if phase != Phase.EVENING:
			_open_cross_streets()
		return
	var days := data.list("cross_street_days")
	var cut := data.list("ribbons_cut")
	if days.size() != cross_street_days.size() or cut.size() != ribbons_cut.size():
		data.fail()
		return
	for street in days.size():
		var opened: Variant = days[street]
		if not (opened is float or opened is int) or opened != floorf(opened) or opened < 0 \
				or opened > day or not cut[street] is bool or (cut[street] and opened == 0):
			data.fail()
			return
		cross_street_days[street] = int(opened)
		ribbons_cut[street] = cut[street]
	if data.optional("fair") != null:
		fair = RunShop.from_reader(data.child(data.optional("fair")))
		fair.shop_name = RunShop.FAIR_NAME


## Statistiche e Rogiti di `to_dict`. Sono arrivati dopo: nei salvataggi di prima le statistiche
## partono da quello che il Run sapeva già, il resto si conta da adesso.
func _read_finale(data: SaveReader) -> void:
	if data.optional("stats") == null:
		stats.ticks = tick_count
		stats.best_day = best_day_total
		stats.money_earned = money
		return
	stats = CityStats.from_reader(data.child(data.optional("stats")))
	for item: Variant in data.list("deeds"):
		deeds.append(Deed.from_reader(data.child(item)))
	finale_pending = data.boolean("finale_pending")
	credits_seen = data.boolean("credits_seen")
	if finale_pending and not (owns_villa() and is_evening()):
		data.fail()


## La lista `key` se c'è, vuota se manca (salvataggi di prima che esistesse); rovinato se
## c'è ma non è una lista.
static func _optional_list(data: SaveReader, key: String) -> Array:
	return [] if data.optional(key) == null else data.list(key)


## Se non hai in mano niente: bustine da pagare, chiave o box in vista.
func hands_free() -> bool:
	return held == null and key_shop < 0 and boxes_in_hand().is_empty()


func _hands_free_for(shop: int, spot: int) -> bool:
	return hands_free() and has_shop(shop) and shop_at(shop).has_pack(spot) \
			and not pockets_full() and not shop_at(shop).banned and shops_open()


## Non sei rientrato in tempo (§3.2): ciò che hai in tasca e nel sacco e i box sono persi e comincia
## la sera.
func _stranded() -> void:
	packs_lost_today += pockets.size() + cart_paid.size() \
			+ (boxes.size() + bag_boxes.size()) * Box.PACKS
	boxes.clear()
	bag_boxes.clear()
	pockets.clear()
	_return_uniques()
	pocket_cards.clear()
	cart_paid.clear()
	_begin_evening()


func _begin_evening() -> void:
	ticks_left = 0
	phase = Phase.EVENING
	couriers.end_day()
	achievements.end_day(self)
	_hold_auction()
	report = _make_report()
	update_report()


## Stasera bussano gli incappucciati (§5.4)? Se sì la carta lascia gli espositori e com'è andata è
## già deciso; i soldi arrivano quando la scena finisce (`close_auction`). La fortuna viene dal
## seed della partita e dal giorno, non da `rng`: rifare la giornata non cambia la sera.
func _hold_auction() -> void:
	auction = null
	var card := IllegalAuction.wanted(your_shop.cards, market)
	if card == null or not IllegalAuction.far_enough(day, last_auction_day):
		return
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([game_seed, city, day, "auction"])
	if dice.randf() >= IllegalAuction.EVENING_CHANCE:
		return
	your_shop.cards.erase(card)
	auction = IllegalAuction.hold(card, market.price(card), dice)
	last_auction_day = day


## L'asta di stasera è finita: gli incappucciati pagano. Restituisce quanto, in centesimi; 0,
## senza cambiare niente, se non c'è un'asta.
func close_auction() -> int:
	if auction == null:
		return 0
	var paid := auction.final_price()
	_earn(paid, paid if auction.card.paid else 0)
	achievements.unlock(Achievements.BLACK_MARKET)
	polaroids.offer(Polaroid.with_cards(Polaroid.Moment.AUCTION, [auction.card]))
	auction = null
	_shoot()
	return paid


## Mette nel resoconto quello che è successo da quando è stato fatto o messo in pari: gli incassi
## della sera e i set completati (§5.5). Ogni incasso ci entra una volta sola, quindi si può
## richiamare; senza un resoconto da leggere non fa niente e gli incassi aspettano il prossimo.
func update_report() -> void:
	if report == null:
		return
	report.vehicle_income += vehicle_income_since_report
	vehicle_income_since_report = 0
	report.customers_income += your_shop.take_income()
	report.sets_completed.append_array(sets_completed_since_report)
	sets_completed_since_report.clear()
	# Il record da battere resta quello di prima di oggi: `best_day_total` cambia solo allo strappo.
	if report.total_record_before == DayReport.NO_RECORD and best_day_total > 0 \
			and report.total() > best_day_total:
		report.total_record_before = best_day_total
	stats.best_day = maxi(stats.best_day, report.total())


## Lo scontrino è stato strappato: il resoconto è letto e non ricompare più, e il suo totale entra
## nei record.
func close_report() -> void:
	if report == null:
		return
	best_day_total = maxi(best_day_total, report.total())
	report = null


## Il resoconto della giornata finita (§5.5), con i record battuti. Un record conta solo se ce
## n'era già uno da battere. Gli incassi li mette `update_report`.
func _make_report() -> DayReport:
	var out := DayReport.new()
	out.day = day
	out.packs_home = packs_home_today
	out.boxes_home = boxes_home_today
	# Le bustine della Banda hanno la loro riga: quelle portate a casa, e il record, sono solo tue.
	out.thieves_caught = gang.caught_count()
	out.gang_packs = gang.deliver(self, deposit)
	out.spent_at_counter = spent_at_counter_today
	if auction != null:
		out.auction_income = auction.final_price()
	for shop in ejected_today:
		out.ejected_from.append(shop_at(shop).shop_name)
	if best_packs_home > 0 and out.packs_home > best_packs_home:
		out.packs_record_before = best_packs_home
	best_packs_home = maxi(best_packs_home, out.packs_home)
	return out

