extends Node
## Il gioco vero con la prima città tutta aperta, per girarla a piedi e fotografare i punti da chiudere (#182):
## 20 negozi, traverse, Fiera, retrobottega al massimo e cancello della villa aperto. È sempre domenica mattina.
##   godot --path . res://tools/city_walk/city_walk.tscn
## Niente viene salvato: le partite vere non si toccano.
##   F12   foto in reports/muri_invisibili, con posizione e direzione nel nome
##   F10   torna davanti al tuo negozio (se resti incastrato o cadi fuori dalla mappa)

const FairBench := preload("res://tools/fair_bench/fair_bench.gd")
const MAIN := preload("res://scenes/main.tscn")
const SHOTS := "res://reports/muri_invisibili"

var _run: Run


func _ready() -> void:
	_run = _open_city()
	var main := MAIN.instantiate()
	add_child(main)
	# Senza una partita scelta (`SaveSystem.slot` 0) non si scrive nessun salvataggio.
	Game.start(_run)
	main._show_city()
	_run.open_shop()
	for street in _run.ribbons_cut.size():
		_run.ribbons_cut[street] = true
	print("CITY_WALK negozi=%d traverse=%s fiera=%s villa=%s retrobottega=%d slot=%d" % [_run.shops.size(),
			_run.cross_street_days, _run.fair != null, _run.owns_villa(), _run.backroom_level, SaveSystem.slot])


static func _open_city() -> Run:
	var run := FairBench.sunday()
	run.backroom_level = Upgrades.MAX_BACKROOM
	run.money = run.villa_price()
	run.buy_villa()
	run.finale_pending = false
	return run


func _process(_delta: float) -> void:
	# Dal menu di pausa si può passare a una partita vera: lì l'orologio non si tocca.
	if Game.run == _run and _run.phase == Run.Phase.DAY:
		_run.ticks_left = _run.day_ticks


func _input(event: InputEvent) -> void:
	if Game.run != _run or not event is InputEventKey or not event.pressed or event.echo:
		return
	var player := get_tree().get_first_node_in_group(Player.GROUP) as Player
	if player == null:
		return
	match event.keycode:
		KEY_F12:
			_shoot(player)
		KEY_F10:
			player.global_position = Vector3(0, 0.1, 0)
			player.velocity = Vector3.ZERO


func _shoot(player: Player) -> void:
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(SHOTS))
	var at := player.global_position
	var file := "%s/%s x%.1f y%.1f z%.1f dir%d.png" % [SHOTS, Time.get_datetime_string_from_system().replace(":", "-"),
			at.x, at.y, at.z, roundi(player.rotation_degrees.y)]
	get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path(file))
	print("CITY_WALK foto: ", file)
	# Un lampo bianco: la foto è fatta.
	var layer := CanvasLayer.new()
	layer.layer = 100
	var flash := ColorRect.new()
	flash.color = Color(1, 1, 1, 0.6)
	flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(flash)
	add_child(layer)
	var tween := create_tween()
	tween.tween_property(flash, "color:a", 0.0, 0.25)
	tween.tween_callback(layer.queue_free)
