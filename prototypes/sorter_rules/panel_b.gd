extends Control
## PROTOTIPO USA E GETTA. Variante B: tre cassette, ognuna con gli adesivi delle carte che vuole.
const D := preload("res://data.gd")
const K := preload("res://ui_kit.gd")

var cfg := {}
var piles := {} # uscita -> HBoxContainer
var row: HBoxContainer
var inbox: Control
var pal := []


func load_preset(p: Dictionary) -> void:
	cfg = {"order": [], "tags": {0: [], 1: [], 2: []}}
	for r in p.rules:
		if r[1] not in cfg.order:
			cfg.order.append(r[1])
		cfg.tags[r[1]].append(r[0][0].duplicate())
	for o in 3:
		if o != p.rest and o not in cfg.order:
			cfg.order.append(o)
	cfg.order.append(p.rest)
	if row:
		build()


func decide(c: Dictionary) -> Array:
	for i in 2:
		for k in cfg.tags[cfg.order[i]]:
			if D.matches(c, k):
				return [cfg.order[i], i]
	return [cfg.order[2], 2]


func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	for i in [0, 1, 2, 3, 5, 6, 7, 9]: # tolti dopo la prova: set, tendenza, originale, non ancora duplicato
		pal.append([i, D.DEFVAL[i]])
	var root := K.panel(Color("3a3128"), 14, 18)
	root.position = Vector2(50, 30)
	root.size = Vector2(1180, 595)
	add_child(root)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 9)
	root.add_child(v)
	var top := HBoxContainer.new()
	top.add_child(K.label("Chi vuole questa carta?", 24, Color("f6efdf")))
	var sp := Control.new()
	sp.size_flags_horizontal = SIZE_EXPAND_FILL
	top.add_child(sp)
	top.add_child(K.label("Già pronte:", 15, Color("b8aa92")))
	for p in D.PRESETS:
		top.add_child(K.button(p.name, load_preset.bind(p), Color("5a4d3f"), Color("f6efdf")))
	v.add_child(top)
	inbox = Control.new()
	inbox.custom_minimum_size.y = 66
	inbox.z_index = 5
	inbox.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_child(inbox)
	row = HBoxContainer.new()
	row.size_flags_vertical = SIZE_EXPAND_FILL
	row.add_theme_constant_override("separation", 14)
	v.add_child(row)
	v.add_child(K.label("Adesivi: trascinali su una cassetta. Clic o rotella cambiano il valore, clic destro stacca.", 14, Color("b8aa92")))
	var palbox := HFlowContainer.new()
	for k in pal:
		palbox.add_child(sticker(k, -1, -1))
	v.add_child(palbox)
	build()


# o = -1: adesivo del foglio in basso, da copiare
func sticker(k: Array, o: int, idx: int) -> PanelContainer:
	var p := K.panel(Color("ffe68a") if o < 0 else Color("fff3c0"), 4, 8, Color("c9a93a"), 1)
	var l := K.label(D.text(k), 15)
	p.add_child(l)
	p.mouse_default_cursor_shape = CURSOR_POINTING_HAND
	var get_d := func(_p):
		p.set_drag_preview(sticker(k, o, -1))
		return {"k": k.duplicate(), "from": o, "idx": idx}
	var can_d := func(_p, d): return o >= 0 and d is Dictionary and d.has("k")
	var do_d := func(_p, d): put(d, o)
	p.set_drag_forwarding(get_d, can_d, do_d)
	p.gui_input.connect(func(e):
		if not e is InputEventMouseButton:
			return
		var s := 0
		if e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_UP:
			s = 1
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			s = -1
		elif not e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			s = 1
		if s != 0:
			D.step_val(k, s)
			l.text = D.text(k)
		if e.pressed and e.button_index == MOUSE_BUTTON_RIGHT and o >= 0:
			cfg.tags[o].remove_at(idx)
			build.call_deferred())
	return p


func put(d: Dictionary, o: int) -> void:
	if d.from >= 0 and d.idx >= 0:
		cfg.tags[d.from].remove_at(d.idx)
	cfg.tags[o].append(d.k)
	build.call_deferred()


func build() -> void:
	for c in row.get_children():
		row.remove_child(c)
		c.queue_free()
	piles.clear()
	for i in 3:
		crate(i)


func crate(i: int) -> void:
	var o: int = cfg.order[i]
	var col: Color = D.OUT_COL[o]
	var p := K.panel(col.darkened(0.15), 10, 12, col.lightened(0.3), 3)
	p.custom_minimum_size.x = 370
	p.size_flags_horizontal = SIZE_EXPAND_FILL
	row.add_child(p)
	var v := VBoxContainer.new()
	v.mouse_filter = MOUSE_FILTER_IGNORE
	p.add_child(v)
	var h := HBoxContainer.new()
	h.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_child(h)
	if i > 0:
		h.add_child(K.button("◀", swap.bind(i, i - 1), col.darkened(0.35), Color.WHITE))
	var t := K.label("%s %s" % [D.OUT_SYM[o], D.OUT[o]], 22, Color.WHITE)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	h.add_child(t)
	if i < 2:
		h.add_child(K.button("▶", swap.bind(i, i + 1), col.darkened(0.35), Color.WHITE))
	v.add_child(K.label(["Sceglie per prima. Vuole le carte che:", "Poi sceglie lei. Vuole le carte che:", "Prende tutto il resto."][i], 15, Color.WHITE))
	if i < 2:
		var fl := HFlowContainer.new()
		fl.mouse_filter = MOUSE_FILTER_IGNORE
		fl.size_flags_vertical = SIZE_EXPAND_FILL
		for j in cfg.tags[o].size():
			fl.add_child(sticker(cfg.tags[o][j], o, j))
		if cfg.tags[o].is_empty():
			fl.add_child(K.label("(niente: trascina qui un adesivo)", 14, Color(1, 1, 1, 0.75)))
		v.add_child(fl)
		p.set_drag_forwarding(Callable(), func(_p, d): return d is Dictionary and d.has("k"), func(_p, d): put(d, o))
	else:
		var e := Control.new()
		e.size_flags_vertical = SIZE_EXPAND_FILL
		e.mouse_filter = MOUSE_FILTER_IGNORE
		v.add_child(e)
	var pile := HBoxContainer.new()
	pile.custom_minimum_size.y = 74
	pile.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_child(pile)
	piles[o] = pile


func swap(a: int, b: int) -> void:
	var x = cfg.order[a]
	cfg.order[a] = cfg.order[b]
	cfg.order[b] = x
	build.call_deferred()


# la carta appare in alto, poi vola nella sua cassetta
func on_card(c: Dictionary, o: int, _i: int) -> void:
	if not is_visible_in_tree():
		return
	var m := K.mini_card(c, 110)
	inbox.add_child(m)
	m.position = Vector2(inbox.size.x / 2 - 55, 0)
	var tw := m.create_tween()
	tw.tween_interval(0.4)
	tw.tween_callback(fly.bind(m, c, o))


func fly(m: Control, c: Dictionary, o: int) -> void:
	var target: Vector2 = piles[o].global_position - inbox.global_position
	var t := m.create_tween()
	t.tween_property(m, "position", target, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	t.tween_callback(func():
		m.queue_free()
		var pile: HBoxContainer = piles[o]
		var k := K.mini_card(c)
		pile.add_child(k)
		pile.move_child(k, 0)
		if pile.get_child_count() > 4:
			pile.get_child(4).queue_free())
