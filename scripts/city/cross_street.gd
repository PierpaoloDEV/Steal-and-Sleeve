class_name CrossStreet
extends Node3D
## Una delle due nuove vie (SPEC §3.1): la Via delle fumetterie, a nord a metà della strada
## principale, e la Galleria, a sud vicino alla collina, con in fondo la piazza della Fiera.
## Finché il Run la tiene chiusa si vede solo la recinzione "Lavori in corso" all'imbocco. Da quando
## è aperta c'è un nastro con i palloncini, che si spezza la prima volta che ci passi.
## Un passaggio stretto tra i lotti della strada principale porta alla via vera, coi suoi 6 lotti, 3 per
## lato: i numeri vanno dal più vicino all'incrocio al più lontano, così "Nuovo negozio" li riempie
## in quest'ordine. Nelle traverse non c'è nessuno Scivolo.
## L'aspetto sta nelle scene visive; qui ci sono la pianta, il nastro e che cosa si vede.

const LOTS := 6
## Metà della via da facciata a facciata.
const HALF := 5.0
## Dove comincia la via vera, oltre gli edifici dietro i lotti della strada principale (dal centro strada).
const START := 55.5
## Da una fila di lotti alla successiva: 20 m più il vicoletto.
const ROW_STEP := 22.0
## La piazza della Fiera, in fondo alla Galleria: dove finisce la via, dov'è la facciata del
## tendone e dove finisce la piazza.
const SQUARE_Z := 121.5
const FAIR_FRONT_Z := 132.0
const SQUARE_END := 165.0
## Dalla strada principale la via si vede solo stando davanti all'imbocco: entro tanti metri.
const SEEN_FROM := 5.0
## Il nastro si spezza in tanti secondi, coi palloncini che volano via.
const SNAP_SECONDS := 0.5
const FLY_SECONDS := 5.0
const FLY_HEIGHT := 25.0

## Lungo la strada principale, da che parte va (-1 nord, +1 sud) e fin dove arriva.
const X: Array[float] = [59.0, 105.0]
const SIDE: Array[float] = [-1.0, 1.0]
const END: Array[float] = [SQUARE_Z, SQUARE_END]
const SCENES: Array[PackedScene] = [
	preload("res://scenes/city/visual/comics_street.tscn"),
	preload("res://scenes/city/visual/gallery_street.tscn"),
]
const FRONTS: Array[PackedScene] = [
	preload("res://scenes/city/visual/comics_front.tscn"),
	preload("res://scenes/city/visual/gallery_front.tscn"),
]
const RIBBON_SCENE := preload("res://scenes/city/visual/opening_ribbon.tscn")

var which := Run.CrossStreets.COMICS
var run: Run
## Il nastro da spezzare; null se la via è chiusa o ci sei già passato.
var ribbon: Node3D
var scenery: Node3D

var _roadworks: Node3D
var _was_open := false


func setup(p_run: Run, p_which: Run.CrossStreets) -> void:
	run = p_run
	which = p_which
	scenery = SCENES[which].instantiate()
	scenery.name = "Scenery"
	add_child(scenery)
	_roadworks = scenery.get_node("Roadworks")
	(scenery.get_node("Passage") as Node3D).visible = false
	see(false)
	sync()


## Il centro della facciata del lotto `n` (da 0) della via `street`, sul marciapiede.
static func lot_front(street: int, n: int) -> Vector3:
	@warning_ignore("integer_division")
	var along := START + City.LOT_WIDTH / 2.0 + (n / 2) * ROW_STEP
	return Vector3(X[street], 0, SIDE[street] * along) + lot_inward(n) * HALF


## Verso dove si entra nel lotto `n`: a ovest o a est della via, alternati.
static func lot_inward(n: int) -> Vector3:
	return Vector3.LEFT if n % 2 == 0 else Vector3.RIGHT


## Dove va il tendone della Fiera, grande `size`: in piazza, con la facciata verso la Galleria.
static func fair_transform(size: Vector2) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI), Vector3(X[Run.CrossStreets.GALLERY], 0,
			FAIR_FRONT_Z + size.y / 2.0 + Shop.WALL_THICKNESS))


## Quanto `point` è addentro alla traversa `street`, dal centro della strada principale; negativo
## dall'altra parte.
static func depth(street: int, point: Vector3) -> float:
	return point.z * SIDE[street]


## Se `point` è nel passaggio o nella via `street`, piazza e lotti compresi.
static func contains(street: int, point: Vector3) -> bool:
	var deep := depth(street, point)
	if deep <= City.STREET_HALF or deep > END[street]:
		return false
	return absf(point.x - X[street]) <= (HALF + City.LOT_DEPTH if deep > START else City.CROSS_STREET_WIDTH / 2.0)


## Il punto della via `street` più vicino a `point` dove si può stare in piedi per strada, a `gap`
## metri dai muri.
static func clamp_to_street(street: int, point: Vector3, gap: float) -> Vector3:
	var deep := clampf(depth(street, point), City.STREET_HALF, END[street] - gap)
	var half := HALF if deep > START + gap else City.CROSS_STREET_WIDTH / 2.0
	if deep > SQUARE_Z:
		half = 25.0
		# Il tendone, quando c'è, è di Fiera: davanti resta la piazza.
		deep = minf(deep, FAIR_FRONT_Z - gap)
	return Vector3(clampf(point.x, X[street] - half + gap, X[street] + half - gap), point.y,
			deep * SIDE[street])


func is_open() -> bool:
	return run.is_cross_street_open(which)


## Rimette la via in pari col Run: la recinzione sparisce la mattina che si apre, e il nastro c'è
## finché non lo spezzi. Vero se si è aperta adesso.
func sync() -> bool:
	if _was_open or not is_open():
		return false
	_was_open = true
	_roadworks.queue_free()
	_roadworks = null
	(scenery.get_node("Passage") as Node3D).visible = true
	if not run.ribbons_cut[which]:
		ribbon = RIBBON_SCENE.instantiate()
		ribbon.name = "Ribbon"
		ribbon.position = Vector3(X[which], 0, SIDE[which] * City.STREET_HALF)
		add_child(ribbon)
	return true


## Il giocatore è in `at`: se passa il nastro, lo spezza. Vero solo quella volta.
func pass_through(at: Vector3) -> bool:
	if ribbon == null or not contains(which, at) or not run.cut_ribbon(which):
		return false
	_snap(ribbon)
	ribbon = null
	return true


## Se da `at` la via vera (oltre il passaggio) si può vedere: ci sei dentro o sei davanti
## all'imbocco. Da tutto il resto della città la coprono gli edifici.
func is_seen_from(at: Vector3) -> bool:
	return is_open() and (contains(which, at) or absf(at.x - X[which]) <= SEEN_FROM)


## Mostra o nasconde la via vera, per non disegnarla quando la coprono gli edifici.
func see(seen: bool) -> void:
	(scenery.get_node("Beyond") as Node3D).visible = seen


## Le due metà del nastro cadono lungo i paletti e i palloncini volano via.
func _snap(cut: Node3D) -> void:
	(cut.get_node("Bow") as Node3D).visible = false
	var tween := create_tween().set_parallel()
	tween.tween_property(cut.get_node("Left"), "rotation:z", -PI / 2.0, SNAP_SECONDS) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.tween_property(cut.get_node("Right"), "rotation:z", PI / 2.0, SNAP_SECONDS) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	for balloons: Node3D in cut.get_node("Balloons").get_children():
		tween.tween_property(balloons, "position", balloons.position
				+ Vector3(signf(balloons.position.x) * 3.0, FLY_HEIGHT, 0), FLY_SECONDS) \
				.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tween.chain().tween_callback(cut.queue_free)
