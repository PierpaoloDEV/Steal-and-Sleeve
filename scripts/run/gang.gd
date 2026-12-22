class_name Gang
extends RefCounted
## La Banda (SPEC §3.8 C): i ladri assunti che ogni giorno rubano da soli nei negozi aperti, dalla
## stessa scorta da cui rubi tu. È un timer dentro il tick, senza scene: chi si fa beccare, e
## quando, è deciso la mattina, e i ladri che si vedono (`ShopThieves`) recitano questi colpi.
## `bustine al giorno = ladri × ritmo × durata della giornata (min) × (1 − probabilità)`
## - **Il bottino** resta ai ladri fino a sera, poi finisce nel Deposito (`deliver`).
## - **Chi viene beccato** torna a casa a mani vuote: le sue bustine tornano sugli scaffali.
## - **Col Capobanda** ogni ladro che non si fa beccare lancia anche una mini-granata, che prende
##   solo bustine sfuse.
## La fortuna viene dal seed della partita e dal giorno, non da `Run.rng`: rifare la giornata non
## cambia i colpi, e assumere un ladro non cambia il resto.

const TICKS_PER_MINUTE := 60 * TickClock.TICKS_PER_SECOND
## La mini-granata del Capobanda: raggio del vortice, in metri.
const MINI_GRENADE_RADIUS := 3.0
## In che parte della giornata un ladro può essere beccato, e quando lancia la mini-granata: presto,
## così di solito arriva prima delle tue.
const CAUGHT_FROM := 0.25
const CAUGHT_TO := 0.95
const THROW_FROM := 0.1
const THROW_TO := 0.4


## Il colpo di un ladro nella giornata di oggi.
class Raid:
	## Il negozio dove ruba adesso: cambia solo se resta senza bustine.
	var shop := 0
	## Il posto della prossima bustina, dove il ladro che si vede va a mettersi.
	var next := 0
	## Quanto è già avanti verso la prima bustina, così i ladri non rubano tutti insieme.
	var head_start := 0
	## Quante bustine ha provato a prendere col suo ritmo, comprese quelle che non c'erano più.
	var tries := 0
	## A che tick della giornata viene beccato; -1 se oggi la fa franca.
	var caught_at := -1
	var caught := false
	## A che tick lancia la mini-granata; -1 se non ce l'ha o l'ha già lanciata.
	var throw_at := -1
	## Le bustine prese, come (negozio, posto): il contenuto lo sa il negozio fino al mattino.
	var loot: Array[Vector2i] = []
	## I posti svuotati dalla mini-granata, da far vedere. Non si salvano.
	var blast: Array[int] = []


## Un colpo per ladro, da stamattina a stasera.
var raids: Array[Raid] = []


## La mattina: ogni ladro va in un negozio, sparsi il più possibile, e si decide chi verrà beccato.
func begin_day(run: Run) -> void:
	raids.clear()
	var thieves := Perks.thieves(run)
	if thieves == 0 or run.shops.is_empty():
		return
	var dice := RandomNumberGenerator.new()
	dice.seed = hash([run.game_seed, run.city, run.day, "gang"])
	var order := range(run.shops.size())
	for i in range(order.size() - 1, 0, -1):
		var other := dice.randi_range(0, i)
		var swapped: int = order[i]
		order[i] = order[other]
		order[other] = swapped
	for i in thieves:
		var raid := Raid.new()
		raid.shop = order[i % order.size()]
		@warning_ignore("integer_division")
		raid.head_start = dice.randi_range(0, TICKS_PER_MINUTE / 2)
		raid.next = _next_spot(run.shops[raid.shop],
				dice.randi_range(0, run.shops[raid.shop].data.packs - 1))
		var caught_at := floori(run.day_ticks * dice.randf_range(CAUGHT_FROM, CAUGHT_TO))
		var throw_at := floori(run.day_ticks * dice.randf_range(THROW_FROM, THROW_TO))
		if dice.randf() < Perks.thief_caught_chance(run):
			raid.caught_at = caught_at
		elif Perks.has_gang_leader(run):
			raid.throw_at = throw_at
		raids.append(raid)


## Un tick di giorno, quando ne sono passati `elapsed` dall'apertura.
func advance_tick(run: Run, elapsed: int) -> void:
	for raid in raids:
		if raid.caught:
			continue
		if raid.caught_at >= 0 and elapsed >= raid.caught_at:
			_get_caught(run, raid)
			continue
		if raid.throw_at >= 0 and elapsed >= raid.throw_at:
			_throw(run, raid)
		@warning_ignore("integer_division")
		var due := (elapsed * Perks.thief_rate(run) + raid.head_start) / TICKS_PER_MINUTE
		while raid.tries < due:
			raid.tries += 1
			_steal(run, raid)


## A fine giornata il bottino finisce in `deposit` e i ladri vanno a casa. Restituisce quante
## bustine.
func deliver(run: Run, deposit: Array[Pack]) -> int:
	var count := 0
	for raid in raids:
		for from in raid.loot:
			deposit.append(run.shops[from.x].pack_at(from.y))
		count += raid.loot.size()
	raids.clear()
	return count


## Quanti ladri sono stati beccati oggi.
func caught_count() -> int:
	return raids.filter(func(r: Raid) -> bool: return r.caught).size()


## Prende la prossima bustina e sceglie quella dopo, lì accanto. Negozio vuoto: passa a un altro.
func _steal(run: Run, raid: Raid) -> void:
	if not _find_next(run, raid):
		return
	run.shops[raid.shop].take(raid.next)
	raid.loot.append(Vector2i(raid.shop, raid.next))
	_find_next(run, raid)


## La mini-granata: la stessa formula delle tue, sulle bustine più vicine al ladro.
func _throw(run: Run, raid: Raid) -> void:
	raid.throw_at = -1
	if not _find_next(run, raid):
		return
	var here := run.shops[raid.shop]
	var haul := GrenadeHaul.of(here.stock(), 0, MINI_GRENADE_RADIUS, here.data.size.x * here.data.size.y)
	for i in haul.packs:
		raid.next = _next_spot(here, raid.next)
		here.take(raid.next)
		raid.blast.append(raid.next)
		raid.loot.append(Vector2i(raid.shop, raid.next))
	_find_next(run, raid)


## Beccato: le sue bustine tornano ai loro posti e per oggi ha finito.
func _get_caught(run: Run, raid: Raid) -> void:
	raid.caught = true
	for from in raid.loot:
		run.shops[from.x].put_back(from.y)
	raid.loot.clear()


## Fa puntare `raid` a una bustina che c'è ancora, nel suo negozio o nel primo dopo che ne ha.
## False se in città non ne è rimasta nessuna.
func _find_next(run: Run, raid: Raid) -> bool:
	for i in run.shops.size():
		var shop := (raid.shop + i) % run.shops.size()
		var spot := _next_spot(run.shops[shop], raid.next)
		if spot >= 0:
			raid.shop = shop
			raid.next = spot
			return true
	return false


## Il primo posto con una bustina da `from` in poi, ricominciando dall'inizio; -1 se non ce ne sono.
static func _next_spot(shop: RunShop, from: int) -> int:
	for i in shop.data.packs:
		var spot := (from + i) % shop.data.packs
		if shop.has_pack(spot):
			return spot
	return -1


## I colpi in corso come dati semplici per il salvataggio; di sera non ce ne sono.
func to_list() -> Array:
	return raids.map(func(r: Raid) -> Dictionary: return {
		"shop": r.shop,
		"next": r.next,
		"head_start": r.head_start,
		"tries": r.tries,
		"caught_at": r.caught_at,
		"caught": r.caught,
		"throw_at": r.throw_at,
		"loot": r.loot.map(func(from: Vector2i) -> Array: return [from.x, from.y]),
	})


## La Banda di `to_list`, coi negozi `shops` già riletti. I dati sbagliati segnano `data`.
static func from_list(data: SaveReader, list: Array, shops: Array[RunShop]) -> Gang:
	var out := Gang.new()
	for item: Variant in list:
		var saved := data.child(item)
		var raid := Raid.new()
		raid.shop = saved.integer("shop")
		raid.next = saved.integer("next")
		raid.head_start = saved.integer("head_start")
		raid.tries = saved.integer("tries")
		raid.caught_at = saved.integer("caught_at")
		raid.caught = saved.boolean("caught")
		raid.throw_at = saved.integer("throw_at")
		if not _is_spot(shops, raid.shop, raid.next):
			data.fail()
		for from: Variant in saved.list("loot"):
			if from is Array and from.size() == 2 and (from[0] is float or from[0] is int) \
					and (from[1] is float or from[1] is int) \
					and _is_spot(shops, int(from[0]), int(from[1])):
				raid.loot.append(Vector2i(int(from[0]), int(from[1])))
			else:
				data.fail()
		out.raids.append(raid)
	return out


static func _is_spot(shops: Array[RunShop], shop: int, spot: int) -> bool:
	return shop >= 0 and shop < shops.size() and spot >= 0 and spot < shops[shop].data.packs
