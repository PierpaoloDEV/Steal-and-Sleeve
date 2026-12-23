class_name ShopThieves
extends Node3D
## I ladri della Banda che si vedono in un negozio (SPEC §3.8 C, §12.2): uno per colpo in corso qui,
## più il vortice della mini-granata col Capobanda. Come i commessi ci sono solo nei negozi vicini a
## te: quando un negozio si accende i suoi ladri sono già al lavoro, dopo entrano dalla porta. Il
## bottino l'ha già contato il Run.

var _shop: Shop
var _actors := {}
var _was_active := false
## Le mini-granate già fatte vedere, per colpo.
var _blasts_seen := {}
var _wind: AudioStreamPlayer3D
var _vortices: Array[Vortex] = []


func setup(shop: Shop) -> void:
	_shop = shop
	_wind = WatchSounds.player(self, "Wind", GrenadeSounds.wind(), 25.0)


## I ladri che si vedono adesso, compresi quelli che stanno uscendo.
func actors() -> Array[ShopThief]:
	var out: Array[ShopThief] = []
	for child in get_children():
		if child is ShopThief and not child.is_queued_for_deletion():
			out.append(child)
	return out


func _process(_delta: float) -> void:
	sync()


## Rimette in pari i ladri coi colpi del Run (lo chiama anche il test).
func sync() -> void:
	for vortex in _vortices.duplicate():
		if vortex.time >= Vortex.SECONDS:
			_vortices.erase(vortex)
			vortex.queue_free()
			_wind.stop()
	var active := _shop.clerks_active()
	if not active:
		if _was_active:
			for actor in actors():
				actor.queue_free()
			_actors.clear()
		_was_active = false
		return
	var here := {}
	if _shop.run.shops_open():
		for raid in _shop.run.gang.raids:
			if raid.shop == _shop.index and not raid.caught:
				here[raid] = true
	for raid: Gang.Raid in _actors.keys():
		if not here.has(raid):
			(_actors[raid] as ShopThief).leave()
			_actors.erase(raid)
	for raid: Gang.Raid in here:
		if not _actors.has(raid):
			_actors[raid] = _enter(raid)
			# Quello che è successo prima che si vedesse non si recita.
			if not _was_active and not raid.blast.is_empty():
				_blasts_seen[raid] = true
		if not raid.blast.is_empty() and not _blasts_seen.has(raid):
			_blasts_seen[raid] = true
			_show_blast(raid)
	for raid: Gang.Raid in _blasts_seen.keys():
		if not _shop.run.gang.raids.has(raid):
			_blasts_seen.erase(raid)
	_was_active = true


func _enter(raid: Gang.Raid) -> ShopThief:
	var actor := ShopThief.new()
	actor.name = "Thief"
	add_child(actor, true)
	var tones := CharacterModel.SKIN_TONES
	var number := _shop.run.gang.raids.find(raid)
	actor.setup(_shop, raid, _was_active,
			tones[posmod(hash([_shop.run.game_seed, "thief", number]), tones.size())])
	# Col Capobanda è lui il primo ladro.
	(actor.model as ThiefModel).set_member(number, number == 0 and Perks.has_gang_leader(_shop.run))
	actor.left.connect(actor.queue_free)
	return actor


## Il vortice della mini-granata, davanti allo scaffale che ha svuotato per primo.
func _show_blast(raid: Gang.Raid) -> void:
	var places := {}
	for spot in raid.blast:
		places[spot] = _shop.pack_place(spot)
	var vortex := Vortex.new()
	vortex.name = "MiniVortex"
	vortex.top_level = true
	add_child(vortex)
	vortex.global_position = _shop.shelf_front(raid.blast[0]).origin
	vortex.open(Balance.shared().mini_grenade_radius)
	_shop.feed_vortex(vortex, raid.blast, places)
	_vortices.append(vortex)
	_wind.global_position = vortex.global_position + Vector3(0, 1.2, 0)
	_wind.play()
