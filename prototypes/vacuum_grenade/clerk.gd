class_name Clerk
extends Node3D
## PROTOTIPO: il commesso. Tre caratteri diversi (0 Distratto, 1 Curioso, 2 Girovago),
## stessa macchina a stati dello spec (§4.2).

enum St { CALM, SUSP, INVEST, RETURN, BUST, EJECT, CHASE }
const ST_NAMES := ["Tranquillo", "Sospettoso", "Indaga", "Torna al posto", "Flagrante", "Cacciata", "Ti insegue"]

## Severità: angolo e lunghezza del cono diretto, della periferia, crescita al secondo, tempo di reazione
const LEVELS := [
	{"n": "Largo di maniche", "da": 50.0, "dl": 5.0, "pa": 120.0, "pl": 7.0, "grow": 45.0, "grace": 0.6},
	{"n": "Proposta", "da": 60.0, "dl": 6.0, "pa": 140.0, "pl": 9.0, "grow": 60.0, "grace": 0.4},
	{"n": "Severo (coni dello spec)", "da": 70.0, "dl": 7.0, "pa": 140.0, "pl": 11.0, "grow": 90.0, "grace": 0.2},
]
signal busted(who: Clerk)
signal caught(who: Clerk)
signal alerted(who: Clerk)
signal invest_started

var shop: Shop
var post := Vector3.ZERO
var post_yaw := PI / 2
var route: Array = []   # [punto, direzione da guardare]
var cap: Node3D
var divert := Vector3.INF
var hush := false       # un altro flagrante e' in corso: nessun secondo richiamo
var noise_model := 1
var _hear := 0.0
var _glance := 0.0
const GUARD := {"da": 50.0, "dl": 8.0, "pa": 140.0, "pl": 9.0, "grow": 60.0, "grace": 0.3}
var player: Node3D # espone stealing, moving_fast, browsing, inside
var kind := 0
var lv := 1
var st := St.CALM
var susp := 0.0
var seen := 0.0
var z := 0 # 0 non vede, 1 periferia, 2 diretto
var head := PI / 2
var body := PI / 2
var down := 0.0
var strikes := 0

var _t := 0.0
var _step := 0
var _path: Array[Vector3] = []
var _slow := 0.0
var _tgt_head := PI / 2
var _tgt_down := 0.0
var _hidden := 0.0
var _last := Vector3.ZERO
var _way := 0
var _dir := 1
var _pause := 0.0
var _walk := 0.0
var _hold := 0.0
var _arrived := false
var _warned := false
var _glare := 0.0
var _bub := 0.0
var _s := {}
var rng := RandomNumberGenerator.new()

var vis: Node3D
var hd: Node3D
var arm_l: Node3D
var arm_r: Node3D
var brow_l: Node3D
var brow_r: Node3D
var phone: Node3D
var legs: Array[Node3D] = []
var mark: Label3D
var bubble: Label3D
var voice: AudioStreamPlayer3D
var feet: AudioStreamPlayer3D
var cone: MeshInstance3D

func _ready() -> void:
	_build()
	_s = {
		"gasp": Snd.voice([330, 480], 0.07, 1.0),
		"sigh": Snd.voice([190, 170, 150], 0.13, 0.35),
		"hm": Snd.voice([170, 210, 290], 0.13, 0.7),
		"ask": Snd.voice([200, 230, 190, 240, 220, 310], 0.09, 0.7),
		"bye": Snd.voice([200, 170, 150, 140], 0.11, 0.5),
		"ehi": Snd.voice([420, 520, 380], 0.16, 1.0),
		"out": Snd.voice([380, 430, 300, 450, 480, 260], 0.12, 1.0),
		"hum": Snd.voice([196, 220, 247, 220, 262, 247], 0.2, 0.25),
		"step": Snd.noise(0.09, 0.25, 0.5, 0.6),
	}
	restart()

func restart() -> void:
	position = post if kind < 2 else route[0][0]
	st = St.CALM
	susp = 0.0
	seen = 0.0
	strikes = 0
	_slow = 0.0
	_step = 0
	_t = 1.0
	_path = []
	_way = 0
	_dir = 1
	_pause = 2.0
	_hidden = 0.0
	_glare = 0.0
	_hear = 0.0
	_glance = 0.0
	divert = Vector3.INF
	cap.visible = true
	down = 0.0
	_tgt_down = 0.0
	head = PI / 2
	body = PI / 2
	_tgt_head = head
	bubble.visible = false
	mark.visible = false

func p() -> Dictionary:
	return GUARD if kind == 3 else LEVELS[lv]

func say(t: String, snd: String, dur := 1.6) -> void:
	bubble.text = t
	bubble.visible = true
	_bub = dur
	murmur(snd)

func murmur(snd: String) -> void:
	voice.stream = _s[snd]
	voice.play()

func eye() -> Vector3:
	return global_position + Vector3(0, 1.62, 0)

func yaw_to(v: Vector3) -> float:
	return atan2(v.x - global_position.x, v.z - global_position.z)

## Quanto conta il cono adesso: chi guarda in basso (telefono, cassa) vede solo vicino.
func reach() -> float:
	return lerpf(1.0, 0.3, down)

func zone_of(pos: Vector3) -> int:
	var to := pos - global_position
	to.y = 0
	var d := to.length()
	var c := p()
	if d > float(c.pl) * reach() and d > 1.3:
		return 0
	var ang := rad_to_deg(absf(angle_difference(head, atan2(to.x, to.z))))
	if ang > float(c.pa) / 2 and d > 1.3:
		return 0
	var sp := get_world_3d().direct_space_state
	var ok := false
	for h: float in [1.55, 0.9]:
		var q := PhysicsRayQueryParameters3D.create(eye(), Vector3(pos.x, h, pos.z), 1)
		if sp.intersect_ray(q).is_empty():
			ok = true
			break
	if not ok:
		return 0
	return 2 if ang <= float(c.da) / 2 and d <= float(c.dl) * reach() else 1

func _physics_process(dt: float) -> void:
	z = zone_of(player.global_position) if player.inside else 0
	if st == St.EJECT:
		_animate(dt)
		return
	if st == St.CHASE:
		_go(player.global_position, 5.5, dt)
		_look_at(player.global_position, 0.0)
		_turn(dt, 600)
		_animate(dt)
		if Vector2(player.global_position.x - global_position.x, player.global_position.z - global_position.z).length() < 1.0: caught.emit(self)
		return
	_t -= dt
	_slow = maxf(0, _slow - dt)
	_glare = maxf(0, _glare - dt)
	if z > 0:
		_last = player.global_position
		_hidden = 0.0
	elif player.inside:
		_hidden += dt
	else:
		_hidden = 0.0
	if st == St.BUST:
		_look_at(player.global_position, 0.0)
		if _t <= 0:
			_calm_down()
			_glare = 2.0
		_turn(dt, 900)
		body = head
		_animate(dt)
		return
	_perceive(dt)
	match st:
		St.CALM: _calm(dt)
		St.SUSP: _susp(dt)
		St.INVEST: _invest(dt)
		St.RETURN: _return(dt)
	if _glance > 0 and st != St.INVEST: _look_at(_last, 0.0)
	if _glare > 0 and z > 0:
		_look_at(player.global_position, 0.0)
	_turn(dt, 240 if st == St.CALM or st == St.RETURN else 300)
	_animate(dt)

func _perceive(dt: float) -> void:
	var c := p()
	var up := 0.0
	if player.stealing and z == 2 and not hush:
		if seen == 0.0: murmur("gasp") # avvisa anche chi gli dà le spalle
		seen += dt
		if seen > float(c.grace):
			_bust()
			return
		up = c.grow
	else:
		seen = maxf(0, seen - dt)
	if player.stealing and z == 1:
		up = c.grow * (1.0 + 2.0 * player.loud)
	_glance = maxf(0, _glance - dt)
	var near: bool = player.loud > 0 and player.inside and (player.global_position - global_position).length() < player.ear
	if near and noise_model == 1:
		# il rumore fa girare la testa, ma non insospettisce
		_hear += dt * player.loud
		if _hear > 1.0:
			_glance = 1.5
			_last = player.global_position
	elif near and noise_model == 2:
		# il rumore insospettisce anche senza vederti: prima guarda, poi viene
		up = maxf(up, 20.0 * player.loud)
		_last = player.global_position
	else:
		_hear = maxf(0, _hear - dt)
	if kind == 1 and st != St.INVEST:
		# il Curioso giudica come ti comporti, non solo se rubi
		if z > 0 and player.moving_fast:
			up += 25.0
		elif _hidden > 7.0:
			up += 9.0
	if up > 0:
		susp = minf(100, susp + up * dt)
	elif st != St.INVEST:
		var fall := 10.0 if z == 0 else 5.0
		if kind == 1 and z > 0 and player.browsing:
			fall = 20.0
		if _slow > 0:
			fall *= 0.5
		susp = maxf(0, susp - fall * dt)
	if susp >= 100 and st != St.INVEST:
		st = St.INVEST
		_arrived = false
		_path = []
		_t = 12.0
		_last = player.global_position
		say("Ehm… serve aiuto?" if kind == 0 or kind == 2 else "Che fai là?", "ask", 2.0)
		invest_started.emit()
	elif susp > 50 and (st == St.CALM or st == St.RETURN):
		st = St.SUSP
		_hold = 2.0
		_last = player.global_position
		say("Mh?", "hm", 1.0)
		alerted.emit(self)

func _look_at(v: Vector3, dn: float) -> void:
	_tgt_head = yaw_to(v)
	_tgt_down = dn

func _at_post() -> bool:
	return (global_position - post).length() < 0.4

func _calm_down() -> void:
	st = St.CALM if kind >= 2 or _at_post() else St.RETURN
	_path = []
	_pause = 0.01
	_step = 0
	_t = 0.5

func _susp(dt: float) -> void:
	_look_at(_last, 0.0)
	_hold -= dt
	if _hold <= 0 and susp < 50:
		_calm_down()

func _invest(dt: float) -> void:
	if not player.inside:
		_end_invest("Mah.")
		return
	var d := (player.global_position - global_position).length()
	if z > 0 and d < 2.6:
		if not _arrived:
			_arrived = true
			_t = 6.0
			_warned = false
		_look_at(player.global_position, 0.0)
		_path = []
		if _t < 3.0 and not _warned:
			_warned = true
			say("Ti tengo d'occhio…", "ask", 1.6)
	else:
		_go(player.global_position, 2.4, dt)
		if z > 0:
			_look_at(player.global_position, 0.0)
	if _t <= 0:
		_end_invest("Va bene, va bene…")

func _end_invest(t: String) -> void:
	say(t, "bye", 1.6)
	susp = 25.0
	_hidden = 0.0
	_calm_down()

func _return(dt: float) -> void:
	if _at_post():
		_calm_down()
		return
	_go(post, 1.6, dt)

func _go(to: Vector3, speed: float, dt: float) -> bool:
	if _path.is_empty() or (_path[-1] - to).length() > 0.5:
		_path = shop.path(global_position, to)
	if _path.is_empty():
		return true
	var n := _path[0] - global_position
	n.y = 0
	if n.length() < speed * dt * 1.5:
		_path.remove_at(0)
		return _path.is_empty()
	global_position += n.normalized() * speed * dt
	body = rotate_toward(body, atan2(n.x, n.z), dt * 7.0)
	if st != St.INVEST or z == 0:
		_tgt_head = atan2(n.x, n.z)
		_tgt_down = 0.0
	var w := _walk
	_walk += speed * dt * 4.2
	if int(w / PI) != int(_walk / PI):
		feet.stream = _s["step"]
		feet.pitch_scale = rng.randf_range(0.9, 1.1)
		feet.play()
	return false

# --- comportamento tranquillo, diverso per carattere ---
func _calm(dt: float) -> void:
	match kind:
		0: _calm_distracted()
		1: _calm_curious()
		2: _calm_rover(dt)
		3: _calm_guard(dt)

## Abitudini fisse: telefono -> sospiro -> occhiata larga -> cassa -> occhiata.
func _calm_distracted() -> void:
	body = rotate_toward(body, PI / 2, 0.05)
	if _t > 0:
		if _step % 5 == 2 or _step % 5 == 4: # occhiata: la testa passa da un lato all'altro
			var k := 1.0 - _t / 3.2
			_tgt_head = PI / 2 + lerpf(-0.75, 1.0, smoothstep(0.0, 1.0, k)) * _dir
			_tgt_down = 0.0
		return
	_step += 1
	match _step % 5:
		0:
			_t = rng.randf_range(5.0, 7.5)
			_tgt_head = PI / 2 - 0.2
			_tgt_down = 1.0
		1:
			_t = 0.9
			_tgt_down = 0.6
			murmur("sigh")
		2, 4:
			_t = 3.2
			_dir = -_dir
		3:
			_t = rng.randf_range(3.5, 5.5)
			_tgt_head = 0.35 # verso la cassa
			_tgt_down = 0.8

## Ti tiene d'occhio: occhiate verso di te, e tra una e l'altra la cassa.
func _calm_curious() -> void:
	body = rotate_toward(body, PI / 2, 0.05)
	if _step % 2 == 1:
		if player.inside and z > 0:
			_look_at(player.global_position, 0.0)
		else:
			_tgt_head = PI / 2 + sin(_t * 2.0) * 0.6
			_tgt_down = 0.0
	if _t > 0:
		return
	_step += 1
	if _step % 2 == 1:
		_t = rng.randf_range(1.4, 2.2)
	else:
		_t = rng.randf_range(2.8, 5.0)
		_tgt_head = 0.35
		_tgt_down = 0.8

## Giro tra gli scaffali, con pause per sistemare; ogni tanto torna indietro.
func _calm_rover(dt: float) -> void:
	if _pause > 0:
		_pause -= dt
		var l: Vector3 = route[_way][1]
		if l != Vector3.ZERO and _pause > 0.02:
			_tgt_head = atan2(l.x, l.z)
			_tgt_down = 0.5
			body = rotate_toward(body, _tgt_head, dt * 5)
		if _pause <= 0:
			if rng.randf() < 0.15:
				_dir = -_dir
				say("Ah, già…", "sigh", 1.0)
			_way = posmod(_way + _dir, route.size())
			_path = []
		return
	if _go(route[_way][0], 1.25, dt):
		_pause = rng.randf_range(2.0, 3.5) if route[_way][1] != Vector3.ZERO else 0.02
		if _pause > 1 and rng.randf() < 0.5:
			murmur("hum")

## Guarda sempre: cammina e a ogni incrocio si ferma 2 s a guardare a destra e a sinistra.
func _calm_guard(dt: float) -> void:
	_tgt_down = 0.0
	if divert != Vector3.INF:
		if _go(divert, 1.6, dt):
			divert = Vector3.INF
			_pause = 2.0
		return
	if _pause > 0:
		_pause -= dt
		_tgt_head = body + sin(clampf(1.0 - _pause / 2.0, 0, 1) * TAU) * 1.3
		if _pause <= 0:
			_way = (_way + 1) % route.size()
			_path = []
		return
	if _go(route[_way][0], 1.0, dt): _pause = 2.0

func _turn(dt: float, deg: float) -> void:
	head = rotate_toward(head, _tgt_head, deg_to_rad(deg) * dt)
	down = move_toward(down, _tgt_down, dt * 2.2)
	if absf(angle_difference(body, head)) > 1.2:
		body = rotate_toward(body, head, dt * 6)

func _bust() -> void:
	strikes += 1
	seen = 0
	susp = 40
	_slow = 20
	st = St.BUST
	_t = 1.5
	_path = []
	say("EHI!", "ehi", 1.4)
	busted.emit(self)

# --- aspetto ---
func _build() -> void:
	vis = Node3D.new()
	add_child(vis)
	var skin := Color("f0b98d")
	var shirt: Color = Color("2b3140") if kind == 3 else [Color("4b6fb5"), Color("8a5bb0"), Color("3f9a6b")][kind]
	for s: int in [-1, 1]:
		var lg := Node3D.new()
		lg.position = Vector3(s * 0.11, 0.75, 0)
		vis.add_child(lg)
		Shop.box(lg, Vector3(0, -0.36, 0), Vector3(0.15, 0.72, 0.17), Color("39404f"))
		Shop.box(lg, Vector3(0, -0.7, 0.05), Vector3(0.16, 0.1, 0.3), Color("22252c"))
		legs.append(lg)
	Shop.box(vis, Vector3(0, 1.05, 0), Vector3(0.46, 0.62, 0.28), shirt)
	Shop.box(vis, Vector3(0, 0.93, 0.145), Vector3(0.38, 0.6, 0.02), Color("d35445") if kind != 3 else Color("20242f"))
	Shop.box(vis, Vector3(0.1, 1.18, 0.16), Vector3(0.12, 0.05, 0.01), Color("fff6dd"))
	for s: int in [-1, 1]:
		var a := Node3D.new()
		a.position = Vector3(s * 0.29, 1.3, 0)
		vis.add_child(a)
		Shop.box(a, Vector3(0, -0.22, 0), Vector3(0.12, 0.5, 0.14), shirt)
		Shop.box(a, Vector3(0, -0.52, 0), Vector3(0.11, 0.14, 0.12), skin)
		if s < 0: arm_l = a
		else: arm_r = a
	phone = Shop.box(arm_r, Vector3(-0.06, -0.6, 0.06), Vector3(0.09, 0.02, 0.17), Color("16181d"))
	hd = Node3D.new()
	hd.position = Vector3(0, 1.42, 0)
	hd.rotation_order = EULER_ORDER_YXZ
	vis.add_child(hd)
	Shop.box(hd, Vector3(0, 0.2, 0), Vector3(0.36, 0.38, 0.34), skin)
	Shop.box(hd, Vector3(0, 0.15, 0.22), Vector3(0.09, 0.1, 0.14), Color("e59a72"))
	Shop.box(hd, Vector3(0, 0.075, 0.185), Vector3(0.22, 0.05, 0.04), Color("5a3a22"))
	Shop.box(hd, Vector3(0, 0.39, -0.02), Vector3(0.34, 0.03, 0.32), Color("e59a72"))
	cap = Node3D.new()
	hd.add_child(cap)
	var cc := Color("1b2a52") if kind == 3 else Color("d35445")
	Shop.box(cap, Vector3(0, 0.42, -0.01), Vector3(0.39, 0.12, 0.37), cc)
	Shop.box(cap, Vector3(0, 0.38, 0.27), Vector3(0.34, 0.03, 0.22), cc.darkened(0.25))
	for s: int in [-1, 1]:
		Shop.box(hd, Vector3(s * 0.09, 0.25, 0.172), Vector3(0.11, 0.11, 0.02), Color.WHITE)
		Shop.box(hd, Vector3(s * 0.085, 0.245, 0.185), Vector3(0.045, 0.06, 0.01), Color("16181d"))
		var b := Shop.box(hd, Vector3(s * 0.09, 0.325, 0.185), Vector3(0.12, 0.03, 0.02), Color("5a3a22"))
		if s < 0: brow_l = b
		else: brow_r = b
	mark = _label(150, Vector3(0, 2.15, 0))
	bubble = _label(56, Vector3(0, 2.45, 0))
	voice = AudioStreamPlayer3D.new()
	voice.position.y = 1.6
	voice.unit_size = 5
	add_child(voice)
	feet = AudioStreamPlayer3D.new()
	feet.unit_size = 4
	add_child(feet)
	cone = MeshInstance3D.new()
	cone.mesh = ImmediateMesh.new()
	cone.top_level = true
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	cone.material_override = m
	cone.visible = false
	add_child(cone)

func _label(size: int, pos: Vector3) -> Label3D:
	var l := Label3D.new()
	l.font_size = size
	l.outline_size = size / 4
	l.pixel_size = 0.003
	l.position = pos
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(l)
	return l

func _animate(dt: float) -> void:
	vis.rotation.y = body
	hd.rotation = Vector3(down * 0.65, angle_difference(body, head), 0)
	var moving := not _path.is_empty() or st == St.EJECT or st == St.CHASE
	var sw := sin(_walk) * 0.5 if moving else 0.0
	legs[0].rotation.x = sw
	legs[1].rotation.x = -sw
	var on_phone := kind == 0 and st == St.CALM and down > 0.5 and _step % 5 == 0
	phone.visible = on_phone
	var ar := -sw * 0.7
	if on_phone: ar = -1.25
	if st == St.BUST or st == St.EJECT or st == St.CHASE: ar = -1.5
	arm_r.rotation.x = lerp_angle(arm_r.rotation.x, ar, minf(1, dt * 14))
	arm_l.rotation.x = lerp_angle(arm_l.rotation.x, sw * 0.7, minf(1, dt * 14))
	var angry := 0.0
	if st == St.BUST or st == St.EJECT or st == St.CHASE or _glare > 0: angry = 1.0
	elif st == St.INVEST: angry = 0.4
	var up := 0.03 if st == St.SUSP else 0.0
	brow_l.rotation.z = -0.5 * angry
	brow_r.rotation.z = 0.5 * angry
	brow_l.position.y = 0.325 + up - 0.015 * angry
	brow_r.position.y = 0.325 + up * 2 - 0.015 * angry
	var alarm := st == St.CHASE or st == St.BUST or st == St.EJECT or seen > 0.02
	mark.visible = alarm or st == St.SUSP or st == St.INVEST
	mark.text = "!" if alarm else "?"
	mark.modulate = Color("ff4030") if alarm else (Color("ffd23e") if st == St.SUSP else Color("ff8a1f"))
	_bub -= dt
	if _bub <= 0: bubble.visible = false

## Occhiali speciali: coni disegnati a terra, tagliati da muri e scaffali.
func draw_cone(on: bool) -> void:
	cone.visible = on
	var im: ImmediateMesh = cone.mesh
	im.clear_surfaces()
	if not on: return
	cone.global_transform = Transform3D.IDENTITY
	var c := p()
	var sp := get_world_3d().direct_space_state
	var o := global_position + Vector3(0, 1.5, 0)
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for layer: Array in [[c.pa, c.pl, Color(1, 0.85, 0.1, 0.28), 0.02], [c.da, c.dl, Color(1, 0.15, 0.1, 0.42), 0.03]]:
		var n := 56
		var prev := Vector3.ZERO
		for i in n + 1:
			var a := head + deg_to_rad(float(layer[0])) * (float(i) / n - 0.5)
			var dir := Vector3(sin(a), 0, cos(a))
			var l := float(layer[1]) * reach()
			var hit := sp.intersect_ray(PhysicsRayQueryParameters3D.create(o, o + dir * l, 1))
			if not hit.is_empty(): l = (Vector3(hit.position) - o).length()
			var e := global_position + dir * l
			e.y = layer[3]
			if i > 0:
				for v: Vector3 in [Vector3(global_position.x, layer[3], global_position.z), prev, e]:
					im.surface_set_color(layer[2])
					im.surface_add_vertex(v)
			prev = e
	im.surface_end()
