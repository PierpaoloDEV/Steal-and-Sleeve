# PROTOTIPO USA E GETTA. B - Carte coperte sul banco: la bustina scoppia, le carte cadono coperte e le giri
# passandoci sopra il mouse, nell'ordine che vuoi. Un alone tradisce che c'è qualcosa di buono, non cosa.
extends Flow

var auras := {}
var turning := 0

func hint() -> String:
	return {pack = "Clic sulla bustina: scoppia", spread = "Passa il mouse sulle carte per girarle (l'alone = Rara o meglio)", shown = "Clic: raccogli e prendi la prossima bustina"}.get(state, "")

func _begin() -> void:
	auras.clear()
	turning = 0
	for i in m.multi():
		var p := make_pack()
		move(p, m.table_xf((i - (m.multi() - 1) / 2.0) * 0.16, 0.03, 0.05 - i * 0.1, 0.03 + i * 0.01), 0.28, 0.0, true)
	var tw := create_tween()
	tw.tween_interval(0.2 / m.spd())
	tw.tween_callback(func(): state = "pack")

func press(_p: Vector2) -> void:
	if state != "spread":
		advance()

func drag(p: Vector2) -> void:
	if state == "spread":
		for k in cards:
			if not k.has_meta("up") and m.hit(k, p):
				_turn(k)

func advance() -> void:
	match state:
		"pack": _burst()
		"spread":
			for k in cards:
				if not k.has_meta("up"):
					if turning < 2:
						_turn(k)
					return
		"shown": finish()

func _burst() -> void:
	state = "wait"
	m.snd.play("tear", 1.4, -6)
	m.snd.play("pop", 1.0, -3)
	m.shake(0.006, 0.15)
	var from: Transform3D = packs[0].transform
	for p in packs:
		m.sparks(p.global_position, Color("d8dde6"), 14, 0.5)
		m.foil_away(p)
	var multi: bool = m.multi() > 1
	if multi:
		rain(from)
	var ds: Array = rares() if multi else loot.duplicate()
	ds.shuffle() # la carta rara non è sempre l'ultima
	var n := ds.size()
	for i in n:
		var k := add(ds[i], false, from)
		var o := i - (n - 1) / 2.0
		move(k, m.table_xf(o * 0.208, 0.03 + absf(o) * 0.022, -o * 0.07, 0.012 + i * 0.002), 0.34, i * 0.03, true)
		if ds[i].rar >= 2:
			var a: Node3D = m.aura()
			k.add_child(a)
			auras[k] = a
	var tw := create_tween()
	tw.tween_interval(0.3 / m.spd())
	tw.tween_callback(func(): state = "spread")

func _turn(k: Node3D) -> void:
	k.set_meta("up", true)
	turning += 1
	if auras.has(k):
		auras[k].queue_free()
	var home := k.transform
	var d: Dictionary = k.get_meta("d")
	if d.rar >= 3: # le carte grosse si alzano verso di te
		state = "wait"
		move(k, m.hold_xf(0, 0.03, 0.56), 0.25)
		await m.reveal(k)
		state = "spread"
	else:
		var up := home
		up.origin += Vector3(0, 0.07, 0.02)
		move(k, up, 0.1)
		await m.reveal(k)
		move(k, home, 0.12)
	turning -= 1
	if cards.all(func(c): return c.has_meta("up")) and turning == 0:
		state = "shown"
