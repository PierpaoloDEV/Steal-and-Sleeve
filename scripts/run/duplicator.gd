class_name Duplicator
extends RefCounted
## Come lavorano i Duplicatori di carte (SPEC §6.8), dai potenziamenti comprati (§9.6): la
## "fotocopiatrice" che a volte fa una copia della carta che riceve.
## - **Ogni originale** ha `chance` di essere copiato, e una volta sola: dopo il primo passaggio
##   ha il segno "già fotocopiata" (`Card.duplicated`). Le copie e gli originali già fotocopiati
##   passano e basta (`Card.can_be_copied`).
## - **La copia** ha il timbro "COPIA", vale `quality` del valore dell'originale (`Market`), non
##   entra nell'album e perde le varianti, salvo l'Inchiostro olografico (`holo_ink`), che tiene
##   olografica e Full art. Nell'1% dei casi esce stampata male: un Errore di stampa (§7.2).
## - **La velocità** (`rate`) è in carte al minuto per Duplicatore.
## La fortuna viene dal generatore della partita (`Run.rng`), salvato con lei (§6.7).

## Quante copie escono stampate male (§6.8).
const MISPRINT_CHANCE := 0.01

var chance := Balance.shared().duplicator_chances[0]
var quality := Balance.shared().duplicator_qualities[0]
var rate := Balance.shared().duplicator_rates[0]
var holo_ink := false
var misprint_chance := MISPRINT_CHANCE
var rng: RandomNumberGenerator


## Il Duplicatore coi livelli comprati: `chance_level` di probabilità, `quality_level` di
## qualità, `speed_level` di velocità e l'Inchiostro olografico se `p_holo_ink`. Tira i dadi
## con `p_rng`.
static func of_levels(chance_level: int, quality_level: int, speed_level: int, p_holo_ink: bool,
		p_rng: RandomNumberGenerator) -> Duplicator:
	var duplicator := Duplicator.new()
	var balance := Balance.shared()
	duplicator.chance = Balance.at(balance.duplicator_chances, chance_level)
	duplicator.quality = Balance.at(balance.duplicator_qualities, quality_level)
	duplicator.rate = Balance.at(balance.duplicator_rates, speed_level)
	duplicator.holo_ink = p_holo_ink
	duplicator.rng = p_rng
	return duplicator


## Fotocopia `card`, se si può: ora è "già fotocopiata". Restituisce la copia, o null se la
## fortuna non c'è stata o la carta non si può copiare (e allora non cambia niente).
func copy_of(card: Card) -> Card:
	if not card.can_be_copied():
		return null
	card.duplicated = true
	if rng.randf() >= chance:
		return null
	var copy := card.photocopy(holo_ink)
	if rng.randf() < misprint_chance:
		copy.misprint = rng.randi_range(Card.Misprint.NAME, Card.Misprint.ART) as Card.Misprint
	return copy
