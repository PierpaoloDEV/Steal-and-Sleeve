extends GdUnitTestSuite
## L'HUD quando cambia la scala dell'interfaccia (SPEC §10.2) o la finestra: lo spazio cambia e
## ogni foglietto torna al suo posto da solo, senza aspettare che cambi quello che c'è scritto.

const BEFORE := Vector2(1280, 720)
## Lo spazio che resta con l'interfaccia al 150%.
const AFTER := Vector2(853, 480)

var _screen: Control


func before_test() -> void:
	_screen = auto_free(Control.new())
	add_child(_screen)
	_screen.size = BEFORE


func test_pockets_stay_at_the_bottom_center() -> void:
	var hud := PocketsHud.new()
	_add(hud)
	hud.show_pockets(3, 3, true)
	await _shrink()
	var slots := hud.get_node("Slots") as Control
	assert_float(slots.position.x + slots.size.x / 2.0).is_equal_approx(AFTER.x / 2.0, 1.0)
	assert_float(slots.position.y + slots.size.y).is_equal_approx(AFTER.y - 24.0, 1.0)
	var note := hud.get_node("FullNote") as Control
	assert_float(note.position.x + note.size.x / 2.0).is_equal_approx(AFTER.x / 2.0, 1.0)
	assert_float(note.position.y + note.size.y).is_less(slots.position.y)


func test_strikes_stay_on_the_right() -> void:
	var hud := StrikesHud.new()
	_add(hud)
	hud.show_strikes(1)
	await _shrink()
	assert_float(hud._note.position.x + hud._note.size.x).is_equal_approx(AFTER.x - 28.0, 1.0)


func test_the_grenade_note_stays_in_the_middle() -> void:
	var hud := GrenadeHud.new()
	_add(hud)
	hud._show("GRENADE", "1")
	await _shrink()
	assert_float(hud._note.position.x + hud._note.size.x / 2.0).is_equal_approx(AFTER.x / 2.0, 1.0)


func test_the_clock_notice_stays_on_screen() -> void:
	var hud := DayClockHud.new()
	_add(hud)
	hud.notify("Il tuo negozio chiude tra un minuto")
	await _shrink()
	var half := hud._notice.size.x * hud._notice.scale.x / 2.0
	var middle := hud._notice.position.x + hud._notice.size.x / 2.0
	assert_float(middle + half).is_less_equal(AFTER.x - Minimap.CARD.x - 28.0 - DayClockHud.NOTICE_GAP + 1.0)


## Prima si aspetta che tutto sia al suo posto nello spazio grande, poi lo spazio si restringe.
func _shrink() -> void:
	await await_idle_frame()
	await await_idle_frame()
	_screen.size = AFTER
	await await_idle_frame()
	await await_idle_frame()


## Come nella scena del giocatore: a tutto schermo, ma fermo, senza leggere il Run.
func _add(hud: Control) -> void:
	_screen.add_child(hud)
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.set_process(false)
