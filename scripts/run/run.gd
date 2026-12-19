class_name Run
extends RefCounted
## Tutta la partita in un solo oggetto di dati (SPEC §12.2).
## Le scene non cambiano mai questi campi da sole: chiedono un'azione al Run.

## Posti nelle tasche all'inizio (SPEC §3.3); giacca, cappotto e borsone li alzeranno.
const BASE_POCKET_SLOTS := 4
## I negozi da svaligiare all'inizio della partita (§3.1), di livello 1 (§9.4).
const STARTING_SHOPS := 2
const STARTING_SHOP_DATA := preload("res://data/shops/shop_level_1.tres")

## Tick eseguiti dall'inizio della partita.
var tick_count := 0
## I soldi, in centesimi di euro: all'inizio 0 (SPEC §8). Mai sotto zero: niente debiti.
var money := 0
## Le bustine in tasca, rubate o comprate.
var pockets: Array[Pack] = []
var pocket_slots := BASE_POCKET_SLOTS
## I negozi della città, nell'ordine in cui sono stati aperti.
var shops: Array[RunShop] = []
## La bustina afferrata per comprarla (SPEC §3.5 A), non ancora pagata; null a mani vuote.
## Si porta un oggetto per volta: con qualcosa in mano non si afferra né si ruba altro.
var held: Pack = null
## Da quale negozio e da quale posto viene la bustina in mano: lì si paga e lì torna.
var held_shop := -1
var held_spot := -1
## Quante volte oggi sei stato cacciato da un negozio: la prima cacciata della giornata ha la
## scena completa, le altre quella lampo (§4.2).
var ejections_today := 0


## Una partita nuova (§3.1): niente soldi e i negozi di partenza in città.
static func new_game() -> Run:
	var run := Run.new()
	for i in STARTING_SHOPS:
		run.add_shop(STARTING_SHOP_DATA)
	return run


## Una giornata nuova: i richiami si azzerano e i negozi da cui eri stato cacciato
## riaprono anche per te (§4.3).
func begin_day() -> void:
	for shop in shops:
		shop.reset_strikes()
	ejections_today = 0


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
	return _hands_free_for(shop, spot)


## Furto riuscito (SPEC §3.5 B): la bustina lascia lo scaffale e va in tasca.
## Restituisce false, senza cambiare niente, se non si può.
func steal_pack(shop: int, spot: int) -> bool:
	if not can_steal(shop, spot):
		return false
	shops[shop].take(spot)
	pockets.append(Pack.new())
	return true


## Se la bustina al posto `spot` del negozio `shop` si può afferrare per comprarla.
## Come per il furto servono le mani libere e un posto in tasca, dove finirà pagata.
func can_grab(shop: int, spot: int) -> bool:
	return _hands_free_for(shop, spot)


## Afferra la bustina per portarla al bancone (SPEC §3.5 A): lascia lo scaffale e resta in mano.
## Restituisce false, senza cambiare niente, se non si può.
func grab_pack(shop: int, spot: int) -> bool:
	if not can_grab(shop, spot):
		return false
	shops[shop].take(spot)
	held = Pack.new()
	held_shop = shop
	held_spot = spot
	return true


## Rimette la bustina in mano al suo posto sullo scaffale. False a mani vuote.
func put_back_held() -> bool:
	if held == null:
		return false
	shops[held_shop].put_back(held_spot)
	_empty_hands()
	return true


## Quanto costa al bancone la bustina in mano, in centesimi; 0 a mani vuote.
func held_price() -> int:
	return shops[held_shop].data.pack_price if held != null else 0


## Se al bancone del negozio `shop` si può pagare adesso la bustina in mano.
func can_pay(shop: int) -> bool:
	return held != null and held_shop == shop and money >= held_price() and not pockets_full()


## Paga al bancone (SPEC §3.5 A): scala i soldi e la bustina va in tasca col segno "comprata".
## Restituisce false, senza cambiare niente, se non si può: senza soldi non si paga.
func pay_held(shop: int) -> bool:
	if not can_pay(shop):
		return false
	money -= held_price()
	held.paid = true
	pockets.append(held)
	_empty_hands()
	return true


## Colto in flagrante nel negozio `shop` (SPEC §4.2, §4.3): +1 richiamo del negozio.
## Le bustine in tasca restano tue; quella che stavi rubando non ha mai lasciato lo
## scaffale. Al terzo richiamo sei cacciato: il negozio resta chiuso per te fino a fine
## giornata, né rubare né comprare, e la bustina afferrata per comprarla torna sullo scaffale.
## Restituisce false, senza cambiare niente, se i richiami sono già tutti presi.
func catch_red_handed(shop: int) -> bool:
	if shop < 0 or shop >= shops.size() or not shops[shop].add_strike():
		return false
	if shops[shop].strikes >= RunShop.MAX_STRIKES:
		shops[shop].banned = true
		ejections_today += 1
		if held != null and held_shop == shop:
			put_back_held()
	return true


## Se oggi sei stato cacciato dal negozio `shop`.
func is_banned(shop: int) -> bool:
	return shop >= 0 and shop < shops.size() and shops[shop].banned


func _hands_free_for(shop: int, spot: int) -> bool:
	return held == null and shop >= 0 and shop < shops.size() and shops[shop].has_pack(spot) \
			and not pockets_full() and not shops[shop].banned


func _empty_hands() -> void:
	held = null
	held_shop = -1
	held_spot = -1
