extends RefCounted
## Il giocatore simulato: gioca un `Run` vero, giorno per giorno, con le stesse chiamate che fanno le
## scene (rubare, consegnare, aprire, caricare, comprare) e mandando avanti i tick di quanto ci mette.
## Di suo ha solo i tempi e le scelte (`sim_model.gd`).
## **Cosa compra:** ogni sera stima quanto incasserebbe in più con ogni acquisto possibile e prende
## quelli che si ripagano prima; poi espande il retrobottega appena può. Come sceglie dipende dallo stile.

const Model := preload("res://tools/balance_sim/sim_model.gd")
const Factory := preload("res://tools/balance_sim/sim_factory.gd")

## Gli stili: entro quanti giorni deve ripagarsi un acquisto (`patience`), entro quanti va fatto anche se
## i soldi per espandere ci sono già (`first`), e quanta parte dei potenziamenti aperti vuole avere
## prima di espandere (`share`).
const STYLES := {
	"tipico": {"patience": 8.0, "first": 4.0, "share": 0.9},
	"completo": {"patience": 14.0, "first": 10.0, "share": 0.95},
	"corsa": {"patience": 2.0, "first": 0.7, "share": 0.0},
}
## I potenziamenti che servono solo a rubare: chi compra li salta.
const THEFT_ONLY: Array[String] = ["quick_hands", "magnet_gloves", "vacuum", "vacuum_range",
		"vacuum_power", "vacuum_bag", "vacuum_silencer", "vacuum_wide", "grenade", "grenade_radius",
		"grenade_charges", "grenade_power", "grenade_silent", "thief", "gang_training", "gang_stealth",
		"gang_leader", "lockpick"]
## Quelli che servono solo a comprare.
const BUYING_ONLY: Array[String] = ["smooth_talk", "shopping_cart", "thursday_sale", "whole_shelf"]
## Le comodità: non aumentano l'incasso stimato, ci va una parte di ogni giornata (`COMFORT_SHARE`).
const COMFORTS: Array[String] = ["silent_shoes", "duffel_bag", "angel_face", "fake_receipt",
		"special_glasses", "rare_radar", "tip_off", "online_catalog", "holo_ink"]
const COMFORT_SHARE := 0.12
## STIMA: quanti macchinari per aprire bustine e quanti Duplicatori monta un giocatore normale, per
## retrobottega: la griglia ne terrebbe di più, ma lui lascia spazio ai nastri e per camminare.
const STATIONS: Array[int] = [0, 2, 4, 7, 12, 15]
const LINES: Array[int] = [0, 0, 0, 0, 0, 4]
const DUPLICATORS: Array[int] = [0, 0, 0, 1, 2, 3]
## Quante bustine tiene da parte, in giornate di lavoro dei macchinari: il resto lo vende sigillato.
const KEEP_DAYS := 0.5
## Una settimana, così c'è anche la Fiera.
const STILL_DAYS := 7
## Coi soldi di chi comincia a comprare, e sotto quanto torna a rubare, in centesimi.
const FIRST_SHOPPING := 200_00
const BROKE := 100_00
## Chi va al casinò (§3.11): quante carte punta ogni sera, le più care, e quanti secondi per ognuna.
const SPINS := 20
const SPIN_SECONDS := 10.0

var run: Run
var profile: Dictionary
var style: Dictionary
## Se prova a finire la partita comprando invece di rubare.
var wants_to_buy := false
var buys := false
## Su cosa punta ogni sera alla roulette; vuoto se non ci va.
var roulette_bet := ""
var dice := RandomNumberGenerator.new()
var factory := Factory.new()
var plan := Factory.Plan.new()
## Il giorno e le ore di gioco di ogni tappa.
var milestones := {}
## Una riga per giornata, per la tabella.
var days: Array[Dictionary] = []

## Cosa ha comprato stasera.
var bought: Array[String] = []

## Quanti secondi ha passato a calcolare, per parte della giornata.
var spent := {"giorno": 0, "sera": 0, "scelte": 0}

var _evening_left := 0.0
## Quante carte del mazzetto erano già in ordine l'ultima volta.
var _sorted := 0
var _comfort_fund := 0.0
var _earned_before := 0


func _init(game_seed: int, p_profile: String, p_style: String, p_buys: bool) -> void:
	profile = Model.PROFILES[p_profile]
	style = STYLES[p_style]
	wants_to_buy = p_buys
	dice.seed = hash([game_seed, "giocatore"])
	run = Run.new_game(game_seed)


## Gioca fino alla villa, o fino al giorno `last_day`. Con `short` si ferma dopo `STILL_DAYS` giorni senza
## più niente da comprare e conta quanti ne mancano alla villa, all'incasso medio di quei giorni.
func play(last_day: int, short := false) -> void:
	var still := 0
	while run.day <= last_day and not run.owns_villa():
		bought.clear()
		var stolen := run.stats.packs_stolen + run.stats.packs_bought
		var started := Time.get_ticks_msec()
		_play_day()
		spent.giorno += Time.get_ticks_msec() - started
		started = Time.get_ticks_msec()
		_play_evening()
		spent.sera += Time.get_ticks_msec() - started
		days.append({"day": run.day, "backroom": run.backroom_level, "minutes": Perks.day_ticks(run) / 600.0,
				"stock": run.shops.reduce(func(sum: int, s: RunShop) -> int: return sum + s.data.packs, 0),
				"taken": run.stats.packs_stolen + run.stats.packs_bought - stolen,
				"deposit": run.deposit.size(), "income": run.stats.money_earned - _earned_before,
				"money": run.money, "bought": ", ".join(bought), "opens": Model.capacity(_kit()),
				"hours": run.play_seconds() / 3600.0})
		_earned_before = run.stats.money_earned
		still = 0 if run.backroom_level < Upgrades.WAREHOUSE or not bought.is_empty() else still + 1
		if short and still >= STILL_DAYS and not run.owns_villa():
			var week := days.slice(-STILL_DAYS)
			var daily: float = week.reduce(func(sum: float, d: Dictionary) -> float: return sum + d.income, 0.0) \
					/ STILL_DAYS
			var missing := ceili((run.villa_price() - run.money) / daily)
			milestones["villa"] = {"day": run.day + missing, "hours": run.play_seconds() / 3600.0 \
					+ missing * (week[-1].hours - week[0].hours) / (STILL_DAYS - 1)}
			return
		if not run.owns_villa():
			run.open_shop()


func _reach(what: String) -> void:
	if not milestones.has(what):
		milestones[what] = {"day": run.day, "hours": run.play_seconds() / 3600.0}


func _wait(seconds: float) -> void:
	for i in roundi(seconds * TickClock.TICKS_PER_SECOND):
		run.advance_tick()


func _kit() -> Model.Kit:
	return Model.kit_of(run, profile, plan, _comfort(), buys)


## Quanta parte delle comodità aperte ha.
func _comfort() -> float:
	var open := 0
	var owned := 0
	for id in COMFORTS:
		open += Upgrades.find(id).levels_open(run.backroom_level)
		owned += run.upgrade_level(id)
	return float(owned) / open if open > 0 else 0.0


# --- il giorno ----------------------------------------------------------------------------

func _play_day() -> void:
	var kit := _kit()
	# Chi compra e resta al verde per un giorno torna a rubare.
	if buys and run.money >= BROKE:
		_shop_around(kit)
	else:
		_throw_grenades(kit)
		_steal_around(kit)
	while run.phase == Run.Phase.DAY:
		run.advance_tick()
		if run.first_day_here() != null and run.first_day_here().clock_held:
			run.first_day_here().release_clock()
	run.arrive_home()


## I secondi che restano prima che i negozi chiudano.
func _left() -> float:
	return run.ticks_left / float(TickClock.TICKS_PER_SECOND) if run.phase == Run.Phase.DAY else 0.0


func _views() -> Array[Model.View]:
	var out: Array[Model.View] = []
	for shop in run.shop_ids():
		if not run.is_banned(shop):
			out.append(Model.view_of(run, shop))
	return out


func _throw_grenades(kit: Model.Kit) -> void:
	if kit.grenades == 0:
		return
	for view in Model.grenade_order(kit, _views()):
		if run.grenades_left() == 0 or _left() < Model.grenade_seconds(kit) + 5.0:
			return
		_wait(Model.grenade_seconds(kit))
		var here := run.shop_at(view.shop)
		if not run.throw_grenade(view.shop):
			continue
		run.open_vortex(view.shop, _shuffled(here.data.packs), _shuffled(here.data.boxes))
		if dice.randf() < 0.12 * kit.grenade_noise:
			run.close_for_grenade(view.shop)


## I posti da 0 a `count`, da un punto a caso in poi.
func _shuffled(count: int) -> Array[int]:
	var out: Array[int] = []
	var from := dice.randi_range(0, maxi(0, count - 1))
	for i in count:
		out.append((from + i) % count)
	return out


func _steal_around(kit: Model.Kit) -> void:
	while _left() > 5.0:
		var trip := Model.best_trip(kit, _views())
		if trip.kind == Model.Trip.NONE:
			return
		# L'ultimo giro si accorcia: si torna a casa mentre i negozi chiudono.
		var needed := trip.work + trip.travel / 2.0
		var part := minf(1.0, _left() / needed)
		if part < 1.0 and part * trip.amount < 1.0:
			return
		_wait(minf(needed, _left() - 0.2))
		var caught: bool = dice.randf() < profile.caught
		var amount := floorf(trip.amount * part)
		if caught:
			amount = floorf(amount / 2.0)
		_take(trip, int(amount))
		if caught:
			run.catch_red_handed(trip.view.shop)
		_deliver(kit, trip.travel / 2.0)


func _take(trip: Model.Choice, amount: int) -> void:
	var shop := trip.view.shop
	var here := run.shop_at(shop)
	match trip.kind:
		Model.Trip.HAND, Model.Trip.VACUUM:
			var spots := here.filled_spots_of(false) if trip.kind == Model.Trip.HAND else here.filled_spots()
			if spots.is_empty():
				spots = here.filled_spots()
			var from := dice.randi_range(0, maxi(0, spots.size() - 1))
			for i in mini(amount, spots.size()):
				run.steal_pack(shop, spots[(from + i) % spots.size()])
		Model.Trip.HAND_BOX, Model.Trip.VACUUM_BOXES:
			if not here.cabinet_open and not run.pick_lock(shop):
				run.take_key(shop, here.key_spot())
				run.unlock_cabinet(shop)
			for i in amount:
				if trip.kind == Model.Trip.HAND_BOX:
					run.take_box(shop, here.first_box())
				else:
					run.vacuum_box(shop, here.first_box())


## Porta a casa quello che ha: allo Scivolo, o al corriere se fa prima.
func _deliver(kit: Model.Kit, seconds: float) -> void:
	_wait(seconds)
	if not run.can_empty_pockets():
		return
	var free := run.couriers.next_free()
	if kit.courier_seconds > 0.0 and free >= 0 and run.phase != Run.Phase.EVENING:
		run.hand_over(free)
	if run.can_empty_pockets():
		run.empty_pockets()
		_restock()


## Già che è a casa rimette negli espositori le carte pronte, anche di giorno (§5.4). Il tempo che ci
## mette non si conta: è il guadagno massimo che può dare.
func _restock() -> void:
	if run.phase != Run.Phase.DAY or not run.can_fill_displays() or run.your_shop.card_room() == 0:
		return
	_empty_boxes()
	run.take_tray()
	run.fill_displays_with_priciest()


func _shop_around(kit: Model.Kit) -> void:
	var room := Model.capacity(kit) - run.deposit.size() - run.deposit_boxes.size() * Box.PACKS
	while _left() > 5.0 and room >= 1.0:
		var trip := Model.best_purchase(kit, _views(), run.money, room)
		if trip.kind == Model.Trip.NONE or trip.work + trip.travel / 2.0 > _left():
			return
		_wait(trip.work + trip.travel / 2.0)
		var before := run.deposit.size() + run.deposit_boxes.size() * Box.PACKS
		var shop := trip.view.shop
		var here := run.shop_at(shop)
		var amount := int(trip.amount)
		match trip.kind:
			Model.Trip.BUY_SHELF, Model.Trip.BUY_SHELF_BOXES:
				var counts: Array[int] = []
				for line in run.whole_shelf_lines(shop):
					var wanted := not line.old and line.boxes == (trip.kind == Model.Trip.BUY_SHELF_BOXES)
					counts.append(mini(amount, Run.whole_shelf_max(line, run.money)) if wanted else 0)
				if not run.buy_whole_shelf(shop, counts):
					return
			Model.Trip.BUY_BOXES:
				for i in amount:
					run.ask_box(shop)
			Model.Trip.BUY_PACKS:
				for spot in here.filled_spots_of(false).slice(0, amount):
					run.grab_pack(shop, spot)
				while not run.can_pay(shop) and run.put_back_held():
					pass
				run.pay_held(shop)
		_wait(trip.travel / 2.0)
		run.empty_pockets()
		var got := run.deposit.size() + run.deposit_boxes.size() * Box.PACKS - before
		if got <= 0:
			return
		room -= got


# --- la sera ------------------------------------------------------------------------------

func _play_evening() -> void:
	var kit := _kit()
	_sorted = 0
	run.close_auction()
	run.close_report()
	_empty_boxes()
	_evening_left = kit.evening() * 60.0
	_open_by_hand(kit)
	run.take_tray()
	_gamble()
	run.fill_displays_with_priciest()
	var spare := _spare(kit)
	# Mentre sistema e sceglie cosa comprare i veicoli vanno e vengono.
	while _evening_left > 0.0:
		_empty_boxes()
		spare -= _send_off(spare)
		var seconds := minf(_evening_left, _seconds_to_return())
		_evening_left -= seconds
		_wait(seconds)
	_send_off(spare)
	var started := Time.get_ticks_msec()
	_go_shopping()
	spent.scelte += Time.get_ticks_msec() - started
	if run.can_buy_villa():
		run.buy_villa()
		_reach("villa")


## Punta una volta ciascuna le `SPINS` carte più care che ha in mano, da quando il casinò si può raggiungere:
## la parola d'ordine si conta come già trovata.
func _gamble() -> void:
	run.casino_password = true
	if roulette_bet.is_empty() or not run.can_enter_casino():
		return
	for card: Card in run.bundle_in_order().cards.filter(run.can_wager).slice(0, SPINS):
		run.play_roulette(card, roulette_bet)
		run.settle_roulette()
		_evening_left -= SPIN_SECONDS
		_wait(SPIN_SECONDS)


## Passa a prendere le carte delle cassette.
func _empty_boxes() -> void:
	for piece in run.layout.pieces.duplicate():
		if piece.id == Factory.BOX:
			run.take_card_box(piece.origin)


func _open_by_hand(kit: Model.Kit) -> void:
	var left := kit.opening() * 60.0
	while left > 0.0 and (run.can_open_packs() or run.open_box()):
		var opened := run.open_packs().size()
		var seconds := opened * 60.0 / kit.manual_per_minute
		left -= seconds
		_wait(seconds)
		# Gli espositori si riempiono per primi, con le più care.
		if run.tray.size() >= run.vehicle.slots or not run.can_open_packs():
			_empty_boxes()
			run.take_tray()
			run.fill_displays_with_priciest()
			_send_off(0)


## Fa partire i veicoli in garage con quello che ha in mano, le carte più care per prime, e nei posti che
## restano fino a `spare` bustine sigillate. Restituisce quante ne ha vendute.
func _send_off(spare: int) -> int:
	var sold := 0
	for i in run.fleet.vehicles.size():
		if run.vehicle_at(i).is_away():
			continue
		_sort_bundle()
		run.load_bundle(i)
		_sorted = mini(_sorted, run.bundle.size())
		while spare - sold >= Box.PACKS and run.load_deposit_box(i):
			sold += Box.PACKS
		while spare - sold > 0 and run.load_deposit_pack(i):
			sold += 1
		run.depart_vehicle(i)
	return sold


## Mette davanti le carte più care, se non ci stanno tutte: solo quando ne sono arrivate di nuove, perché
## a caricarle l'ordine resta.
func _sort_bundle() -> void:
	var cards := run.bundle
	if cards.size() <= run.vehicle.slots or cards.size() <= _sorted:
		_sorted = mini(_sorted, cards.size())
		return
	var order: Array[Array] = []
	for i in cards.size():
		order.append([-Market.base_price(cards[i]), i])
	order.sort()
	var out: Array[Card] = []
	for pair in order:
		out.append(cards[pair[1]])
	run.bundle = out
	_sorted = out.size()


## Tra quanti secondi torna il primo veicolo; almeno qualcuno, il tempo di ricaricarlo.
func _seconds_to_return() -> float:
	return maxf(3.0, run.fleet.vehicles.map(func(v: Vehicle) -> int: return v.away_seconds()).min())


## Quante bustine i macchinari non riusciranno ad aprire presto, e si vendono sigillate.
func _spare(kit: Model.Kit) -> int:
	if buys:
		return 0
	return maxi(0, run.deposit.size() + run.deposit_boxes.size() * Box.PACKS \
			- ceili(Model.capacity(kit) * KEEP_DAYS))


# --- cosa comprare ------------------------------------------------------------------------

## Un acquisto possibile: quanto costa, quanto fa incassare in più al giorno, come si fa.
class Option:
	var name := ""
	var price := 0.0
	var days := 1e9
	var steps: Array[String] = []
	var shop := -1
	var to_level := 0
	var plan: Factory.Plan


func _go_shopping() -> void:
	_buy_comforts()
	if wants_to_buy and not buys and run.backroom_level >= 2:
		if not _learn_to_buy():
			return
	var income := Model.income(_kit())
	var options := _options(income)
	for i in 80:
		var reserve := minf(run.money * 0.5, _shopping_money()) if buys else 0.0
		var cash := run.money - reserve
		var expanding := run.backroom_level < Upgrades.WAREHOUSE
		var goal := float(run.expansion_price() if expanding else run.villa_price())
		var wait := maxf(style.patience, 0.35 * (goal - cash) / maxf(1.0, income)) if expanding \
				else clampf(0.8 * (goal - cash) / maxf(1.0, income), 0.0, 60.0)
		var curious: bool = expanding and _share() < style.share
		options.sort_custom(func(a: Option, b: Option) -> bool: return a.days < b.days)
		var good := options.filter(func(o: Option) -> bool:
			return o.days <= wait or (curious and o.steps.size() == 1 and o.price < 0.6 * goal + 3.0 * income))
		if expanding and cash >= goal and not (curious and cash < 3.0 * goal) \
				and not (not good.is_empty() and good[0].price <= cash and good[0].days < style.first):
			if not run.expand_backroom():
				return
			bought.append("RETROBOTTEGA %d" % run.backroom_level)
			_reach("retrobottega %d" % run.backroom_level)
			_rebuild()
			income = Model.income(_kit())
			options = _options(income)
			continue
		var affordable := good.filter(func(o: Option) -> bool: return o.price <= cash)
		if affordable.is_empty():
			return
		var pick: Option = affordable[0]
		# Meglio aspettare il pezzo che rende molto di più, se arriva entro pochi giorni.
		if good[0].price > cash and good[0].price < cash + 3.0 * income and pick.days > 1.5 * good[0].days:
			return
		bought.append(pick.name)
		if not _buy(pick):
			options.erase(pick)
			continue
		income = Model.income(_kit())
		options = _refreshed(options, pick, income)


## Chi vuole comprare mette da parte per il Carrello e tutta la Parlantina prima di ogni altra cosa: senza,
## aprire rende quasi quanto costa e bastano pochi giorni sfortunati per restare al verde. True quando li ha
## e gli resta qualcosa per la prima spesa.
func _learn_to_buy() -> bool:
	for id: String in ["shopping_cart", "smooth_talk"]:
		while run.upgrade_open(id):
			if not run.buy_upgrade(id):
				return false
	buys = run.money >= FIRST_SHOPPING
	if buys:
		_reach("compra")
	return buys


## Quanto tiene da parte chi compra, per la spesa di domani.
func _shopping_money() -> float:
	var kit := _kit()
	var packs := Model.capacity(kit)
	var best := 1
	for shop in run.shops:
		best = maxi(best, mini(shop.level(), 5))
	return packs * Balance.shared().pack_prices[best] * (1.0 - kit.discount)


func _buy_comforts() -> void:
	var today := run.stats.money_earned - _earned_before
	_comfort_fund += COMFORT_SHARE * today
	while true:
		var cheapest := ""
		for id in COMFORTS:
			if run.upgrade_open(id) and (cheapest.is_empty() \
					or run.upgrade_price(id) < run.upgrade_price(cheapest)):
				cheapest = id
		if cheapest.is_empty() or run.upgrade_price(cheapest) > _comfort_fund:
			return
		var price := run.upgrade_price(cheapest)
		if not run.buy_upgrade(cheapest):
			return
		_comfort_fund -= price


## Quanta parte dei potenziamenti aperti che gli servono ha già.
func _share() -> float:
	var open := 0
	var owned := 0
	for id in _useful():
		open += Upgrades.find(id).levels_open(run.backroom_level)
		owned += run.upgrade_level(id)
	return float(owned) / maxi(1, open)


func _useful() -> Array[String]:
	return Upgrades.IDS.filter(func(id: String) -> bool:
		var data := Upgrades.find(id)
		return not data.consumable and not id in COMFORTS and not id in (THEFT_ONLY if buys else BUYING_ONLY) \
				and not id in [Upgrades.NEW_SHOP_ID, Upgrades.SHOP_LEVEL_ID] and run.owns_required(data))


## Tutti gli acquisti che si possono fare adesso, stimati contro l'incasso di oggi `income`.
func _options(income: float) -> Array[Option]:
	var out: Array[Option] = []
	for id in _useful():
		_offer(out, id, [id])
	if not buys:
		# Pacchetti che hanno senso solo insieme.
		if run.upgrade_level("vacuum") == 0:
			_offer(out, "vacuum", ["vacuum", "vacuum_bag"])
			_offer(out, "vacuum", ["vacuum", "vacuum_power", "vacuum_bag"])
			_offer(out, "vacuum", ["vacuum", "vacuum_range", "vacuum_power", "vacuum_bag"])
		_offer(out, "thief", ["thief", "gang_training"])
		_offer(out, "thief", ["thief", "thief", "thief"])
		var first: Array = [] if run.upgrade_level("grenade") > 0 else ["grenade"]
		for wide in 4:
			for many in 4:
				if wide + many + first.size() > 1:
					var steps := first.duplicate()
					for i in wide:
						steps.append("grenade_radius")
					for i in many:
						steps.append("grenade_charges")
					_offer(out, "grenade", steps)
	for option in _shop_options() + _machine_options():
		out.append(option)
	for option in out:
		_estimate(option, income)
	return out


func _offer(out: Array[Option], name: String, steps: Array) -> void:
	var option := Option.new()
	option.name = name
	option.steps.assign(steps)
	out.append(option)


func _shop_options() -> Array[Option]:
	var out: Array[Option] = []
	for to_level in range(2, run.max_shop_level() + 1):
		# Il più lontano a ogni livello rende uguale agli altri: basta provarne uno per livello.
		var seen := {}
		for shop in run.shops.size():
			var from := run.shops[shop].level()
			if from < to_level and not seen.has(from):
				seen[from] = true
				var option := Option.new()
				option.name = "negozio %d" % to_level
				option.shop = shop
				option.to_level = to_level
				out.append(option)
	if run.upgrade_open(Upgrades.NEW_SHOP_ID):
		for to_level in range(1, run.max_shop_level() + 1):
			var option := Option.new()
			option.name = "nuovo negozio"
			option.shop = run.shops.size()
			option.to_level = to_level
			out.append(option)
	return out


func _machine_options() -> Array[Option]:
	var out: Array[Option] = []
	var at := mini(run.backroom_level, 6) - 1
	var add := func(name: String, change: Callable) -> void:
		var option := Option.new()
		option.name = name
		option.plan = plan.copy()
		change.call(option.plan)
		_make_room(option.plan)
		out.append(option)
	if not plan.automatic and run.backroom_level >= 4:
		for copiers in DUPLICATORS[at] + 1:
			add.call("automazione", func(p: Factory.Plan) -> void:
				p.automatic = true
				p.duplicators = copiers)
	if not plan.automatic:
		return out
	if plan.duplicators < DUPLICATORS[at]:
		add.call("duplicatore", func(p: Factory.Plan) -> void: p.duplicators += 1)
	for more: int in [1, 4]:
		if run.backroom_level >= 5 and plan.arms + more <= STATIONS[at]:
			add.call("braccio", func(p: Factory.Plan) -> void: p.arms += more)
	if plan.lines < LINES[at]:
		add.call("linea", func(p: Factory.Plan) -> void: p.lines += 1)
	return out


## Quanto costa `option` e in quanti giorni si ripaga: si prova sul `Run` e si rimette com'era.
func _estimate(option: Option, income: float) -> void:
	option.days = 1e9
	option.price = INF
	var before := run.upgrades.duplicate()
	var kit: Model.Kit
	if option.plan != null:
		var price := factory.missing_price(run, option.plan)
		if price < 0:
			return
		option.price = price
		kit = Model.kit_of(run, profile, option.plan, _comfort(), buys)
	elif option.to_level > 0:
		option.price = _shop_price(option)
		if is_inf(option.price):
			return
		kit = _kit()
		var view := Model.imagined(option.shop, option.to_level)
		if option.shop < kit.views.size():
			kit.views[option.shop] = view
		else:
			kit.views.append(view)
	else:
		var sleight := run.sleight_level
		option.price = 0.0
		for id in option.steps:
			if not run.upgrade_open(id):
				run.upgrades = before
				option.price = INF
				return
			option.price += run.upgrade_price(id)
			run.upgrades[id] = run.upgrade_level(id) + 1
		run.sleight_level = run.upgrade_level(Upgrades.SLEIGHT_ID)
		var wanted := _with_hands(plan)
		kit = Model.kit_of(run, profile, wanted, _comfort(), buys)
		run.upgrades = before
		run.sleight_level = sleight
	var more := Model.income(kit) - income
	# Aprire più in fretta fa risparmiare anche tempo vero.
	if more > 1.0 and option.price > 0.0:
		option.days = option.price / more


## Il piano `from` con le scrivanie per tutti gli sbustatori assunti.
func _with_hands(from: Factory.Plan) -> Factory.Plan:
	var out := from.copy()
	out.desks = run.upgrade_level(Upgrades.UNPACKER_ID)
	_make_room(out)
	return out


## Toglie da `wanted` le scrivanie che non ci stanno più, e poi i bracci se ci sono le linee.
func _make_room(wanted: Factory.Plan) -> void:
	wanted.desks = clampi(STATIONS[mini(run.backroom_level, 6) - 1] - wanted.arms, 0, wanted.desks)
	while wanted.desks > 0 and factory.blueprint(run.backroom_level, wanted) == null:
		wanted.desks -= 1
	while wanted.lines > 0 and wanted.arms > 0 and factory.blueprint(run.backroom_level, wanted) == null:
		wanted.arms -= 1


## Quanto costa portare un negozio (anche nuovo) al livello di `option`; infinito se non si può.
func _shop_price(option: Option) -> float:
	var total := 0.0
	var from := 1
	if option.shop >= run.shops.size():
		if not run.upgrade_open(Upgrades.NEW_SHOP_ID):
			return INF
		total = run.upgrade_price(Upgrades.NEW_SHOP_ID)
	else:
		from = run.shops[option.shop].level()
		if from >= option.to_level:
			return INF
	for level in range(from + 1, option.to_level + 1):
		total += run.pricier(ShopData.for_level(level).upgrade_price(run.shops_at_level(level)))
	return total


## Dopo aver comprato `bought` si ristimano gli acquisti dello stesso tipo e quelli che già convenivano;
## gli altri si riguardano domani.
func _refreshed(options: Array[Option], bought: Option, income: float) -> Array[Option]:
	var fresh: Array[Option] = []
	if bought.to_level > 0:
		fresh = options.filter(func(o: Option) -> bool: return o.to_level == 0)
		for option in _shop_options():
			fresh.append(option)
	elif bought.plan != null:
		fresh = options.filter(func(o: Option) -> bool: return o.plan == null)
		for option in _machine_options():
			fresh.append(option)
	else:
		return _options(income) if bought.steps.size() > 1 or options.size() < 40 else _again(options, bought, income)
	for option in fresh:
		if (option.to_level > 0) == (bought.to_level > 0) and (option.plan != null) == (bought.plan != null):
			_estimate(option, income)
	return fresh


func _again(options: Array[Option], bought: Option, income: float) -> Array[Option]:
	for option in options:
		if option.name == bought.name or option.days < 60.0:
			_estimate(option, income)
	return options


func _buy(option: Option) -> bool:
	if option.plan != null:
		if not factory.build(run, option.plan):
			return false
		plan = option.plan
		_tune_sorters()
		_reach(option.name)
		return true
	if option.to_level > 0:
		if option.shop >= run.shops.size() and not run.buy_upgrade(Upgrades.NEW_SHOP_ID):
			return false
		while run.shops[option.shop].level() < option.to_level:
			if not run.level_up_shop(option.shop):
				return false
			_reach("negozio %d" % run.shops[option.shop].level())
		return true
	for id in option.steps:
		if not run.buy_upgrade(id):
			return false
		_reach(id)
	if Upgrades.UNPACKER_ID in option.steps:
		_rebuild()
	_tune_sorters()
	return true


## Rimette in pari il retrobottega con gli sbustatori e lo spazio che ha adesso.
func _rebuild() -> void:
	var wanted := _with_hands(plan)
	if factory.build(run, wanted):
		plan = wanted
	_tune_sorters()


## Gli smistatori mandano ai Duplicatori solo quello che riescono a smaltire.
func _tune_sorters() -> void:
	if plan.duplicators == 0:
		return
	var kit := _kit()
	# Ogni Duplicatore serve una linea, due bracci o due scrivanie.
	var feeding := float(Balance.shared().line_rate) if plan.lines > 0 else 2.0 * kit.arm_rate if plan.arms > 1 \
			else 2.0 * kit.desk_rate
	var wanted := Factory.threshold(feeding, kit.copy_rate)
	for piece in run.layout.pieces:
		if piece.id == Factory.SORTER:
			piece.threshold = wanted
