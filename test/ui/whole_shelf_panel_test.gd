extends GdUnitTestSuite
## La schermata di Tutto lo scaffale (SPEC §3.5): un cursore per set, fermo a quanto puoi
## pagare, il totale già scontato, e comprando la merce va nel Deposito.

const LEVEL_1 := "res://data/shops/shop_level_1.tres"

var _run: Run
var _shop: int
var _panel: WholeShelfPanel
var _previous_locale := ""


func before_test() -> void:
	_previous_locale = TranslationServer.get_locale()
	TranslationServer.set_locale("it")
	_run = Run.new()
	_shop = _run.add_shop(load(LEVEL_1))
	_run.upgrades["whole_shelf"] = 1
	_panel = auto_free(WholeShelfPanel.new())
	add_child(_panel)


func after_test() -> void:
	TranslationServer.set_locale(_previous_locale)


func test_one_slider_per_set_starting_at_zero() -> void:
	_run.money = 1_000_00
	_panel.open(_run, _shop)
	assert_bool(_panel.visible).is_true()
	assert_array(_panel.counts()).is_equal([0])
	assert_int(_panel.total()).is_equal(0)


func test_the_slider_stops_at_what_you_can_pay() -> void:
	_run.money = 10_00
	_panel.open(_run, _shop)
	_panel.set_count(0, 40)
	assert_array(_panel.counts()).is_equal([2])
	assert_int(_panel.total()).is_equal(8_00)


func test_the_total_is_discounted() -> void:
	_run.money = 1_000_00
	_run.upgrades["smooth_talk"] = 3
	_panel.open(_run, _shop)
	_panel.set_count(0, 10)
	assert_int(_panel.total()).is_equal(10 * 280)


func test_buying_sends_the_packs_to_the_deposit_and_closes() -> void:
	_run.money = 1_000_00
	var events := monitor_signals(_panel, false)
	_panel.open(_run, _shop)
	_panel.set_count(0, 12)
	assert_bool(_panel.confirm()).is_true()
	assert_bool(_panel.visible).is_false()
	assert_int(_run.deposit.size()).is_equal(12)
	assert_int(_run.money).is_equal(1_000_00 - 12 * 400)
	await assert_signal(events).is_emitted("bought", [_shop, [12] as Array[int]])


func test_cancel_buys_nothing() -> void:
	_run.money = 1_000_00
	_panel.open(_run, _shop)
	_panel.set_count(0, 12)
	_panel.cancel()
	assert_bool(_panel.visible).is_false()
	assert_array(_run.deposit).is_empty()
	assert_int(_run.money).is_equal(1_000_00)
