class_name Upgrades
extends RefCounted
## Dove si trovano i potenziamenti (SPEC §9): una risorsa `UpgradeData` per id in
## `data/upgrades/`. L'elenco è scritto qui, non letto dalla cartella, così funziona anche nel
## gioco esportato; un test controlla che ogni file della cartella ci sia.
## Le espansioni del retrobottega (§6.1) stanno qui accanto perché sono loro ad aprire i gruppi.

const DIR := "res://data/upgrades/"
## Tutti i potenziamenti della scheda Potenziamenti del tablet. L'ordine non conta per il
## tablet, che li mette dal meno caro; è quello in cui si leggono i dati.
const IDS: Array[String] = ["jacket", "quick_hands", "shoes", "silent_shoes", "duffel_bag",
		"smooth_talk", "shopping_cart", "angel_face", "lockpick", "fake_receipt", "whole_shelf",
		"magnet_gloves", "special_glasses", "rare_radar", "vacuum", "vacuum_range", "vacuum_power",
		"vacuum_bag", "vacuum_silencer", "vacuum_wide", "grenade",
		"grenade_radius", "grenade_charges", "grenade_power", "grenade_silent",
		"early_alarm", "thursday_sale", "tip_off", "thief", "gang_training",
		"gang_stealth", "gang_leader", "courier",
		"unpacker", "unpacker_speed", "sleight", "online_catalog", "your_shop", "vehicle",
		"second_vehicle", "wholesale_contacts", "coin", "disguise", "new_shop", "shop_level", "fair",
		"duplicator_chance", "duplicator_quality", "duplicator_speed", "holo_ink",
		"robot_arm_speed", "overclock"]
## Il potenziamento che il banco da lavoro legge come `Run.sleight_level` (§6.2).
const SLEIGHT_ID := "sleight"
## I consumabili (§9.1): si comprano uno alla volta e si usano.
const COIN_ID := "coin"
const DISGUISE_ID := "disguise"
## Il Catalogo online (§6.3): la scheda Ferramenta del tablet funziona ovunque, non solo al
## bancone della Ferramenta.
const ONLINE_CATALOG_ID := "online_catalog"
## Tutto lo scaffale (§3.5), che apre la sua schermata al bancone.
const WHOLE_SHELF_ID := "whole_shelf"
## Gli sbustatori assunti e la loro scala di velocità (§6.5, §9.6), letti dalla simulazione.
const UNPACKER_ID := "unpacker"
const UNPACKER_SPEED_ID := "unpacker_speed"
## Il Duplicatore di carte (§6.8, §9.6): probabilità, qualità della copia, velocità e
## Inchiostro olografico. Si comprano solo se hai un Duplicatore.
const DUPLICATOR_CHANCE_ID := "duplicator_chance"
const DUPLICATOR_QUALITY_ID := "duplicator_quality"
const DUPLICATOR_SPEED_ID := "duplicator_speed"
const HOLO_INK_ID := "holo_ink"
## I bracci meccanici Mk2 e Mk3, per tutti i bracci, e l'Overclock di bracci e linee (§9.6): si
## comprano solo se hai i macchinari.
const ARM_SPEED_ID := "robot_arm_speed"
const OVERCLOCK_ID := "overclock"
## La vendita all'ingrosso (§9.2): la scala dei veicoli, il gemello e i Contatti, che alzano
## del 5% a livello quello che paga il grossista.
const VEHICLE_ID := "vehicle"
const SECOND_VEHICLE_ID := "second_vehicle"
const WHOLESALE_CONTACTS_ID := "wholesale_contacts"
const WHOLESALE_BONUS_PER_LEVEL := 5
## I negozi della strada (§9.4): "Nuovo negozio" ha un livello per negozio aperto oltre ai due di
## partenza; "Potenzia un negozio" è una riga sola che si apre con un pulsante per negozio, e il
## suo prezzo dipende dal negozio scelto (`Run.level_up_shop`).
const NEW_SHOP_ID := "new_shop"
## Il tuo negozio (§5.4, §9.7): da "Apri il bancone" a Boutique, letto da `YourShopSales`.
const YOUR_SHOP_ID := "your_shop"
const SHOP_LEVEL_ID := "shop_level"
## Il negozio speciale (§9.4): la domenica monta il tendone della Fiera in piazza.
const FAIR_ID := "fair"

## Il Capannone (§6.1): da qui in poi ogni espansione ("Capannone +1…") costa ×5 la precedente.
const WAREHOUSE := 6
const WAREHOUSE_GROWTH := 5
## Le espansioni non finiscono mai per chi gioca: l'ultima costa più di mille miliardi di euro. Un
## tetto serve perché la città ha un bordo (`City`) e i conti restino esatti.
const MAX_BACKROOM := 14
## Quanto costa espandere il retrobottega al livello indicato, in centesimi (§8.2, §8.3).
const BACKROOM_PRICES := {2: 100_00, 3: 500_00, 4: 15_000_00, 5: 90_000_00, 6: 4_000_000_00}

static var _loaded := {}


## Il potenziamento `id`; null se non esiste.
static func find(id: String) -> UpgradeData:
	if _loaded.has(id):
		return _loaded[id]
	if not IDS.has(id):
		return null
	var data := load(DIR + id + ".tres") as UpgradeData
	if data != null and data.id == id:
		_loaded[id] = data
		return data
	return null


## Tutti i potenziamenti, nell'ordine di `IDS`.
static func all() -> Array[UpgradeData]:
	var out: Array[UpgradeData] = []
	for id in IDS:
		var data := find(id)
		if data != null:
			out.append(data)
	return out


## Quanto costa espandere il retrobottega dal livello `from` al successivo; 0 se non si può.
static func expansion_price(from: int) -> int:
	var next := from + 1
	if next <= WAREHOUSE:
		return BACKROOM_PRICES.get(next, 0)
	if next > MAX_BACKROOM:
		return 0
	var price: int = BACKROOM_PRICES[WAREHOUSE]
	for i in next - WAREHOUSE:
		price *= WAREHOUSE_GROWTH
	return price
