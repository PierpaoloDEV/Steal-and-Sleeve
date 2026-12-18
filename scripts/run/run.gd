class_name Run
extends RefCounted
## Tutta la partita in un solo oggetto di dati (SPEC §12.2).
## Le scene non cambiano mai questi campi da sole: chiedono un'azione al Run.

## Posti nelle tasche all'inizio (SPEC §3.3); giacca, cappotto e borsone li alzeranno.
const BASE_POCKET_SLOTS := 4

## Tick eseguiti dall'inizio della partita.
var tick_count := 0
## Le bustine in tasca, rubate o comprate.
var pockets: Array[Pack] = []
var pocket_slots := BASE_POCKET_SLOTS
## I negozi della città, nell'ordine in cui sono stati aperti.
var shops: Array[RunShop] = []


## Fa avanzare la simulazione di un tick (1/10 di secondo di gioco).
func advance_tick() -> void:
	tick_count += 1


## Apre un negozio con la scorta piena e ne restituisce l'indice in `shops`.
func add_shop(data: ShopData) -> int:
	shops.append(RunShop.new(data))
	return shops.size() - 1


func pockets_full() -> bool:
	return pockets.size() >= pocket_slots


## Se la bustina al posto `spot` del negozio `shop` si può rubare adesso.
func can_steal(shop: int, spot: int) -> bool:
	return shop >= 0 and shop < shops.size() and shops[shop].has_pack(spot) and not pockets_full()


## Furto riuscito (SPEC §3.5 B): la bustina lascia lo scaffale e va in tasca.
## Restituisce false, senza cambiare niente, se non si può.
func steal_pack(shop: int, spot: int) -> bool:
	if not can_steal(shop, spot):
		return false
	shops[shop].take(spot)
	pockets.append(Pack.new())
	return true
