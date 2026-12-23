class_name Fleet
extends RefCounted
## I veicoli di vendita nel garage (SPEC §5.2, §5.3): il veicolo e, col potenziamento, il suo
## **gemello**, sempre dello stesso tier.
## - **Si carica un veicolo alla volta** (`current`): il Nastro al veicolo riempie quello; quando
##   parte, passa all'altro se è in garage. Se sono in viaggio tutti e due, il nastro aspetta.
## - **La Centralina** fa partire da sola, dentro il tick, ogni veicolo che rispetta le regole
##   (`rules`), di giorno e di sera.
## - Le partenze avvenute restano in `departed` (indici dei veicoli) finché la scena non le
##   prende per farle vedere; non si salvano.

var vehicles: Array[Vehicle] = [Vehicle.new()]
## Il veicolo che si sta caricando, come indice in `vehicles`.
var loading := 0
var rules := ShippingRules.new()
## Gli incassi delle partenze automatiche non ancora presi da `take_departures`, insieme a
## quale veicolo è partito: `[[indice, incasso]…]`.
var departed: Array[Array] = []
## Quanto dell'ultimo incasso (di `depart` o di `advance_tick`) viene da merce comprata (§3.5).
var bought_income := 0


## Il veicolo che si sta caricando.
func current() -> Vehicle:
	return vehicles[loading]


## Tutti i veicoli diventano del tier `tier` (il gemello migliora insieme al primo, §5.2).
func set_tier(tier: int) -> void:
	for vehicle in vehicles:
		vehicle.set_tier(tier)


## Quanti veicoli ci sono: 1, o 2 col Secondo veicolo. Il nuovo arriva vuoto, dello stesso tier.
func set_count(count: int) -> void:
	while vehicles.size() < count:
		var twin := Vehicle.new()
		twin.set_tier(vehicles[0].tier)
		vehicles.append(twin)


## Il Nastro al veicolo carica `goods` sul veicolo che si sta caricando, se è in garage e ha
## posto. False se non entra: il nastro aspetta.
func load_goods(goods: Goods) -> bool:
	_pick_loading()
	return current().load_goods(goods)


## Il veicolo `index` parte e vende (§5.2). Restituisce l'incasso, coi Contatti all'ingrosso
## (`bonus`); 0 se non è partito.
func depart(index: int, market: Market, bonus := 0) -> int:
	bought_income = 0
	if index < 0 or index >= vehicles.size():
		return 0
	var earned := vehicles[index].depart(market, bonus)
	bought_income = vehicles[index].bought_income
	_pick_loading()
	return earned


## Un tick: i viaggi vanno avanti e, con la Centralina (`hub`), parte da solo ogni veicolo che
## rispetta le regole. Restituisce l'incasso delle partenze di questo tick.
func advance_tick(market: Market, hub: bool, bonus := 0) -> int:
	for vehicle in vehicles:
		vehicle.advance_tick()
	bought_income = 0
	_pick_loading()
	if not hub:
		return 0
	var total := 0
	var bought := 0
	for i in vehicles.size():
		if rules.should_depart(vehicles[i], market, bonus):
			var earned := depart(i, market, bonus)
			departed.append([i, earned])
			total += earned
			bought += bought_income
	bought_income = bought
	return total


## Le partenze automatiche da far vedere, `[[indice, incasso]…]`; poi si svuotano.
func take_departures() -> Array[Array]:
	var out := departed.duplicate()
	departed.clear()
	return out


## Se il veicolo che si stava caricando è partito, si carica il primo in garage.
func _pick_loading() -> void:
	if not current().is_away():
		return
	for i in vehicles.size():
		if not vehicles[i].is_away():
			loading = i
			return


func to_dict() -> Dictionary:
	return {
		"vehicles": vehicles.map(func(v: Vehicle) -> Dictionary: return v.to_dict()),
		"loading": loading,
		"rules": rules.to_dict(),
	}


## La flotta di `to_dict` coi veicoli al tier `tier`, riletta dal salvataggio. I dati sbagliati
## segnano `data`.
static func from_reader(data: SaveReader, tier: int) -> Fleet:
	var out := Fleet.new()
	out.vehicles.clear()
	for item: Variant in data.list("vehicles"):
		out.vehicles.append(Vehicle.from_reader(data.child(item), tier))
	out.loading = data.integer("loading")
	out.rules = ShippingRules.from_reader(data.child(data.optional("rules")))
	if out.vehicles.is_empty() or out.vehicles.size() > 2 or out.loading < 0 \
			or out.loading >= out.vehicles.size():
		data.fail()
		out.vehicles = [Vehicle.new()]
		out.loading = 0
	return out
