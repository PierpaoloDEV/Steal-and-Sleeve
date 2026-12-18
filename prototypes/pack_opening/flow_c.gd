# PROTOTIPO USA E GETTA. C - La scalata: tieni premuto per aprire, le comuni si distribuiscono da sole e la carta
# dello slot raro sale di rarità una stella alla volta. Più è rara, più dura: il tempo si spende solo se serve.
extends Flow

var fill := 0.0
var held := false
var buzz := 0.0
const STEP := [0.16, 0.22, 0.34, 0.5, 0.72, 1.0]

func hint() -> String:
	return {pack = "Tieni premuto il mouse per aprire", climb = "Quante stelle?", shown = "Clic: raccogli e prendi la prossima bustina"}.get(state, "")

func _begin() -> void:
	fill = 0.0
	held = false
	for i in m.multi():
		var p := make_pack()
		move(p, m.hold_xf((i - (m.multi() - 1) / 2.0) * 0.17, -0.01, 0.62), 0.28, 0.0, true)
	var tw := create_tween()
	tw.tween_interval(0.28 / m.spd())
	tw.tween_callback(func(): state = "pack")

func press(_p: Vector2) -> void:
	held = true
	if state == "shown":
		held = false
		finish()

func release(_p: Vector2) -> void:
	held = false

func advance() -> void:
	if state == "pack":
		held = true
	elif state == "shown":
		held = false
		finish()

func _process(dt: float) -> void:
	if state != "pack":
		return
	fill = clampf(fill + (dt * m.spd() / 0.45 if held else -dt * 2.0), 0, 1)
	buzz += dt * fill
	if buzz > 0.04:
		buzz = 0
		m.snd.play("grain", 0.7 + fill * 0.8, -16 + fill * 8)
	for i in packs.size(): # gonfia e trema
		var x: Transform3D = m.hold_xf((i - (packs.size() - 1) / 2.0) * 0.17 + randf_range(-1, 1) * 0.006 * fill, -0.01 + randf_range(-1, 1) * 0.006 * fill, 0.62, randf_range(-1, 1) * 0.04 * fill)
		x.basis = x.basis.scaled_local(Vector3(1 + fill * 0.12, 1 + fill * 0.05, 1 + fill * 2.5))
		packs[i].transform = x
	if fill >= 1.0:
		_open()

func _open() -> void:
	state = "wait"
	_open_sound()
	var from: Transform3D = packs[0].transform.orthonormalized()
	for p in packs:
		m.sparks(p.global_position, Color("d8dde6"), 14, 0.5)
		m.foil_away(p)
	var wait := 0.1
	if m.multi() > 1:
		rain(from)
	else:
		var cs := commons()
		for i in cs.size():
			var k := add(cs[i], true, from)
			move(k, m.hold_xf((i - 1.5) * 0.19 + (0.13 if i > 1 else -0.13), -0.17, 0.74, (1.5 - i) * 0.06), 0.24, i * 0.07, true)
			var ts := create_tween()
			ts.tween_interval(i * 0.07 / m.spd())
			ts.tween_callback(m.reveal_small.bind(k))
		wait = 0.36
	var rs := rares()
	var ks := []
	for i in rs.size():
		var k := add(rs[i], false, from)
		move(k, _slot(i, rs.size()), 0.3, 0.0, true)
		ks.append(k)
	var tw := create_tween()
	tw.tween_interval(wait / m.spd())
	await tw.finished
	_climb(ks)

func _open_sound() -> void:
	m.snd.play("pop", 1.0, -2)
	m.snd.play("tear", 1.2, -6)
	m.shake(0.008, 0.15)

func _slot(i: int, n: int) -> Transform3D:
	return m.hold_xf((i - (n - 1) / 2.0) * 0.19, 0.03, 0.56 if n == 1 else (0.66 if n == 3 else 0.86))

func _climb(ks: Array) -> void:
	state = "climb"
	var top: int = ks.map(func(k): return k.get_meta("d").rar).max()
	for lv in top + 1:
		var slow: float = m.spd() if lv < m.brake else 1.0
		var alive := ks.filter(func(k): return k.get_meta("d").rar >= lv)
		for k in alive:
			_star(k, lv)
		m.snd.play("tick", pow(2.0, [0, 2, 4, 7, 9, 12][lv] / 12.0), -5)
		m.glow(CardGen.RAR_COL[lv], 0.3 + lv * 0.45)
		if lv >= 2:
			m.snd.play("drum", 1.0 + lv * 0.06, -6 + lv)
			m.shake(0.002 * lv, 0.12)
		if lv == 3:
			m.dim(0.35)
		# si ferma qui o continua? L'attesa prima della risposta cresce a ogni stella
		var tw := create_tween()
		tw.tween_interval(STEP[lv] / slow)
		await tw.finished
		for k in alive:
			if k.get_meta("d").rar == lv:
				if lv < 3 and ks.size() > 1:
					m.reveal(k)
				else:
					await m.reveal(k, true)
	state = "shown"

func _star(k: Node3D, lv: int) -> void:
	var row := k.get_node_or_null("stars")
	if row == null:
		row = Node3D.new()
		row.name = "stars"
		row.position = Vector3(0, 0.172, 0.01)
		k.add_child(row)
	var s: Node3D = m.star(CardGen.RAR_COL[lv])
	row.add_child(s)
	for i in row.get_child_count():
		var c: MeshInstance3D = row.get_child(i)
		c.position.x = (i - (row.get_child_count() - 1) / 2.0) * 0.031
		c.material_override.albedo_color = CardGen.RAR_COL[lv]
	s.scale = Vector3.ONE * 3.0
	create_tween().tween_property(s, "scale", Vector3.ONE, 0.14).set_trans(Tween.TRANS_BACK)
