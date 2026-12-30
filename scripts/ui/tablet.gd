class_name Tablet
extends Control
## Il tablet (SPEC §9.0, "Il tablet"): la sera **Tab** lo tira fuori sulla destra dello schermo, il
## mondo resta visibile e si può camminare; Tab o Esc lo rimettono via. Ha tre schede:
## **I miei pezzi**, **Ferramenta** e **Potenziamenti**.
## - **I miei pezzi** (§6.1): i Pezzi da montare divisi per livello del retrobottega, col
##   gruppo del prossimo livello sotto il lucchetto. Ogni riga ha colore, nome, ingombro e "×N"
##   (grigia a zero). Di sera un clic prende il pezzo in mano (`part_picked`) e rimette via il
##   tablet. In cima c'è il pulsante della **modalità costruzione** (`build_mode_asked`), che si
##   preme solo stando nel retrobottega.
## - **Ferramenta** (§6.3): i macchinari sbloccati coi prezzi, ×1 e ×10 per i nastri, e
##   "Vendi" a metà prezzo per quelli che hai da montare; NUOVO su quelli dell'ultima
##   espansione. Si compra solo di sera, al bancone della Ferramenta (`open` con `at_counter`)
##   o ovunque col Catalogo online; altrimenti è grigia e lo dice.
## - **In cima, sempre:** i soldi, la barra della prossima espansione col pulsante **Espandi** e
##   la barra della villa con la percentuale.
## - **Di giorno si guarda soltanto**, dal gancio del retrobottega (`WallTablet`): lo dice in cima e i prezzi non si premono; l'orologio non
##   si ferma. **Di sera si compra ovunque.** Niente conferma: il prezzo è il pulsante.
## - **La lista** viene da `UpgradeBoard`: sezioni, ordine dal meno caro, tacchette dei livelli
##   (gialle comprate, grigie comprabili, spente quelle del prossimo retrobottega), filtri.
## - **Comprando** si scalano i soldi, sulla riga sbatte il timbro **"COMPRATO"** e si salva.
## - **Potenzia un negozio** è una riga sola ("da 60 €"): un clic sul prezzo la apre e mostra un
##   pulsante per ogni negozio della strada, con nome, livello e prezzo; si sceglie quale.
## Le novità dell'ultima espansione restano "Mai viste prima" finché non lo chiudi di sera.
## Mentre è aperto il mouse è libero per cliccare: chi lo mostra lo dice al giocatore.

## Il tablet è stato tirato fuori o rimesso via.
signal opened
signal closed
## Comprato il livello `level` di `id`, o espanso il retrobottega: chi lo mostra salva.
signal bought(id: String, level: int)
signal expanded(level: int)
## Potenziato il negozio `shop` al livello `level` (§9.4): chi lo mostra salva.
signal shop_leveled(shop: int, level: int)
## Comprato o rivenduto un macchinario alla Ferramenta: chi lo mostra salva.
signal parts_changed
## Il giocatore ha preso in mano il pezzo `id` dalla scheda I miei pezzi.
signal part_picked(id: String)
## Il giocatore ha acceso o spento la modalità costruzione dalla scheda I miei pezzi.
signal build_mode_asked(on: bool)

enum Tab { PARTS, HARDWARE, UPGRADES }
const TAB_KEYS: Array[String] = ["TABLET_TAB_PARTS", "TABLET_TAB_HARDWARE", "TABLET_TAB_UPGRADES"]

const WIDTH := 470.0
## Lo spazio della spunta a sinistra del prezzo.
const TICK_ROOM := 25.0
const MARGIN := 18.0
const FRAME := Color(0.13, 0.12, 0.12)
const ROW_BG := Color(1, 1, 1, 0.75)
const NEW_YELLOW := Color(1.0, 0.86, 0.2)
const BUY_GREEN := Color(0.2, 0.5, 0.3)
const NO_GREY := Color(0.55, 0.55, 0.55)
const TICK_GOLD := Color(0.95, 0.75, 0.15)
const TICK_OPEN := Color(0.62, 0.62, 0.62)
const TICK_NEXT := Color(0.85, 0.85, 0.85)
## Quanto resta il timbro "COMPRATO" prima che la lista si rimetta in ordine.
const STAMP_SECONDS := 0.7

var run: Run
## La scheda mostrata (`Tab`).
var tab: int = Tab.UPGRADES
## Se è aperto al bancone della Ferramenta: lì si compra anche senza Catalogo online.
var at_counter := false
## Se la modalità costruzione è accesa e se adesso si può accendere: li dice la città.
var is_building := func() -> bool: return false
var can_build_here := func() -> bool: return false
## Il filtro scelto: -1 per Tutti, altrimenti un `UpgradeData.Category`.
var category := -1
## Se la sezione Al massimo è aperta (si apre con un clic).
var maxed_open := false
## Se la riga Potenzia un negozio è aperta, coi pulsanti dei negozi.
var shops_open := false

var _money: Label
var _backroom: Label
var _backroom_bar: ProgressBar
var _expand: Button
var _villa_bar: ProgressBar
var _villa: Label
var _villa_name: Label
## Le soglie del bonus velocità, dalla seconda città.
var _speed: Label
var _day_notice: Label
var _filters: Array[Button] = []
var _filters_box: Control
var _tabs: Array[Button] = []
## Le righe della scheda I miei pezzi, per id, e i pulsanti della Ferramenta, per
## "id×quanti" e "sell:id".
var _part_rows := {}
var _machine_buttons := {}
var _hardware_notice := ""
## Il pulsante della modalità costruzione, quando si vede.
var _build_mode: Button
var _list: VBoxContainer
var _scroll: ScrollContainer
## I pulsanti dei prezzi, per id: per i test e per il timbro.
var _buy_buttons := {}
var _rows_by_id := {}
## I pulsanti dei negozi nella riga Potenzia un negozio, per indice del negozio.
var _shop_buttons := {}
## Ciò che la lista mostrava all'ultimo disegno: se cambia si ridisegna.
var _shown_key := ""
var _stamping := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = Cartoleria.theme()
	_build()
	visible = false


## Tira fuori il tablet sul Run `p_run`, sulla scheda `p_tab` (-1 per quella di prima);
## `p_at_counter` se lo si apre al bancone della Ferramenta.
func open(p_run: Run, p_tab := -1, p_at_counter := false) -> void:
	run = p_run
	at_counter = p_at_counter
	if p_tab >= 0:
		_select_tab(p_tab)
	visible = true
	Audio.paper.sheet()
	_shown_key = ""
	_refresh()
	opened.emit()


## Lo rimette via; di sera le novità dell'ultima espansione sono viste.
func close() -> void:
	if not visible:
		return
	visible = false
	Audio.paper.sheet()
	at_counter = false
	if run != null and run.is_evening():
		run.see_news()
	closed.emit()


## Mostra la scheda `p_tab` (`Tab`), come col clic sulla sua linguetta.
func set_tab(p_tab: int) -> void:
	_select_tab(p_tab)
	if run != null:
		_refresh()


## Prende in mano il pezzo `id` dei Pezzi da montare, come col clic sulla sua riga, e rimette
## via il tablet. False se non ne hai o adesso non si costruisce.
func pick(id: String) -> bool:
	if run == null or not run.can_build() or run.part_count(id) <= 0:
		return false
	close()
	part_picked.emit(id)
	return true


## Accende o spegne la modalità costruzione, come col suo pulsante, e rimette via il tablet. False
## se adesso non si può.
func toggle_build_mode() -> bool:
	if run == null or not can_build_here.call():
		return false
	var on: bool = not is_building.call()
	close()
	build_mode_asked.emit(on)
	return true


## Se il pulsante della modalità costruzione si vede ed è attivo (per i test).
func can_press_build_mode() -> bool:
	return _build_mode != null and not _build_mode.disabled


## Compra `count` macchinari `id`, come col pulsante del prezzo nella Ferramenta.
func buy_machine(id: String, count := 1) -> bool:
	if run == null or not run.buy_machine(id, count, at_counter):
		return false
	_stamp(id)
	_refresh_header()
	parts_changed.emit()
	return true


## Rivende un macchinario `id` dei Pezzi da montare, come col pulsante Vendi.
func sell_machine(id: String) -> bool:
	if run == null or not run.sell_machine(id, at_counter):
		return false
	_shown_key = ""
	_refresh()
	parts_changed.emit()
	return true


## Se nella Ferramenta il pulsante per comprarne `count` di `id` si può premere (per i test).
func can_press_machine(id: String, count := 1) -> bool:
	var key := "%s×%d" % [id, count]
	return _machine_buttons.has(key) and not (_machine_buttons[key] as Button).disabled


## Se nella Ferramenta il pulsante Vendi di `id` si vede ed è attivo (per i test).
func can_sell(id: String) -> bool:
	var key := "sell:" + id
	return _machine_buttons.has(key) and not (_machine_buttons[key] as Button).disabled


## Se la riga del pezzo `id` è nella scheda I miei pezzi (per i test).
func shows_part(id: String) -> bool:
	return _part_rows.has(id)


## La scritta grigia della Ferramenta quando non si compra (per i test); vuota se si compra.
func hardware_notice() -> String:
	return _hardware_notice


func _select_tab(p_tab: int) -> void:
	tab = p_tab
	for i in _tabs.size():
		_tabs[i].button_pressed = i == tab
	_filters_box.visible = tab == Tab.UPGRADES
	_shown_key = ""
	_scroll.scroll_vertical = 0


## Compra il prossimo livello di `id`, come col clic sul prezzo. False se non si può.
func buy(id: String) -> bool:
	if run == null or not run.buy_upgrade(id):
		return false
	# Di un consumabile si dice quanti ne hai adesso.
	var level := run.supply(id) if Upgrades.find(id).consumable else run.upgrade_level(id)
	_stamp(id)
	_refresh_header()
	bought.emit(id, level)
	return true


## Potenzia il negozio `shop`, come col suo pulsante nella riga Potenzia un negozio. False se
## non si può.
func level_up_shop(shop: int) -> bool:
	if run == null or not run.level_up_shop(shop):
		return false
	_stamp(Upgrades.SHOP_LEVEL_ID)
	_refresh_header()
	shop_leveled.emit(shop, run.shops[shop].level())
	return true


## Apre o chiude la riga Potenzia un negozio, come col clic sul suo prezzo.
func toggle_shops() -> void:
	shops_open = not shops_open
	_shown_key = ""
	_refresh()


## Se il pulsante del negozio `shop` si può premere adesso (per i test): la riga è aperta e il
## pulsante è attivo.
func can_press_shop(shop: int) -> bool:
	return _shop_buttons.has(shop) and not (_shop_buttons[shop] as Button).disabled


## Quanti pulsanti di negozio si vedono (per i test): 0 a riga chiusa.
func shop_buttons_shown() -> int:
	return _shop_buttons.size()


## Espande il retrobottega, come col pulsante Espandi. False se non si può.
func expand() -> bool:
	if run == null or not run.expand_backroom():
		return false
	_shown_key = ""
	_refresh()
	expanded.emit(run.backroom_level)
	return true


## Sceglie il filtro: -1 Tutti, altrimenti un `UpgradeData.Category`.
func set_category(p_category: int) -> void:
	category = p_category
	for i in _filters.size():
		_filters[i].button_pressed = i - 1 == category
	_shown_key = ""
	_refresh()


## Se il prezzo di `id` si può premere adesso (per i test): c'è ed è attivo.
func can_press(id: String) -> bool:
	return _buy_buttons.has(id) and not (_buy_buttons[id] as Button).disabled


## Se la riga di `id` è in lista (per i test).
func shows(id: String) -> bool:
	return _rows_by_id.has(id)


## Il timbro sulla riga di `id`, se c'è (per i test).
func stamp_on(id: String) -> Label:
	if not _rows_by_id.has(id):
		return null
	return (_rows_by_id[id] as Control).get_node_or_null("Stamp") as Label


## La scritta in cima di giorno; vuota la sera.
func day_notice() -> String:
	return tr(_day_notice.text) if _day_notice.visible else ""


func _process(delta: float) -> void:
	if not visible or run == null:
		return
	if _stamping > 0.0:
		_stamping -= delta
		if _stamping > 0.0:
			return
	_refresh()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("tablet") or event.is_action_pressed("pause") \
			or event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()


## I soldi in breve per le cifre grandi: "60 M €", "1,5 M €"; sotto il milione come sempre.
static func compact_money(cents: int) -> String:
	return MoneyText.compact(cents)


# --- rimettersi in pari col Run ---------------------------------------------------------

func _refresh() -> void:
	_refresh_header()
	var levels := run.shops.map(func(shop: RunShop) -> int: return shop.level())
	var key := "%d|%d|%d|%d|%d|%s|%s|%s|%s|%s|%d|%s|%s|%s|%s" % [run.money, run.phase,
			run.backroom_level, run.news_level, category, maxed_open, str(run.upgrades),
			str(run.supplies), str(levels), shops_open, tab, at_counter, str(run.parts),
			is_building.call(), can_build_here.call()]
	if key == _shown_key:
		return
	_shown_key = key
	match tab:
		Tab.PARTS:
			_rebuild_parts()
		Tab.HARDWARE:
			_rebuild_hardware()
		_:
			_rebuild_list()


func _refresh_header() -> void:
	_money.text = MoneyText.text(run.money)
	var price := run.expansion_price()
	if price > 0:
		_backroom.text = tr("TABLET_BACKROOM") % (run.backroom_level + 1)
		_backroom_bar.value = clampf(float(run.money) / price, 0.0, 1.0)
		_expand.text = tr("TABLET_EXPAND") % MoneyText.text(price)
		_expand.visible = true
		_expand.disabled = not run.can_expand()
		_paint_button(_expand, run.can_expand())
	else:
		_backroom.text = tr("TABLET_BACKROOM_TOP")
		_backroom_bar.value = 1.0
		_expand.visible = false
	_villa_bar.value = run.villa_fraction()
	if run.owns_villa():
		_villa.text = tr("VILLA_SOLD")
	else:
		_villa.text = tr("TABLET_VILLA_PROGRESS") % [villa_percent(run), compact_money(run.villa_price())]
	_villa_name.text = CityTheme.of_city(run.city).goal_short_key
	# Nella prima città le soglie si scoprono solo sul Rogito; dalla seconda si vedono sempre (§9.8).
	_speed.visible = run.city > 1 and not run.owns_villa()
	if _speed.visible:
		_speed.text = CityChangeSheet.speed_text(run.city)
	_day_notice.visible = not run.is_evening()


## La percentuale del prezzo della villa come si legge su tablet e termometro: "12,3%".
static func villa_percent(of_run: Run) -> String:
	return NumberText.percent(NumberText.decimal("%.1f" % (floorf(of_run.villa_fraction() * 1000.0) / 10.0)))


func _clear_list() -> void:
	for child in _list.get_children():
		_list.remove_child(child)
		child.queue_free()
	_buy_buttons.clear()
	_rows_by_id.clear()
	_shop_buttons.clear()
	_part_rows.clear()
	_machine_buttons.clear()
	_hardware_notice = ""
	_build_mode = null


func _rebuild_list() -> void:
	_clear_list()
	var rows := UpgradeBoard.rows(run, category)
	var section := -1
	for row in rows:
		if row.section != section:
			section = row.section
			_list.add_child(_section_title(row.section, UpgradeBoard.count(rows, row.section)))
		if row.section == UpgradeBoard.Section.MAXED and not maxed_open:
			continue
		var line := _row(row)
		_rows_by_id[row.data.id] = line
		_list.add_child(line)


# --- I miei pezzi e la Ferramenta (§6.1, §6.3) --------------------------------------------

## I livelli del retrobottega che hanno macchinari: quelli che hai, poi il prossimo (sotto il
## lucchetto, solo i nomi).
func _machine_levels() -> Array[int]:
	var out: Array[int] = []
	for level in range(Machines.FIRST_BACKROOM, run.backroom_level + 2):
		if not Machines.of_level(level).is_empty():
			out.append(level)
	return out


func _rebuild_parts() -> void:
	_clear_list()
	if run.backroom_level < Machines.FIRST_BACKROOM:
		_list.add_child(_notice(tr("TABLET_PARTS_FROM") % Machines.FIRST_BACKROOM))
	else:
		_list.add_child(_build_mode_button())
	for level in _machine_levels():
		var locked := level > run.backroom_level
		_list.add_child(_level_title(level, locked))
		for data in Machines.of_level(level):
			var line := _part_row(data, locked)
			if not locked:
				_part_rows[data.id] = line
			_list.add_child(line)


func _rebuild_hardware() -> void:
	_clear_list()
	if run.is_evening() and not run.hardware_open(at_counter):
		_hardware_notice = "TABLET_HARDWARE_NEEDS_CATALOG"
	elif not run.is_evening():
		_hardware_notice = "TABLET_HARDWARE_EVENING"
	if not _hardware_notice.is_empty():
		_list.add_child(_notice(tr(_hardware_notice)))
	if run.backroom_level < Machines.FIRST_BACKROOM:
		_list.add_child(_notice(tr("TABLET_PARTS_FROM") % Machines.FIRST_BACKROOM))
	for level in _machine_levels():
		var locked := level > run.backroom_level
		_list.add_child(_level_title(level, locked))
		for data in Machines.of_level(level):
			if not data.for_sale():
				continue
			var line := _machine_row(data, locked)
			if not locked:
				_rows_by_id[data.id] = line
			_list.add_child(line)


## Il pulsante della modalità costruzione (§6.1): fuori dal retrobottega o di giorno è spento e dice
## dove si usa.
func _build_mode_button() -> Button:
	var can: bool = can_build_here.call()
	_build_mode = _price_button(17)
	_build_mode.name = "BuildMode"
	_build_mode.text = "TABLET_BUILD_MODE_WHERE"
	if can:
		_build_mode.text = "TABLET_BUILD_MODE_OFF" if is_building.call() else "TABLET_BUILD_MODE_ON"
	_build_mode.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_build_mode.disabled = not can
	_paint_button(_build_mode, can)
	_build_mode.pressed.connect(toggle_build_mode)
	return _build_mode


func _notice(text: String) -> Label:
	var label := Cartoleria.ink_label(15, Cartoleria.STAMP_RED)
	label.name = "Notice"
	label.text = text
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return label


## "Retrobottega livello N"; quello del prossimo livello col lucchetto.
func _level_title(level: int, locked: bool) -> Control:
	var line := HBoxContainer.new()
	if locked:
		line.add_child(_padlock())
	var label := Cartoleria.ink_label(16, Cartoleria.FADED_INK if locked else Cartoleria.INK)
	label.text = tr("TABLET_SECTION_NEXT" if locked else "TABLET_PARTS_LEVEL") % level
	line.add_child(label)
	return line


## La pastiglia col colore del macchinario, come lo vedi nel retrobottega.
func _swatch(data: MachineData) -> ColorRect:
	var swatch := ColorRect.new()
	swatch.custom_minimum_size = Vector2(16, 16)
	swatch.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	swatch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	swatch.color = data.color
	return swatch


func _row_panel(row_name: String, data: MachineData, faded: bool) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.name = row_name
	var style := Cartoleria.paper(Vector2(8, 5), Color(1, 1, 1, 0.35) if faded else ROW_BG)
	style.shadow_size = 0
	style.border_width_left = 6
	style.border_color = data.color
	panel.add_theme_stylebox_override("panel", style)
	return panel


## Una riga di I miei pezzi: colore, nome, ingombro e quanti ne hai; grigia a zero. Di sera un
## clic la prende in mano.
func _part_row(data: MachineData, locked: bool) -> Control:
	var count := run.part_count(data.id)
	var faded := locked or count == 0
	var panel := _row_panel("Part_" + data.id, data, faded)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 8)
	panel.add_child(line)
	line.add_child(_swatch(data))
	var title := Cartoleria.ink_label(17, Cartoleria.FADED_INK if faded else Cartoleria.INK)
	title.text = data.name_key
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.add_child(title)
	if locked:
		return panel
	var size := Cartoleria.ink_label(14, Cartoleria.FADED_INK)
	size.text = data.footprint_text()
	line.add_child(size)
	var have := Cartoleria.ink_label(17, Cartoleria.FADED_INK if faded else Cartoleria.INK)
	have.name = "Count"
	have.text = "×%d" % count
	line.add_child(have)
	if count > 0 and run.can_build():
		panel.mouse_filter = Control.MOUSE_FILTER_STOP
		panel.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		panel.gui_input.connect(func(event: InputEvent) -> void:
			if event is InputEventMouseButton and event.pressed \
					and event.button_index == MOUSE_BUTTON_LEFT:
				pick(data.id))
	return panel


## Una riga della Ferramenta: nome (NUOVO se viene dall'ultima espansione), effetto, ingombro e
## quanti ne hai, coi prezzi e, se ne hai da montare, Vendi.
func _machine_row(data: MachineData, locked: bool) -> Control:
	var panel := _row_panel("Row_" + data.id, data, locked)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 2)
	panel.add_child(column)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 6)
	column.add_child(line)
	line.add_child(_swatch(data))
	var texts := VBoxContainer.new()
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texts.add_theme_constant_override("separation", 0)
	line.add_child(texts)
	var name_line := HBoxContainer.new()
	texts.add_child(name_line)
	var title := Cartoleria.ink_label(17, Cartoleria.FADED_INK if locked else Cartoleria.INK)
	title.text = data.name_key
	name_line.add_child(title)
	if locked:
		return panel
	if run.news_level > 0 and data.backroom == run.news_level:
		name_line.add_child(_new_tag())
	var detail := Cartoleria.ink_label(13, Cartoleria.FADED_INK)
	detail.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	detail.text = "%s · %s · %s" % [tr(data.effect_key), data.footprint_text(),
			tr("TABLET_PARTS_OWNED") % run.part_count(data.id)]
	texts.add_child(detail)
	var buttons := HBoxContainer.new()
	buttons.alignment = BoxContainer.ALIGNMENT_END
	buttons.add_theme_constant_override("separation", 4)
	column.add_child(buttons)
	if run.part_count(data.id) > 0:
		var sell := _price_button(14)
		sell.name = "Sell"
		sell.text = tr("TABLET_SELL") % MoneyText.text(run.machine_resale(data.id))
		sell.disabled = not run.can_sell_machine(data.id, at_counter)
		_paint_button(sell, not sell.disabled)
		sell.pressed.connect(sell_machine.bind(data.id))
		_machine_buttons["sell:" + data.id] = sell
		buttons.add_child(sell)
	var counts: Array[int] = [1]
	if data.belt:
		counts.append(Machines.BELT_BATCH)
	for count in counts:
		var price := _price_button(16)
		price.name = "Buy%d" % count
		var cost := MoneyText.text(run.machine_price(data.id) * count)
		price.text = "×%d  %s" % [count, cost] if data.belt else cost
		price.disabled = not run.can_buy_machine(data.id, count, at_counter)
		_paint_button(price, run.money >= run.machine_price(data.id) * count and run.hardware_open(at_counter))
		price.pressed.connect(buy_machine.bind(data.id, count))
		_machine_buttons["%s×%d" % [data.id, count]] = price
		buttons.add_child(price)
	return panel


# --- i pezzi ------------------------------------------------------------------------------

func _build() -> void:
	var frame := PanelContainer.new()
	frame.name = "Frame"
	frame.mouse_filter = Control.MOUSE_FILTER_STOP
	frame.anchor_left = 1.0
	frame.anchor_right = 1.0
	frame.anchor_bottom = 1.0
	frame.offset_left = -WIDTH - MARGIN
	frame.offset_right = -MARGIN
	frame.offset_top = MARGIN
	frame.offset_bottom = -MARGIN
	# Se una lingua allunga le scritte, il tablet si allarga verso sinistra, mai fuori schermo.
	frame.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	var outer := StyleBoxFlat.new()
	outer.bg_color = FRAME
	outer.set_corner_radius_all(26)
	outer.set_content_margin_all(12)
	outer.shadow_color = Color(0, 0, 0, 0.4)
	outer.shadow_size = 6
	frame.add_theme_stylebox_override("panel", outer)
	add_child(frame)
	var screen := PanelContainer.new()
	var inner := Cartoleria.paper(Vector2(12, 10), Cartoleria.PAPER)
	inner.set_corner_radius_all(14)
	inner.shadow_size = 0
	screen.add_theme_stylebox_override("panel", inner)
	frame.add_child(screen)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 6)
	screen.add_child(box)

	var top := HBoxContainer.new()
	box.add_child(top)
	var tabs := HBoxContainer.new()
	tabs.name = "Tabs"
	tabs.add_theme_constant_override("separation", 4)
	tabs.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(tabs)
	for i in TAB_KEYS.size():
		var tab_button := _filter_chip(TAB_KEYS[i], Cartoleria.INK)
		tab_button.name = "Tab%d" % i
		tab_button.add_theme_font_size_override("font_size", 17)
		tab_button.button_pressed = i == tab
		tab_button.pressed.connect(set_tab.bind(i))
		_tabs.append(tab_button)
		tabs.add_child(tab_button)
	_money = Cartoleria.ink_label(24, Cartoleria.GAIN_GREEN)
	_money.name = "Money"
	top.add_child(_money)

	var backroom_line := HBoxContainer.new()
	box.add_child(backroom_line)
	_backroom = Cartoleria.ink_label(17)
	backroom_line.add_child(_backroom)
	_backroom_bar = _bar(TICK_GOLD)
	backroom_line.add_child(_backroom_bar)
	_expand = _price_button(16)
	_expand.name = "Expand"
	_expand.pressed.connect(expand)
	backroom_line.add_child(_expand)

	var villa_line := HBoxContainer.new()
	box.add_child(villa_line)
	_villa_name = Cartoleria.ink_label(17)
	villa_line.add_child(_villa_name)
	_villa_bar = _bar(Cartoleria.GAIN_GREEN)
	villa_line.add_child(_villa_bar)
	_villa = Cartoleria.ink_label(15, Cartoleria.FADED_INK)
	villa_line.add_child(_villa)
	_speed = Cartoleria.ink_label(14, Cartoleria.FADED_INK)
	_speed.name = "Speed"
	_speed.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	_speed.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_speed.visible = false
	box.add_child(_speed)

	_day_notice = Cartoleria.ink_label(16, Cartoleria.STAMP_RED)
	_day_notice.name = "DayNotice"
	_day_notice.text = "TABLET_DAY_ONLY_LOOK"
	_day_notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_day_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_day_notice)

	var filters := HFlowContainer.new()
	filters.add_theme_constant_override("h_separation", 4)
	filters.add_theme_constant_override("v_separation", 4)
	box.add_child(filters)
	_filters_box = filters
	var keys: Array[String] = ["TABLET_FILTER_ALL"]
	keys.append_array(UpgradeData.CATEGORY_KEYS)
	for i in keys.size():
		var color := Cartoleria.INK if i == 0 else UpgradeData.CATEGORY_COLORS[i - 1]
		var chip := _filter_chip(keys[i], color)
		chip.button_pressed = i == 0
		chip.pressed.connect(set_category.bind(i - 1))
		_filters.append(chip)
		filters.add_child(chip)

	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	box.add_child(_scroll)
	_list = VBoxContainer.new()
	_list.name = "List"
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_list.add_theme_constant_override("separation", 5)
	_scroll.add_child(_list)


func _section_title(section: UpgradeBoard.Section, count: int) -> Control:
	var panel := PanelContainer.new()
	var color := Color(0, 0, 0, 0)
	if section == UpgradeBoard.Section.NEW:
		color = NEW_YELLOW
	var style := Cartoleria.paper(Vector2(8, 3), color)
	style.shadow_size = 0
	panel.add_theme_stylebox_override("panel", style)
	var line := HBoxContainer.new()
	panel.add_child(line)
	if section == UpgradeBoard.Section.NEXT:
		line.add_child(_padlock())
	var label := Cartoleria.ink_label(16, Cartoleria.INK if section != UpgradeBoard.Section.NEXT \
			else Cartoleria.FADED_INK)
	match section:
		UpgradeBoard.Section.NEW:
			label.text = tr("TABLET_SECTION_NEW") % run.news_level
		UpgradeBoard.Section.AFFORD:
			label.text = "TABLET_SECTION_AFFORD"
		UpgradeBoard.Section.SAVING:
			label.text = "TABLET_SECTION_SAVING"
		UpgradeBoard.Section.NEXT:
			label.text = tr("TABLET_SECTION_NEXT") % (run.backroom_level + 1)
		UpgradeBoard.Section.MAXED:
			label.text = ("▾ " if maxed_open else "▸ ") + tr("TABLET_SECTION_MAXED") % count
			panel.mouse_filter = Control.MOUSE_FILTER_STOP
			panel.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
			panel.gui_input.connect(func(event: InputEvent) -> void:
				if event is InputEventMouseButton and event.pressed \
						and event.button_index == MOUSE_BUTTON_LEFT:
					maxed_open = not maxed_open
					_refresh())
	line.add_child(label)
	return panel


func _row(row: UpgradeBoard.Row) -> Control:
	var data := row.data
	var panel := PanelContainer.new()
	panel.name = "Row_" + data.id
	var style := Cartoleria.paper(Vector2(8, 5), ROW_BG if row.section != UpgradeBoard.Section.NEXT \
			else Color(1, 1, 1, 0.35))
	style.shadow_size = 0
	style.border_width_left = 6
	style.border_color = UpgradeData.CATEGORY_COLORS[data.category]
	panel.add_theme_stylebox_override("panel", style)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 2)
	panel.add_child(column)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 6)
	column.add_child(line)
	var texts := VBoxContainer.new()
	texts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	texts.add_theme_constant_override("separation", 0)
	line.add_child(texts)
	var name_line := HBoxContainer.new()
	texts.add_child(name_line)
	var title := Cartoleria.ink_label(17, Cartoleria.INK if row.section != UpgradeBoard.Section.NEXT \
			else Cartoleria.FADED_INK)
	title.text = data.name_key
	name_line.add_child(title)
	if row.is_new_level:
		name_line.add_child(_new_tag())
	if row.section == UpgradeBoard.Section.NEXT:
		return panel
	var detail := Cartoleria.ink_label(13, Cartoleria.FADED_INK)
	detail.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	detail.text = _detail(row)
	texts.add_child(detail)
	line.add_child(_ticks(row))
	if row.section == UpgradeBoard.Section.MAXED:
		var status := Cartoleria.ink_label(14, Cartoleria.FADED_INK)
		status.text = _maxed_text(row)
		line.add_child(status)
	elif data.id == Upgrades.SHOP_LEVEL_ID:
		# Il prezzo "da …" apre la riga; si compra coi pulsanti dei negozi (§9.0).
		var from := _price_button(16)
		from.name = "Price"
		from.text = ("▾ " if shops_open else "▸ ") + tr("TABLET_FROM") % MoneyText.text(row.price)
		_paint_button(from, run.money >= row.price and run.is_evening())
		from.pressed.connect(toggle_shops)
		_buy_buttons[data.id] = from
		line.add_child(from)
		if shops_open:
			column.add_child(_shop_list())
	else:
		var price := _price_button(16)
		price.name = "Price"
		price.text = MoneyText.text(row.price)
		var can := run.can_buy_upgrade(data.id)
		price.disabled = not can
		_paint_button(price, run.money >= row.price and run.is_evening())
		price.pressed.connect(buy.bind(data.id))
		_buy_buttons[data.id] = price
		line.add_child(price)
		if row.section == UpgradeBoard.Section.SAVING:
			var saving := _bar(TICK_GOLD)
			saving.custom_minimum_size = Vector2(0, 5)
			saving.value = clampf(float(run.money) / row.price, 0.0, 1.0)
			column.add_child(saving)
	return panel


## I pulsanti della riga Potenzia un negozio: uno per negozio della strada, con nome, livello e
## prezzo; chi è già al massimo per il retrobottega lo dice, spento.
func _shop_list() -> Control:
	var list := VBoxContainer.new()
	list.name = "Shops"
	list.add_theme_constant_override("separation", 3)
	for i in run.shops.size():
		var shop := run.shops[i]
		var line := HBoxContainer.new()
		list.add_child(line)
		var label := Cartoleria.ink_label(14)
		label.text = tr("TABLET_SHOP_LINE") % [shop.shop_name, shop.level()]
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_child(label)
		var button := _price_button(14)
		button.name = "Shop%d" % i
		var price := run.shop_level_up_price(i)
		if price > 0:
			button.text = tr("TABLET_SHOP_TO_LEVEL") % [shop.level() + 1, MoneyText.text(price)]
			button.disabled = not run.can_level_up_shop(i)
			_paint_button(button, run.money >= price and run.is_evening())
			button.pressed.connect(level_up_shop.bind(i))
		else:
			button.text = "TABLET_MAXED_FOR_NOW"
			button.disabled = true
			_paint_button(button, false)
		_shop_buttons[i] = button
		line.add_child(button)
	return list


## "effetto · cosa dà il prossimo livello"; per Al massimo solo l'effetto.
func _detail(row: UpgradeBoard.Row) -> String:
	var parts: Array[String] = []
	if not row.data.effect_key.is_empty():
		parts.append(tr(row.data.effect_key))
	if row.section != UpgradeBoard.Section.MAXED:
		var gives := row.data.gives(row.level)
		if not gives.is_empty():
			parts.append(gives)
	# I consumabili (§9.1) dicono quanti ne hai.
	if row.data.consumable and row.section != UpgradeBoard.Section.NEXT:
		parts.append(tr("UPG_OWNED") % run.supply(row.data.id))
	return " · ".join(parts)


func _maxed_text(row: UpgradeBoard.Row) -> String:
	if row.continues_with > 0:
		return tr("TABLET_CONTINUES_WITH") % row.continues_with
	if row.continues_with == 0:
		return tr("TABLET_MAXED_FOR_NOW")
	return tr("TABLET_MAXED")


## Le tacchette dei livelli; oltre `MAX_TICKS` la scritta "6 di 12". Una cosa da un livello
## solo non ne ha.
func _ticks(row: UpgradeBoard.Row) -> Control:
	if row.data.max_level() <= 1:
		return Control.new()
	if row.ticks.size() > UpgradeBoard.MAX_TICKS:
		var count := Cartoleria.ink_label(13, Cartoleria.FADED_INK)
		count.name = "LevelCount"
		count.text = tr("TABLET_LEVELS_COUNT") % [row.level, row.data.max_level()]
		return count
	var ticks := HBoxContainer.new()
	ticks.name = "Ticks"
	ticks.add_theme_constant_override("separation", 3)
	ticks.alignment = BoxContainer.ALIGNMENT_CENTER
	for tick in row.ticks:
		var mark := ColorRect.new()
		mark.custom_minimum_size = Vector2(12, 7)
		mark.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mark.mouse_filter = Control.MOUSE_FILTER_IGNORE
		mark.color = [TICK_GOLD, TICK_OPEN, TICK_NEXT][tick]
		ticks.add_child(mark)
	return ticks


## Il timbro rosso "COMPRATO" che sbatte sulla riga; la lista aspetta che si legga.
func _stamp(id: String) -> void:
	_stamping = STAMP_SECONDS
	if not _rows_by_id.has(id):
		return
	var row := _rows_by_id[id] as Control
	var stamp := Cartoleria.ink_label(26, Cartoleria.STAMP_RED)
	stamp.name = "Stamp"
	stamp.text = "TABLET_BOUGHT"
	stamp.rotation_degrees = -8.0
	stamp.z_index = 5
	row.add_child(stamp)
	stamp.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	stamp.grow_horizontal = Control.GROW_DIRECTION_BOTH
	stamp.grow_vertical = Control.GROW_DIRECTION_BOTH
	stamp.pivot_offset = stamp.get_combined_minimum_size() / 2.0
	stamp.scale = Vector2(2.0, 2.0)
	stamp.modulate.a = 0.0
	var tween := stamp.create_tween().set_parallel()
	tween.tween_property(stamp, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_BACK) \
			.set_ease(Tween.EASE_IN)
	tween.tween_property(stamp, "modulate:a", 1.0, 0.1)
	# Il colpo quando si appoggia sulla riga.
	tween.tween_callback(Audio.paper.stamp).set_delay(0.12)


func _new_tag() -> Control:
	var tag := PanelContainer.new()
	tag.name = "NewTag"
	var style := Cartoleria.paper(Vector2(5, 0), NEW_YELLOW)
	style.shadow_size = 0
	tag.add_theme_stylebox_override("panel", style)
	var label := Cartoleria.ink_label(11)
	label.text = "TABLET_NEW_TAG"
	tag.add_child(label)
	tag.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return tag


## Un lucchetto disegnato a penna, per il gruppo del prossimo retrobottega.
func _padlock() -> Control:
	var lock := Control.new()
	lock.custom_minimum_size = Vector2(14, 16)
	lock.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lock.draw.connect(func() -> void:
		lock.draw_arc(Vector2(7, 7), 4.0, PI, TAU, 10, Cartoleria.FADED_INK, 2.0)
		lock.draw_rect(Rect2(2, 7, 10, 8), Cartoleria.FADED_INK))
	return lock


func _bar(color: Color) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.max_value = 1.0
	bar.step = 0.0
	bar.show_percentage = false
	bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bar.custom_minimum_size = Vector2(60, 10)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var back := StyleBoxFlat.new()
	back.bg_color = Color(0, 0, 0, 0.12)
	back.set_corner_radius_all(5)
	var fill := StyleBoxFlat.new()
	fill.bg_color = color
	fill.set_corner_radius_all(5)
	bar.add_theme_stylebox_override("background", back)
	bar.add_theme_stylebox_override("fill", fill)
	return bar


func _price_button(font_size: int) -> Button:
	var b := Button.new()
	b.add_theme_font_override("font", Cartoleria.hand_font())
	b.add_theme_font_size_override("font_size", font_size)
	b.focus_mode = Control.FOCUS_NONE
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size = Vector2(76, 0)
	return b


## Verde se bastano i soldi, grigio se no (§9.0); di giorno grigio comunque, perché non si preme.
func _paint_button(b: Button, green: bool) -> void:
	var style := StyleBoxFlat.new()
	style.bg_color = BUY_GREEN if green else NO_GREY
	style.set_corner_radius_all(8)
	style.content_margin_left = TICK_ROOM if green else 8.0
	style.content_margin_right = 8
	style.content_margin_top = 2
	style.content_margin_bottom = 2
	b.set_meta("tick", green)
	if not b.draw.is_connected(_draw_tick.bind(b)):
		b.draw.connect(_draw_tick.bind(b))
	b.queue_redraw()
	var hover := style.duplicate() as StyleBoxFlat
	hover.bg_color = style.bg_color.lightened(0.15)
	for state in ["normal", "disabled", "focus"]:
		b.add_theme_stylebox_override(state, style)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", hover)
	for state in ["font_color", "font_disabled_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(state, Color.WHITE if green else Color(1, 1, 1, 0.8))


## La spunta sui pulsanti che si possono premere: non lo dice solo il verde (§10.2).
func _draw_tick(b: Button) -> void:
	if b.get_meta("tick"):
		var y := b.size.y / 2.0
		b.draw_polyline(PackedVector2Array([Vector2(8, y), Vector2(12, y + 5), Vector2(19, y - 6)]),
				Color.WHITE, 2.5, true)


func _filter_chip(key: String, color: Color) -> Button:
	var chip := Button.new()
	chip.text = key
	chip.toggle_mode = true
	chip.focus_mode = Control.FOCUS_NONE
	chip.add_theme_font_override("font", Cartoleria.hand_font())
	chip.add_theme_font_size_override("font_size", 14)
	var off := StyleBoxFlat.new()
	off.bg_color = Color(color, 0.15)
	off.set_corner_radius_all(8)
	off.content_margin_left = 8
	off.content_margin_right = 8
	off.content_margin_top = 1
	off.content_margin_bottom = 1
	var on := off.duplicate() as StyleBoxFlat
	on.bg_color = color
	for state in ["normal", "hover", "focus"]:
		chip.add_theme_stylebox_override(state, off)
	for state in ["pressed", "hover_pressed"]:
		chip.add_theme_stylebox_override(state, on)
	chip.add_theme_color_override("font_color", Cartoleria.INK)
	chip.add_theme_color_override("font_hover_color", Cartoleria.INK)
	chip.add_theme_color_override("font_pressed_color", Color.WHITE)
	chip.add_theme_color_override("font_hover_pressed_color", Color.WHITE)
	return chip
