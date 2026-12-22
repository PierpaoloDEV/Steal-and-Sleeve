class_name Couriers
extends RefCounted
## Corriere e droni (SPEC §9.5.1): quanti ne hai e tra quanto torna ognuno. È un conto alla rovescia
## dentro il tick, senza scene: il carico è nel Deposito appena glielo dai (`Run.hand_over`), e il
## tempo di andata e ritorno dice solo quando quel corriere è di nuovo disponibile. Quelli che si
## vedono per strada (`StreetCouriers`) recitano questi viaggi. La sera non c'è nessuno.

## I tick che mancano al ritorno di ognuno; 0 se è lì con te.
var trips: Array[int] = []


## La mattina: ci sono tutti.
func begin_day(run: Run) -> void:
	trips.clear()
	trips.resize(Perks.couriers(run))
	trips.fill(0)


## La sera vanno tutti a casa.
func end_day() -> void:
	trips.clear()


func advance_tick() -> void:
	for i in trips.size():
		trips[i] = maxi(0, trips[i] - 1)


## Se il numero `index` è lì con te.
func is_free(index: int) -> bool:
	return index >= 0 and index < trips.size() and trips[index] == 0


## Il primo che è lì con te; -1 se sono tutti in viaggio, o non ne hai.
func next_free() -> int:
	return trips.find(0)


## Tra quanti tick torna il primo; 0 se ce n'è già uno con te, o non ne hai.
func ticks_to_next() -> int:
	return trips.min() if not trips.is_empty() else 0


## I viaggi di `list` per la partita `run`, già coi suoi potenziamenti. I dati sbagliati segnano
## `data`.
static func from_list(data: SaveReader, list: Array, run: Run) -> Couriers:
	var out := Couriers.new()
	for item: Variant in list:
		if (item is float or item is int) and item == floorf(item) \
				and item >= 0 and item <= Perks.courier_trip_ticks(run):
			out.trips.append(int(item))
		else:
			data.fail()
	if out.trips.size() > Perks.couriers(run):
		data.fail()
	return out
