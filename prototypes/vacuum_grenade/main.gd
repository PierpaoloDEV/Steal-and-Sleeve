extends Node3D
## PROTOTIPO USA E GETTA. Domanda: che sensazione danno aspiratore e granata, senza rendere inutile lo stealth?
## Scelte indipendenti: aspirazione (1/2/3), vortice (4/5/6), finale della granata (F), rumore (V).

const VAC := ["IL NASTRO", "I GIRI", "LA BOCCATA"]
const VAC_D := ["Tieni premuto: una bustina dopo l'altra, sempre allo stesso ritmo e rumore.",
	"Più tieni premuto più il motore sale di giri: parte piano e zitto, finisce veloce e assordante.",
	"Tieni premuto per caricare, rilascia: un solo risucchio enorme, e un solo gran botto. Clic sinistro annulla."]
const VOR := ["TROMBA D'ARIA", "BUCO NERO", "SCIACQUONE"]
const VOR_D := ["Le bustine salgono a spirale in una tromba d'aria.", "Tutto si stacca, resta sospeso... e implode in un colpo solo.", "Si apre uno scarico nel pavimento e le bustine ci girano dentro."]
const FIN := ["Lampo (cacciato subito)", "Fuga (scappa prima della saracinesca)", "Sputato (il vortice ti spara fuori)"]
const NOI := ["spec: solo chi ti ha in periferia, x3", "+ chi sente si gira a guardare", "+ chi sente si insospettisce e viene"]
const RANGE := [1.5, 2.5, 4.0, 6.0, 9.0]
const RATE := [2.0, 4.0, 8.0, 15.0, 15.0]
const SACK := [10, 25, 60, 150, 400]
const RADIUS := [3.0, 5.0, 8.0, 12.0, 18.0]
const SIL := [1.0, 0.5, 0.25]
# fin dove si sente la granata, dal punto in cui si apre
const GEAR := [99.0, 12.0, 8.0, 4.0, 0.0]
const VOR_OF := [0, 0, 2, 2, 1] # vortice per livello di raggio
const EAR := [9.0, 6.5, 4.5]
const STEAL := 0.8
const POCKETS := 4
const FUSE := 1.5
const VTIME := 3.0
const SHUT := 7.0

class Thief extends CharacterBody3D:
	var stealing := false
	var moving_fast := false
	var browsing := false
	var inside := false
	var loud := 0.0   # 1 = aspiratore normale (x3 in periferia)
	var ear := 9.0    # fin dove si sente

class Cctv extends Node3D:
	var yaw0 := 0.0
	var ang := 0.0
	var t := 0.0
	var seen := 0.0
	var head: Node3D
	var led: MeshInstance3D
	var snd: AudioStreamPlayer3D

var shop: Shop
var crew: Array[Clerk] = []
var cams: Array[Cctv] = []
var me: Thief
var cam: Camera3D
var ui: Control
var info: RichTextLabel
var toast: Label
var big: Label
var iris: ColorRect

var vac := 0
var vor := 0

var noi := 0
var gsil := 0
var gr_seen: Array = []
var ear_ring: MeshInstance3D
var aim_hear := 0
var lvl := 0
var glv := 0
var sil := 0
var glasses := false
var panel := false
var shop_lv := 3

var got: Array = []          # bustine in tasca e nel sacco
var pending := 0
var banked := 0
var strikes := 0
var busts := 0
var alarms := 0
var invests := 0
var time := 0.0
var lock_t := 0.0
var locked := false
var banned := false
var scripted := false
var run_id := 0
var pitch := 0.0
var toast_t := 0.0
var steal_t := 0.0
var aim: Shop.Item
var active: Array = []
var cone: Array = []         # bustine nel cono adesso
var cone_t := 0.0
var acc := 0.0
var revs := 0.0
var charge := 0.0
var gulp_t := 0.0
var held := false
var combo := 0
var combo_t := 0.0
var full_t := 0.0
var shake := 0.0
var alarm_on := false

var gr := 0 # 0 pronta, 1 in volo, 2 miccia, 3 vortice, 4 usata
var gr_path: Array = []
var gr_i := 0.0
var gr_t := 0.0
var gr_node: Node3D
var gr_c := Vector3.ZERO
var gr_n := 0
var gr_beep := 0.0
var aiming := false
var aim_n := 0
var shut_t := -1.0
var dots: Array = []
var ring: MeshInstance3D
var fx: Array[Node3D] = []

var gun: Node3D
var drum: MeshInstance3D
var minis: Array = []
var streak: MeshInstance3D
var snd := {}
var players: Array[AudioStreamPlayer] = []
var motor: AudioStreamPlayer
var wind: AudioStreamPlayer
var siren: AudioStreamPlayer

var bot := false
var bot_style := "fermo"
var bot_rmb := false
var force_rmb := false
var bot_cancel := false
var bot_path: Array[Vector3] = []
var bot_goal: Shop.Item
var bot_wait := 0.0
var bot_seen := 0.0

func _ready() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("a8d8ea")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("cfd6e6")
	e.ambient_light_energy = 0.6
	e.ssao_enabled = true
	e.glow_enabled = true
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.5, 0)
	sun.shadow_enabled = true
	sun.light_energy = 0.9
	add_child(sun)
	me = Thief.new()
	me.collision_layer = 0
	me.collision_mask = 4
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.25
	cap.height = 1.7
	cs.shape = cap
	cs.position.y = 0.86
	me.add_child(cs)
	me.motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	add_child(me)
	cam = Camera3D.new()
	cam.fov = 75
	cam.near = 0.03
	cam.position.y = 1.6
	me.add_child(cam)
	cam.current = true
	AudioServer.add_bus(1)
	AudioServer.set_bus_name(1, "Forte")
	snd = {
		"take": Snd.noise(0.16, 0.6, 0.6), "bank": Snd.tones([660, 880, 1100], 0.07), "slam": Snd.noise(0.5, 0.12, 1.0, 1.0),
		"whoosh": Snd.noise(0.35, 0.3, 0.7), "plop": Snd.slide(260, 620, 0.07, 0.45), "gulp": Snd.slide(140, 900, 0.3, 0.7, 0.3),
		"full": Snd.slide(130, 70, 0.4, 0.5, 0.8), "tick": Snd.tones([1500], 0.06, 0.3), "boom": Snd.noise(0.9, 0.2, 1.0, 1.2),
		"pop": Snd.slide(900, 60, 0.22, 0.9), "burp": Snd.slide(120, 65, 0.8, 0.8, 0.9), "bip": Snd.tones([2400], 0.09, 0.5),
		"whistle": Snd.tones([2900, 3100, 2900], 0.1, 0.35), "jingle": Snd.tones([3800, 4300], 0.03, 0.06),
	}
	for i in 14:
		var pl := AudioStreamPlayer.new()
		add_child(pl)
		players.append(pl)
	motor = _loop_player(Snd.motor())
	wind = _loop_player(Snd.wind())
	siren = _loop_player(Snd.siren())
	_gun()
	_grenade_bits()
	_hud()
	_load_shop(3)
	_args()

func _loop_player(s: AudioStream) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = s
	p.bus = "Forte"
	add_child(p)
	return p

func play(n: String, pit := 1.0, vol := 0.0) -> void:
	for pl in players:
		if not pl.playing:
			pl.stream = snd[n]
			pl.pitch_scale = pit
			pl.volume_db = vol
			pl.play()
			return

func _load_shop(lv: int) -> void:
	shop_lv = lv
	run_id += 1
	for it: Shop.Item in active:
		if it.fake: it.node.queue_free()
	active = []
	cone = []
	got = []
	aim = null
	if shop:
		shop.free()
		for c in crew: c.free()
		for c in cams: c.free()
	crew = []
	cams = []
	shop = Shop.new()
	add_child(shop)
	shop.build(lv)
	for a: Array in shop.crew:
		var c := Clerk.new()
		c.shop = shop
		c.player = me
		c.kind = a[0]
		c.route = a[1]
		c.post = shop.post
		add_child(c)
		c.busted.connect(_on_busted)
		c.caught.connect(_on_caught)
		c.alerted.connect(_on_alerted)
		c.invest_started.connect(func() -> void: invests += 1)
		crew.append(c)
	for a: Array in shop.cams: _cctv(a[0], a[1])
	restart()

func _cctv(p: Vector3, yaw: float) -> void:
	var c := Cctv.new()
	c.position = p
	c.yaw0 = yaw
	add_child(c)
	c.head = Node3D.new()
	c.add_child(c.head)
	Shop.box(c.head, Vector3(0, 0, 0.1), Vector3(0.16, 0.14, 0.36), Color("e8e8ea"))
	Shop.box(c.head, Vector3(0, 0, 0.29), Vector3(0.1, 0.1, 0.03), Color("16181d"))
	c.led = Shop.box(c.head, Vector3(0.05, 0.09, 0.22), Vector3(0.04, 0.04, 0.04), Color("ff3020"))
	var m: StandardMaterial3D = c.led.material_override
	m.emission_enabled = true
	m.emission = Color("ff3020")
	c.snd = AudioStreamPlayer3D.new()
	c.snd.stream = snd["bip"]
	c.snd.unit_size = 9
	c.add_child(c.snd)
	cams.append(c)

func restart() -> void:
	run_id += 1
	scripted = false
	banned = false
	locked = false
	alarm_on = false
	got = []
	pending = 0
	banked = 0
	strikes = 0
	busts = 0
	alarms = 0
	invests = 0
	time = 0
	lock_t = 0
	steal_t = 0
	acc = 0
	revs = 0
	charge = 0
	gulp_t = 0
	shake = 0
	for it: Shop.Item in active:
		if it.fake: it.node.queue_free()
	active = []
	cone = []
	for it in shop.items: _home(it)
	gr = 0
	gr_n = 0
	gr_node.visible = false
	shut_t = -1
	for f in fx: f.visible = false
	siren.stop()
	wind.stop()
	shop.set_shutter(0)
	me.position = shop.outside
	me.rotation = Vector3.ZERO
	me.inside = false
	me.stealing = false
	me.loud = 0
	pitch = 0
	cam.transform = Transform3D(Basis.IDENTITY, Vector3(0, 1.6, 0))
	iris.visible = false
	big.visible = false
	toast_t = 0
	for c in crew:
		c.noise_model = noi
		c.restart()
	_drum()
	_refresh()

func _home(it: Shop.Item) -> void:
	it.st = 0
	it.node.visible = true
	it.node.transform = it.home

func left() -> int:
	var n := 0
	for it in shop.items:
		if it.st == 0: n += 1
	return n

func cap_tot() -> int:
	return POCKETS + SACK[lvl]

func say_toast(t: String, d := 2.5) -> void:
	toast.text = t
	toast.visible = true
	toast_t = d

func _unhandled_input(ev: InputEvent) -> void:
	if bot: return
	if ev is InputEventMouseButton and ev.pressed:
		if ev.button_index == MOUSE_BUTTON_WHEEL_UP: lvl = mini(4, lvl + 1)
		if ev.button_index == MOUSE_BUTTON_WHEEL_DOWN: lvl = maxi(0, lvl - 1)
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		_refresh()
	if ev is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not scripted:
		me.rotation.y -= ev.relative.x * 0.0024
		pitch = clampf(pitch - ev.relative.y * 0.0024, -1.3, 1.3)
	if not (ev is InputEventKey and ev.pressed and not ev.echo): return
	match ev.physical_keycode:
		KEY_V: gsil = (gsil + 1) % 5
		KEY_Z:
			if gr == 0:
				glv = (glv + 1) % 5
				vor = VOR_OF[glv]
		KEY_X: sil = (sil + 1) % 3
		KEY_N: _load_shop(5 if shop_lv == 3 else 3)
		KEY_O: glasses = not glasses
		KEY_TAB: panel = not panel
		KEY_R: restart()
		KEY_ESCAPE: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()

func _physics_process(dt: float) -> void:
	me.inside = me.position.z < shop.D / 2 and absf(me.position.x) < shop.W / 2
	lock_t = maxf(0, lock_t - dt)
	for c in crew: c.hush = lock_t > 0
	if not scripted:
		if not banned and (me.inside or banked + got.size() > 0): time += dt
		if bot: _bot(dt)
		else: _walk(dt)
		_hands(dt)
	else:
		me.stealing = false
		me.loud = 0
		held = false
		aiming = false
	_vacuum(dt)
	_grenade(dt)
	_items(dt)
	_cctvs(dt)
	_sound(dt)
	for c in crew:
		if glasses or c.cone.visible: c.draw_cone(glasses)
	toast_t -= dt
	if toast_t <= 0: toast.visible = false
	shake = maxf(0, shake - dt * 1.5)
	cam.h_offset = randf_range(-1, 1) * shake * 0.04
	cam.v_offset = randf_range(-1, 1) * shake * 0.04
	ui.queue_redraw()
	if panel: _refresh()

func _walk(_dt: float) -> void:
	cam.rotation.x = pitch
	var v := Vector2(int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A)),
		int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W)))
	var run := Input.is_physical_key_pressed(KEY_SHIFT) and not held
	me.velocity = me.basis * Vector3(v.x, 0, v.y).normalized() * (5.0 if run else (2.2 if held else 3.0))
	if gr == 3 and me.inside: # il vortice tira un po' anche te
		var to := gr_c - me.position
		to.y = 0
		if to.length() < RADIUS[glv] and to.length() > 0.8: me.velocity += to.normalized() * 1.2
	me.moving_fast = run and v != Vector2.ZERO
	me.move_and_slide()
	me.position.y = 0
	if banned: me.position.z = maxf(me.position.z, shop.D / 2 + 0.6)

func _free(a: Vector3, b: Vector3) -> bool:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1)).is_empty()

func _at_chute() -> bool:
	return not me.inside and Vector2(me.position.x - shop.chute.x, me.position.z - shop.chute.z).length() < 1.7

func _hands(dt: float) -> void:
	var e := Input.is_physical_key_pressed(KEY_E) and not bot
	var rmb := (bot_rmb or force_rmb) if bot else Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
	if not e and not rmb: locked = false
	if vac == 2 and charge > 0 and (bot_cancel if bot else Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)):
		charge = 0 # annulla la carica: il motore si sgonfia e nessuno se ne accorge
		locked = true
		play("full", 1.6, -8)
	held = rmb and not locked and not banned and lock_t <= 0
	# furto a mano
	aim = null
	var o := cam.global_position
	var f := -cam.global_basis.z
	var bd := 0.16
	if not held and me.inside and not bot:
		for it in shop.items:
			if it.st != 0: continue
			var to := it.home.origin - o
			var d := to.dot(f)
			if d < 0.2 or d > 2.0: continue
			var off := (to - f * d).length()
			if off < bd and _free(o, it.home.origin):
				bd = off
				aim = it
	me.browsing = aim != null and not e
	me.stealing = false
	if _at_chute() and (e or bot) and got.size() > 0:
		banked += got.size()
		got = []
		_drum()
		play("bank")
	elif aim and e and not locked and not banned and lock_t <= 0:
		if got.size() >= cap_tot(): say_toast("Sacco pieno! Svuotalo nello Scivolo arancione, fuori.")
		else:
			me.stealing = true
			steal_t += dt
			if steal_t >= STEAL:
				steal_t = 0
				aim.st = 2
				aim.node.visible = false
				got.append(aim)
				_drum()
				play("take")
	if not me.stealing: steal_t = 0
	# granata: tieni G per mirare, rilascia per lanciare
	var g := Input.is_physical_key_pressed(KEY_G) and not bot and gr == 0 and not banned
	if aiming and not g and gr == 0 and not banned: _throw()
	aiming = g
	_arc()

# --- aspiratore ---
func _scan() -> void:
	cone = []
	var o := cam.global_position
	var f := -cam.global_basis.z
	var r: float = RANGE[lvl]
	for it in shop.items:
		if it.st != 0: continue
		var to := it.home.origin - o
		var d := to.length()
		if d > r or to.dot(f) < d * 0.866: continue
		if _free(o, it.home.origin): cone.append([d * (2.0 - to.dot(f) / d), it])
	cone.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])

func _room() -> int:
	return cap_tot() - got.size() - pending

func _pull(n: int, quick: bool) -> int:
	var k := 0
	var i := 0
	while k < n and i < cone.size() and _room() > 0:
		var it: Shop.Item = cone[i][1]
		i += 1
		if it.st != 0: continue
		it.st = 1
		it.t = 0
		it.from = it.node.position
		it.dur = 0.35 + 0.09 * (it.from - cam.global_position).length() + (k * 0.012 if quick else 0.0)
		it.spin = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9))
		active.append(it)
		pending += 1
		k += 1
	return k

func _vacuum(dt: float) -> void:
	var rate: float = RATE[lvl]
	me.ear = EAR[sil]
	cone_t -= dt
	if not held and gulp_t <= 0:
		for q: Array in cone:
			if q[1].st == 0: q[1].node.transform = q[1].home
		cone = []
	elif cone_t <= 0:
		cone_t = 0.08
		for q: Array in cone:
			if q[1].st == 0: q[1].node.transform = q[1].home
		_scan()
	var loud := 0.0
	if held and _room() <= 0:
		full_t -= dt
		if full_t <= 0:
			full_t = 0.7
			play("full")
			shake = 0.5
			say_toast("Sacco pieno! Svuotalo nello Scivolo arancione, fuori.")
	match vac:
		0:
			revs = move_toward(revs, 1.0 if held else 0.0, dt * 5)
			if held:
				loud = 1.0
				me.stealing = true
				acc += rate * dt
		1:
			revs = move_toward(revs, 1.0 if held else 0.0, dt / (2.5 if held else 0.8))
			if held:
				loud = lerpf(0.3, 1.8, revs)
				me.stealing = true
				acc += rate * lerpf(0.4, 1.7, revs) * dt
		2:
			if held:
				charge = minf(2.0, charge + dt)
				loud = 0.25
			elif charge > 0:
				if charge > 0.25 and not scripted and not locked:
					_scan()
					var n := _pull(ceili(rate * charge * 1.4), true)
					play("gulp", 1.3 - charge * 0.3)
					shake = 0.5 + charge * 0.6
					gulp_t = 0.8
					if n == 0: say_toast("A vuoto!", 1)
				charge = 0
			revs = charge / 2.0
			if gulp_t > 0:
				gulp_t -= dt
				loud = 2.5
				me.stealing = me.stealing or gulp_t > 0.3
				revs = 1.0
	if vac != 2:
		charge = 0
		gulp_t = 0
		if held:
			while acc >= 1.0:
				acc -= 1.0
				if _pull(1, false) == 0: acc = 0
		else: acc = 0.95 # il primo risucchio e' quasi immediato
	me.loud = loud * SIL[sil]
	if not me.inside: me.stealing = false
	var on := held or gulp_t > 0
	if on:
		for q: Array in cone: # tremolio delle bustine nel cono
			var it: Shop.Item = q[1]
			if it.st == 0:
				it.node.position = it.home.origin + Vector3(randf_range(-1, 1), randf_range(-0.3, 1), randf_range(-1, 1)) * 0.012
				it.node.rotation.z = randf_range(-0.12, 0.12)
	var tr := revs if on else 0.0
	gun.position = gun.position.lerp(Vector3(randf_range(-1, 1), randf_range(-1, 1), 0.0) * 0.006 * tr + Vector3(0, 0, charge * 0.05), minf(1, dt * 18))
	streak.visible = tr > 0.05
	streak.scale = Vector3.ONE * RANGE[lvl]
	(streak.material_override as ShaderMaterial).set_shader_parameter("k", tr)
	combo_t -= dt
	if combo_t <= 0: combo = 0

func _arrive(it: Shop.Item) -> void:
	it.st = 2
	it.node.visible = false
	pending -= 1
	got.append(it)
	combo += 1
	combo_t = 0.6
	play("plop", minf(2.2, 0.85 + combo * 0.035), -3)
	gun.position.z += 0.035
	drum.scale = Vector3(1.12, 0.94, 1.12)
	_drum()

func _drum() -> void:
	var k := float(got.size()) / cap_tot()
	for i in minis.size(): minis[i].visible = i < ceili(k * minis.size())

# --- movimento delle bustine in volo ---
func _items(dt: float) -> void:
	drum.scale = drum.scale.lerp(Vector3.ONE, minf(1, dt * 12))
	if active.is_empty(): return
	var keep: Array = []
	var noz := gun.to_global(Vector3(0.17, -0.19, -0.64))
	for it: Shop.Item in active:
		it.t += dt
		match it.st:
			1:
				var k := minf(1, it.t / it.dur)
				var side := it.from.direction_to(noz).cross(Vector3.UP)
				it.node.position = it.from.lerp(noz, k) + (side + Vector3.UP * 0.4) * sin(k * TAU * 1.5) * 0.07 * sin(k * PI)
				it.node.basis = it.home.basis
				it.node.scale = Vector3.ONE * (1.0 if k < 0.7 else lerpf(1.0, 0.3, (k - 0.7) / 0.3))
				if k >= 1:
					_arrive(it)
					continue
			3:
				if _vortex_move(it):
					if it.fake: it.node.queue_free()
					else:
						it.st = 2
						it.node.visible = false
						gr_n += 1
						banked += 1
						if gr_n % maxi(1, shop.items.size() / 60) == 0: play("plop", 1.0 + 1.2 * float(gr_n) / shop.items.size(), -6)
					continue
			4:
				# dal sacco al commesso, poi sullo scaffale
				if it.t >= 0 and it.t < 0.5:
					var k := it.t / 0.5
					it.node.visible = true
					it.node.position = it.from.lerp(it.to, k) + Vector3.UP * sin(k * PI) * 0.7
					it.node.rotation = it.spin * it.t
					it.node.scale = Vector3.ONE
				elif it.t > 1.6:
					_home(it)
					continue
		keep.append(it)
	active = keep

func _back(it: Shop.Item, from: Vector3, who: Clerk, delay := 0.0) -> void:
	it.st = 4
	it.t = -delay
	it.from = from
	it.to = who.global_position + Vector3(0, 1.2, 0)
	it.spin = Vector3(randf_range(-12, 12), randf_range(-12, 12), 0)

func _give_back(list: Array, who: Clerk) -> void:
	var i := 0
	for it: Shop.Item in list:
		got.erase(it)
		_back(it, cam.global_position + me.basis * Vector3(0.2, -0.4, -0.4), who, minf(1.0, 0.04 * i))
		i += 1
		active.append(it)
	_drum()

# --- chi ti becca ---
func _on_busted(who: Clerk) -> void:
	if lock_t > 0 or scripted or shut_t >= 0: return
	lock_t = 1.5
	busts += 1
	var sucking := held or gulp_t > 0 or charge > 0
	strikes += 2 if who.kind == 3 else 1
	play("whistle" if who.kind == 3 else "full")
	locked = true
	me.stealing = false
	charge = 0
	gulp_t = 0
	shake = 0.8
	for it: Shop.Item in active: # quelle ancora in aria tornano a posto
		if it.st == 1:
			_back(it, it.node.position, who)
			pending -= 1
	if sucking: _give_back(got.slice(maxi(0, got.size() - 10)), who)
	elif aim:
		_back(aim, aim.home.origin, who)
		active.append(aim)
	if strikes >= 3: _eject("CHIUSO PER TE FINO A DOMANI")

func _on_alerted(who: Clerk) -> void:
	var best: Clerk
	for c in crew:
		if c.kind == 3 and c != who and c.st == Clerk.St.CALM and (best == null or (c.global_position - who.global_position).length() < (best.global_position - who.global_position).length()): best = c
	if best and who.kind != 3: best.divert = me.global_position

func _on_caught(who: Clerk) -> void:
	if scripted or banned or not me.inside: return
	var n := mini(POCKETS, got.size())
	n += (got.size() - n) / 4
	say_toast("Preso! Confiscate %d bustine su %d." % [n, got.size()], 3)
	_give_back(got.slice(got.size() - n), who)
	play("full")
	shake = 0.8
	if shut_t >= 0: _eject("CHIUSO PER TE FINO A DOMANI")
	else: _end_alarm()

func _end_alarm() -> void:
	alarm_on = false
	for c in crew:
		if c.st == Clerk.St.CHASE:
			c._calm_down()
			c._glare = 2

func _cctvs(dt: float) -> void:
	if alarm_on and not me.inside:
		_end_alarm()
		say_toast("Sei fuori: ti tieni tutto.", 2)
	for c in cams:
		c.t += dt
		var k := fmod(c.t, 11.0)
		var a := -1.0
		if k < 4: a = lerpf(-1, 1, k / 4)
		elif k < 5.5: a = 1
		elif k < 9.5: a = lerpf(1, -1, (k - 5.5) / 4)
		c.ang = c.yaw0 + a * deg_to_rad(30) # 30 + meta' del cono = 100 gradi coperti
		c.head.rotation = Vector3(0.3, c.ang, 0)
		var to := me.global_position + Vector3(0, 1.2, 0) - c.global_position
		var flat := Vector2(to.x, to.z).length()
		var sees := me.inside and flat < 9.0 and flat > 1.0 and absf(angle_difference(c.ang, atan2(to.x, to.z))) < deg_to_rad(20) and _free(c.global_position, me.global_position + Vector3(0, 1.4, 0))
		if sees and me.stealing and not alarm_on and not scripted and shut_t < 0:
			var was := int(c.seen / 0.2)
			if c.seen == 0: c.snd.play()
			c.seen += dt
			if int(c.seen / 0.2) != was: c.snd.play()
			if c.seen > 0.8:
				c.seen = 0
				alarm_on = true
				alarms += 1
				say_toast("ALLARME! Esci dal negozio!", 3)
				var best: Clerk
				for q in crew:
					if q.kind < 3 and (best == null or (q.global_position - me.global_position).length() < (best.global_position - me.global_position).length()): best = q
				best.st = Clerk.St.CHASE
				best.say("FERMO LÀ!", "ehi", 1.5)
		else: c.seen = 0
		c.led.visible = c.seen == 0 or fmod(c.seen, 0.2) < 0.1
	if alarm_on and fmod(time, 0.5) < dt: play("bip", 0.7)

# --- granata ---
func _sim() -> Array:
	var p := cam.global_position + me.basis * Vector3(0.2, -0.1, -0.3)
	var v := -cam.global_basis.z * 9.5 + Vector3.UP * 2.2
	var out: Array = [p]
	var sp := get_world_3d().direct_space_state
	for i in 160:
		var n := p + v / 60.0
		v.y -= 13.0 / 60
		if n.y > 2.95:
			n.y = 2.95
			v.y = -absf(v.y) * 0.3
		var h := sp.intersect_ray(PhysicsRayQueryParameters3D.create(p, n, 4))
		if not h.is_empty():
			n = Vector3(h.position) + Vector3(h.normal) * 0.06
			v = v.bounce(h.normal) * 0.35
		p = n
		if p.y <= 0.08:
			p.y = 0.08
			out.append(p)
			break
		out.append(p)
	return out

func _in_radius(c: Vector3) -> Array:
	var l: Array = []
	for it in shop.items:
		if it.st == 0 and Vector2(it.home.origin.x - c.x, it.home.origin.z - c.z).length() <= RADIUS[glv]: l.append(it)
	return l

func _arc() -> void:
	var pts: Array = _sim() if aiming else []
	for i in dots.size():
		dots[i].visible = aiming
		if aiming: dots[i].position = pts[mini(pts.size() - 1, 3 + i * maxi(1, pts.size() / dots.size()))]
	ring.visible = aiming
	ear_ring.visible = aiming and gsil > 0 and gsil < 4
	if aiming:
		var c: Vector3 = pts[-1]
		ring.position = Vector3(c.x, 0.04, c.z)
		(ring.mesh as TorusMesh).inner_radius = RADIUS[glv] - 0.08
		(ring.mesh as TorusMesh).outer_radius = RADIUS[glv]
		aim_n = _in_radius(c).size()
		aim_hear = _hearers(c).size()
		ear_ring.position = Vector3(c.x, 0.05, c.z)
		(ear_ring.mesh as TorusMesh).inner_radius = maxf(0.01, GEAR[gsil] - 0.05)
		(ear_ring.mesh as TorusMesh).outer_radius = GEAR[gsil] + 0.02

func _throw() -> void:
	gr_seen = crew.filter(func(c: Clerk) -> bool: return c.z == 2)
	gr_path = _sim()
	gr_i = 0
	gr = 1
	gr_node.visible = true
	play("whoosh", 1.4)

func _grenade(dt: float) -> void:
	match gr:
		1:
			gr_i += dt * 60
			var i := mini(int(gr_i), gr_path.size() - 1)
			gr_node.visible = true
			gr_node.position = gr_path[i]
			gr_node.rotation += Vector3(9, 5, 0) * dt
			if i == gr_path.size() - 1:
				gr = 2
				gr_t = 0
				gr_beep = 0
				gr_c = gr_path[i]
				play("tick", 0.5)
		2:
			gr_t += dt
			gr_beep -= dt
			if gr_beep <= 0:
				gr_beep = lerpf(0.35, 0.06, gr_t / FUSE)
				play("tick", 1.0 + gr_t * 0.6)
				gr_node.scale = Vector3.ONE * 1.5
			gr_node.scale = gr_node.scale.lerp(Vector3.ONE, minf(1, dt * 14))
			if gr_t >= FUSE: _open()
		3:
			gr_t += dt
			var k := gr_t / VTIME
			shake = maxf(shake, (0.35 + 0.4 * k) * clampf(1.5 - (me.position - gr_c).length() / (RADIUS[glv] + 3), 0.2, 1))
			_fx_anim(dt, k)
			for c in crew: # i cappelli volano via
				if c.cap.visible and Vector2(c.position.x - gr_c.x, c.position.z - gr_c.z).length() < RADIUS[glv] + 1 and gr_t > 0.5: _hat(c)
			if gr_t >= VTIME + 0.15:
				gr = 4
				_vortex_end()
	if shut_t >= 0 and not banned and not scripted:
		shut_t += dt
		shop.set_shutter(clampf((shut_t - 1.0) / (SHUT - 1.0), 0, 1))
		if not me.inside and gr == 4: _closed("FUGA! Tieni tutto. Chiuso fino a domani")
		elif me.inside and shut_t >= SHUT:
			_on_caught(crew[0]) # saracinesca chiusa con te dentro: vale come preso

func _vortex_end() -> void:
	for it: Shop.Item in active: # chi e' rimasto in aria per un pelo finisce dentro
		if it.st == 3 and not it.fake:
			it.st = 2
			it.node.visible = false
			gr_n += 1
			banked += 1
	gr_node.visible = false
	for f in fx: f.visible = false
	play(["boom", "pop", "burp"][vor])
	play("pop", 0.8)
	shake = 1.6
	wind.stop()
	big.text = "+%d NELLO SCIVOLO" % gr_n
	big.visible = true
	var id := run_id
	get_tree().create_timer(1.6).timeout.connect(func() -> void:
		if id == run_id and not banned: big.visible = false)
	for c in crew: # chi non ha sentito niente trova gli scaffali vuoti
		if c.st != Clerk.St.CHASE and not banned and not scripted: c.say("...eh?", "gasp", 2.0)

func _open() -> void:
	gr = 3
	gr_t = 0
	var hear := _hearers(gr_c)
	for c: Clerk in gr_seen:
		if not hear.has(c): hear.append(c)
	wind.volume_db = [0, -4, -8, -13, -18][gsil]
	wind.play()
	play("boom", 1.5, [0, -5, -10, -15, -22][gsil])
	for it: Shop.Item in _in_radius(gr_c): _to_vortex(it, false)
	for i in 50: # cartacce
		var it := Shop.Item.new()
		it.node = Shop.box(self, Vector3.ZERO, Vector3(0.12, 0.004, 0.16), Color("fffbe8"))
		var a := randf() * TAU
		var r: float = sqrt(randf()) * minf(RADIUS[glv], 8)
		it.node.position = gr_c + Vector3(cos(a) * r, randf_range(0.1, 1.5), sin(a) * r)
		_to_vortex(it, true)
	if hear.is_empty():
		say_toast("Nessuno ha sentito: il negozio resta aperto.", 3)
		return
	_end_alarm()
	siren.play()
	for c: Clerk in hear:
		c.st = Clerk.St.EJECT
		c.head = c.yaw_to(gr_c)
		c.body = c.head
		c.down = 0
	hear[0].say("MA CHE...?!", "gasp", 1.5)
	shut_t = 0
	say_toast("Ti hanno sentito in %d su %d. SCAPPA prima della saracinesca!" % [hear.size(), crew.size()], 3)
	var id := run_id
	await get_tree().create_timer(1.0).timeout
	if id == run_id and not banned and not scripted:
		for c: Clerk in hear: c.st = Clerk.St.CHASE

func _hearers(c: Vector3) -> Array:
	return crew.filter(func(q: Clerk) -> bool: return Vector2(q.position.x - c.x, q.position.z - c.z).length() < GEAR[gsil])

func _hat(c: Clerk) -> void:
	c.cap.visible = false
	var it := Shop.Item.new()
	it.node = Shop.box(self, c.global_position + Vector3(0, 1.85, 0), Vector3(0.39, 0.12, 0.4), Color("1b2a52") if c.kind == 3 else Color("d35445"))
	_to_vortex(it, true)
	it.dur = 0.0

func _to_vortex(it: Shop.Item, fake: bool) -> void:
	it.st = 3
	it.fake = fake
	it.t = 0
	it.from = it.node.position
	# ritardo prima di staccarsi: prima le vicine
	it.dur = clampf(Vector2(it.from.x - gr_c.x, it.from.z - gr_c.z).length() / RADIUS[glv], 0, 1) * 1.1 + randf() * 0.2
	it.spin = Vector3(randf_range(-9, 9), randf_range(-9, 9), randf_range(-9, 9))
	active.append(it)

## true quando la bustina e' stata inghiottita
func _vortex_move(it: Shop.Item) -> bool:
	var d := it.from - gr_c
	var r0 := Vector2(d.x, d.z).length()
	var a0 := atan2(d.z, d.x)
	var n := it.node
	if gr == 4: return true
	if it.t < it.dur and vor != 1:
		n.rotation.z = randf_range(-0.15, 0.15)
		return false
	match vor:
		0:
			var u := (it.t - it.dur) / 1.6
			if u >= 1: return true
			var r := lerpf(r0, 0.25 + 0.7 * u, 1 - pow(1 - u, 2.2))
			var a := a0 + 11 * u * u + 2 * u
			n.position = Vector3(gr_c.x + cos(a) * r, lerpf(it.from.y, 2.75, minf(1, u * 1.15)), gr_c.z + sin(a) * r)
			n.rotation = it.spin * it.t * 1.3
			n.scale = Vector3.ONE * minf(1, (1 - u) * 4 + 0.15)
		1:
			var hang := VTIME * 0.78
			if it.t < hang:
				var u := clampf(it.t - it.dur, 0, 1)
				u = u * u * (3 - 2 * u)
				var a := a0 + 0.35 * it.t * u
				var r := lerpf(r0, r0 * 0.75, u)
				n.position = Vector3(gr_c.x + cos(a) * r, lerpf(it.from.y, 1.1 + fmod(it.spin.x + 9, 1.5), u), gr_c.z + sin(a) * r)
				it.to = n.position
				n.rotation = it.spin * 0.12 * maxf(0, it.t - it.dur)
				return false
			var u := (it.t - hang) / (VTIME - hang)
			if u >= 1: return true
			n.position = it.to.lerp(gr_c + Vector3(0, 1.5, 0), u * u * u)
			n.scale = Vector3.ONE * lerpf(1, 0.2, u * u * u)
		2:
			var u := (it.t - it.dur) / 1.65
			if u >= 1: return true
			var r := r0 * pow(1 - u, 1.2) + 0.1
			var a := a0 + 14 * u * u + 2.5 * u
			var fall := minf(1, u * 3.5)
			n.position = Vector3(gr_c.x + cos(a) * r, lerpf(it.from.y, 0.12, fall * fall), gr_c.z + sin(a) * r)
			n.rotation = it.spin * it.t * 1.3
			n.scale = Vector3.ONE * minf(1, (1 - u) * 5 + 0.2)
	return false

## Il vortice si rigira e ti spara fuori dalla porta.
func _blast() -> void:
	scripted = true
	var id := run_id
	play("boom", 1.2)
	var a := me.position
	var pts: Array = [a, Vector3(lerpf(a.x, shop.door.x, 0.5), 0.9, lerpf(a.z, shop.door.z, 0.45)), Vector3(shop.door.x, 0.1, shop.door.z - 0.6), shop.outside + Vector3(0, 0, 0.8)]
	if not me.inside: pts = [a, a, a, shop.outside + Vector3(0, 0, 0.8)]
	var t := 0.0
	var yaw := me.rotation.y
	while t < 1.2 and id == run_id:
		t += 1.0 / 60
		var k := minf(1, t / 1.2)
		var i := mini(2, int(k * 3))
		me.position = (pts[i] as Vector3).lerp(pts[i + 1], k * 3 - i)
		# si guarda il negozio allontanarsi mentre si rotola all'indietro
		me.rotation.y = lerp_angle(yaw, 0.0, minf(1, k * 2))
		cam.rotation = Vector3(lerpf(pitch, 0, k) + sin(k * PI) * 0.5, 0, sin(k * 8) * 0.35 * (1 - k))
		shake = 1.0
		await get_tree().physics_frame
	if id != run_id: return
	cam.position.y = 0.55
	shake = 1.5
	siren.stop()
	play("slam")
	shop.set_shutter(1)
	for i in 3: # i cappelli risputati
		var h := Shop.box(self, shop.door + Vector3(randf_range(-0.3, 0.3), 1.5, 0.3), Vector3(0.39, 0.12, 0.4), Color("d35445"))
		var tw := create_tween()
		tw.tween_property(h, "position", me.position + Vector3(-0.8 + i * 0.8, 0.07, -1.3 + 0.2 * i), 0.5 + i * 0.15).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		tw.tween_interval(6)
		tw.tween_callback(h.queue_free)
	await get_tree().create_timer(0.9).timeout
	if id != run_id: return
	var tw2 := create_tween()
	tw2.tween_property(cam, "position:y", 1.6, 0.5).set_trans(Tween.TRANS_BACK)
	pitch = 0
	cam.rotation = Vector3.ZERO
	_closed("CHIUSO PER TE FINO A DOMANI")

func _closed(t: String) -> void:
	scripted = false
	banned = true
	siren.stop()
	shop.set_shutter(1)
	play("slam")
	big.text = t + ("   (+%d)" % gr_n if gr == 4 else "")
	big.visible = true
	for c in crew: c.st = Clerk.St.EJECT
	say_toast("[R] nuova giornata", 99)

## Cacciata lampo, come deciso nel ticket del commesso.
func _eject(t: String) -> void:
	if scripted or banned: return
	scripted = true
	var id := run_id
	var who := crew[0]
	for c in crew:
		c.st = Clerk.St.EJECT
		if (c.global_position - me.global_position).length() < (who.global_position - me.global_position).length(): who = c
	who.say("FUORI!", "out", 1.2)
	var k := 0.0
	while k < 0.6 and id == run_id:
		var d := who.global_position - me.global_position
		me.rotation.y = lerp_angle(me.rotation.y, atan2(-d.x, -d.z), 0.2)
		pitch = lerpf(pitch, 0, 0.2)
		cam.rotation.x = pitch
		k += 1.0 / 60
		await get_tree().physics_frame
	if id != run_id: return
	play("whoosh")
	iris.visible = true
	var tw := create_tween()
	tw.tween_method(_iris, 1.1, 0.0, 0.22)
	await tw.finished
	if id != run_id: return
	me.global_position = shop.outside
	me.rotation.y = 0
	pitch = 0.2
	cam.rotation.x = pitch
	cam.position.y = 0.55
	who.global_position = shop.door + Vector3(0, 0, -0.6)
	who.head = 0
	who.body = 0
	tw = create_tween()
	tw.tween_interval(0.12)
	tw.tween_method(_iris, 0.0, 1.1, 0.2)
	await get_tree().create_timer(0.7).timeout
	if id != run_id: return
	iris.visible = false
	tw = create_tween()
	tw.tween_property(cam, "position:y", 1.6, 0.5).set_trans(Tween.TRANS_BACK)
	_closed(t)

func _iris(r: float) -> void:
	(iris.material as ShaderMaterial).set_shader_parameter("r", r)

# --- suoni continui ---
func _sound(dt: float) -> void:
	var on := revs > 0.02
	if on and not motor.playing: motor.play()
	if not on and motor.playing: motor.stop()
	var p: float = [0.6 + 0.6 * revs, 0.5 + 1.3 * revs, 0.5 + 1.5 * revs][vac]
	motor.pitch_scale = p * (0.8 if held and _room() <= 0 else 1.0)
	motor.volume_db = linear_to_db(maxf(0.01, revs * (0.35 + 0.65 * SIL[sil]) * (0.9 if vac == 0 else 0.4 + 0.9 * revs)))
	if wind.playing: wind.pitch_scale = 0.7 + gr_t / VTIME * 0.9
	siren.volume_db = -12
	# "Ah!" e "bip bip" devono sentirsi: il motore si abbassa quando qualcuno ti sta beccando
	var warn := false
	for c in cams: warn = warn or c.seen > 0
	for c in crew: warn = warn or c.seen > 0
	AudioServer.set_bus_volume_db(1, lerpf(AudioServer.get_bus_volume_db(1), -12.0 if warn else 0.0, minf(1, dt * 15)))
	for c in crew:
		if c.kind == 3 and c.st == Clerk.St.CALM and c._pause <= 0 and fmod(c._walk, TAU) < dt * 4.2 and not c.voice.playing:
			c.voice.stream = snd["jingle"]
			c.voice.play()

# --- costruzione di oggetti e interfaccia ---
func _shader(code: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = code
	return m

func _mesh(parent: Node, mesh: Mesh, m: Material, pos := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = m
	mi.position = pos
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi

func _cyl(top: float, bot: float, h: float) -> CylinderMesh:
	var c := CylinderMesh.new()
	c.top_radius = top
	c.bottom_radius = bot
	c.height = h
	c.radial_segments = 20
	return c

func _gun() -> void:
	gun = Node3D.new()
	cam.add_child(gun)
	var g := Node3D.new()
	g.position = Vector3(0.2, -0.2, -0.42)
	g.scale = Vector3.ONE * 0.62
	g.rotation = Vector3(0.06, 0.1, 0)
	gun.add_child(g)
	_mesh(g, _cyl(0.035, 0.035, 0.42), Shop.mat(Color("4a4f5c")), Vector3(0, 0, -0.05)).rotation.x = PI / 2
	_mesh(g, _cyl(0.1, 0.04, 0.14), Shop.mat(Color("e67e22")), Vector3(0, 0, -0.3)).rotation.x = -PI / 2
	_mesh(g, _cyl(0.075, 0.075, 0.1), Shop.mat(Color("c0392b")), Vector3(0.02, 0.0, 0.14)).rotation.x = PI / 2
	# il sacco e' un barattolo trasparente: si vede quanto e' pieno
	drum = _mesh(g, _cyl(0.085, 0.085, 0.2), Shop.mat(Color(0.75, 0.92, 1.0, 0.22), 0.1), Vector3(0.0, 0.11, 0.03))
	_mesh(drum, _cyl(0.09, 0.09, 0.02), Shop.mat(Color("e67e22")), Vector3(0, 0.1, 0))
	_mesh(drum, _cyl(0.09, 0.09, 0.02), Shop.mat(Color("e67e22")), Vector3(0, -0.1, 0))
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	for i in 24:
		var m := Shop.box(drum, Vector3(rng.randf_range(-0.04, 0.04), -0.08 + 0.16 * i / 24, rng.randf_range(-0.04, 0.04)), Vector3(0.045, 0.06, 0.01), Shop.COLS[i % 4])
		m.rotation = Vector3(rng.randf() * 6, rng.randf() * 6, 0)
		minis.append(m)
	var st := SurfaceTool.new()
	st.append_from(_cyl(0.577, 0.03, 1.0), 0, Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(0, 0, -0.5)))
	streak = _mesh(cam, st.commit(), _shader("""shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform float k = 1.0;
void fragment(){
	float a = UV.x * 26.0; float s = fract(sin(floor(a) * 91.7) * 437.5);
	float l = smoothstep(0.8, 1.0, fract(UV.y * 2.6 - TIME * (1.5 + 2.0 * k) * (0.6 + s) + s * 7.0));
	l *= smoothstep(0.5, 0.1, abs(fract(a) - 0.5));
	ALBEDO = vec3(0.8, 0.93, 1.0); ALPHA = l * 0.28 * k * step(UV.y, 0.5) * smoothstep(0.0, 0.1, UV.y);
}"""), Vector3(0.12, -0.12, -0.5))

func _grenade_bits() -> void:
	gr_node = Node3D.new()
	add_child(gr_node)
	var sp := SphereMesh.new()
	sp.radius = 0.09
	sp.height = 0.18
	_mesh(gr_node, sp, Shop.mat(Color("7d3fc2"), 0.3))
	_mesh(gr_node, _cyl(0.095, 0.095, 0.03), Shop.mat(Color("ffd23e")))
	_mesh(gr_node, _cyl(0.03, 0.04, 0.06), Shop.mat(Color("4a4f5c")), Vector3(0, 0.1, 0))
	var dm := StandardMaterial3D.new()
	dm.albedo_color = Color("ffd23e")
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dm.no_depth_test = true
	var ds := SphereMesh.new()
	ds.radius = 0.03
	ds.height = 0.06
	for i in 26: dots.append(_mesh(self, ds, dm))
	var tm := TorusMesh.new()
	tm.rings = 64
	tm.ring_segments = 6
	ring = _mesh(self, tm, dm)
	var rm := dm.duplicate() as StandardMaterial3D
	rm.albedo_color = Color("ff4030")
	ear_ring = _mesh(self, tm.duplicate(), rm)
	# 0 tromba d'aria
	var v0 := Node3D.new()
	add_child(v0)
	for i in 2:
		_mesh(v0, _cyl(1.5 - i * 0.6, 0.15, 2.9), _shader("""shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
void fragment(){
	float b = fract(UV.x * 3.0 + UV.y * 5.0 + TIME * 1.6);
	float a = smoothstep(0.35, 0.5, b) * smoothstep(0.85, 0.7, b);
	ALBEDO = mix(vec3(0.75, 0.62, 1.0), vec3(1.0), a * 0.6); ALPHA = (a * 0.5 + 0.07) * step(UV.y, 0.5);
}"""), Vector3(0, 1.45, 0))
	fx.append(v0)
	# 1 buco nero
	var v1 := Node3D.new()
	add_child(v1)
	var bs := SphereMesh.new()
	bs.radius = 0.4
	bs.height = 0.8
	var blk := StandardMaterial3D.new()
	blk.albedo_color = Color.BLACK
	blk.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_mesh(v1, bs, blk)
	var q := PlaneMesh.new()
	q.size = Vector2(3, 3)
	_mesh(v1, q, _shader("""shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled;
void fragment(){
	vec2 p = UV * 2.0 - 1.0; float r = length(p); float a = atan(p.y, p.x);
	float w = 0.5 + 0.5 * sin(a * 3.0 + 14.0 * r + TIME * 9.0);
	ALBEDO = mix(vec3(1.0, 0.45, 0.1), vec3(1.0, 0.9, 0.6), w) * 1.6; ALPHA = smoothstep(1.0, 0.3, r) * smoothstep(0.24, 0.32, r) * (0.35 + 0.65 * w);
}""")).rotation.x = 0.35
	fx.append(v1)
	# 2 sciacquone
	var v2 := Node3D.new()
	add_child(v2)
	var q2 := PlaneMesh.new()
	q2.size = Vector2(2, 2)
	_mesh(v2, q2, _shader("""shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
void fragment(){
	vec2 p = UV * 2.0 - 1.0; float r = length(p); float a = atan(p.y, p.x);
	if (r > 1.0) discard;
	float w = smoothstep(0.1, 0.5, sin(a * 4.0 + 7.0 / (r + 0.15) + TIME * 9.0));
	vec3 c = mix(vec3(0.16, 0.5, 0.85), vec3(0.8, 0.95, 1.0), w * 0.7);
	ALBEDO = r < 0.16 ? vec3(0.02, 0.05, 0.12) : c; ALPHA = smoothstep(1.0, 0.75, r) * 0.9;
}"""), Vector3(0, 0.03, 0))
	fx.append(v2)
	for f in fx: f.visible = false

func _fx_anim(dt: float, k: float) -> void:
	var f := fx[vor]
	f.visible = true
	var grow := clampf(k * 8, 0.02, 1)
	match vor:
		0:
			f.position = Vector3(gr_c.x, 0, gr_c.z)
			f.scale = Vector3(grow, 1, grow) * (1 + 0.05 * sin(gr_t * 20))
		1:
			f.position = gr_c + Vector3(0, 1.42, 0)
			f.scale = Vector3.ONE * (lerpf(0.3, 1.1, k / 0.78) if k < 0.78 else maxf(0.02, lerpf(1.1, 0.02, pow((k - 0.78) / 0.22, 3))))
		2:
			f.position = Vector3(gr_c.x, 0, gr_c.z)
			f.scale = Vector3.ONE * grow * (1.0 + RADIUS[glv] * 0.18 * sin(minf(1, k) * PI))
	gr_node.position = gr_c + Vector3(0, 0.0 if vor == 2 else 1.4 * grow, 0)
	gr_node.rotation.y += dt * 25

func _hud() -> void:
	var cl := CanvasLayer.new()
	add_child(cl)
	iris = ColorRect.new()
	iris.set_anchors_preset(Control.PRESET_FULL_RECT)
	iris.mouse_filter = Control.MOUSE_FILTER_IGNORE
	iris.material = _shader("shader_type canvas_item; uniform float r = 1.1; void fragment(){ vec2 p=(UV-0.5)*vec2(1.778,1.0); COLOR=vec4(0.05,0.04,0.08,step(r,length(p))); }")
	cl.add_child(iris)
	ui = Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.draw.connect(_draw_ui)
	cl.add_child(ui)
	toast = _lab(cl, 20, Rect2(240, 540, 800, 60))
	toast.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	big = _lab(cl, 36, Rect2(90, 200, 1100, 70))
	info = RichTextLabel.new()
	info.bbcode_enabled = true
	info.position = Vector2(16, 12)
	info.size = Vector2(520, 480)
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.add_theme_font_size_override("normal_font_size", 15)
	info.add_theme_font_size_override("bold_font_size", 16)
	info.add_theme_constant_override("outline_size", 5)
	info.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	cl.add_child(info)

func _lab(p: Node, size: int, r: Rect2) -> Label:
	var l := Label.new()
	l.position = r.position
	l.size = r.size
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_constant_override("outline_size", 8)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	p.add_child(l)
	return l

func _refresh() -> void:
	var k := "[color=#ffd75e][%s][/color] "
	var t := k % "Rotella" + "Livello aspiratore %d: %s m, %d al sec, sacco +%d\n" % [lvl + 1, str(RANGE[lvl]), RATE[lvl], SACK[lvl]]
	t += k % "X" + "Silenziatore: %s\n" % ["nessuno", "livello 1", "livello 2"][sil]
	t += k % "Z" + "Raggio granata: %d m, [b]%s[/b]\n" % [RADIUS[glv], VOR[vor]]
	t += k % "V" + "Granata silenziosa: %s\n" % ["no, la sente tutto il negozio", "livello 1, si sente a 12 m", "livello 2, si sente a 8 m", "livello 3, si sente a 4 m", "livello 4, non si sente"][gsil]
	t += k % "N" + "Negozio di livello %d\n" % shop_lv
	t += k % "O" + "Occhiali: %s   " % ("accesi" if glasses else "spenti") + k % "Tab" + "numeri   " + k % "R" + "nuova giornata"
	if panel:
		t += "\n\nFlagranti %d   Indagini %d   Allarmi %d" % [busts, invests, alarms]
		for c in crew: t += "\n%s: %s, sospetto %d%%, %s" % [["Distratto", "Curioso", "Girovago", "Controllore"][c.kind], Clerk.ST_NAMES[c.st], c.susp, ["non ti vede", "periferia", "TI VEDE"][c.z]]
	info.text = t

func _draw_ui() -> void:
	var f := ThemeDB.fallback_font
	var c := ui.size / 2
	if not scripted and not banned:
		ui.draw_circle(c, 3, Color(1, 1, 1, 0.9))
		if charge > 0:
			ui.draw_arc(c, 34, -PI / 2, -PI / 2 + TAU, 40, Color(0, 0, 0, 0.4), 8)
			ui.draw_arc(c, 34, -PI / 2, -PI / 2 + TAU * charge / 2.0, 40, Color("7fd8ff"), 8)
		elif steal_t > 0:
			ui.draw_arc(c, 26, -PI / 2, -PI / 2 + TAU, 40, Color(0, 0, 0, 0.5), 7)
			ui.draw_arc(c, 26, -PI / 2, -PI / 2 + TAU * steal_t / STEAL, 40, Color("ffd23e"), 7)
		elif aiming: _text(f, c + Vector2(0, 46), "Rilascia per lanciare: %d bustine nel raggio, ti sentono in %d" % [aim_n, aim_hear], 18)
		elif aim: _text(f, c + Vector2(0, 46), "[E] Ruba   [Tasto destro] Aspira", 18)
		elif got.size() > 0 and _at_chute(): _text(f, c + Vector2(0, 46), "[E] Svuota tasche e sacco", 18)
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and not bot:
			_text(f, c + Vector2(0, 100), "Clic per iniziare  ·  WASD muovi  ·  Maiusc corri  ·  Tasto destro aspira  ·  Tieni G e rilascia: granata  ·  Esc libera il mouse", 16)
	var w := 260.0
	var k := float(got.size()) / cap_tot()
	var y := ui.size.y - 60
	ui.draw_rect(Rect2(c.x - w / 2, y, w, 22), Color(0, 0, 0, 0.5))
	ui.draw_rect(Rect2(c.x - w / 2 + 3, y + 3, (w - 6) * k, 16), Color("ffd23e") if k < 1 else Color("ff4030"))
	_text(f, Vector2(c.x, y + 17), "%d / %d" % [got.size(), cap_tot()], 16)
	if gr == 0: _text(f, Vector2(c.x + w / 2 + 70, y + 17), "[G] Granata", 16)
	for i in 3:
		ui.draw_circle(Vector2(ui.size.x - 120 + i * 34, 36), 12, Color(0, 0, 0, 0.5))
		ui.draw_circle(Vector2(ui.size.x - 120 + i * 34, 36), 9, Color("ff4030") if i < strikes else Color(1, 1, 1, 0.35))
	_text(f, Vector2(ui.size.x - 180, 42), "Richiami", 18)
	_text(f, Vector2(ui.size.x - 185, 76), "Al sicuro: %d   Sugli scaffali: %d   Tempo %d:%02d" % [banked, left(), int(time) / 60, int(time) % 60], 15)

func _text(f: Font, p: Vector2, t: String, s: int) -> void:
	var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x
	ui.draw_string_outline(f, p - Vector2(w / 2, 0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, 6, Color(0, 0, 0, 0.8))
	ui.draw_string(f, p - Vector2(w / 2, 0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, Color.WHITE)

# --- collaudo automatico ---
func _args() -> void:
	var a := OS.get_cmdline_user_args()
	if a.is_empty(): return
	if a[0] == "--bot": _bench(int(a[1]), int(a[2]))
	if a[0] == "--shots": _shots(a[1])
	if a[0] == "--grenade": _bench_gr()
	if a[0] == "--caught": _bench_caught()

## "attento" smette dopo 0,3 s se lo stanno vedendo; "cieco" aspira sempre.
func _bot(dt: float) -> void:
	bot_rmb = false
	bot_cancel = false
	bot_wait -= dt
	me.moving_fast = false
	if bot_style == "fermo" or banned: return
	var danger := 0
	for c in crew:
		if c.z == 2 or c.st == Clerk.St.INVEST or c.st == Clerk.St.BUST: danger = 2
		elif c.z == 1 and c.susp > 45: danger = maxi(danger, 1)
	for c in cams:
		if c.seen > 0: danger = 2
	if alarm_on or _room() <= 0 or (bot_goal == null and got.size() > 0):
		bot_goal = null
		bot_seen = 0
		if not _bot_go(Vector3(shop.chute.x + 1.3, 0, shop.chute.z), dt, 5.0 if alarm_on else 3.0): return
	if bot_goal == null or bot_goal.st != 0:
		bot_goal = null
		var bd := INF
		for it in shop.items:
			if it.st != 0: continue
			var d := (it.stand - me.position).length()
			if d > bd: continue
			if bot_style == "attento":
				for c in crew:
					if c.zone_of(it.stand) > 0: d += 5.0
			if d < bd:
				bd = d
				bot_goal = it
		if bot_goal == null: return
	if not _bot_go(bot_goal.stand, dt, 3.0): return
	var to := bot_goal.home.origin - cam.global_position
	me.rotation.y = atan2(-to.x, -to.z)
	cam.rotation.x = atan2(to.y, Vector2(to.x, to.z).length())
	if bot_style == "attento":
		bot_seen = bot_seen + dt if danger > 0 else 0.0
		if danger > 0 and bot_seen > 0.3:
			bot_wait = 0.4
			bot_cancel = true
			if bot_seen > 3.0:
				bot_goal = shop.items[randi() % shop.items.size()]
				bot_seen = 0
				return
	bot_rmb = bot_wait <= 0 and not locked and not (vac == 2 and charge > 1.5)

func _bot_go(to: Vector3, dt: float, sp: float) -> bool:
	if Vector2(to.x - me.position.x, to.z - me.position.z).length() < 0.2: return true
	if bot_path.is_empty() or (bot_path[-1] - to).length() > 0.4: bot_path = shop.path(me.position, to)
	if bot_path.is_empty(): return true
	var n := bot_path[0] - me.position
	if n.length() < sp * dt * 1.5: bot_path.remove_at(0)
	else:
		me.position += n.normalized() * sp * dt
		me.rotation.y = atan2(-n.x, -n.z)
	return bot_path.is_empty()

func _bench(slv: int, lv: int) -> void:
	bot = true
	if slv != 3: _load_shop(slv)
	lvl = lv
	for style: String in ["attento", "cieco"]:
		bot_style = style
		for n in 3:
			for v in 3:
				noi = n
				vac = v
				var sum := [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
				var runs := 12
				for r in runs:
					seed(r + 1)
					for c in crew: c.rng.seed = r + 1
					restart()
					for c in crew:
						c._t = randf() * 6
						c._step = randi() % 10
						if c.kind >= 2:
							c._way = randi() % c.route.size()
							c.position = c.route[c._way][0]
					bot_goal = null
					bot_path = []
					bot_wait = 0
					bot_seen = 0
					var lim := 0.0
					while lim < 90.0 and not banned and not scripted and left() > 0:
						await get_tree().physics_frame
						lim += 1.0 / 60
					sum[0] += banked + got.size()
					sum[1] += time
					sum[2] += busts
					sum[3] += invests
					sum[4] += alarms
					if strikes >= 3: sum[5] += 1
				print("%s | %s | rumore %d: bustine %.0f, al minuto %.0f, durata %.0f s, flagranti %.1f, indagini %.1f, allarmi %.1f, cacciate %d/%d" % [style, VAC[v], n + 1, sum[0] / runs, sum[0] / sum[1] * 60, sum[1] / runs, sum[2] / runs, sum[3] / runs, sum[4] / runs, sum[5], runs])
	get_tree().quit()

## Bottino vero della granata al centro del negozio, contro la formula dello spec.
func _bench_gr() -> void:
	bot = true
	for slv in [3, 5]:
		_load_shop(slv)
		for g in 5:
			glv = g
			vor = VOR_OF[g]
			gsil = g
			bot_style = "fermo"
			restart()
			me.position = Vector3(1.3, 0, 5.2)
			gr_path = [Vector3(1.3, 0.08, 1.5)]
			gr = 1
			var t := 0.0
			while not banned and t < 9:
				if shut_t >= 0 and not scripted: _bot_go(shop.outside, 1.0 / 60, 5.0)
				await get_tree().physics_frame
				t += 1.0 / 60
			var want := shop.items.size() * minf(1, PI * RADIUS[g] * RADIUS[g] / (shop.W * shop.D))
			print("liv %d raggio %d vortice %s, silenzio %d: prese %d (formula %.0f), chiuso %s dopo %.1f s, perse %d, fuori %s" % [slv, RADIUS[g], VOR[vor], gsil, gr_n, want, banned, t, shop.items.size() - left() - gr_n, me.position.z > shop.D / 2])
	get_tree().quit()

## Resti dentro dopo una granata sentita: preso dal commesso, o chiuso dalla saracinesca.
func _bench_caught() -> void:
	bot = true
	for frozen in [false, true]:
		gsil = 0
		bot_style = "fermo"
		restart()
		me.position = Vector3(1.3, 0, 5.2)
		for i in 44:
			var it: Shop.Item = shop.items[-1 - i]
			it.st = 2
			it.node.visible = false
			got.append(it)
		gr_path = [Vector3(1.3, 0.08, 1.5)]
		gr = 1
		var t := 0.0
		while not banned and t < 15:
			if frozen:
				for c in crew: c.st = Clerk.St.EJECT
			await get_tree().physics_frame
			t += 1.0 / 60
		print("%s: avevo 44, restano %d (attese 30), granata al sicuro %d, chiuso %s dopo %.1f s, fuori %s" % ["saracinesca" if frozen else "commesso", got.size(), gr_n, banned, t, not me.inside])
	get_tree().quit()

func _look(from: Vector3, to: Vector3) -> void:
	me.position = from
	var d := to - from - Vector3(0, 1.6, 0)
	me.rotation.y = atan2(-d.x, -d.z)
	pitch = atan2(d.y, Vector2(d.x, d.z).length())
	cam.rotation.x = pitch

func _shots(dir: String) -> void:
	bot = true
	for s: Array in [[0, 0, "nastro"], [0, 3, "nastro4"]]:
		vac = s[0]
		lvl = s[1]
		restart()
		_look(Vector3(0, 0, -1.2), Vector3(0.3, 0.95, -2.9))
		for i in 75:
			force_rmb = not (vac == 2 and i >= 55)
			await get_tree().physics_frame
			if i == 64: await _snap("%s/vac_%s" % [dir, s[2]])
	force_rmb = false
	for v in 3:
		vor = v
		glv = [1, 4, 2][v]
		gsil = v * 2
		restart()
		_look(Vector3(1.0, 0, 5.2), Vector3(1.0, 1.0, 0.6))
		gr_path = [Vector3(1.0, 0.08, 1.6)]
		gr = 1
		for i in 360:
			await get_tree().physics_frame
			if gr >= 2 and i > 80 and i % 30 == 0: await _snap("%s/vor%d_%03d" % [dir, v, i])
	_load_shop(5)
	_look(Vector3(1.3, 0, 6.5), Vector3(1.3, 1.2, -3))
	await get_tree().create_timer(0.3).timeout
	await _snap(dir + "/liv5")
	get_tree().quit()

func _snap(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path + ".png")
