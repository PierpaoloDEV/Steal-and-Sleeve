extends RefCounted
## Quello che il giocatore simulato sa fare e come sceglie: `Kit` legge dal `Run` cosa ha comprato, e
## da lì si sceglie il prossimo giro (`best_trip`) e si stima l'incasso di una giornata (`income`), per
## decidere cosa conviene comprare. La giornata vera non si stima: la gioca `sim_player.gd` sul `Run`.
## Le voci segnate STIMA non sono nel gioco: sono ipotesi, da cambiare quando qualcuno le misura.

const Factory := preload("res://tools/balance_sim/sim_factory.gd")

enum Trip { NONE, HAND, VACUUM, VACUUM_BOXES, HAND_BOX, BUY_PACKS, BUY_BOXES, BUY_SHELF, BUY_SHELF_BOXES }

## STIMA, i profili: `look` sono i secondi persi per ogni bustina a guardarsi intorno, `duty` quanto
## riesce a tenere acceso l'Aspiratore, `caught` la probabilità di farsi beccare in un giro.
const PROFILES := {
	"tipico": {"look": 4.7, "duty": 1.0, "caught": 0.12},
	"bravo": {"look": 3.6, "duty": 1.15, "caught": 0.04},
	"scarso": {"look": 6.5, "duty": 0.75, "caught": 0.3},
}
## STIMA: in che parte del tempo si può aspirare senza farsi vedere, per livello del negozio (il 3 viene
## da un prototipo giocato).
const DUTY: Array[float] = [0.85, 0.85, 0.75, 0.68, 0.60, 0.55]
## STIMA: la velocità di corsa in ciabatte, in metri al secondo, contando le curve.
const SPEED := 5.0
## STIMA: secondi per trovare la chiave e aprire, per scassinare, e per prendere un box.
const KEY_SECONDS := 45.0
const LOCKPICK_SECONDS := 12.0
const BOX_SECONDS := 10.0
## STIMA: secondi tra un giro e l'altro anche coi droni, e quanto dentro al negozio si cammina.
const PAUSE_SECONDS := 6.0
const INSIDE_METERS := 10.0
## Gli 8 negozi della strada nell'ordine in cui si riempiono i lotti (`City.LOT_ORDER`), in metri dalla tua
## porta: quelli di fronte hanno la strada da attraversare.
const DISTANCES: Array[float] = [25.0, 62.0, 71.0, 108.0, 40.0, 47.0, 86.0, 93.0]
## STIMA: minuti di sera per sistemare e comprare, e per aprire a mano, per retrobottega.
const EVENING_MINUTES: Array[float] = [1.0, 1.3, 1.6, 1.6, 1.5, 1.5]
const OPENING_MINUTES: Array[float] = [3.0, 3.0, 3.0, 2.5, 1.5, 1.0]
## STIMA: secondi per aprire una bustina a mano, per livello di Mani da prestigiatore.
const OPENING_SECONDS: Array[float] = [2.5, 1.8, 0.9, 0.45, 0.25]
## STIMA: quanto fanno rendere di più, in tutto, le comodità che si possono avere.
const COMFORT_BONUS := 0.1
## STIMA: quanto di quello che i macchinari potrebbero aprire si apre davvero.
const MACHINE_USE := 0.92


## Un negozio come lo vede il giocatore.
class View:
	var shop := 0
	var level := 1
	var packs := 0.0
	var boxes := 0.0
	var full := 0.0
	## Quanto valgono in media le bustine nuove, e tutte comprese le Vecchie edizioni.
	var multiplier := 1.0
	var mixed := 1.0
	var distance := 0.0
	var area := 64.0
	var open := false

	func copy() -> View:
		var out := View.new()
		out.shop = shop
		out.level = level
		out.packs = packs
		out.boxes = boxes
		out.full = full
		out.multiplier = multiplier
		out.mixed = mixed
		out.distance = distance
		out.area = area
		out.open = open
		return out


## Un giro deciso: dove, cosa, quanto e quanti secondi costa sul posto e per strada.
class Choice:
	var kind := Trip.NONE
	var view: View
	var amount := 0.0
	var work := 0.0
	var travel := 0.0
	var worth := 0.0


## Quello che il giocatore ha, in numeri.
class Kit:
	var profile: Dictionary
	var backroom := 1
	var minutes := 4.0
	var speed := SPEED
	var pockets := 4
	var bag := 0
	var hand_seconds := 5.5
	var vacuum_range := 0.0
	var vacuum_rate := 0.0
	var vacuum_duty := 1.0
	var vacuum_boxes := false
	var grenade_radius := 0.0
	var grenades := 0
	var grenade_noise := 1.0
	var grenade_boxes := false
	var thieves := 0
	var thief_rate := 0
	var thief_caught := 0.2
	var leader := false
	var courier_seconds := 0.0
	var lockpick := false
	var manual_per_minute := 24.0
	var desk_rate := 0
	var arm_rate := 0
	var plan: Factory.Plan
	var copy_chance := 0.0
	var copy_quality := 0.0
	var copy_rate := 0
	var wholesale := 0.0
	var displays := 0
	var customers := 0.0
	var vehicles := 1
	var vehicle_slots := 40
	var vehicle_seconds := 30.0
	var fair := false
	## Chi compra invece di rubare.
	var buys := false
	var discount := 0.0
	var hands := 1
	var shelf := false
	var views: Array[View] = []

	## Quante bustine al minuto aprono i macchinari. Coi Nastri al veicolo si fermano finché non c'è un
	## veicolo in garage: con uno solo per tutto il viaggio, con due solo se l'altro non è ancora tornato.
	func machine_rate() -> float:
		var most := (plan.desks * desk_rate + plan.arms * arm_rate \
				+ plan.lines * Balance.shared().line_rate) * MACHINE_USE
		if not plan.automatic or most <= 0.0:
			return most
		var filling := vehicle_slots / (most * Pack.CARD_COUNT / 60.0)
		return most * minf(1.0, vehicles * filling / (filling + vehicle_seconds))

	## Quante bustine aprono i macchinari in una giornata. Senza Nastri al veicolo ogni scrivania si ferma
	## quando le sue due cassette sono piene; la sera si svuotano man mano.
	func machine_packs(evening_minutes: float) -> float:
		var by_day := machine_rate() * minutes
		if not plan.automatic:
			by_day = minf(by_day, plan.desks * 2.0 * BackroomSim.CARD_BOX_SLOTS / Pack.CARD_COUNT)
		return by_day + machine_rate() * evening_minutes

	func evening() -> float:
		return EVENING_MINUTES[mini(backroom, 6) - 1] - (0.4 if plan.automatic else 0.0)

	func opening() -> float:
		return OPENING_MINUTES[mini(backroom, 6) - 1]


## Quante carte di ogni rarità ci sono in media in una bustina, e quanto valgono in media, in centesimi
## nel set base con le varianti.
static var _counts: Array[float] = []
static var _values: Array[float] = []


static func counts() -> Array[float]:
	if _counts.is_empty():
		for rarity in CardSetData.Rarity.size():
			var normal := Pack.WILDCARD_ODDS[rarity] + Pack.RARE_SLOT_ODDS[rarity] \
					+ (Pack.COMMONS if rarity == 0 else 0)
			_counts.append(lerpf(normal, Pack.CARD_COUNT * Pack.GOLDEN_ODDS[rarity], Pack.GOLDEN_CHANCE))
			var value := float(Balance.shared().rarity_values[rarity]) * (1.0 + Pack.HOLO_CHANCE) \
					* (1.0 + Pack.MISPRINT_CHANCE * 4.0)
			if rarity >= CardSetData.Rarity.SECRET:
				value *= 1.0 + Pack.FULL_ART_CHANCE * (Card.FULL_ART_MULTIPLIER - 1.0)
			_values.append(value)
	return _counts


## Quanto valgono in media le carte di una bustina del set base, in centesimi.
static func pack_value() -> float:
	var total := 0.0
	for rarity in counts().size():
		total += _counts[rarity] * _values[rarity]
	return total


## Quanto dista dalla tua porta il negozio numero `shop`, in metri a piedi, fin dentro (§3.1).
static func distance(shop: int) -> float:
	var out := 0.0
	if shop == Run.FAIR:
		out = 160.0
	else:
		out = DISTANCES[shop] if shop < DISTANCES.size() else 100.0 if shop < DISTANCES.size() + 6 else 133.0
	return out + INSIDE_METERS


static func view_of(run: Run, shop: int) -> View:
	var here := run.shop_at(shop)
	var out := View.new()
	out.shop = shop
	out.level = mini(here.level(), 6)
	out.packs = here.stock()
	out.boxes = here.box_stock()
	out.full = here.data.packs
	out.multiplier = here.card_set.multiplier()
	out.mixed = out.multiplier
	if here.old_set != null:
		out.mixed = lerpf(out.multiplier, here.old_set.multiplier(), ShopData.OLD_EDITIONS_SHARE)
	out.distance = distance(shop)
	out.area = here.data.size.x * here.data.size.y
	out.open = here.cabinet_open
	return out


## Il negozio `shop` portato al livello `level`, per stimare quanto renderebbe.
static func imagined(shop: int, level: int) -> View:
	var data := ShopData.for_level(level)
	var out := View.new()
	out.shop = shop
	out.level = level
	out.packs = data.packs
	out.boxes = data.boxes
	out.full = data.packs
	out.multiplier = Balance.shared().set_multipliers[mini(level, 5)]
	var lower := 0.0
	for below in range(1, mini(level, 5)):
		lower += Balance.shared().set_multipliers[below] / (mini(level, 5) - 1.0)
	out.mixed = lerpf(out.multiplier, lower, ShopData.OLD_EDITIONS_SHARE) if level > 1 else out.multiplier
	out.distance = distance(shop)
	out.area = data.size.x * data.size.y
	return out


## Che cosa ha adesso il giocatore di `run`; `comfort` è la parte delle comodità che ha, da 0 a 1.
static func kit_of(run: Run, profile: Dictionary, plan: Factory.Plan, comfort: float, buys := false) -> Kit:
	var kit := Kit.new()
	var helped := COMFORT_BONUS * comfort
	kit.profile = profile
	kit.backroom = run.backroom_level
	kit.minutes = Perks.day_ticks(run) / 600.0
	kit.speed = SPEED * Perks.speed_factor(run)
	kit.pockets = Perks.pocket_slots(run)
	kit.bag = Perks.bag_slots(run)
	kit.hand_seconds = Perks.steal_seconds(run) + profile.look * (1.0 - helped) \
			* (1.0 - 0.07 * run.upgrade_level("magnet_gloves"))
	kit.vacuum_range = Perks.vacuum_range(run)
	kit.vacuum_rate = Perks.vacuum_rate(run)
	kit.vacuum_duty = profile.duty * (1.0 + helped) * (1.0 + 0.06 * run.upgrade_level("vacuum_silencer"))
	kit.vacuum_boxes = Perks.vacuums_boxes(run)
	kit.grenade_radius = Perks.grenade_radius(run)
	kit.grenades = Perks.grenade_charges(run)
	kit.grenade_noise = [1.0, 0.75, 0.5, 0.2, 0.0][run.upgrade_level("grenade_silent")]
	kit.grenade_boxes = Perks.grenade_breaks_glass(run)
	kit.thieves = Perks.thieves(run)
	kit.thief_rate = Perks.thief_rate(run)
	kit.thief_caught = Perks.thief_caught_chance(run)
	kit.leader = Perks.has_gang_leader(run)
	if Perks.couriers(run) > 0:
		kit.courier_seconds = Perks.courier_trip_ticks(run) / 10.0 / Perks.couriers(run)
	kit.lockpick = Perks.has_lockpick(run)
	kit.manual_per_minute = 60.0 / OPENING_SECONDS[mini(run.sleight_level, 4)]
	kit.desk_rate = BackroomSim.unpack_rate(run.upgrade_level(Upgrades.UNPACKER_SPEED_ID))
	kit.arm_rate = BackroomSim.arm_rate(run.upgrade_level(Upgrades.ARM_SPEED_ID)) / BackroomSim.FINE
	kit.plan = plan
	kit.copy_chance = Balance.at(Balance.shared().duplicator_chances, run.upgrade_level(Upgrades.DUPLICATOR_CHANCE_ID))
	kit.copy_quality = Balance.at(Balance.shared().duplicator_qualities, run.upgrade_level(Upgrades.DUPLICATOR_QUALITY_ID))
	kit.copy_rate = Balance.at(Balance.shared().duplicator_rates, run.upgrade_level(Upgrades.DUPLICATOR_SPEED_ID))
	kit.wholesale = run.wholesale_bonus() / 100.0
	kit.displays = YourShopSales.displays_at(run.upgrade_level(Upgrades.YOUR_SHOP_ID))
	kit.customers = YourShopSales.customers_at(run.upgrade_level(Upgrades.YOUR_SHOP_ID))
	kit.vehicles = 1 + run.upgrade_level(Upgrades.SECOND_VEHICLE_ID)
	kit.vehicle_slots = Vehicle.slots_for(run.upgrade_level(Upgrades.VEHICLE_ID))
	kit.vehicle_seconds = Vehicle.trip_ticks_for(run.upgrade_level(Upgrades.VEHICLE_ID)) / 10.0
	kit.fair = run.has_fair()
	kit.buys = buys
	kit.discount = Balance.shared().smooth_talk_discount * run.upgrade_level("smooth_talk")
	kit.hands = Perks.hands(run)
	kit.shelf = run.upgrade_level(Upgrades.WHOLE_SHELF_ID) > 0
	for shop in run.shops.size():
		kit.views.append(imagined(shop, run.shops[shop].level()))
	return kit


# --- la giornata, un giro alla volta ------------------------------------------------------

## Il giro che rende di più al secondo tra i negozi `views`; `NONE` se non c'è più niente da prendere.
static func best_trip(kit: Kit, views: Array[View]) -> Choice:
	var best := 0.0
	var out := Choice.new()
	var room := kit.pockets + kit.bag
	for view in views:
		var walk := 2.0 * view.distance / kit.speed + 2.0
		var packs := floorf(view.packs)
		if packs >= 1.0:
			var amount := minf(kit.pockets, packs)
			var work := amount * kit.hand_seconds * (1.0 + 0.12 * (view.level - 1))
			var rate := amount * view.multiplier / (work + _travel(kit, walk, work))
			if rate > best:
				best = rate
				_choose(out, Trip.HAND, view, amount, work, _travel(kit, walk, work), rate)
			if kit.vacuum_range > 0.0 and packs > 0.08 * view.full:
				amount = minf(room, floorf(packs * 0.92) + 1.0)
				work = amount / _suction(kit, view, packs)
				rate = amount * view.mixed / (work + _travel(kit, walk, work))
				if rate > best:
					best = rate
					_choose(out, Trip.VACUUM, view, amount, work, _travel(kit, walk, work), rate)
		if view.boxes >= 1.0:
			var opening := 0.0 if view.open else (LOCKPICK_SECONDS if kit.lockpick else KEY_SECONDS)
			opening *= 1.0 + 0.15 * (view.level - 2)
			var work := opening + BOX_SECONDS
			var travel := 1.35 * walk
			var rate := Box.PACKS * view.multiplier / (work + travel)
			if rate > best:
				best = rate
				_choose(out, Trip.HAND_BOX, view, 1.0, work, travel, rate)
			if kit.vacuum_boxes and kit.bag >= Run.BOX_BAG_SLOTS:
				var amount := minf(floorf(view.boxes), floorf(float(kit.bag) / Run.BOX_BAG_SLOTS))
				work = opening + BOX_SECONDS + amount * 4.0
				rate = amount * Box.PACKS * view.multiplier / (work + _travel(kit, walk, work))
				if rate > best:
					best = rate
					_choose(out, Trip.VACUUM_BOXES, view, amount, work, _travel(kit, walk, work), rate)
	return out


## Il giro di chi compra che guadagna di più al secondo, con `money` centesimi e posto nei macchinari per
## altre `room` bustine.
static func best_purchase(kit: Kit, views: Array[View], money: float, room: float) -> Choice:
	var best := 0.0
	var out := Choice.new()
	var value := pack_value()
	for view in views:
		var walk := 2.0 * view.distance / kit.speed + 2.0
		for boxes in [true, false]:
			var stock := floorf(view.boxes if boxes else view.packs)
			var packs := Box.PACKS if boxes else 1
			var price: float = Balance.shared().pack_prices[mini(view.level, 5)] * (1.0 - kit.discount) \
					* (Box.PRICE_IN_PACKS if boxes else 1)
			var gain: float = packs * value * view.multiplier - price
			var amount := minf(stock, minf(floorf(money / price), maxf(1.0, floorf(room / packs))))
			if amount < 1.0 or gain <= 0.0:
				continue
			var work := 25.0
			var travel := walk / 2.0
			if not kit.shelf:
				amount = minf(amount, kit.hands if boxes or kit.hands > 1 else 1)
				work = amount * (5.0 if boxes else 1.5) + 12.0
				travel = walk
			if amount * gain / (work + travel) > best:
				best = amount * gain / (work + travel)
				var kind := Trip.BUY_BOXES if boxes else Trip.BUY_PACKS
				if kit.shelf:
					kind = Trip.BUY_SHELF_BOXES if boxes else Trip.BUY_SHELF
				_choose(out, kind, view, amount, work, travel, best)
	return out


static func _choose(out: Choice, kind: Trip, view: View, amount: float, work: float, travel: float,
		worth: float) -> void:
	out.kind = kind
	out.view = view
	out.amount = amount
	out.work = work
	out.travel = travel
	out.worth = worth


## Quanto si cammina o si aspetta per un giro: coi corrieri si consegna sul posto appena ne torna uno.
static func _travel(kit: Kit, walk: float, work: float) -> float:
	if kit.courier_seconds <= 0.0:
		return walk
	return minf(walk, maxf(PAUSE_SECONDS, kit.courier_seconds - work))


## Quante bustine al secondo si aspirano davvero nel negozio `view`, con `packs` sugli scaffali: quelle
## nel cono, poi ci si sposta. Gli scaffali prendono metà del pavimento.
static func _suction(kit: Kit, view: View, packs: float) -> float:
	var in_cone := 2.0 * packs / view.area * PI * kit.vacuum_range * kit.vacuum_range / 6.0
	var rate := in_cone / (in_cone / kit.vacuum_rate + kit.vacuum_range / 3.0) if in_cone > 0.5 else 0.3
	return rate * minf(0.95, DUTY[view.level - 1] * kit.vacuum_duty)


## Quanto costa in secondi lanciare una granata e scappare.
static func grenade_seconds(kit: Kit) -> float:
	return 8.0 + 60.0 / kit.speed + 15.0 * kit.grenade_noise


## I negozi di `views` dal più al meno conveniente per una granata.
static func grenade_order(kit: Kit, views: Array[View]) -> Array[View]:
	var out := views.duplicate()
	out.sort_custom(func(a: View, b: View) -> bool: return _blast(kit, a) > _blast(kit, b))
	return out


static func _blast(kit: Kit, view: View) -> float:
	var stock := view.packs + (view.boxes * Box.PACKS if kit.grenade_boxes or view.open else 0.0)
	return stock * view.mixed * GrenadeHaul.share(kit.grenade_radius, view.area)


# --- la stima di una giornata -------------------------------------------------------------

## Quanto incassa in media un giorno chi ha `kit`, in centesimi, tolte le spese al bancone.
static func income(kit: Kit, money := 1e15) -> float:
	var views := _fresh(kit)
	var spent := 0.0
	var packs := {}
	if kit.buys:
		spent = _estimate_shopping(kit, views, packs, money)
	else:
		_estimate_theft(kit, views, packs)
	var out := _estimate_sales(kit, packs) - spent
	if kit.fair and not kit.buys:
		# La Fiera c'è un giorno su sette.
		views = _fresh(kit)
		views.append(_fair())
		packs = {}
		_estimate_theft(kit, views, packs)
		out += (_estimate_sales(kit, packs) - out) / Run.DAYS_PER_WEEK
	return out


static func _fresh(kit: Kit) -> Array[View]:
	var out: Array[View] = []
	for view in kit.views:
		out.append(view.copy())
	return out


static func _fair() -> View:
	var out := View.new()
	out.shop = Run.FAIR
	out.level = 6
	out.packs = Run.FAIR_DATA.packs
	out.full = out.packs
	out.boxes = Run.FAIR_DATA.boxes
	out.multiplier = Balance.shared().set_multipliers[CardSetData.FAIR_LEVEL]
	out.mixed = out.multiplier
	out.distance = distance(Run.FAIR)
	out.area = Run.FAIR_DATA.size.x * Run.FAIR_DATA.size.y
	return out


static func _estimate_theft(kit: Kit, views: Array[View], packs: Dictionary) -> void:
	if kit.thieves > 0:
		var each := kit.thieves * kit.thief_rate * kit.minutes * (1.0 - kit.thief_caught) / kit.views.size()
		for view in views:
			if view.shop == Run.FAIR:
				continue
			var taken := minf(each, view.packs)
			if kit.leader:
				taken += (view.packs - taken) * (1.0 - pow(1.0 - GrenadeHaul.share(
						Balance.shared().mini_grenade_radius, view.area), float(kit.thieves) / kit.views.size()))
			view.packs -= taken
			_add(packs, view.mixed, taken)
	var left := kit.minutes * 60.0 * 0.96
	if kit.grenades > 0:
		var throws := kit.grenades
		for view in grenade_order(kit, views):
			if throws == 0 or left < grenade_seconds(kit):
				break
			throws -= 1
			left -= grenade_seconds(kit)
			var part := GrenadeHaul.share(kit.grenade_radius, view.area)
			_add(packs, view.mixed, view.packs * part)
			view.packs *= 1.0 - part
			if kit.grenade_boxes:
				_add(packs, view.multiplier, view.boxes * part * Box.PACKS)
				view.boxes *= 1.0 - part
				view.open = true
			view.packs *= 1.0 - 0.12 * kit.grenade_noise
	var kept: float = 1.0 - kit.profile.caught * 0.5
	while left > 5.0:
		var trip := best_trip(kit, views)
		if trip.kind == Trip.NONE:
			break
		var part := minf(1.0, left / (trip.work + trip.travel))
		left -= trip.work + trip.travel
		var amount := trip.amount * part
		if trip.kind == Trip.HAND_BOX or trip.kind == Trip.VACUUM_BOXES:
			trip.view.boxes -= trip.amount
			trip.view.open = true
			_add(packs, trip.view.multiplier, amount * kept * Box.PACKS)
		else:
			trip.view.packs -= trip.amount
			_add(packs, trip.view.multiplier if trip.kind == Trip.HAND else trip.view.mixed, amount * kept)


static func _estimate_shopping(kit: Kit, views: Array[View], packs: Dictionary, money: float) -> float:
	var left := kit.minutes * 60.0 * 0.96
	var room := capacity(kit)
	var spent := 0.0
	while left > 5.0 and room >= 1.0:
		var trip := best_purchase(kit, views, money - spent, room)
		if trip.kind == Trip.NONE:
			break
		left -= trip.work + trip.travel
		var boxes := trip.kind == Trip.BUY_BOXES or trip.kind == Trip.BUY_SHELF_BOXES
		var amount := trip.amount
		spent += amount * Balance.shared().pack_prices[mini(trip.view.level, 5)] * (1.0 - kit.discount) \
				* (Box.PRICE_IN_PACKS if boxes else 1)
		if boxes:
			trip.view.boxes -= amount
			amount *= Box.PACKS
		else:
			trip.view.packs -= amount
		room -= amount
		_add(packs, trip.view.multiplier, amount)
	return spent


static func _add(packs: Dictionary, multiplier: float, amount: float) -> void:
	packs[multiplier] = packs.get(multiplier, 0.0) + amount


## Quante bustine si aprono in un giorno, tra macchinari e mani.
static func capacity(kit: Kit) -> float:
	return kit.machine_packs(kit.evening() + kit.opening() * 0.5) + kit.opening() * kit.manual_per_minute


## Quanto si incassa dalle bustine `packs` (quante per ogni moltiplicatore), in centesimi.
static func _estimate_sales(kit: Kit, packs: Dictionary) -> float:
	var total := 0.0
	for multiplier: float in packs:
		total += packs[multiplier]
	var minutes := kit.minutes + kit.evening() + kit.opening()
	var by_machine := minf(total, kit.machine_packs(kit.evening() + kit.opening()))
	var room := by_machine + minf(total - by_machine, kit.opening() * kit.manual_per_minute)
	var opened := room
	var sealed := 0.0
	var classes: Array = []
	var order := packs.keys()
	order.sort()
	order.reverse()
	counts()
	for multiplier: float in order:
		var here := minf(room, packs[multiplier])
		room -= here
		sealed += (packs[multiplier] - here) * Balance.shared().pack_prices[1] * multiplier \
				* Balance.shared().sealed_pack_share
		for rarity in _counts.size():
			if here > 0.0:
				classes.append([_values[rarity] * multiplier, here * _counts[rarity], rarity])
	classes.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var gross := 0.0
	var shown := kit.displays * YourShopSales.DISPLAY_SLOTS * 1.0
	var sold := minf(shown, kit.customers * kit.minutes * 2.0)
	var share := sold / shown if shown > 0.0 else 0.0
	var copies := kit.plan.duplicators * kit.copy_rate * minutes
	for one: Array in classes:
		# La saturazione: i due set di ogni livello hanno `RARITY_COUNTS` carte diverse.
		var alike: float = one[1] / (2.0 * CardSetData.RARITY_COUNTS[3][one[2]])
		var price: float = one[0] * maxf(Balance.shared().saturation_floor,
				1.0 - Balance.shared().saturation_step * maxf(0.0, alike - 1.0) / 2.0)
		var displayed := minf(shown, one[1])
		shown -= displayed
		gross += displayed * share * one[0] * Balance.shared().customer_markup
		gross += (one[1] - displayed * share) * price * (1.0 + kit.wholesale)
		if one[2] >= CardSetData.Rarity.RARE:
			var copied := minf(copies, one[1])
			copies -= copied
			gross += copied * price * kit.copy_chance * kit.copy_quality * (1.0 + kit.wholesale)
	gross += sealed * (1.0 + kit.wholesale)
	if kit.plan.automatic:
		return gross
	# Senza Centralina i veicoli partono solo di sera: quello che non ci sta aspetta.
	var load := opened * Pack.CARD_COUNT + total - opened
	var evening := kit.evening() + kit.opening()
	var carried := kit.vehicles * kit.vehicle_slots * (1.0 + evening * 60.0 / kit.vehicle_seconds)
	return gross * minf(1.0, carried / maxf(1.0, load))
