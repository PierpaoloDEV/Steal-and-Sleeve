extends Control
## PROTOTIPO USA E GETTA. Variante A: foglio di frasi in ordine, con le carte appena passate a fianco.
const D := preload("res://data.gd")
const K := preload("res://ui_kit.gd")

var cfg := {}
var counts := []
var rows: Array = []
var count_lbl: Array = []
var list: VBoxContainer
var log_box: VBoxContainer


func load_preset(p: Dictionary) -> void:
	cfg = {"rules": [], "rest": p.rest}
	for r in p.rules:
		cfg.rules.append({"c": r[0].duplicate(true), "o": r[1]})
	reset()


func decide(c: Dictionary) -> Array:
	for i in cfg.rules.size():
		var ok := true
		for k in cfg.rules[i].c:
			ok = ok and D.matches(c, k)
		if ok:
			return [cfg.rules[i].o, i]
	return [cfg.rest, cfg.rules.size()]


func reset() -> void:
	counts.clear()
	counts.resize(cfg.rules.size() + 1)
	counts.fill(0)
	if list:
		build_list()


func later() -> void:
	reset.call_deferred()


func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	var root := K.panel(Color("f6efdf"), 14, 22)
	root.position = Vector2(50, 50)
	root.size = Vector2(1180, 570)
	add_child(root)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 20)
	root.add_child(h)
	var left := VBoxContainer.new()
	left.size_flags_horizontal = SIZE_EXPAND_FILL
	left.add_theme_constant_override("separation", 10)
	h.add_child(left)
	left.add_child(K.label("Smistatore: cosa faccio con ogni carta?", 24))
	var pr := HBoxContainer.new()
	pr.add_child(K.label("Già pronte:", 15, Color("8a7f6c")))
	for p in D.PRESETS:
		pr.add_child(K.button(p.name, load_preset.bind(p)))
	left.add_child(pr)
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(sc)
	list = VBoxContainer.new()
	list.add_theme_constant_override("separation", 7)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	sc.add_child(list)
	var right := K.panel(Color("e9dfc9"), 10, 12)
	right.custom_minimum_size.x = 270
	h.add_child(right)
	var rv := VBoxContainer.new()
	right.add_child(rv)
	rv.add_child(K.label("Ultime carte passate", 17))
	log_box = VBoxContainer.new()
	log_box.add_theme_constant_override("separation", 4)
	rv.add_child(log_box)
	build_list()


func out_drop(o: int, f: Callable) -> OptionButton:
	var names := []
	for i in 3:
		names.append(D.OUT_SYM[i] + " " + D.OUT[i])
	return K.drop(names, o, f, D.OUT_COL[o], Color.WHITE)


func build_list() -> void:
	for c in list.get_children():
		list.remove_child(c)
		c.queue_free()
	rows.clear()
	count_lbl.clear()
	for i in cfg.rules.size():
		add_rule(i)
	if cfg.rules.size() < 8:
		list.add_child(K.button("+ Aggiungi una riga", func():
			cfg.rules.append({"c": [[0, 0]], "o": 0})
			later(), Color("e9dfc9")))
	var p := K.panel(Color("efe5cf"), 8, 8, Color("d9ccb0"), 2)
	var h := HBoxContainer.new()
	p.add_child(h)
	h.add_child(K.label("       Tutto il resto", 17))
	finish_row(h, cfg.rules.size(), out_drop(cfg.rest, func(x):
		cfg.rest = x
		later()))
	rows.append(p)
	list.add_child(p)


func add_rule(i: int) -> void:
	var r: Dictionary = cfg.rules[i]
	var p := K.panel(Color("fffaf0"), 8, 8, Color("d9ccb0"), 2)
	var h := HBoxContainer.new()
	p.add_child(h)
	var grip := K.label(" ≡ %d " % (i + 1), 20, Color("a3967d"))
	grip.mouse_filter = MOUSE_FILTER_STOP
	grip.mouse_default_cursor_shape = CURSOR_DRAG
	h.add_child(grip)
	var get_d := func(_p):
		var pv := K.panel(Color("fffaf0"), 8, 8)
		pv.add_child(K.label("%d. %s" % [i + 1, D.text(r.c[0])]))
		grip.set_drag_preview(pv)
		return {"row": i}
	var can_d := func(_p, d): return d is Dictionary and d.has("row")
	var do_d := func(_p, d): move(d.row, i)
	grip.set_drag_forwarding(get_d, can_d, do_d)
	p.set_drag_forwarding(Callable(), can_d, do_d)
	for ci in r.c.size():
		var cond: Array = r.c[ci]
		if ci > 0:
			h.add_child(K.label("e", 16))
		var names := []
		for d in D.CONDS:
			names.append(d[0])
		h.add_child(K.drop(names, cond[0], func(x):
			cond[0] = x
			cond[1] = D.DEFVAL[x]
			later(), Color("e9dfc9")))
		if D.CONDS[cond[0]][1].size() > 0:
			h.add_child(K.drop(D.CONDS[cond[0]][1], cond[1], func(x):
				cond[1] = x
				later(), Color("e9dfc9")))
	if r.c.size() < 2:
		h.add_child(K.button("+ e", func():
			r.c.append([2, 3])
			later(), Color("fffaf0"), Color("a3967d")))
	else:
		h.add_child(K.button("− e", func():
			r.c.pop_back()
			later(), Color("fffaf0"), Color("a3967d")))
	finish_row(h, i, out_drop(r.o, func(x):
		r.o = x
		later()))
	h.add_child(K.button("✕", func():
		cfg.rules.remove_at(i)
		later(), Color("fffaf0"), Color("b0533f")))
	rows.append(p)
	list.add_child(p)


func finish_row(h: HBoxContainer, i: int, o: OptionButton) -> void:
	var sp := Control.new()
	sp.size_flags_horizontal = SIZE_EXPAND_FILL
	sp.mouse_filter = MOUSE_FILTER_IGNORE
	h.add_child(sp)
	var l := K.label(str(counts[i]), 14, Color("a3967d"))
	count_lbl.append(l)
	h.add_child(l)
	h.add_child(K.label("→", 20))
	h.add_child(o)


func move(a: int, b: int) -> void:
	var r = cfg.rules[a]
	cfg.rules.remove_at(a)
	cfg.rules.insert(b, r)
	later()


func on_card(c: Dictionary, o: int, i: int) -> void:
	if i < rows.size():
		counts[i] += 1
		count_lbl[i].text = str(counts[i])
		rows[i].modulate = Color(D.OUT_COL[o]).lightened(0.35)
		rows[i].create_tween().tween_property(rows[i], "modulate", Color.WHITE, 0.7)
	var p := K.panel(Color("fffaf0"), 6, 6, D.RAR_COL[c.rar], 2)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -2)
	p.add_child(v)
	v.add_child(K.label("%s  %s  %s" % [c.name, "★".repeat(c.rar + 1), D.euro(c.val)], 13))
	var who := "tutto il resto" if i >= cfg.rules.size() else "riga %d" % (i + 1)
	var l := K.label("%s %s (%s)  %s" % [D.OUT_SYM[o], D.OUT[o], who, D.tags(c)], 12, D.OUT_COL[o].darkened(0.3))
	l.clip_text = true
	v.add_child(l)
	log_box.add_child(p)
	log_box.move_child(p, 0)
	if log_box.get_child_count() > 9:
		log_box.get_child(9).queue_free()
