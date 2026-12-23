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
## Da una fila di lotti alla successiva: 20 m più i 2 m di palazzine che le separano.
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

## Le facciate delle palazzine (`Palazzine`): di quanto sporgono dagli edifici di bordo che coprono, dietro
## la recinzione di quanto rientrano, fin dove arriva il passaggio tra i lotti della strada, dov'è il filo
## dei suoi muri dal centro e quanto sono alti.
const SKIN := 0.1
const PLUG_BACK := 0.6
const PASSAGE_WALL := 1.655
const PASSAGE_WALL_THICKNESS := 0.35
const PASSAGE_TOP: Array[float] = [3.2, 3.6]
## Le palazzine sul lato della piazza verso la via: quanto sono profonde, per stare tra la piazza e
## l'ultimo Megastore, e fin dove arrivano dal centro della via.
const SQUARE_HOUSES := 1.4
const SQUARE_HALF := 26.0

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


func setup(p_run: Run, p_which: Run.CrossStreets, theme: CityTheme) -> void:
	run = p_run
	which = p_which
	scenery = SCENES[which].instantiate()
	scenery.name = "Scenery"
	add_child(scenery)
	_roadworks = scenery.get_node("Roadworks")
	(scenery.get_node("Passage") as Node3D).visible = false
	_build_houses(theme)
	see(false)
	sync()


## Le palazzine che non cambiano: finché la via è chiusa una riempie l'imbocco dietro la recinzione,
## poi si vede il passaggio con le case sopra i suoi muri, e in fondo la via.
func _build_houses(theme: CityTheme) -> void:
	var plug := Palazzine.new(theme, 200 + which)
	plug.name = "Plug"
	plug.position.z = -PLUG_BACK
	plug.row(-City.CROSS_STREET_WIDTH / 2.0, City.CROSS_STREET_WIDTH / 2.0, Vector2i(3, 3), true)
	_roadworks.add_child(plug.finish())
	var passage := scenery.get_node("Passage")
	var beyond := scenery.get_node("Beyond")
	var half := City.CROSS_STREET_WIDTH / 2.0
	for side: float in [-1.0, 1.0]:
		var inward := Vector3(side, 0, 0)
		# Lungo i muri del passaggio, poi tra gli edifici in fondo ai lotti della strada.
		var turn := SIDE[which] * side
		var over := _house_row(passage, theme, "Over%d" % side, X[which] + side * PASSAGE_WALL, 0.0, inward)
		var ends := Vector2(City.STREET_HALF, City.BACK_Z) * turn
		over.above(minf(ends.x, ends.y), maxf(ends.x, ends.y), PASSAGE_TOP[which], 1, true, PASSAGE_WALL_THICKNESS)
		over.finish()
		var inner := _house_row(beyond, theme, "Inner%d" % side, X[which] + side * (half - SKIN), 0.0, inward)
		ends = Vector2(City.BACK_Z, START) * turn
		inner.cover(minf(ends.x, ends.y), maxf(ends.x, ends.y)).finish()
		# Le due spalle dove la via si allarga.
		var shoulder := _house_row(beyond, theme, "Shoulder%d" % side, X[which], SIDE[which] * (START + SKIN),
				Vector3(0, 0, -SIDE[which]))
		var out := side * SIDE[which]
		shoulder.cover(minf(out * half, out * HALF), maxf(out * half, out * HALF)).finish()
		if which == Run.CrossStreets.GALLERY:
			var square := _house_row(beyond, theme, "SquareHouses%d" % side, X[which], SQUARE_Z, Vector3.FORWARD)
			square.row(minf(side * HALF, side * SQUARE_HALF), maxf(side * HALF, side * SQUARE_HALF), Vector2i(3, 3),
					true, SQUARE_HOUSES)
			square.finish()


func _house_row(parent: Node, theme: CityTheme, row_name: String, x: float, z: float, inward: Vector3) -> Palazzine:
	var out := Palazzine.new(theme, hash([which, row_name]))
	out.name = row_name.replace("-1", "West").replace("1", "East")
	out.transform = Transform3D(City.facing(inward), Vector3(x, 0, z))
	parent.add_child(out)
	return out


## Il centro della facciata del lotto `n` (da 0) della via `street`, sul marciapiede.
static func lot_front(street: int, n: int) -> Vector3:
	@warning_ignore("integer_division")
	var along := START + City.LOT_WIDTH / 2.0 + (n / 2) * ROW_STEP
	return Vector3(X[street], 0, SIDE[street] * along) + lot_inward(n) * HALF


## Dove comincia e finisce il tratto di via del lotto `n`, dal centro della strada principale: le file si
## toccano, e in fondo alla Galleria cominciano le palazzine della piazza.
static func lot_ends(street: int, n: int) -> Vector2:
	@warning_ignore("integer_division")
	var row := n / 2
	var center := START + City.LOT_WIDTH / 2.0 + row * ROW_STEP
	@warning_ignore("integer_division")
	var last := row == LOTS / 2 - 1
	var end := SQUARE_Z - (SQUARE_HOUSES if street == Run.CrossStreets.GALLERY else 0.0)
	return Vector2(START if row == 0 else center - City.LOT_REACH, end if last else center + City.LOT_REACH)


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
