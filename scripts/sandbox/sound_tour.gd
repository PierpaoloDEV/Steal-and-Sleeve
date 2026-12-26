extends Node
## I suoni nelle scene vere del gioco (#188): un tasto numerico ti porta sul posto e fa succedere la
## cosa, coi volumi e le distanze di sempre. Si apre nell'editor e si lancia con F6. Non salva niente:
## nessuna partita vera viene toccata.

const CITY := "res://scenes/city/city.tscn"
const VEHICLES: Array[String] = ["Pickup", "Furgone", "Camion", "Tir", "Elicottero", "UFO", "Astronave"]
const HELP := """1  Garage: parte il prossimo veicolo
2  Arriva il Riccone
3  Arriva l'Influencer
4  Asta illegale (tutta)
5  Festa in villa (sali a piedi, poi tuffo)
6  Scatto della Polaroid
7  Timbro di un traguardo
0  Nascondi o mostra questo elenco

Premi di nuovo lo stesso numero per ripetere.
Puoi camminare e girarti per sentire da dove arriva."""

enum Place { NONE, HOME, AUCTION, PARTY }

var _city: City
var _place := Place.NONE
var _next_vehicle := 0
var _busy := false
var _panel: PanelContainer
var _now: Label


func _ready() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 50
	add_child(layer)
	_panel = PanelContainer.new()
	_panel.position = Vector2(12, 12)
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.modulate.a = 0.9
	layer.add_child(_panel)
	var column := VBoxContainer.new()
	_panel.add_child(column)
	_now = Label.new()
	_now.add_theme_font_size_override("font_size", 20)
	column.add_child(_now)
	var help := Label.new()
	help.text = HELP
	help.add_theme_font_size_override("font_size", 15)
	column.add_child(help)
	await _go_home()
	_now.text = "Premi un numero"


func _exit_tree() -> void:
	Game.run = null


func _input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	var number := key.physical_keycode - KEY_0
	if number < 0 or number > 7:
		return
	get_viewport().set_input_as_handled()
	if number == 0:
		_panel.visible = not _panel.visible
	elif not _busy:
		_busy = true
		await show_sound(number)
		_busy = false


## Fa succedere la cosa numero `number` dell'elenco.
func show_sound(number: int) -> void:
	match number:
		1:
			await _go_home()
			await _depart()
		2:
			await _go_home()
			await _visit(YourShopSales.Kind.RICH, "Arriva il Riccone")
		3:
			await _go_home()
			await _visit(YourShopSales.Kind.INFLUENCER, "Arriva l'Influencer")
		4:
			await _auction()
		5:
			await _party()
		6:
			await _go_home()
			var board := _city.your_shop.pin_board
			_stand(board.front_spot(), board.global_position)
			_now.text = "Scatto della Polaroid"
			await _pause(0.6)
			board._snap([] as Array[Polaroid])
		7:
			await _go_home()
			_now.text = "Timbro di un traguardo"
			EventBus.achievement_unlocked.emit(Achievements.ALL_SETS)


func _depart() -> void:
	var garage := _city.your_shop.garage
	garage.finish_departures()
	var tier := _next_vehicle
	_next_vehicle = (tier + 1) % VEHICLES.size()
	_now.text = "Garage: %s (%d di %d)" % [VEHICLES[tier], tier + 1, VEHICLES.size()]
	Game.run.vehicle.tier = tier
	await _pause(0.1)
	var inside := _city.your_shop.workbench.global_position - garage.global_position
	inside.y = 0.0
	_stand(garage.global_position + inside.normalized() * 5.0, garage.global_position + Vector3.UP)
	await _pause(0.5)
	garage._leave(0)


func _visit(kind: YourShopSales.Kind, title: String) -> void:
	var shop := _city.your_shop.floor_shop
	shop.send_customers_away()
	var door := shop._marker("DoorInside").global_position
	var counter := shop._marker("CounterFront").global_position
	_stand(door.lerp(counter, 0.6), door + Vector3.UP * 1.5)
	_now.text = title
	await _pause(0.6)
	var visit := YourShopSales.Visit.new()
	visit.kind = kind
	Game.run.your_shop.visits.append(visit)


func _auction() -> void:
	var run := _evening()
	run.upgrades[Upgrades.YOUR_SHOP_ID] = 1
	run.your_shop.level = 1
	var auction := IllegalAuction.new()
	var card_set := CardSets.base_set()
	auction.card = Card.new(card_set, card_set.first_index(CardSetData.Rarity.LEGENDARY))
	auction.start_price = 10_000
	# Tutti e dieci i rilanci, per sentire la scala intera.
	auction.raises.assign([0, 1, 2, 0, 1, 2, 0, 1, 2, 0])
	run.auction = auction
	run.report.auction_income = auction.final_price()
	_now.text = "Asta: bussata, dieci rilanci, martelletto"
	await _open(run, Place.AUCTION)


func _party() -> void:
	var run := _evening()
	run.close_auction()
	run.close_report()
	run.money = Balance.shared().villa_price
	await _open(run, Place.PARTY)
	_now.text = "Festa: sali il vialetto e salta nella piscina"
	_player().global_position = City.gate_position() + Vector3(-4, 0, 3)
	_city.gate.use.interact(_player())
	_city.confirm.answer(true)


func _go_home() -> void:
	if _place == Place.HOME:
		return
	var run := _evening()
	run.report = null
	run.backroom_level = 6
	for i in 4:
		run.money += run.upgrade_price(Upgrades.YOUR_SHOP_ID)
		run.buy_upgrade(Upgrades.YOUR_SHOP_ID)
	await _open(run, Place.HOME)


## Una partita finta, di sera.
func _evening() -> Run:
	var run := Run.new_game(188)
	run.first_day = null
	run.close_shops()
	run.arrive_home()
	return run


func _open(run: Run, place: Place) -> void:
	if _city != null:
		_city.queue_free()
		await _city.tree_exited
	Game.start(run)
	_city = (load(CITY) as PackedScene).instantiate()
	add_child(_city)
	_place = place
	await _pause(0.3)


func _player() -> Player:
	return _city.find_child("Player") as Player


func _stand(at: Vector3, target: Vector3) -> void:
	var player := _player()
	player.global_position = at
	player.velocity = Vector3.ZERO
	player.face(target)


func _pause(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout
