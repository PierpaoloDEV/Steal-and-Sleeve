extends RefCounted
## PROTOTIPO USA E GETTA. Pezzetti di interfaccia.
const D := preload("res://data.gd")


static func sb(c: Color, r := 8, m := 10, border := Color.TRANSPARENT, bw := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(r)
	s.set_content_margin_all(m)
	s.content_margin_top = m * 0.6
	s.content_margin_bottom = m * 0.6
	s.border_color = border
	s.set_border_width_all(bw)
	return s


static func panel(c: Color, r := 8, m := 10, border := Color.TRANSPARENT, bw := 0) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", sb(c, r, m, border, bw))
	return p


static func label(t: String, size := 16, c := Color("2b2620")) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


static func button(t: String, f: Callable, c := Color("e9dfc9"), fc := Color("2b2620"), size := 15) -> Button:
	var b := Button.new()
	b.text = t
	b.focus_mode = Control.FOCUS_NONE
	skin(b, c, fc, size)
	b.pressed.connect(f)
	return b


static func skin(b: Button, c: Color, fc: Color, size := 15) -> void:
	b.add_theme_font_size_override("font_size", size)
	for s in ["normal", "pressed", "hover", "disabled"]:
		b.add_theme_stylebox_override(s, sb(c.lightened(0.15) if s == "hover" else c, 7, 10))
	for s in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(s, fc)


static func drop(items: Array, sel: int, f: Callable, c: Color, fc := Color("2b2620")) -> OptionButton:
	var o := OptionButton.new()
	for i in items:
		o.add_item(i)
	o.select(sel)
	o.focus_mode = Control.FOCUS_NONE
	skin(o, c, fc)
	o.add_theme_color_override("icon_normal_color", fc)
	o.item_selected.connect(f)
	return o


static func mini_card(c: Dictionary, w := 78.0) -> PanelContainer:
	var p := panel(D.RAR_COL[c.rar], 6, 5, Color("2b2620"), 1)
	p.custom_minimum_size = Vector2(w, 0)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -3)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(v)
	for t in [[c.name, 12], ["★".repeat(c.rar + 1), 11], [D.euro(c.val), 14], [D.tags(c), 10]]:
		if t[0] == "":
			continue
		var l := label(t[0], t[1], Color.WHITE)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.clip_text = true
		v.add_child(l)
	return p
