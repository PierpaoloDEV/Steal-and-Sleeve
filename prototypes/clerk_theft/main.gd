extends Node3D
## PROTOTIPO USA E GETTA. Domanda: come si comporta il commesso perché rubare sia teso ma giusto?
## Tre caratteri (1/2/3), più scelte indipendenti: occhiali (O), segnali (V), severità (X), cacciata (F, C).

const KINDS := ["IL DISTRATTO", "IL CURIOSO", "IL GIROVAGO"]
const KIND_DESC := [
	"Sta al bancone e ha le sue abitudini: telefono, sospiro, occhiata, cassa. Impari il ritmo e rubi quando non guarda.",
	"Sta al bancone ma ti studia: correre o sparire dietro lo scaffale lo insospettisce, guardare le bustine senza rubare lo calma.",
	"Gira tra gli scaffali: ascolta i passi e tieni lo scaffale tra te e lui.",
]
const SIGNALS := ["solo testa, \"?\" e voce", "+ specchi sopra gli scaffali", "+ occhio sullo schermo"]
const OUTS := ["Accompagnato", "Lampo"]
const STEAL := 0.8
const POCKETS := 4

class Thief extends CharacterBody3D:
	var stealing := false
	var moving_fast := false
	var browsing := false
	var inside := false

var shop: Shop
var clerk: Clerk
var me: Thief
var cam: Camera3D
var ui: Control
var info: RichTextLabel
var toast: Label
var big: Label
var iris: ColorRect

var signals := 0
var glasses := false
var panel := false
var out_style := 0
var aim: StaticBody3D
var aim_chute := false
var steal_t := 0.0
var pocket := 0
var banked := 0
var taken := 0
var time := 0.0
var busts := 0
var invests := 0
var banned := false
var scripted := false
var pitch := 0.0
var toast_t := 0.0
var eye_v := 0.0
var locked := false # dopo un flagrante bisogna rilasciare il tasto
var snd := {}
var players: Array[AudioStreamPlayer] = []
var run_id := 0

var bot := false
var bot_style := "attento"
var bot_E := false
var bot_path: Array[Vector3] = []
var bot_goal: StaticBody3D
var bot_wait := 0.0
var bot_seen := 0.0

func _ready() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("a8d8ea")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("cfd6e6")
	e.ambient_light_energy = 0.55
	e.ssao_enabled = true
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.5, 0)
	sun.shadow_enabled = true
	sun.light_energy = 0.9
	add_child(sun)
	shop = Shop.new()
	add_child(shop)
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
	cam.position.y = 1.6
	me.add_child(cam)
	cam.current = true
	clerk = Clerk.new()
	clerk.shop = shop
	clerk.player = me
	add_child(clerk)
	clerk.busted.connect(_on_busted)
	clerk.invest_started.connect(func() -> void: invests += 1)
	snd = {
		"take": Snd.noise(0.16, 0.6, 0.6), "bank": Snd.tones([660, 880, 1100], 0.07),
		"bust": Snd.tones([220, 165], 0.2, 0.6), "slam": Snd.noise(0.5, 0.12, 1.0, 1.0),
		"whoosh": Snd.noise(0.35, 0.3, 0.7),
	}
	for i in 5:
		var pl := AudioStreamPlayer.new()
		add_child(pl)
		players.append(pl)
	_hud()
	restart()
	_args()

func play(n: String) -> void:
	for pl in players:
		if not pl.playing:
			pl.stream = snd[n]
			pl.play()
			return

func restart() -> void:
	run_id += 1
	scripted = false
	banned = false
	locked = false
	pocket = 0
	banked = 0
	taken = 0
	time = 0
	busts = 0
	invests = 0
	steal_t = 0
	me.position = Vector3(2.5, 0, 6.4)
	me.rotation.y = 0
	me.inside = false
	me.stealing = false
	pitch = 0
	cam.transform = Transform3D(Basis.IDENTITY, Vector3(0, 1.6, 0))
	for p in shop.packs:
		shop.take(p, false)
	shop.set_door(true)
	shop.sign_piv.rotation.z = 0
	iris.visible = false
	big.visible = false
	toast_t = 0
	clerk.restart()
	shop.show_mirrors(signals == 1)
	_refresh()

func set_kind(k: int) -> void:
	clerk.kind = k
	restart()
	say_toast(KIND_DESC[k], 6.0)

func say_toast(t: String, d := 2.0) -> void:
	toast.text = t
	toast.visible = true
	toast_t = d

func _unhandled_input(ev: InputEvent) -> void:
	if bot: return
	if ev is InputEventMouseButton and ev.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if ev is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and not scripted:
		me.rotation.y -= ev.relative.x * 0.0024
		pitch = clampf(pitch - ev.relative.y * 0.0024, -1.3, 1.3)
	if not (ev is InputEventKey and ev.pressed and not ev.echo): return
	match ev.physical_keycode:
		KEY_1: set_kind(0)
		KEY_2: set_kind(1)
		KEY_3: set_kind(2)
		KEY_O: glasses = not glasses
		KEY_V:
			signals = (signals + 1) % 3
			shop.show_mirrors(signals == 1)
		KEY_X: clerk.lv = (clerk.lv + 1) % 3
		KEY_C:
			if not scripted and not banned:
				eject()
		KEY_F: out_style = 1 - out_style
		KEY_TAB: panel = not panel
		KEY_R: restart()
		KEY_ESCAPE: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()

func _physics_process(dt: float) -> void:
	me.inside = me.position.z < 4.0 and absf(me.position.x) < 4.0
	if not scripted:
		if not banned and (me.inside or taken > 0): time += dt
		if bot: _bot(dt)
		else: _walk(dt)
		_hands(dt)
	if glasses or clerk.cone.visible: clerk.draw_cone(glasses)
	toast_t -= dt
	if toast_t <= 0: toast.visible = false
	var want: float = [0.0, 0.55, 1.0][clerk.z] if me.inside else 0.0
	eye_v = move_toward(eye_v, want, dt * 5)
	ui.queue_redraw()
	if panel: _refresh()

func _walk(_dt: float) -> void:
	cam.rotation.x = pitch
	var v := Vector2(int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A)),
		int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W)))
	var run := Input.is_physical_key_pressed(KEY_SHIFT)
	var d := me.basis * Vector3(v.x, 0, v.y).normalized()
	me.velocity = d * (5.0 if run else 3.0)
	me.moving_fast = run and v != Vector2.ZERO
	me.move_and_slide()
	me.position.y = 0
	if banned: me.position.z = maxf(me.position.z, 4.6)

func _hands(dt: float) -> void:
	aim = null
	var from := cam.global_position
	var dir := -cam.global_basis.z
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * 2.0, 3))
	if not hit.is_empty() and hit.collider is StaticBody3D and shop.packs.has(hit.collider): aim = hit.collider
	aim_chute = Vector2(me.position.x - Shop.CHUTE.x, me.position.z - Shop.CHUTE.z).length() < 1.7
	var e := bot_E if bot else Input.is_physical_key_pressed(KEY_E)
	if not e: locked = false
	me.browsing = aim != null and not e
	me.stealing = false
	if aim_chute and e and pocket > 0:
		banked += pocket
		pocket = 0
		play("bank")
	elif aim and e and not locked and not banned:
		if pocket >= POCKETS:
			say_toast("Tasche piene! Esci e svuotale nello Scivolo arancione.")
		else:
			me.stealing = true
			steal_t += dt
			if steal_t >= STEAL:
				steal_t = 0
				pocket += 1
				taken += 1
				shop.take(aim, true)
				play("take")
	if not me.stealing: steal_t = 0

func _on_busted() -> void:
	busts += 1
	steal_t = 0
	locked = true
	me.stealing = false
	play("bust")
	if aim: _confiscate(aim)
	if clerk.strikes >= 3: eject()

## La bustina ti scappa di mano e vola al commesso, poi torna sullo scaffale.
func _confiscate(p: StaticBody3D) -> void:
	var id := run_id
	shop.take(p, true)
	var b := Shop.box(self, p.global_position, Vector3(0.2, 0.28, 0.03), p.get_meta("color"))
	var a := p.global_position
	var tw := create_tween()
	tw.tween_method(func(t: float) -> void:
		b.global_position = a.lerp(clerk.global_position + Vector3(0, 1.25, 0), t) + Vector3(0, sin(t * PI) * 0.7, 0)
		b.rotation = Vector3(t * 9, t * 12, 0), 0.0, 1.0, 0.55).set_delay(0.12)
	tw.tween_interval(0.7)
	tw.tween_callback(func() -> void:
		b.queue_free()
		if id == run_id: shop.take(p, false))

# --- cacciata ---
func eject() -> void:
	scripted = true
	toast_t = 0
	me.stealing = false
	var id := run_id
	clerk.st = Clerk.St.EJECT
	clerk.down = 0.0
	if out_style == 0: await _escort(id)
	else: await _flash(id)
	if id != run_id: return
	banned = true
	big.text = "CHIUSO PER TE FINO A DOMANI"
	big.visible = true
	say_toast("[R] nuova giornata", 99)
	scripted = false

func _face(v: Vector3, dt: float, sp := 8.0) -> void:
	var d := v - me.global_position
	me.rotation.y = lerp_angle(me.rotation.y, atan2(-d.x, -d.z), minf(1, dt * sp))
	pitch = lerpf(pitch, 0.0, minf(1, dt * sp))
	cam.rotation.x = pitch

func _clerk_face(v: Vector3) -> void:
	clerk.head = clerk.yaw_to(v)
	clerk.body = clerk.head

## Arriva, ti prende per il colletto e ti porta alla porta.
func _escort(id: int) -> void:
	clerk.say("ADESSO BASTA!", "out", 1.6)
	var dt := 1.0 / 60
	var path: Array[Vector3] = []
	if me.inside: path = shop.path(clerk.global_position, me.global_position)
	var t := 0.0
	while t < 3.0 and id == run_id and (clerk.global_position - me.global_position).length() > 0.95 and not path.is_empty():
		_step_clerk(path, 5.5, dt)
		_face(clerk.global_position, dt)
		t += dt
		await get_tree().physics_frame
	if id != run_id: return
	clerk.say("Fuori di qui!", "ehi", 2.0)
	path = shop.path(me.global_position, Shop.OUTSIDE)
	var off := 0.0
	while not path.is_empty() and id == run_id:
		var n := path[0] - me.global_position
		n.y = 0
		if n.length() < 0.06:
			path.remove_at(0)
			continue
		me.global_position += n.normalized() * minf(n.length(), 3.4 * dt)
		off += dt
		# trascinato all'indietro: vedi la sua faccia mentre il negozio si allontana
		var back := me.global_position - n.normalized() * 0.95
		clerk.global_position = clerk.global_position.lerp(Vector3(back.x, 0, minf(back.z, 3.6)), minf(1, dt * 9))
		_clerk_face(me.global_position)
		clerk._walk += dt * 14
		_face(clerk.global_position, dt, 10)
		cam.position.y = 1.5 + absf(sin(off * 9)) * 0.06
		cam.rotation.z = sin(off * 9) * 0.03
		await get_tree().physics_frame
	if id != run_id: return
	clerk.global_position = Vector3(2.5, 0, 3.55)
	_clerk_face(me.global_position)
	await _door(id, 0.35, 0.35)

## Taglio comico: buio a cerchio, e sei già sul marciapiede.
func _flash(id: int) -> void:
	clerk.say("FUORI!", "out", 1.2)
	var t := 0.0
	while t < 0.6 and id == run_id:
		_clerk_face(me.global_position)
		_face(clerk.global_position, 1.0 / 60, 12)
		t += 1.0 / 60
		await get_tree().physics_frame
	if id != run_id: return
	play("whoosh")
	iris.visible = true
	var tw := create_tween()
	tw.tween_method(_iris, 1.1, 0.0, 0.22)
	await tw.finished
	if id != run_id: return
	me.global_position = Shop.OUTSIDE
	me.rotation.y = 0
	pitch = 0.25
	cam.rotation.x = pitch
	cam.position.y = 0.55 # seduto sul marciapiede
	clerk.global_position = Vector3(2.5, 0, 3.55)
	_clerk_face(me.global_position)
	tw = create_tween()
	tw.tween_interval(0.12)
	tw.tween_method(_iris, 0.0, 1.1, 0.2)
	await _door(id, 0.35, 0.14)
	if id != run_id: return
	iris.visible = false
	tw = create_tween()
	tw.tween_property(cam, "position:y", 1.6, 0.5).set_trans(Tween.TRANS_BACK)

func _iris(r: float) -> void:
	(iris.material as ShaderMaterial).set_shader_parameter("r", r)

func _door(id: int, wait: float, dur: float) -> void:
	await get_tree().create_timer(wait).timeout
	if id != run_id: return
	var tw := create_tween()
	tw.tween_property(shop.door, "rotation:y", 0.0, dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await tw.finished
	if id != run_id: return
	shop.set_door(false)
	play("slam")
	tw = create_tween()
	tw.tween_method(func(k: float) -> void:
		shop.sign_piv.rotation.z = sin(k * 22) * 0.45 * (1 - k)
		cam.h_offset = sin(k * 90) * 0.04 * maxf(0, 1 - k * 4)
		cam.rotation.z = lerpf(cam.rotation.z, 0.0, 0.2), 0.0, 1.0, 1.3)
	await get_tree().create_timer(0.8).timeout

func _step_clerk(path: Array[Vector3], sp: float, dt: float) -> void:
	var n := path[0] - clerk.global_position
	n.y = 0
	if n.length() < sp * dt * 1.5:
		path.remove_at(0)
	else:
		clerk.global_position += n.normalized() * sp * dt
	clerk._walk += dt * 18
	_clerk_face(me.global_position)

# --- interfaccia ---
func _hud() -> void:
	var cl := CanvasLayer.new()
	add_child(cl)
	iris = ColorRect.new()
	iris.set_anchors_preset(Control.PRESET_FULL_RECT)
	iris.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sm := ShaderMaterial.new()
	sm.shader = Shader.new()
	sm.shader.code = "shader_type canvas_item; uniform float r = 1.1; void fragment(){ vec2 p=(UV-0.5)*vec2(1.778,1.0); COLOR=vec4(0.05,0.04,0.08,step(r,length(p))); }"
	iris.material = sm
	cl.add_child(iris)
	ui = Control.new()
	ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.draw.connect(_draw_ui)
	cl.add_child(ui)
	toast = _lab(cl, 20, Rect2(240, 520, 800, 60))
	toast.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	big = _lab(cl, 44, Rect2(140, 120, 1000, 70))
	info = RichTextLabel.new()
	info.bbcode_enabled = true
	info.position = Vector2(16, 12)
	info.size = Vector2(440, 400)
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.add_theme_font_size_override("normal_font_size", 15)
	info.add_theme_font_size_override("bold_font_size", 17)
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
	var t := "[b]%d. %s[/b]   " % [clerk.kind + 1, KINDS[clerk.kind]] + k % "1 2 3" + "cambia\n"
	t += k % "X" + "Severità: %s\n" % clerk.p().n
	t += k % "V" + "Segnali: %s\n" % SIGNALS[signals]
	t += k % "O" + "Occhiali: %s\n" % ("accesi" if glasses else "spenti")
	t += k % "F" + "Cacciata: %s   " % OUTS[out_style] + k % "C" + "provala\n"
	t += k % "R" + "ricomincia   " + k % "Tab" + "numeri\n"
	if panel:
		t += "\nStato: %s\nSospetto: %d%%\nTi vede: %s\nTi sta beccando da: %.2f s\nIndagini: %d   Flagranti: %d" % [Clerk.ST_NAMES[clerk.st], clerk.susp, ["no", "periferia", "DIRETTO"][clerk.z], clerk.seen, invests, busts]
	info.text = t

func _draw_ui() -> void:
	var f := ThemeDB.fallback_font
	var c := ui.size / 2
	if not scripted and not banned:
		ui.draw_circle(c, 3, Color(1, 1, 1, 0.9))
		if me.stealing:
			ui.draw_arc(c, 26, -PI / 2, -PI / 2 + TAU, 40, Color(0, 0, 0, 0.5), 7)
			ui.draw_arc(c, 26, -PI / 2, -PI / 2 + TAU * steal_t / STEAL, 40, Color("ffd23e"), 7)
		elif aim: _text(f, c + Vector2(0, 46), "[E] Ruba (tieni premuto)", 18)
		elif aim_chute and pocket > 0: _text(f, c + Vector2(0, 46), "[E] Svuota tasche", 18)
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and not bot:
			_text(f, c + Vector2(0, 110), "Clic per iniziare  ·  WASD muovi  ·  Maiusc corri  ·  E ruba  ·  Esc libera il mouse", 18)
	for i in POCKETS:
		var r := Rect2(c.x - POCKETS * 23 + i * 46, ui.size.y - 92, 38, 50)
		ui.draw_rect(r, Color(0, 0, 0, 0.45))
		if i < pocket: ui.draw_rect(r.grow(-5), Color("ffd23e"))
		ui.draw_rect(r, Color(1, 1, 1, 0.7), false, 2)
	for i in 3:
		ui.draw_circle(Vector2(ui.size.x - 120 + i * 34, 36), 12, Color(0, 0, 0, 0.5))
		ui.draw_circle(Vector2(ui.size.x - 120 + i * 34, 36), 9, Color("ff4030") if i < clerk.strikes else Color(1, 1, 1, 0.35))
	_text(f, Vector2(ui.size.x - 180, 42), "Richiami", 18)
	var per := taken / time * 60 if time > 5 else 0.0
	_text(f, Vector2(ui.size.x - 175, 76), "Al sicuro: %d   Tempo %d:%02d   (%.1f al minuto)" % [banked, int(time) / 60, int(time) % 60, per], 15)
	if signals == 2 and me.inside:
		var p := Vector2(c.x, 58)
		var col := Color(0.8, 0.8, 0.8, 0.6).lerp(Color("ffd23e"), minf(1, eye_v * 2)) if eye_v < 0.6 else Color("ff4030")
		var h := 2.0 + 18.0 * eye_v
		var pts := PackedVector2Array()
		for i in 25: pts.append(p + Vector2(-34 + 68.0 * i / 24, -sin(PI * i / 24) * h))
		for i in 25: pts.append(p + Vector2(34 - 68.0 * i / 24, sin(PI * i / 24) * h))
		ui.draw_polyline(pts, Color(0, 0, 0, 0.6), 9)
		ui.draw_polyline(pts, col, 4)
		if eye_v > 0.2: ui.draw_circle(p, h * 0.55, col)
		if clerk.susp > 1:
			ui.draw_rect(Rect2(p.x - 40, p.y + 28, 80, 6), Color(0, 0, 0, 0.5))
			ui.draw_rect(Rect2(p.x - 40, p.y + 28, 0.8 * clerk.susp, 6), Color("ffd23e").lerp(Color("ff4030"), clerk.susp / 100))

func _text(f: Font, p: Vector2, t: String, s: int) -> void:
	var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x
	ui.draw_string_outline(f, p - Vector2(w / 2, 0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, 6, Color(0, 0, 0, 0.8))
	ui.draw_string(f, p - Vector2(w / 2, 0), t, HORIZONTAL_ALIGNMENT_LEFT, -1, s, Color.WHITE)

# --- collaudo automatico ---
func _args() -> void:
	var a := OS.get_cmdline_user_args()
	if a.is_empty(): return
	if a[0] == "--bot": _bench(a[1])
	if a[0] == "--shots": _shots(a[1])
	if a[0] == "--keys": _keys()

## Un ladro finto: "attento" guarda il commesso e smette se lo vede girarsi (0,3 s di riflessi),
## "cieco" ruba senza guardare mai.
func _bot(dt: float) -> void:
	bot_E = false
	bot_wait -= dt
	me.moving_fast = false
	if bot_style == "fermo": return
	if pocket >= POCKETS or (pocket > 0 and clerk.st == Clerk.St.INVEST and bot_style == "attento"):
		_bot_go(Vector3(Shop.CHUTE.x + 1.2, 0, Shop.CHUTE.z), dt)
		bot_E = aim_chute
		return
	if bot_goal == null or not bot_goal.visible:
		bot_goal = null
		var bd := INF
		for p in shop.packs:
			if not p.visible: continue
			var s: Vector3 = p.get_meta("stand")
			var d := (s - me.position).length()
			if bot_style == "attento" and clerk.zone_of(s) > 0: d += 4.0
			if d < bd:
				bd = d
				bot_goal = p
		if bot_goal == null: return
	var sp: Vector3 = bot_goal.get_meta("stand")
	if not _bot_go(Vector3(sp.x, 0, sp.z), dt): return
	var to := bot_goal.global_position - cam.global_position
	me.rotation.y = atan2(-to.x, -to.z)
	cam.rotation.x = atan2(to.y, Vector2(to.x, to.z).length())
	if bot_style == "cieco":
		bot_E = not locked
		return
	var bad := clerk.z == 2 or (clerk.z == 1 and clerk.susp > 45) or clerk.st == Clerk.St.INVEST or clerk.st == Clerk.St.BUST
	bot_seen = bot_seen + dt if bad else 0.0
	if bad and bot_seen > 0.3:
		bot_wait = 0.4
		if bot_seen > 3.0:
			bot_goal = shop.packs[randi() % 40]
			bot_seen = 0
	bot_E = bot_wait <= 0 and not locked

func _bot_go(to: Vector3, dt: float) -> bool:
	if Vector2(to.x - me.position.x, to.z - me.position.z).length() < 0.2: return true
	if bot_path.is_empty() or (bot_path[-1] - to).length() > 0.4: bot_path = shop.path(me.position, to)
	if bot_path.is_empty(): return true
	var n := bot_path[0] - me.position
	if n.length() < 3.0 * dt * 1.5: bot_path.remove_at(0)
	else:
		me.position += n.normalized() * 3.0 * dt
		me.rotation.y = atan2(-n.x, -n.z)
	return bot_path.is_empty()

func _bench(style: String) -> void:
	bot = true
	bot_style = style
	for k in 3:
		for lv in 3:
			var tot := 0
			var b := 0
			var inv := 0
			var ban := 0
			var secs := 0.0
			for r in 6:
				clerk.kind = k
				clerk.lv = lv
				clerk.rng.seed = r + 1
				seed(r + 1)
				restart()
				bot_goal = null
				bot_path = []
				var lim := 0.0
				while lim < 240.0 and not banned and not scripted and taken < 40:
					await get_tree().physics_frame
					lim += 1.0 / 60
				tot += taken
				secs += time
				b += busts
				inv += invests
				if busts >= 3: ban += 1
			print("%s | %s | %s: bustine %.1f, al minuto %.1f, flagranti %.1f, indagini %.1f, cacciate %d/6, durata %.0f s" % [style, KINDS[k], Clerk.LEVELS[lv].n, tot / 6.0, tot / secs * 60, b / 6.0, inv / 6.0, ban, secs / 6])
	get_tree().quit()

func _shots(dir: String) -> void:
	bot = true
	bot_style = "fermo"
	for s: Array in [["a", 0, 0, Vector3(1.0, 0, 3.0), Vector3(-3.2, 1.5, 1.2)], ["b", 1, 1, Vector3(1.5, 0, -2.2), Vector3(1.1, 2.1, -3.9)],
			["c", 2, 0, Vector3(3.2, 0, 3.3), Vector3(-1, 0.6, 0)], ["d", 2, 2, Vector3(0.8, 0, 0.75), Vector3(0.8, 1.3, -0.3)], ["e", 0, 2, Vector3(3.0, 0, 5.6), Vector3(0, 1.4, 2)]]:
		signals = s[2]
		set_kind(s[1])
		glasses = s[0] == "c"
		_refresh()
		me.position = s[3]
		var to: Vector3 = Vector3(s[4]) - me.position - Vector3(0, 1.6, 0)
		me.rotation.y = atan2(-to.x, -to.z)
		cam.rotation.x = atan2(to.y, Vector2(to.x, to.z).length())
		for i in 100:
			await get_tree().physics_frame
			if s[0] == "d" and i > 70: clerk.susp = 70
		await _snap(dir + "/" + str(s[0]))
	for o in 2:
		signals = 0
		set_kind(0)
		glasses = false
		out_style = o
		me.position = Vector3(1.0, 0, -2.0)
		me.inside = true
		eject()
		for i in 18:
			for j in 14: await get_tree().physics_frame
			await _snap(dir + "/eject%d_%02d" % [o, i])
	get_tree().quit()

func _snap(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path + ".png")

## Prova i tasti veri (eventi simulati) per ogni carattere.
func _key(k: Key, down: bool) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = k
	ev.keycode = k
	ev.pressed = down
	Input.parse_input_event(ev)

func _frames(n: int) -> void:
	for i in n: await get_tree().physics_frame

func _keys() -> void:
	for k: Key in [KEY_1, KEY_2, KEY_3]:
		_key(k, true); _key(k, false)
		await _frames(5)
		var z0 := me.position.z
		_key(KEY_W, true)
		await _frames(50)
		_key(KEY_W, false)
		var moved := z0 - me.position.z
		var g := shop.packs[8]
		var s: Vector3 = g.get_meta("stand")
		me.position = Vector3(s.x, 0, s.z)
		var to := g.global_position - Vector3(s.x, 1.6, s.z)
		me.rotation.y = atan2(-to.x, -to.z)
		pitch = atan2(to.y, Vector2(to.x, to.z).length())
		clerk.lv = 0
		_key(KEY_E, true)
		await _frames(60)
		_key(KEY_E, false)
		await _frames(5)
		print(KINDS[clerk.kind], " camminata ", moved, " m, in tasca ", pocket)
		_key(KEY_C, true); _key(KEY_C, false)
		await _frames(480)
		print("  cacciata: fuori=", me.position.z > 4.0, " chiuso=", banned, " porta=", shop.door.rotation.y, " stile ", OUTS[out_style])
		_key(KEY_F, true); _key(KEY_F, false)
		_key(KEY_O, true); _key(KEY_O, false)
		_key(KEY_V, true); _key(KEY_V, false)
		_key(KEY_TAB, true); _key(KEY_TAB, false)
		await _frames(10)
		_key(KEY_R, true); _key(KEY_R, false)
		await _frames(10)
		print("  dopo R: tasca ", pocket, " chiuso=", banned)
	get_tree().quit()
