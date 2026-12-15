# PROTOTIPO USA E GETTA. D - Scelta dell'utente: lo strappo di A (trascini verso destra), poi tutto come C.
extends "res://flow_c.gd"

var tear := 0.0
var start := Vector2.ZERO
var grab := false
var auto := false
var last := 0.0
const GIVE := 0.25 # tiri fin qui, poi la pellicola cede e lo strappo parte da solo insieme al suono

func hint() -> String:
	if state == "pack" and not grab:
		return "Trascina il mouse verso destra per strappare la bustina (o fai un clic)" + ("   ·   tieni premuto Spazio: raffica" if m.level >= 2 else "")
	return super() if state != "pack" else ""

func _begin() -> void:
	tear = 0.0
	last = 0.0
	grab = false
	auto = false
	super()

func press(p: Vector2) -> void:
	if state == "pack":
		grab = true
		start = p
		if not m.snd.lib.has("real"):
			m.snd.play("crinkle", randf_range(0.9, 1.15), -7)
	elif state == "shown":
		finish()

func drag(p: Vector2) -> void:
	if state == "pack" and grab:
		tear = clampf((p.x - start.x) / 260.0, tear, GIVE)
		if tear >= GIVE:
			_give()

func release(p: Vector2) -> void:
	if state == "pack" and grab:
		grab = false
		if p.distance_to(start) < 8:
			_give()

func advance() -> void:
	if state == "pack" and not auto:
		_give()
	elif state == "shown":
		finish()

func _give() -> void:
	if auto:
		return
	grab = false
	auto = true
	if m.snd.lib.has("real"): # un po' di variazione, così 40 bustine di fila non suonano uguali
		m.snd.play("real", randf_range(0.93, 1.08) * lerpf(1.0, m.spd(), 0.12), randf_range(-2.0, 0.0))

func _process(dt: float) -> void:
	if state != "pack":
		m.snd.rip(0.0, dt)
		return
	if auto:
		tear = minf(1.0, tear + dt * m.spd() / 0.2)
	if not m.snd.lib.has("real"):
		m.snd.rip((tear - last) / maxf(dt, 0.001), dt) # più strappi in fretta, più il suono è forte e acuto
	last = tear
	for p in packs:
		var s: Node3D = p.get_node("strip")
		s.rotation = Vector3(0.5 * tear, 0, -0.5 * tear)
		s.position = Vector3(0.05 * tear, 0.02 * tear, 0.03 * tear)
	if tear >= 1.0:
		_open()

func _open_sound() -> void:
	if m.snd.lib.has("real"):
		return
	m.snd.play("snap", randf_range(0.95, 1.08), -3)
	m.snd.play("slide", 1.0, -10)
