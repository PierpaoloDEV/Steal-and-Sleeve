class_name Balance
extends Resource
## Le leve del bilanciamento (SPEC §8.1): i numeri che decidono quanto si ruba, si apre e si incassa,
## tutti in un posto solo, `data/balance.tres`, così si tara il gioco senza toccare il codice. I prezzi
## dei potenziamenti, dei macchinari e le scorte dei negozi stanno accanto alle loro cose, in
## `data/upgrades/`, `data/machines/` e `data/shops/`; quanto è più dura ogni città dopo la prima è in
## `DifficultyCurve`. Dopo aver cambiato qualcosa si rilancia il simulatore (`tools/balance_sim`).
## Gli elenchi vanno livello per livello, dal primo.

const PATH := "res://data/balance.tres"

@export_group("Obiettivo ed espansioni")
## Quanto costa la villa nella prima città, in centesimi (§2.1).
@export var villa_price := 6_000_000_000
## Quanto costa espandere il retrobottega al livello indicato, dal 2 al Capannone, in centesimi
## (§8.2, §8.3); dopo, ogni espansione costa `warehouse_growth` volte la precedente.
@export var backroom_prices: Dictionary[int, int] = {}
@export var warehouse_growth := 5

@export_group("Giornata")
## Quanto dura una giornata, in secondi (§3.2), e quanto l'allunga ogni livello di Sveglia presto (§9.3).
@export var day_seconds := 240
@export var alarm_seconds := 30

@export_group("Furto a mano")
## La barra del furto di base (§3.5 B) e quanto la accorcia ogni livello di Mani veloci (§9.1).
@export var steal_seconds := 0.8
@export var quick_hands_factor := 0.85
## Le tasche di partenza (§3.3) e quelle in più per livello di Giacca (§9.1).
@export var pocket_slots := 4
@export var jacket_pockets := 2
## La velocità di ogni tier di Scarpe, dalle ciabatte alle scarpe a razzo (§9.1.1).
@export var shoe_speeds: Array[float] = []
## Fin dove arrivano i Guanti calamita (§9.1.4), in metri; il primo è senza.
@export var magnet_ranges: Array[float] = []

@export_group("Acquisti")
## Quanto toglie al bancone ogni livello di Parlantina (§9.1) e quanto i Saldi del giovedì (§9.3).
@export var smooth_talk_discount := 0.10
@export var thursday_discount := 0.30

@export_group("Aspiratore")
## L'Aspiratore (§3.8 A) dal primo acquisto: fin dove arriva, in metri, quante bustine al secondo,
## quanti posti ha il sacco e quante volte più in fretta fa salire il sospetto in periferia.
@export var vacuum_ranges: Array[float] = []
@export var vacuum_rates: Array[float] = []
@export var vacuum_bags: Array[int] = []
@export var vacuum_noises: Array[float] = []

@export_group("Granata")
## La Granata risucchiatutto (§3.8 B): raggio del vortice in metri, cariche al giorno e fin dove la
## sentono commessi e controllori (all'inizio tutto il negozio, alla fine nessuno).
@export var grenade_radii: Array[float] = []
@export var grenade_charges: Array[int] = []
@export var grenade_heard_from: Array[float] = []

@export_group("Banda e corrieri")
## La Banda (§3.8 C): bustine al minuto di ogni ladro con la Banda addestrata, la probabilità che in
## una giornata si faccia beccare con la Banda furtiva e il raggio della mini-granata del Capobanda.
@export var thief_rates: Array[int] = []
@export var thief_caught_chances: Array[float] = []
@export var mini_grenade_radius := 3.0
## Corriere e droni (§9.5.1): quanti sono, secondi di andata e ritorno e quanti box porta ognuno oltre
## alle tasche. Dopo il Drone cargo ogni livello dà un drone in più e il tempo si moltiplica per
## `courier_trip_factor`.
@export var courier_counts: Array[int] = []
@export var courier_seconds: Array[float] = []
@export var courier_boxes: Array[int] = []
@export var courier_trip_factor := 0.9

@export_group("Retrobottega")
## Bustine al minuto per sbustatore a ogni tier di "Velocità sbustatori", per braccio meccanico (Mk1,
## Mk2, Mk3) e per linea automatica (§9.6).
@export var unpack_rates: Array[int] = []
@export var arm_rates: Array[int] = []
@export var line_rate := 300
## Il Duplicatore (§6.8): probabilità di copia, quanto vale la copia sull'originale e carte al minuto.
@export var duplicator_chances: Array[float] = []
@export var duplicator_qualities: Array[float] = []
@export var duplicator_rates: Array[int] = []

@export_group("Carte")
## Il valore base di ogni rarità nel set base, in centesimi (§7.2).
@export var rarity_values: Array[int] = []
## Quanto vale un set rispetto al set base e quanto costa una sua bustina in centesimi, per livello di
## chi lo vende; 7 è la Fiera (§7.1).
@export var set_multipliers: Dictionary[int, float] = {}
@export var pack_prices: Dictionary[int, int] = {}

@export_group("Vendita")
## La scala dei veicoli (§5.2), tier per tier: posti e secondi di viaggio. Dopo l'ultimo ogni
## Astronave +1 ha `vehicle_plus_growth` volte i posti.
@export var vehicle_slots: Array[int] = []
@export var vehicle_trip_seconds: Array[int] = []
@export var vehicle_plus_growth := 1.5
## Quanto paga il grossista per la merce sigillata, sul prezzo in negozio (§5.2), e i punti percentuali
## in più per livello di Contatti all'ingrosso (§9.2).
@export var sealed_pack_share := 0.4
@export var sealed_box_share := 0.45
@export var wholesale_bonus := 5
## La saturazione al grossista (§7.3): quanto toglie ogni copia uguale e sotto quanto non scende.
@export var saturation_step := 0.01
@export var saturation_floor := 0.4
## Il tuo negozio (§5.4), da bancone chiuso a Boutique: espositori e clienti al minuto; quanto pagano
## sul prezzo di mercato un cliente e il Riccone.
@export var displays: Array[int] = []
@export var customers_per_minute: Array[int] = []
@export var customer_markup := 1.3
@export var rich_markup := 2.0

@export_group("Casinò")
## Quanto può arrivare a moltiplicare in tutto il timbro dorato di una carta (§3.11).
@export var stamp_cap := 36.0

static var _shared: Balance


## Il valore al livello `level` di `list`; oltre l'ultimo resta l'ultimo.
static func at(list: Array, level: int) -> Variant:
	return list[clampi(level, 0, list.size() - 1)]


## Il bilanciamento del gioco.
static func shared() -> Balance:
	if _shared == null:
		_shared = load(PATH) as Balance
	return _shared


## Quanto dura una giornata senza Sveglia presto, in tick.
func day_ticks() -> int:
	return day_seconds * TickClock.TICKS_PER_SECOND


## Quanti tick aggiunge ogni livello di Sveglia presto.
func alarm_ticks() -> int:
	return alarm_seconds * TickClock.TICKS_PER_SECOND
