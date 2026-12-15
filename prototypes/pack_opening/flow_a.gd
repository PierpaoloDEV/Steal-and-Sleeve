# PROTOTIPO USA E GETTA. A - Mazzetto in mano: strappi trascinando, sfogli le carte una a una, l'ultima è coperta.
extends Flow

var tear := 0.0
var start := Vector2.ZERO
var held := false
var idx := 0
var last_grain := 0.0

func hint() -> String:
	return {pack = "Trascina il mouse verso destra per strappare la bustina (o fai un clic)", deck = "Clic: carta successiva", shown = "Clic: raccogli e prendi la prossima bustina"}.get(state, "")

func _begin() -> void:
	tear = 0.0
	held = false
	for i in m.multi():
		var p := make_pack()
		move(p, m.hold_xf((i - (m.multi() - 1) / 2.0) * 0.1, -0.02, 0.62 + i * 0.01), 0.3, 0.0, true)
	var tw := create_tween()
	tw.tween_interval(0.22 / m.spd())
	tw.tween_callback(func(): state = "pack")

func press(p: Vector2) -> void:
	if state == "pack":
		held = true
		start = p
	else:
		advance()

func drag(p: Vector2) -> void:
	if state == "pack" and held:
		_tear_to(clampf((p.x - start.x) / 260.0, tear, 1.0))

func release(p: Vector2) -> void:
	if state == "pack" and held:
		held = false
		if p.distance_to(start) < 8 or tear > 0.5:
			advance()

func _tear_to(v: float) -> void:
	tear = v
	if tear - last_grain > 0.06 or tear < last_grain:
		last_grain = tear
		m.snd.play("grain", randf_range(0.8, 1.3), -8)
	for p in packs: # la striscia si arriccia seguendo il mouse
		var s: Node3D = p.get_node("strip")
		s.rotation = Vector3(0.5 * tear, 0, -0.5 * tear)
		s.position = Vector3(0.05 * tear, 0.02 * tear, 0.03 * tear)
	if tear >= 1.0 and state == "pack":
		_torn()

func advance() -> void:
	match state:
		"pack":
			state = "tearing"
			m.snd.play("tear", 1.0, -4)
			var tw := create_tween()
			tw.tween_method(func(v): state = "pack"; _tear_to(v); state = "tearing" if state == "pack" else state, tear, 1.0, 0.22 / m.spd())
		"deck":
			_next()
		"shown":
			finish()

func _torn() -> void:
	state = "wait"
	m.snd.play("pop", 1.3, -10)
	var multi: bool = m.multi() > 1
	if multi:
		rain(packs[0].transform)
	var ds: Array = rares() if multi else commons() + rares()
	for i in ds.size():
		add(ds[i], not ds[i].slot, m.hold_xf(0, -0.04, 0.64 + i * 0.003))
	for p in packs:
		m.foil_away(p)
	for i in cards.size():
		move(cards[i], _deck_xf(i), 0.22, 0.0, true)
	idx = 0
	var tw := create_tween()
	tw.tween_interval(0.16 / m.spd())
	tw.tween_callback(_ready_deck)

func _deck_xf(i: int) -> Transform3D:
	return m.hold_xf(0.004 * i, 0.03 + 0.003 * i, 0.56 + i * 0.004, deg_to_rad(-1.5 * i + 1.0))

func _ready_deck() -> void:
	if cards[idx].get_meta("d").slot:
		_show_rare()
	else:
		m.reveal_small(cards[idx])
		state = "deck"

func _next() -> void:
	if idx < cards.size() - 1 and (idx < cards.size() - 1):
		state = "wait"
		m.snd.play("swish", randf_range(0.9, 1.2), -10)
		move(cards[idx], m.hold_xf(-0.42 + idx * 0.05, -0.20, 0.72 - idx * 0.004, 0.25 - idx * 0.1), 0.2)
		idx += 1
		for i in range(idx, cards.size()):
			move(cards[i], _deck_xf(i - idx), 0.1)
		var tw := create_tween()
		tw.tween_interval(0.1 / m.spd())
		tw.tween_callback(func():
			if cards[idx].get_meta("d").slot:
				state = "covered" # ultima carta: un attimo coperta
				_show_rare()
			else:
				m.reveal_small(cards[idx])
				state = "deck")

func _show_rare() -> void:
	state = "wait"
	await m.reveal(cards[idx])
	state = "deck" if idx < cards.size() - 1 else "shown"
