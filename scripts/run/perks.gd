class_name Perks
extends RefCounted
## Cosa danno al giocatore i potenziamenti comprati (SPEC §9.1, §9.3): ogni effetto è un numero
## letto dal livello che il Run ha di quel potenziamento. Chi gioca lo chiede qui (il giocatore
## la velocità, il negozio la barra del furto, il commesso il sospetto), così le regole stanno
## in un posto solo e si provano senza scene.

## La barra del furto di base (§3.5 B) e quanto la accorcia ogni livello di Mani veloci (§9.1).
const BASE_STEAL_SECONDS := 0.8
const QUICK_HANDS_FACTOR := 0.85
## Gli Occhiali speciali fanno vedere i coni di controllori e telecamere da questo livello (§9.1.3).
const GLASSES_FOR_GUARDS := 3
## Due tasche in più per livello di Giacca (§9.1).
const POCKETS_PER_JACKET := 2
## La velocità di ogni tier di Scarpe, dalle ciabatte alle scarpe a razzo (§9.1.1).
const SHOE_SPEEDS: Array[float] = [1.0, 1.15, 1.30, 1.50, 1.75, 2.0]
## Il tier da cui lo scatto dura di più (corsa professionali) e quanto dura (§9.1.1, §10.1).
const LONG_SPRINT_TIER := 3
const BASE_SPRINT_SECONDS := 2.5
const LONG_SPRINT_SECONDS := 4.0
## Il tier col saltello in più (con le molle) e la spinta del salto con e senza (§9.1.1).
const SPRING_TIER := 4
const BASE_JUMP := 4.2
const SPRING_JUMP := 5.6
## Fin dove arrivano i Guanti calamita, livello per livello (§9.1.4), in metri.
const MAGNET_RANGES: Array[float] = [0.0, 3.0, 5.0, 8.0]
## Scarpe silenziose: il sospetto in periferia sale a questa frazione (§9.1).
const SILENT_PERIPHERY := 0.5
## Faccia d'angelo: il sospetto cala tante volte più in fretta (§9.1).
const ANGEL_FALL := 2.0
## Parlantina: −10% per livello sugli acquisti al bancone (§9.1); Saldi del giovedì −30% il
## giovedì, sommati (§9.3).
const SMOOTH_TALK_DISCOUNT := 0.10
const THURSDAY_DISCOUNT := 0.30
const THURSDAY := 3
## Oggetti in mano: uno, dieci col Carrello della spesa (§3.3, §9.1).
const HANDS := 1
const CART_HANDS := 10
## Scontrino falso: la probabilità di cavartela senza richiamo dopo un flagrante (§9.1).
const FAKE_RECEIPT_CHANCE := 0.5
## Prendere la chiave della vetrinetta è un furto più lento: tante volte la barra normale (§3.6).
const KEY_FACTOR := 2.5
## Con un box in mano si va al 60%: è ingombrante (§3.6).
const BOX_SPEED := 0.6
## L'Aspiratore (§3.8 A), livello per livello dal primo acquisto: fin dove arriva, in metri, quante
## bustine al secondo e quanti posti ha il sacco.
const VACUUM_RANGES: Array[float] = [1.5, 2.5, 4.0, 6.0, 9.0]
const VACUUM_RATES: Array[float] = [2.0, 4.0, 8.0, 15.0]
const VACUUM_BAGS: Array[int] = [10, 25, 60, 150, 400]
## Quante volte più in fretta sale il sospetto in periferia mentre aspiri, col Silenziatore meno.
const VACUUM_NOISES: Array[float] = [3.0, 2.0, 1.5]
## La Granata risucchiatutto (§3.8 B), livello per livello: raggio del vortice in metri, cariche al
## giorno e fin dove la sentono commessi e controllori (all'inizio tutto il negozio, alla fine
## nessuno).
const GRENADE_RADII: Array[float] = [3.0, 5.0, 8.0, 12.0, 18.0]
const GRENADE_CHARGES: Array[int] = [1, 2, 3, 5, 8, 12]
const GRENADE_HEARD_FROM: Array[float] = [INF, 12.0, 8.0, 4.0, 0.0]
## La Banda (§3.8 C): bustine al minuto di ogni ladro con la Banda addestrata, e la probabilità che
## in una giornata si faccia beccare con la Banda furtiva.
const THIEF_RATES: Array[int] = [3, 6, 10, 15]
const THIEF_CAUGHT_CHANCES: Array[float] = [0.20, 0.10, 0.05]
## Corriere e droni (§9.5.1), livello per livello: quanti sono, secondi di andata e ritorno e quanti
## box porta ognuno oltre alle tasche. Dopo il Drone cargo ogni livello dà un drone in più e il 10% di
## tempo in meno.
const COURIER_COUNTS: Array[int] = [1, 1, 1, 2, 3]
const COURIER_SECONDS: Array[float] = [75.0, 45.0, 20.0, 15.0, 10.0]
const COURIER_BOXES: Array[int] = [1, 2, 1, 2, 4]
const COURIER_TRIP_FACTOR := 0.9
## Sveglia presto (§9.3): mezzo minuto di giornata in più per livello.
const ALARM_TICKS := 30 * TickClock.TICKS_PER_SECOND


## Quanti secondi dura la barra del furto: 0,8 s meno il 15% per ogni livello di Mani veloci,
## che valgono anche per i Guanti calamita (§9.1.4).
static func steal_seconds(run: Run) -> float:
	return BASE_STEAL_SECONDS * pow(QUICK_HANDS_FACTOR, _level(run, "quick_hands"))


## Quanti secondi dura la barra per prendere la chiave della vetrinetta (§3.6).
static func key_seconds(run: Run) -> float:
	return steal_seconds(run) * KEY_FACTOR


## Quante tasche: le 4 di partenza (§3.3), due per livello di Giacca e quelle della Fodera doppia,
## che vanno oltre il massimo della Giacca (§9.8).
static func pocket_slots(run: Run) -> int:
	var lining := PrestigeBonuses.LINING_ID
	return Run.BASE_POCKET_SLOTS + POCKETS_PER_JACKET * _level(run, "jacket") \
			+ PrestigeBonuses.find(lining).amount(run.prestige.level(lining))


## Quanto dura una giornata, in tick: 4 minuti più mezzo per livello di Sveglia presto.
static func day_ticks(run: Run) -> int:
	return Run.BASE_DAY_TICKS + ALARM_TICKS * _level(run, "early_alarm")


## Quanto sale in fretta il sospetto e quanto arrivano lontano i coni in questa città (§9.8).
static func suspicion_rise(run: Run) -> float:
	return DifficultyCurve.shared().suspicion(run.city) if run != null else 1.0


static func cone_range(run: Run) -> float:
	return DifficultyCurve.shared().cones(run.city) if run != null else 1.0


## La velocità di camminata e corsa rispetto alle ciabatte, col tier di Scarpe comprato.
static func speed_factor(run: Run) -> float:
	return SHOE_SPEEDS[mini(_level(run, "shoes"), SHOE_SPEEDS.size() - 1)]


## Quanto rallenta quello che hai in mano: un box fa andare al 60% (§3.6), nel Borsone no.
static func load_factor(run: Run) -> float:
	return BOX_SPEED if run != null and not run.boxes_in_hand().is_empty() else 1.0


## Quanti secondi dura uno scatto da pieno: di più dalle scarpe da corsa professionali.
static func sprint_seconds(run: Run) -> float:
	return LONG_SPRINT_SECONDS if _level(run, "shoes") >= LONG_SPRINT_TIER else BASE_SPRINT_SECONDS


## La spinta del salto: un po' di più con le scarpe con le molle.
static func jump_velocity(run: Run) -> float:
	return SPRING_JUMP if _level(run, "shoes") >= SPRING_TIER else BASE_JUMP


## Fin dove si ruba coi Guanti calamita, in metri; 0 senza.
static func magnet_range(run: Run) -> float:
	return MAGNET_RANGES[mini(_level(run, "magnet_gloves"), MAGNET_RANGES.size() - 1)]


## Quanto sale il sospetto in periferia rispetto al normale: meno con le Scarpe silenziose.
static func periphery_rise(run: Run) -> float:
	return SILENT_PERIPHERY if _level(run, "silent_shoes") > 0 else 1.0


## Quanto in fretta cala il sospetto rispetto al normale: di più con la Faccia d'angelo.
static func suspicion_fall(run: Run) -> float:
	return ANGEL_FALL if _level(run, "angel_face") > 0 else 1.0


## Lo sconto al bancone adesso, da 0 a 0,6: Parlantina, più i Saldi del giovedì il giovedì.
static func counter_discount(run: Run) -> float:
	var discount := SMOOTH_TALK_DISCOUNT * _level(run, "smooth_talk")
	if _level(run, "thursday_sale") > 0 and run.weekday() == THURSDAY:
		discount += THURSDAY_DISCOUNT
	return discount


## Il prezzo al bancone di qualcosa che costa `full` centesimi, con lo sconto di adesso,
## arrotondato al centesimo.
static func counter_price(run: Run, full: int) -> int:
	return roundi(full * (1.0 - counter_discount(run)))


## Quanti oggetti fisici si portano in mano insieme (bustine da comprare, box).
static func hands(run: Run) -> int:
	return CART_HANDS if _level(run, "shopping_cart") > 0 else HANDS


## Quanti box si nascondono nel Borsone, che così non contano come "in mano" (§3.6).
static func hidden_boxes(run: Run) -> int:
	return 1 if _level(run, "duffel_bag") > 0 else 0


## Se col Grimaldello si aprono le vetrinette senza chiave (§9.1).
static func has_lockpick(run: Run) -> bool:
	return _level(run, "lockpick") > 0


## Se la Soffiata dice ogni mattina dov'è la chiave di un negozio (§9.3).
static func has_tip_off(run: Run) -> bool:
	return _level(run, "tip_off") > 0


## Il livello degli Occhiali speciali (§9.1.3): 0 senza, poi cono diretto, periferia,
## controllori e telecamere.
static func glasses(run: Run) -> int:
	return _level(run, "special_glasses")


## Il livello del Radar delle rare (§9.1.2); 0 senza.
static func radar(run: Run) -> int:
	return _level(run, "rare_radar")


## La probabilità che lo Scontrino falso ti salvi da un richiamo; 0 senza.
static func receipt_chance(run: Run) -> float:
	return FAKE_RECEIPT_CHANCE if _level(run, "fake_receipt") > 0 else 0.0


## Se hai l'Aspiratore (§3.8 A).
static func has_vacuum(run: Run) -> bool:
	return _level(run, "vacuum") > 0


## Fin dove aspira, in metri; 0 senza Aspiratore.
static func vacuum_range(run: Run) -> float:
	return VACUUM_RANGES[mini(_level(run, "vacuum_range"), VACUUM_RANGES.size() - 1)] \
			if has_vacuum(run) else 0.0


## Quante bustine aspira al secondo; 0 senza Aspiratore.
static func vacuum_rate(run: Run) -> float:
	return VACUUM_RATES[mini(_level(run, "vacuum_power"), VACUUM_RATES.size() - 1)] \
			if has_vacuum(run) else 0.0


## Quanti posti ha il sacco, che si sommano alle tasche; 0 senza Aspiratore.
static func bag_slots(run: Run) -> int:
	return VACUUM_BAGS[mini(_level(run, "vacuum_bag"), VACUUM_BAGS.size() - 1)] \
			if has_vacuum(run) else 0


## Quante volte più in fretta sale il sospetto di chi ti ha in periferia mentre aspiri.
static func vacuum_noise(run: Run) -> float:
	return VACUUM_NOISES[mini(_level(run, "vacuum_silencer"), VACUUM_NOISES.size() - 1)]


## Se il Bocchettone largo aspira anche i box.
static func vacuums_boxes(run: Run) -> bool:
	return has_vacuum(run) and _level(run, "vacuum_wide") > 0


## Se hai la Granata risucchiatutto (§3.8 B).
static func has_grenade(run: Run) -> bool:
	return _level(run, "grenade") > 0


## Il raggio del vortice, in metri; 0 senza granata.
static func grenade_radius(run: Run) -> float:
	return GRENADE_RADII[_level(run, "grenade_radius")] if has_grenade(run) else 0.0


## Quante granate si lanciano al giorno; 0 senza.
static func grenade_charges(run: Run) -> int:
	return GRENADE_CHARGES[_level(run, "grenade_charges")] if has_grenade(run) else 0


## Fin dove si sente la granata, in metri: ovunque senza Granata silenziosa, 0 se non la sente
## nessuno.
static func grenade_heard_from(run: Run) -> float:
	return GRENADE_HEARD_FROM[_level(run, "grenade_silent")]


## Se il Risucchio potenziato rompe il vetro delle vetrinette chiuse e prende anche i loro box.
static func grenade_breaks_glass(run: Run) -> bool:
	return _level(run, "grenade_power") > 0


## Quanti ladri hai assunto (§3.8 C).
static func thieves(run: Run) -> int:
	return _level(run, "thief")


## Quante bustine al minuto ruba ogni ladro.
static func thief_rate(run: Run) -> int:
	return THIEF_RATES[_level(run, "gang_training")]


## La probabilità che un ladro si faccia beccare in una giornata.
static func thief_caught_chance(run: Run) -> float:
	return THIEF_CAUGHT_CHANCES[_level(run, "gang_stealth")]


## Se col Capobanda ogni ladro ha la sua mini-granata al giorno.
static func has_gang_leader(run: Run) -> bool:
	return _level(run, "gang_leader") > 0


## Il tier di Corriere e droni: 0 senza, 1 bicicletta, 2 motorino, 3 Drone, 4 Sciame, 5 Drone cargo;
## poi i livelli infiniti.
static func courier_tier(run: Run) -> int:
	return _level(run, "courier")


## Quanti corrieri o droni hai.
static func couriers(run: Run) -> int:
	var tier := courier_tier(run)
	return COURIER_COUNTS[mini(tier, COURIER_COUNTS.size()) - 1] + _extra_drones(tier) if tier > 0 else 0


## Quanti box porta ognuno in un viaggio, oltre a tutto quello che hai in tasca e nel sacco.
static func courier_boxes(run: Run) -> int:
	var tier := courier_tier(run)
	return COURIER_BOXES[mini(tier, COURIER_BOXES.size()) - 1] if tier > 0 else 0


## Quanti tick dura un viaggio di andata e ritorno, almeno uno; 0 senza corrieri.
static func courier_trip_ticks(run: Run) -> int:
	var tier := courier_tier(run)
	if tier == 0:
		return 0
	var seconds := COURIER_SECONDS[mini(tier, COURIER_SECONDS.size()) - 1] \
			* pow(COURIER_TRIP_FACTOR, _extra_drones(tier))
	return maxi(1, roundi(seconds * TickClock.TICKS_PER_SECOND))


## I livelli comprati oltre il Drone cargo.
static func _extra_drones(tier: int) -> int:
	return maxi(0, tier - COURIER_COUNTS.size())


static func _level(run: Run, id: String) -> int:
	return run.upgrade_level(id) if run != null else 0
