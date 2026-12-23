class_name Perks
extends RefCounted
## Cosa danno al giocatore i potenziamenti comprati (SPEC §9.1, §9.3): ogni effetto è un numero
## letto dal livello che il Run ha di quel potenziamento. Chi gioca lo chiede qui (il giocatore
## la velocità, il negozio la barra del furto, il commesso il sospetto), così le regole stanno
## in un posto solo e si provano senza scene.

## Gli Occhiali speciali fanno vedere i coni di controllori e telecamere da questo livello (§9.1.3).
const GLASSES_FOR_GUARDS := 3
## Il tier da cui lo scatto dura di più (corsa professionali) e quanto dura (§9.1.1, §10.1).
const LONG_SPRINT_TIER := 3
const BASE_SPRINT_SECONDS := 2.5
const LONG_SPRINT_SECONDS := 4.0
## Il tier col saltello in più (con le molle) e la spinta del salto con e senza (§9.1.1).
const SPRING_TIER := 4
const BASE_JUMP := 4.2
const SPRING_JUMP := 5.6
## Scarpe silenziose: il sospetto in periferia sale a questa frazione (§9.1).
const SILENT_PERIPHERY := 0.5
## Faccia d'angelo: il sospetto cala tante volte più in fretta (§9.1).
const ANGEL_FALL := 2.0
## Parlantina: −10% per livello sugli acquisti al bancone (§9.1); Saldi del giovedì −30% il
## giovedì, sommati (§9.3).
const THURSDAY := 3
## Oggetti in mano: uno, dieci col Carrello della spesa (§3.3, §9.1).
const HANDS := 1
const CART_HANDS := 10
## Scontrino falso: la probabilità di cavartela senza richiamo dopo un flagrante (§9.1).
const FAKE_RECEIPT_CHANCE := 0.5
## Prendere la chiave della vetrinetta è un furto più lento: tante volte la barra normale (§3.6).
const KEY_FACTOR := 2.5
## Sfilare una bustina dalla tasca di chi gioca è più lento che prenderla dallo scaffale (§3.7).
const POCKET_FACTOR := 2.0
## Con un box in mano si va al 60%: è ingombrante (§3.6).
const BOX_SPEED := 0.6


## Quanti secondi dura la barra del furto: 0,8 s meno il 15% per ogni livello di Mani veloci,
## che valgono anche per i Guanti calamita (§9.1.4).
static func steal_seconds(run: Run) -> float:
	return Balance.shared().steal_seconds * pow(Balance.shared().quick_hands_factor, _level(run, "quick_hands"))


## Quanti secondi dura la barra per prendere la chiave della vetrinetta (§3.6).
static func key_seconds(run: Run) -> float:
	return steal_seconds(run) * KEY_FACTOR


## Quanti secondi dura la barra per sfilare la bustina dalla tasca di un giocatore (§3.7).
static func pocket_seconds(run: Run) -> float:
	return steal_seconds(run) * POCKET_FACTOR


## Quante tasche: le 4 di partenza (§3.3), due per livello di Giacca e quelle della Fodera doppia,
## che vanno oltre il massimo della Giacca (§9.8).
static func pocket_slots(run: Run) -> int:
	var lining := PrestigeBonuses.LINING_ID
	return Balance.shared().pocket_slots + Balance.shared().jacket_pockets * _level(run, "jacket") \
			+ PrestigeBonuses.find(lining).amount(run.prestige.level(lining))


## Quanto dura una giornata, in tick: 4 minuti più mezzo per livello di Sveglia presto.
static func day_ticks(run: Run) -> int:
	return Balance.shared().day_ticks() + Balance.shared().alarm_ticks() * _level(run, "early_alarm")


## Quanto sale in fretta il sospetto e quanto arrivano lontano i coni in questa città (§9.8).
static func suspicion_rise(run: Run) -> float:
	return DifficultyCurve.shared().suspicion(run.city) if run != null else 1.0


static func cone_range(run: Run) -> float:
	return DifficultyCurve.shared().cones(run.city) if run != null else 1.0


## La velocità di camminata e corsa rispetto alle ciabatte, col tier di Scarpe comprato.
static func speed_factor(run: Run) -> float:
	return Balance.at(Balance.shared().shoe_speeds, _level(run, "shoes"))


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
	return Balance.at(Balance.shared().magnet_ranges, _level(run, "magnet_gloves"))


## Quanto sale il sospetto in periferia rispetto al normale: meno con le Scarpe silenziose.
static func periphery_rise(run: Run) -> float:
	return SILENT_PERIPHERY if _level(run, "silent_shoes") > 0 else 1.0


## Quanto in fretta cala il sospetto rispetto al normale: di più con la Faccia d'angelo.
static func suspicion_fall(run: Run) -> float:
	return ANGEL_FALL if _level(run, "angel_face") > 0 else 1.0


## Lo sconto al bancone adesso, da 0 a 0,6: Parlantina, più i Saldi del giovedì il giovedì.
static func counter_discount(run: Run) -> float:
	var discount := Balance.shared().smooth_talk_discount * _level(run, "smooth_talk")
	if _level(run, "thursday_sale") > 0 and run.weekday() == THURSDAY:
		discount += Balance.shared().thursday_discount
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
	return Balance.at(Balance.shared().vacuum_ranges, _level(run, "vacuum_range")) \
			if has_vacuum(run) else 0.0


## Quante bustine aspira al secondo; 0 senza Aspiratore.
static func vacuum_rate(run: Run) -> float:
	return Balance.at(Balance.shared().vacuum_rates, _level(run, "vacuum_power")) \
			if has_vacuum(run) else 0.0


## Quanti posti ha il sacco, che si sommano alle tasche; 0 senza Aspiratore.
static func bag_slots(run: Run) -> int:
	return Balance.at(Balance.shared().vacuum_bags, _level(run, "vacuum_bag")) \
			if has_vacuum(run) else 0


## Quante volte più in fretta sale il sospetto di chi ti ha in periferia mentre aspiri.
static func vacuum_noise(run: Run) -> float:
	return Balance.at(Balance.shared().vacuum_noises, _level(run, "vacuum_silencer"))


## Se il Bocchettone largo aspira anche i box.
static func vacuums_boxes(run: Run) -> bool:
	return has_vacuum(run) and _level(run, "vacuum_wide") > 0


## Se hai la Granata risucchiatutto (§3.8 B).
static func has_grenade(run: Run) -> bool:
	return _level(run, "grenade") > 0


## Il raggio del vortice, in metri; 0 senza granata.
static func grenade_radius(run: Run) -> float:
	return Balance.shared().grenade_radii[_level(run, "grenade_radius")] if has_grenade(run) else 0.0


## Quante granate si lanciano al giorno; 0 senza.
static func grenade_charges(run: Run) -> int:
	return Balance.shared().grenade_charges[_level(run, "grenade_charges")] if has_grenade(run) else 0


## Fin dove si sente la granata, in metri: ovunque senza Granata silenziosa, 0 se non la sente
## nessuno.
static func grenade_heard_from(run: Run) -> float:
	return Balance.shared().grenade_heard_from[_level(run, "grenade_silent")]


## Se il Risucchio potenziato rompe il vetro delle vetrinette chiuse e prende anche i loro box.
static func grenade_breaks_glass(run: Run) -> bool:
	return _level(run, "grenade_power") > 0


## Quanti ladri hai assunto (§3.8 C).
static func thieves(run: Run) -> int:
	return _level(run, "thief")


## Quante bustine al minuto ruba ogni ladro.
static func thief_rate(run: Run) -> int:
	return Balance.shared().thief_rates[_level(run, "gang_training")]


## La probabilità che un ladro si faccia beccare in una giornata.
static func thief_caught_chance(run: Run) -> float:
	return Balance.shared().thief_caught_chances[_level(run, "gang_stealth")]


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
	return Balance.at(Balance.shared().courier_counts, tier - 1) + _extra_drones(tier) if tier > 0 else 0


## Quanti box porta ognuno in un viaggio, oltre a tutto quello che hai in tasca e nel sacco.
static func courier_boxes(run: Run) -> int:
	var tier := courier_tier(run)
	return Balance.at(Balance.shared().courier_boxes, tier - 1) if tier > 0 else 0


## Quanti tick dura un viaggio di andata e ritorno, almeno uno; 0 senza corrieri.
static func courier_trip_ticks(run: Run) -> int:
	var tier := courier_tier(run)
	if tier == 0:
		return 0
	var seconds: float = Balance.at(Balance.shared().courier_seconds, tier - 1) \
			* pow(Balance.shared().courier_trip_factor, _extra_drones(tier))
	return maxi(1, roundi(seconds * TickClock.TICKS_PER_SECOND))


## I livelli comprati oltre il Drone cargo.
static func _extra_drones(tier: int) -> int:
	return maxi(0, tier - Balance.shared().courier_counts.size())


static func _level(run: Run, id: String) -> int:
	return run.upgrade_level(id) if run != null else 0
