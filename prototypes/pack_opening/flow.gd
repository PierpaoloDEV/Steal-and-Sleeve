# PROTOTIPO USA E GETTA. Attrezzi comuni ai tre modi di aprire; il modo di aprire sta tutto nei figli.
class_name Flow extends Node3D

var m # main
var state := "wait"
var packs: Array = [] # nodi bustina
var loot: Array = [] # dati delle carte, 5 per bustina
var cards: Array = []
var t0 := 0

func begin() -> void:
	state = "wait"
	cards.clear()
	packs.clear()
	loot = m.take()
	t0 = Time.get_ticks_msec()
	_begin()

func finish() -> void: # tutto nel vassoio e avanti la prossima
	state = "wait"
	m.calm()
	for i in cards.size():
		m.to_tray(cards[i], i * 0.03)
	m.pack_done((Time.get_ticks_msec() - t0) / 1000.0, loot.size() / 5)
	var tw := create_tween()
	tw.tween_interval(0.16 / m.spd())
	tw.tween_callback(begin)

func make_pack(x := 0.0) -> Node3D:
	var p: Node3D = m.make_pack()
	add_child(p)
	p.transform = m.crate_xf()
	packs.append(p)
	return p

func commons() -> Array:
	return loot.filter(func(d): return not d.slot)

func rares() -> Array:
	return loot.filter(func(d): return d.slot)

func add(d: Dictionary, up: bool, xf: Transform3D) -> Node3D:
	var k: Node3D = m.make_card(d, up)
	add_child(k)
	k.transform = xf
	cards.append(k)
	return k

# Con più bustine insieme le comuni non si guardano: piovono nel vassoio.
func rain(from: Transform3D) -> void:
	var cs := commons()
	for i in cs.size():
		var k: Node3D = m.make_card(cs[i], true)
		add_child(k)
		k.transform = from
		m.to_tray(k, i * 0.035 / m.spd())

func move(n: Node3D, xf: Transform3D, t: float, delay := 0.0, ease_back := false) -> Tween:
	var tw := create_tween()
	if delay > 0:
		tw.tween_interval(delay / m.spd())
	tw.tween_property(n, "transform", xf, t / m.spd()).set_trans(Tween.TRANS_BACK if ease_back else Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	return tw

func _begin() -> void: pass
func advance() -> void: pass # la prossima azione sensata (spazio tenuto premuto)
func press(_p: Vector2) -> void: pass
func drag(_p: Vector2) -> void: pass
func release(_p: Vector2) -> void: pass
func hint() -> String: return ""
