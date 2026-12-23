class_name VisionCone
extends Node3D
## Gli occhi di un osservatore (SPEC §4.1): un cono diretto e, attorno, la periferia.
## Va messo all'altezza degli occhi, figlio della testa: il cono segue la testa, che si gira
## prima del corpo. Conta solo dove guarda in orizzontale; se l'osservatore guarda in basso
## (telefono, cassa) chi lo comanda abbassa `reach` e il cono si accorcia.
## Muri, scaffali e bancone fermano la vista: il raggio va dagli occhi alla testa del bersaglio,
## così accovacciato sei coperto anche dalle cose basse, che in piedi non ti coprono.

enum Zone { NONE, PERIPHERY, DIRECT }

## Strati fisici che fermano la vista: muri, scaffali, bancone, corpi.
const SIGHT_MASK := 1

## Cono diretto: ampiezza in gradi e lunghezza in metri (valori base del commesso).
@export var direct_angle := 60.0
@export var direct_range := 6.0
## Periferia: l'anello attorno al cono diretto.
@export var periphery_angle := 140.0
@export var periphery_range := 9.0
## Più vicino di così non vede: il punto cieco sotto una telecamera (§4.4).
@export var blind_range := 0.0
## Quanto si allungano cono e periferia nelle città più difficili (§9.8).
var stretch := 1.0
## Quanto della lunghezza conta adesso, da 0,3 (guarda in basso) a 1.
var reach := 1.0


## In quale zona cade `target` (la testa del bersaglio), linea di vista compresa.
## `exclude` sono i corpi che non fermano la vista (il bersaglio, l'osservatore stesso).
func zone_of(target: Vector3, exclude: Array[RID] = []) -> Zone:
	var zone := zone_in_shape(global_position, forward(), target, reach)
	if zone == Zone.NONE or not can_see(target, exclude):
		return Zone.NONE
	return zone


## Se niente si mette in mezzo tra gli occhi e `target`.
func can_see(target: Vector3, exclude: Array[RID] = []) -> bool:
	if not is_inside_tree():
		return false
	var query := PhysicsRayQueryParameters3D.create(global_position, target, SIGHT_MASK, exclude)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


## Dove guarda, in orizzontale.
func forward() -> Vector3:
	var f := -global_basis.z
	f.y = 0.0
	return f.normalized() if f.length_squared() > 1e-6 else Vector3.FORWARD


## La zona di `target` guardando da `eyes` verso `look` (orizzontale), senza ostacoli.
func zone_in_shape(eyes: Vector3, look: Vector3, target: Vector3, p_reach: float) -> Zone:
	var to := target - eyes
	to.y = 0.0
	var distance := to.length()
	if distance < blind_range:
		return Zone.NONE
	if distance < 1e-4:
		return Zone.DIRECT
	var angle := rad_to_deg(look.angle_to(to))
	if angle <= direct_angle / 2.0 and distance <= direct_range * stretch * p_reach:
		return Zone.DIRECT
	if angle <= periphery_angle / 2.0 and distance <= periphery_range * stretch * p_reach:
		return Zone.PERIPHERY
	return Zone.NONE
